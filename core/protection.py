from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

from utils.paths import WindowsPaths
from utils.i18n import tr


class ProtectedPathError(ValueError):
    pass


@dataclass(frozen=True)
class FileStamp:
    device: int
    inode: int
    size: int
    modified_ns: int

    @classmethod
    def from_stat(cls, info: os.stat_result) -> FileStamp:
        return cls(info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
SYSTEM_DIRS = {
    "windows", "program files", "program files (x86)", "programdata", "recovery",
    "boot", "efi", "system volume information", "$recycle.bin", "perflogs",
    "windows.old", "documents and settings", "config.msi",
}
SYSTEM_FILES = {
    "hiberfil.sys", "pagefile.sys", "swapfile.sys", "bootmgr", "bootnxt", "boot.ini",
    "ntuser.dat", "ntuser.dat.log1", "ntuser.dat.log2", "usrclass.dat",
}
PROFILE_DATA_NAMES = {
    "appdata", "msg", "msgattach", "messagedb", "filestorage", "wechat files",
    "xwechat_files", "tencent files", "nt_qq", "dingtalk", "feishu", "lark", "wxwork",
    "wework", "wework files", "tencent", ".ssh", ".gnupg", ".git", ".codex",
}
BROWSER_DATA_NAMES = {
    "bookmarks", "bookmarks.bak", "cookies", "cookies-journal", "login data",
    "login data-journal", "logins.json", "key4.db", "cookies.sqlite", "places.sqlite",
    "local state", "preferences", "secure preferences", "history", "web data",
    "session storage", "local storage", "indexeddb",
}
DEVICE_NAMES = {"con", "prn", "aux", "nul", *(f"{prefix}{n}" for prefix in ("com", "lpt")
                                             for n in "123456789¹²³")}


def is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & REPARSE_POINT)


def scanned_file_stat(path: Path, info: os.stat_result) -> os.stat_result | None:
    if not stat.S_ISREG(info.st_mode):
        return None
    if info.st_nlink == 0:
        # Windows DirEntry.stat() omits the device, file index, and hard-link count.
        info = path.lstat()
    if is_link(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink < 1:
        return None
    return info


def plain_path(path: Path) -> os.stat_result:
    """Check every component without traversing symlinks, junctions or path aliases."""
    if not path.is_absolute() or path.anchor.startswith("\\"):
        raise ProtectedPathError(tr("仅支持本机磁盘的绝对路径。"))
    for part in path.parts[1:]:
        if (
            part in {".", ".."} or part != part.rstrip(" .") or ":" in part
            or part.partition(".")[0].casefold() in DEVICE_NAMES
        ):
            raise ProtectedPathError(tr("路径包含设备名、备用数据流或异常路径段。"))
    for component in [*reversed(path.parents), path]:
        info = component.lstat()
        if is_link(info):
            raise ProtectedPathError(tr("已拦截目录联接、符号链接或其他重解析点：{0}", component))
    if path.resolve(strict=True) != path:
        raise ProtectedPathError(tr("已拦截路径别名。"))
    return info


def regular_file(path: Path) -> FileStamp:
    info = plain_path(path)
    if not stat.S_ISREG(info.st_mode):
        raise ProtectedPathError(tr("只允许对常规文件执行清理。"))
    if info.st_nlink != 1:
        raise ProtectedPathError(tr("已保护共享同一数据的硬链接文件。"))
    return FileStamp.from_stat(info)


class SafetyPolicy:
    def __init__(self, paths: WindowsPaths, app_home: Path, packed_executable: Path | None = None):
        self.paths = paths
        self.protected = (
            (packed_executable, app_home / "assets" / "skins", app_home / "data")
            if packed_executable else (app_home,)
        )

    def _base(self, path: Path) -> Path:
        try:
            relative = path.relative_to(self.paths.drive)
        except ValueError as error:
            raise ProtectedPathError(tr("清理范围限定为 C 盘。")) from error
        if any(path.is_relative_to(location) for location in self.protected):
            raise ProtectedPathError(tr("已保护本工具、皮肤和本地战报数据。"))
        if len(relative.parts) < 2 or path.name.casefold() in SYSTEM_FILES:
            raise ProtectedPathError(tr("已保护盘根及系统文件。"))
        return relative

    def radar(self, path: Path) -> FileStamp:
        relative = self._base(path)
        profile = self.paths.profile
        allowed_roots = (profile, self.paths.downloads, self.paths.documents)
        if (
            relative.parts[0].casefold() in SYSTEM_DIRS
            or not any(path.is_relative_to(root) for root in allowed_roots)
            or any(part.casefold() in PROFILE_DATA_NAMES for part in relative.parts)
            or path.name.casefold() in BROWSER_DATA_NAMES
        ):
            raise ProtectedPathError(tr("此路径受保护。大文件雷达仅允许处理当前用户的普通资料。"))
        return regular_file(path)

    def check_cache_scope(self, path: Path, root: Path, domain: str) -> None:
        drive_relative = self._base(path)
        if not path.is_relative_to(root) or path == root:
            raise ProtectedPathError(tr("文件超出该项扫描的缓存范围。"))
        first = drive_relative.parts[0].casefold()
        if first in SYSTEM_DIRS:
            allowed = (
                self.paths.windows / "Temp",
                self.paths.windows / "Prefetch",
                self.paths.windows / "SoftwareDistribution" / "Download",
                self.paths.program_data / "Microsoft" / "Windows" / "WER",
            )
            if domain != "system" or not any(path.is_relative_to(scope) for scope in allowed):
                raise ProtectedPathError(tr("已保护 Windows 核心目录。"))
        names = {part.casefold() for part in path.relative_to(root).parts}
        if names & (BROWSER_DATA_NAMES | SYSTEM_FILES):
            raise ProtectedPathError(tr("已保护登录凭据、浏览器资料及系统文件。"))
        if domain == "messaging" and (
            names & {"msg", "msgattach", "filestorage", "db", "database", "config", "account", "profile"}
            or path.suffix.casefold() in {".db", ".sqlite", ".sqlite3", ".ldb", ".dat", ".json",
                                         ".ini", ".xml", ".cfg", ".wal", ".shm", ".bak"}
        ):
            raise ProtectedPathError(tr("已保护聊天数据库、接收文件及账号配置。"))

    def cache(self, path: Path, root: Path, domain: str) -> FileStamp:
        self.check_cache_scope(path, root, domain)
        return regular_file(path)
