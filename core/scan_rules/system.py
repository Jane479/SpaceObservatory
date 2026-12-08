from pathlib import Path

from core.scan_rules import CacheRule
from utils.paths import WindowsPaths


def thumbnails(relative: Path) -> bool:
    name = relative.name.casefold()
    return len(relative.parts) == 1 and name.startswith("thumbcache_") and name.endswith(".db")


def prefetch(relative: Path) -> bool:
    return len(relative.parts) == 1 and relative.suffix.casefold() == ".pf"


def rules(p: WindowsPaths):
    standard_temp = p.local / "Temp"
    yield CacheRule("用户临时文件", "system", standard_temp, default=True)
    if p.temp != standard_temp and p.temp.name.casefold() in {"temp", "tmp"}:
        if p.temp != p.windows / "Temp":
            yield CacheRule("自定义 %TEMP%（请核对目录）", "system", p.temp)
    yield CacheRule("Windows 临时文件", "system", p.windows / "Temp", default=True)
    yield CacheRule(
        "Windows 更新下载残留", "system", p.windows / "SoftwareDistribution" / "Download",
        default=True,
    )
    yield CacheRule("预读取缓存（.pf）", "system", p.windows / "Prefetch", prefetch, True)
    for base in (p.local, p.program_data):
        for folder in ("ReportArchive", "ReportQueue"):
            yield CacheRule("Windows 错误报告", "system", base / "Microsoft" / "Windows" / "WER" / folder,
                            default=True)
    yield CacheRule(
        "资源管理器缩略图缓存", "system", p.local / "Microsoft" / "Windows" / "Explorer",
        thumbnails, True,
    )
