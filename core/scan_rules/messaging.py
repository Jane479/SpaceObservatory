from core.scan_rules import CacheRule, subdirs
from utils.paths import WindowsPaths


def rules(p: WindowsPaths):
    for profile in subdirs(p.documents / "WeChat Files"):
        for cache in ("Cache", "Temp"):
            yield CacheRule("微信旧版临时缓存", "messaging", profile / "FileStorage" / cache)
    for profile in subdirs(p.documents / "xwechat_files"):
        for cache in ("cache", "temp"):
            yield CacheRule("微信新版临时缓存", "messaging", profile / cache)
    for profile in subdirs(p.documents / "Tencent Files"):
        if profile.name.isdecimal():
            for cache in ("Cache", "Temp"):
                yield CacheRule("QQ / TIM 临时缓存", "messaging", profile / cache)
                yield CacheRule("QQ NT 临时缓存", "messaging", profile / "nt_qq" / "nt_data" / cache)
    for title, bases in (
        ("钉钉", (p.local / "DingTalk", p.roaming / "DingTalk")),
        ("飞书", (p.local / "Feishu", p.roaming / "Feishu", p.roaming / "LarkShell")),
        ("企业微信", (p.local / "WXWork", p.roaming / "Tencent" / "WXWork")),
        ("QQ / TIM", (p.roaming / "QQ", p.roaming / "TIM")),
    ):
        for base in bases:
            for folder in ("Cache", "Code Cache", "GPUCache"):
                yield CacheRule(f"{title} 界面缓存", "messaging", base / folder)
