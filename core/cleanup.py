from __future__ import annotations

import os
import shutil
import stat
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Callable

from core.protection import (
    FileStamp, ProtectedPathError, SafetyPolicy, is_link, plain_path, scanned_file_stat,
)
from core.scan_rules import CacheRule
from utils.windows import RecycleBinState, empty_recycle_bin, pin_directories, recycle_bin_info
from utils.i18n import tr


@dataclass(frozen=True)
class Candidate:
    path: Path
    stamp: FileStamp


@dataclass(frozen=True)
class ScanGroup:
    rule: CacheRule
    entries: tuple[Candidate, ...]

    @property
    def size(self) -> int:
        return sum(entry.stamp.size for entry in self.entries)


@dataclass(frozen=True)
class ScanReport:
    groups: tuple[ScanGroup, ...]
    recycle: RecycleBinState | None
    skipped: int
    recycle_error: str | None
    unavailable: tuple[str, ...]

    @property
    def size(self) -> int:
        return sum(group.size for group in self.groups) + (self.recycle.bytes if self.recycle else 0)


@dataclass(frozen=True)
class CleanResult:
    files: int
    processed_bytes: int
    free_before: int
    free_after: int
    failures: tuple[str, ...]
    items: tuple[str, ...]

    @property
    def free_change(self) -> int:
        return self.free_after - self.free_before


def scan(
    rules: tuple[CacheRule, ...], policy: SafetyPolicy, cancel: Event, progress: Callable[[str], None]
) -> ScanReport:
    groups = []
    seen = set()
    skipped = 0
    unavailable = []
    for rule in rules:
        if cancel.is_set():
            break
        progress(tr("正在扫描 {0}", tr(rule.title)))
        try:
            root_info = plain_path(rule.root)
            if not stat.S_ISDIR(root_info.st_mode):
                continue
        except FileNotFoundError:
            continue
        except (OSError, ProtectedPathError) as error:
            unavailable.append(f"{rule.root} · {error}")
            continue
        entries = []
        directories = [rule.root]
        while directories and not cancel.is_set():
            folder = directories.pop()
            try:
                with os.scandir(folder) as listing:
                    for entry in listing:
                        if cancel.is_set():
                            break
                        try:
                            info = entry.stat(follow_symlinks=False)
                            if is_link(info):
                                skipped += 1
                                continue
                            path = Path(entry.path)
                            if stat.S_ISDIR(info.st_mode):
                                directories.append(path)
                                continue
                            if not stat.S_ISREG(info.st_mode) or path in seen or not rule.includes(path):
                                continue
                            policy.check_cache_scope(path, rule.root, rule.domain)
                            file_info = scanned_file_stat(path, info)
                            if file_info is None or file_info.st_nlink != 1:
                                skipped += 1
                                continue
                            entries.append(Candidate(path, FileStamp.from_stat(file_info)))
                            seen.add(path)
                        except (OSError, ProtectedPathError):
                            skipped += 1
            except OSError:
                skipped += 1
        if entries:
            groups.append(ScanGroup(rule, tuple(entries)))
    recycle = None
    recycle_error = None
    if not cancel.is_set():
        try:
            recycle = recycle_bin_info(policy.paths.drive)
        except OSError as error:
            recycle_error = str(error)
    return ScanReport(tuple(groups), recycle, skipped, recycle_error, tuple(unavailable))


class Cleaner:
    def __init__(self, policy: SafetyPolicy):
        self.policy = policy

    def _run(
        self,
        targets: list[tuple[Candidate, CacheRule | None]],
        permanent: bool,
        progress: Callable[[str], None],
        recycle: RecycleBinState | None,
    ) -> CleanResult:
        from send2trash import send2trash

        drive = self.policy.paths.drive
        before = shutil.disk_usage(drive).free
        size = 0
        files = 0
        failures = []
        items = []
        seen = set()
        if recycle and recycle.items:
            try:
                if recycle_bin_info(drive) != recycle:
                    raise ProtectedPathError(tr("回收站内容已变化，请重新扫描和确认。"))
                empty_recycle_bin(drive)
                items.append(tr("{0} 回收站（{1} 项）", drive, recycle.items))
                size += recycle.bytes
                files += recycle.items
            except (OSError, ProtectedPathError) as error:
                failures.append(tr("{0} 回收站 · {1}", drive, error))
        for index, (target, rule) in enumerate(targets, 1):
            path = target.path
            if path in seen:
                continue
            seen.add(path)
            if index == 1 or index % 100 == 0:
                progress(tr("正在处理 {0} / {1} 个文件", index, len(targets)))
            try:
                # Validate before opening parents and then again while the parents are held.
                plain_path(path)
                with pin_directories(list(reversed(path.parents))[1:]):
                    if rule:
                        if not rule.includes(path):
                            raise ProtectedPathError(tr("文件已不符合缓存规则。"))
                        actual = self.policy.cache(path, rule.root, rule.domain)
                    else:
                        actual = self.policy.radar(path)
                    if actual != target.stamp:
                        raise ProtectedPathError(tr("文件自扫描后已发生变化，请重新扫描。"))
                    if permanent:
                        path.unlink()
                    else:
                        send2trash(str(path))
                files += 1
                size += actual.size
                items.append(str(path))
            except (OSError, ProtectedPathError) as error:
                failures.append(f"{path} · {error}")
        after = shutil.disk_usage(drive).free
        return CleanResult(files, size, before, after, tuple(failures), tuple(items))

    def selected(
        self, report: ScanReport, selected: list[int], permanent: bool,
        confirmed_bin: bool, progress: Callable[[str], None],
    ) -> CleanResult:
        targets = [(item, report.groups[index].rule)
                   for index in selected for item in report.groups[index].entries]
        recycle = report.recycle if confirmed_bin else None
        return self._run(targets, permanent, progress, recycle)

    def large_file(self, candidate: Candidate, permanent: bool) -> CleanResult:
        return self._run([(candidate, None)], permanent, lambda _: None, None)
