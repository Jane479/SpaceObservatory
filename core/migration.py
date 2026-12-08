from __future__ import annotations

import hashlib
import os
import shutil
import stat
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from core.protection import ProtectedPathError, SYSTEM_DIRS, is_link, plain_path
from core.scan_rules import subdirs
from utils.paths import WindowsPaths
from utils.windows import check_migration_file, named_streams, require_fixed_ntfs, system_tool
from utils.i18n import tr


@dataclass(frozen=True)
class MigrationPlan:
    source: Path
    destination: Path
    bytes: int
    entries: int
    target_free: int


@dataclass(frozen=True)
class MigrationResult:
    source: Path
    destination: Path
    backup: Path
    backup_identity: tuple[int, int]


@dataclass(frozen=True)
class _Entry:
    directory: bool
    bytes: int
    streams: tuple[tuple[str, int], ...]
    fingerprint: tuple[str, ...]


def sources(p: WindowsPaths) -> tuple[tuple[str, Path], ...]:
    choices = [(tr("Windows 下载目录"), p.downloads)]
    for profile in subdirs(p.documents / "WeChat Files"):
        for leaf in ("File", "Video"):
            choices.append((tr("微信 {0} · {1}", profile.name, leaf), profile / "FileStorage" / leaf))
    for profile in subdirs(p.documents / "xwechat_files"):
        for leaf in ("file", "attach"):
            choices.append((tr("微信 {0} · {1}", profile.name, leaf), profile / "msg" / leaf))
    for profile in subdirs(p.documents / "Tencent Files"):
        if profile.name.isdecimal():
            choices.append((tr("QQ / TIM {0} · 接收文件", profile.name), profile / "FileRecv"))
    valid = []
    for label, path in choices:
        if not path.is_relative_to(p.drive) or path == p.drive:
            continue
        if path.relative_to(p.drive).parts[0].casefold() in SYSTEM_DIRS:
            continue
        try:
            if stat.S_ISDIR(plain_path(path).st_mode):
                valid.append((label, path))
        except (OSError, ProtectedPathError):
            continue
    return tuple(valid)


def _sha256(path: Path | str) -> str:
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _manifest(root: Path, hash_contents: bool, require_idle: bool) -> dict[Path, _Entry]:
    records = {}
    pending = [root]
    while pending:
        path = pending.pop()
        info = plain_path(path)
        directory = stat.S_ISDIR(info.st_mode)
        if not directory and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
            raise ProtectedPathError(tr("迁移范围含硬链接或特殊文件：{0}", path))
        attributes = getattr(info, "st_file_attributes", 0)
        if attributes & 0x4000:
            raise ProtectedPathError(tr("迁移范围含 EFS 加密文件：{0}", path))
        if require_idle and not directory:
            try:
                check_migration_file(path)
            except OSError as error:
                raise OSError(tr("请关闭正在占用文件的程序，或检查权限：{0}", path)) from error
        streams = named_streams(path)
        fingerprint = []
        if hash_contents:
            if not directory:
                fingerprint.append(_sha256(path))
            fingerprint.extend(_sha256(str(path) + stream) for stream, _ in streams)
        records[path.relative_to(root)] = _Entry(
            directory, 0 if directory else info.st_size, streams, tuple(fingerprint),
        )
        if directory:
            with os.scandir(path) as children:
                pending.extend(Path(entry.path) for entry in children)
    return records


def _preflight(source: Path, destination: Path, p: WindowsPaths, app_home: Path) -> None:
    if source not in {path for _, path in sources(p)}:
        raise ProtectedPathError(tr("只能迁移已识别的下载目录或微信、QQ 接收目录。"))
    if source == app_home or app_home.is_relative_to(source):
        raise ProtectedPathError(tr("请先把正在运行的便携工具移出迁移范围。"))
    if destination.anchor.casefold() != "d:\\" or destination == Path("D:/"):
        raise ProtectedPathError(tr("请在 D 盘选择迁移目标。"))
    if os.path.lexists(destination):
        raise FileExistsError(tr("目标目录已存在：{0}", destination))
    if destination.name != source.name:
        raise ProtectedPathError(tr("目标目录名称必须与源目录相同。"))
    if not stat.S_ISDIR(plain_path(destination.parent).st_mode):
        raise ProtectedPathError(tr("目标父路径不是普通目录。"))
    require_fixed_ntfs(p.drive)
    require_fixed_ntfs(Path(destination.anchor))


def prepare(source: Path, destination: Path, p: WindowsPaths, app_home: Path) -> MigrationPlan:
    _preflight(source, destination, p, app_home)
    entries = _manifest(source, hash_contents=False, require_idle=True)
    size = sum(entry.bytes + sum(length for _, length in entry.streams) for entry in entries.values())
    free = shutil.disk_usage(destination.parent).free
    if free < size + max(32 * 1024 ** 2, len(entries) * 8192):
        raise OSError(tr("D 盘可用空间不足，无法安全复制源目录。"))
    return MigrationPlan(source, destination, size, len(entries), free)


