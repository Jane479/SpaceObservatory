from __future__ import annotations

import heapq
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Callable

from core.cleanup import Candidate
from core.protection import FileStamp, is_link, scanned_file_stat
from utils.i18n import tr


@dataclass(frozen=True)
class DiskReport:
    directories: tuple[tuple[Path, int], ...]
    large_files: tuple[Candidate, ...]
    file_count: int
    skipped: int
    cancelled: bool
    wechat_bytes: int = 0


def scan_disk(
    root: Path, cancel: Event, progress: Callable[[str], None], wechat_roots: tuple[Path, ...] = ()
) -> DiskReport:
    totals: dict[Path, int] = {}
    largest: list[tuple[int, int, Candidate]] = []
    shared = set()
    stack = [(root, root)]
    skipped = 0
    count = 0
    folders = 0
    wechat_bytes = 0
    while stack and not cancel.is_set():
        folder, bucket = stack.pop()
        folders += 1
        if folders == 1 or folders % 200 == 0:
            progress(tr("已扫描 {0:,} 个目录、{1:,} 个文件", folders, count))
        try:
            with os.scandir(folder) as listing:
                for entry in listing:
                    if cancel.is_set():
                        break
                    path = Path(entry.path)
                    try:
                        info = entry.stat(follow_symlinks=False)
                        file_info = scanned_file_stat(path, info)
                    except OSError:
                        skipped += 1
                        continue
                    if is_link(info):
                        skipped += 1
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        child_bucket = path if folder == root else bucket
                        totals.setdefault(child_bucket, 0)
                        stack.append((path, child_bucket))
                        continue
                    if file_info is None:
                        continue
                    key = (file_info.st_dev, file_info.st_ino)
                    if file_info.st_nlink > 1 and file_info.st_ino:
                        if key in shared:
                            continue
                        shared.add(key)
                    count += 1
                    totals[bucket] = totals.get(bucket, 0) + file_info.st_size
                    if any(path.is_relative_to(directory) for directory in wechat_roots):
                        wechat_bytes += file_info.st_size
                    if len(largest) < 100 or file_info.st_size > largest[0][0]:
                        item = (file_info.st_size, count, Candidate(path, FileStamp.from_stat(file_info)))
                        if len(largest) < 100:
                            heapq.heappush(largest, item)
                        else:
                            heapq.heapreplace(largest, item)
        except OSError:
            skipped += 1
    return DiskReport(
        tuple(sorted(totals.items(), key=lambda item: (-item[1], str(item[0]).casefold()))),
        tuple(item[2] for item in sorted(largest, reverse=True)),
        count, skipped, cancel.is_set(), wechat_bytes,
    )
