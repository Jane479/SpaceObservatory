from pathlib import Path

from core.protection import ProtectedPathError, plain_path
from core.scan_rules import CacheRule, subdirs
from utils.paths import WindowsPaths


def remote_maven_download(repository: Path, relative: Path) -> bool:
    marker = repository / relative.parent / "_remote.repositories"
    try:
        info = plain_path(marker)
        if info.st_size > 128 * 1024:
            return False
        lines = marker.read_text(encoding="utf-8", errors="replace").splitlines()
    except (OSError, ProtectedPathError):
        return False
    prefix = relative.name + ">"
    repositories = [line[len(prefix):].partition("=")[0] for line in lines
                    if line.startswith(prefix) and "=" in line[len(prefix):]]
    return bool(repositories) and all(repositories)


def rules(p: WindowsPaths):
    caches = (
        ("npm 下载缓存", p.local / "npm-cache" / "_cacache"),
        ("Yarn 下载缓存", p.local / "Yarn" / "Cache"),
        ("Yarn Berry 全局下载缓存", p.profile / ".yarn" / "berry" / "cache"),
        ("pnpm 默认存储", p.local / "pnpm" / "store"),
        ("pip HTTP 与 wheel 缓存", p.local / "pip" / "Cache" / "http-v2"),
        ("pip HTTP 与 wheel 缓存", p.local / "pip" / "Cache" / "http"),
        ("pip HTTP 与 wheel 缓存", p.local / "pip" / "Cache" / "wheels"),
        ("Cargo 下载缓存", p.profile / ".cargo" / "registry" / "cache"),
        ("NuGet HTTP 缓存", p.local / "NuGet" / "v3-cache"),
        ("NuGet 临时缓存", p.temp / "NuGetScratch"),
    )
    for title, path in caches:
        yield CacheRule(title, "developer", path)
    for folder in subdirs(p.profile / ".gradle" / "caches" / "modules-2"):
        if folder.name.startswith("files-2."):
            yield CacheRule("Gradle 已下载依赖", "developer", folder)
    repository = p.profile / ".m2" / "repository"
    yield CacheRule("Maven 已标记为远程下载的依赖", "developer", repository,
                    lambda relative: remote_maven_download(repository, relative))
