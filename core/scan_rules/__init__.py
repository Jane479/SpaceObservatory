from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from core.protection import ProtectedPathError, plain_path
from utils.paths import WindowsPaths


@dataclass(frozen=True)
class CacheRule:
    title: str
    domain: str
    root: Path
    accepts: Callable[[Path], bool] | None = None
    default: bool = False

    def includes(self, path: Path) -> bool:
        return self.accepts is None or self.accepts(path.relative_to(self.root))


def subdirs(root: Path):
    try:
        plain_path(root)
        children = list(root.iterdir())
    except (OSError, ProtectedPathError):
        return
    for child in children:
        try:
            if plain_path(child) and child.is_dir():
                yield child
        except (OSError, ProtectedPathError):
            continue


def discover(paths: WindowsPaths) -> tuple[CacheRule, ...]:
    from core.scan_rules import browsers, developers, messaging, system

    return tuple((*system.rules(paths), *browsers.rules(paths),
                  *messaging.rules(paths), *developers.rules(paths)))
