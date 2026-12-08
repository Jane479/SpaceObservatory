from enum import Enum


class Mood(str, Enum):
    IDLE = "idle"
    SCANNING = "scanning"
    SURPRISED = "surprised"
    HAPPY = "happy"
    WARNING = "warning"


def scan_mood(total: int, wechat: int) -> Mood:
    if total >= 5 * 1024 ** 3 or wechat >= 1024 ** 3:
        return Mood.SURPRISED
    return Mood.IDLE
