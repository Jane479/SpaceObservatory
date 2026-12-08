import re

from core.scan_rules import CacheRule, subdirs
from utils.paths import WindowsPaths


CHROMIUM_PROFILE = re.compile(r"Default|Profile \d+|Guest Profile", re.IGNORECASE)
CHROMIUM_CACHES = ("Cache", "Code Cache", "GPUCache", "DawnGraphiteCache", "DawnWebGPUCache")


def rules(p: WindowsPaths):
    for title, base in (
        ("Chrome", p.local / "Google" / "Chrome" / "User Data"),
        ("Edge", p.local / "Microsoft" / "Edge" / "User Data"),
    ):
        for profile in subdirs(base):
            if CHROMIUM_PROFILE.fullmatch(profile.name):
                for cache in CHROMIUM_CACHES:
                    yield CacheRule(f"{title} 浏览器缓存", "browser", profile / cache, default=True)
    for profile in subdirs(p.local / "Mozilla" / "Firefox" / "Profiles"):
        for cache in ("cache2", "startupCache", "shader-cache"):
            yield CacheRule("Firefox 浏览器缓存", "browser", profile / cache, default=True)