def _copy(source: Path, stage: Path) -> None:
    task = subprocess.run([
        str(system_tool("robocopy.exe")), str(source), str(stage), "/E", "/COPY:DATS", "/DCOPY:DATE",
        "/XJ", "/SL", "/R:0", "/W:0", "/NP", "/NFL", "/NDL",
    ], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    if task.returncode not in {0, 1}:
        raise OSError(tr("Robocopy 返回 {0}：{1}", task.returncode, task.stdout.decode('oem', errors='replace').strip()))


def _junction(source: Path, destination: Path) -> None:
    command = system_tool("cmd.exe")
    environment = {**os.environ, "KIORI_JUNCTION_FROM": str(source), "KIORI_JUNCTION_TO": str(destination)}
    line = f'"{command}" /D /V:OFF /C mklink /J "%KIORI_JUNCTION_FROM%" "%KIORI_JUNCTION_TO%"'
    task = subprocess.run(line, executable=command, env=environment, capture_output=True,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    if task.returncode != 0:
        raise OSError(tr("mklink /J 返回 {0}。", task.returncode))


def _expected_link(source: Path, destination: Path) -> bool:
    return os.path.isjunction(source) and source.resolve(strict=True) == destination


def migrate(
    plan: MigrationPlan, p: WindowsPaths, app_home: Path, progress: Callable[[str], None]
) -> MigrationResult:
    current = prepare(plan.source, plan.destination, p, app_home)
    if (plan.bytes, plan.entries) != (current.bytes, current.entries):
        raise ProtectedPathError(tr("源目录内容已变化，请重新检查并确认。"))
    source, destination = current.source, current.destination
    token = uuid.uuid4().hex
    stage = destination.parent / f".kiori-stage-{token}"
    backup = source.parent / f".kiori-original-{token}"
    progress(tr("正在核对源文件内容与数据流"))
    original = _manifest(source, hash_contents=True, require_idle=True)
    stage.mkdir()
    renamed = False
    try:
        progress(tr("正在复制到 D 盘"))
        _copy(source, stage)
        progress(tr("正在验证副本并检查源文件是否变化"))
        if _manifest(stage, hash_contents=True, require_idle=False) != original:
            raise ProtectedPathError(tr("D 盘副本的文件、内容或数据流校验失败。"))
        if _manifest(source, hash_contents=True, require_idle=True) != original:
            raise ProtectedPathError(tr("复制期间源目录有变化，请退出占用程序后重试。"))
        stage.rename(destination)
        source.rename(backup)
        renamed = True
        if _manifest(backup, hash_contents=True, require_idle=True) != original:
            raise ProtectedPathError(tr("目录切换时检测到内容变化。"))
        progress(tr("正在建立并检查目录联接"))
        _junction(source, destination)
        if not _expected_link(source, destination):
            raise ProtectedPathError(tr("新目录联接指向异常。"))
        info = backup.lstat()
        return MigrationResult(source, destination, backup, (info.st_dev, info.st_ino))
    except (OSError, ProtectedPathError) as error:
        if renamed:
            try:
                if _expected_link(source, destination):
                    source.rmdir()
                if not os.path.lexists(source):
                    backup.rename(source)
                    renamed = False
            except OSError:
                pass
        original_path = backup if renamed else source
        copy_path = destination if destination.exists() else stage
        raise OSError(tr("迁移未完成：{0}\n原件：{1}\n副本或临时目录：{2}", error, original_path, copy_path)) from error


def reclaim(result: MigrationResult, progress: Callable[[str], None]) -> int:
    if not _expected_link(result.source, result.destination):
        raise ProtectedPathError(tr("原位置的目录联接已变化，保留 C 盘备份。"))
    backup = result.backup
    info = plain_path(backup)
    if (info.st_dev, info.st_ino) != result.backup_identity or is_link(info):
        raise ProtectedPathError(tr("备份目录已变化。"))
    progress(tr("正在重新验证 C 盘备份与 D 盘副本"))
    old = _manifest(backup, hash_contents=True, require_idle=True)
    target = _manifest(result.destination, hash_contents=True, require_idle=False)
    if any(target.get(path) != entry for path, entry in old.items()):
        raise ProtectedPathError(tr("有文件或数据流在 D 盘缺失或已变化，保留 C 盘备份。"))
    progress(tr("正在清除已验证的 C 盘备份"))
    for path, entry in sorted(old.items(), key=lambda item: len(item[0].parts), reverse=True):
        item = backup / path
        plain_path(item)
        if entry.directory:
            item.rmdir()
        else:
            item.unlink()
    return sum(entry.bytes + sum(length for _, length in entry.streams) for entry in old.values())
