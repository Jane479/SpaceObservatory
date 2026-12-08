from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from utils.windows import is_admin, system_tool
from utils.i18n import tr


class SystemAction(Enum):
    HIBERNATE_OFF = ("关闭休眠", "powercfg.exe", ("-h", "off"))
    HIBERNATE_ON = ("恢复休眠", "powercfg.exe", ("-h", "on"))
    COMPONENTS = ("清理组件存储", "dism.exe", ("/online", "/cleanup-image", "/startcomponentcleanup"))


@dataclass(frozen=True)
class SystemResult:
    code: int
    message: str
    free_before: int
    free_after: int

    @property
    def ok(self) -> bool:
        return self.code in {0, 3010}


def run(action: SystemAction, drive: Path) -> SystemResult:
    if not is_admin():
        raise PermissionError(tr("此操作需要管理员权限。"))
    _, exe, args = action.value
    before = shutil.disk_usage(drive).free
    task = subprocess.run(
        [str(system_tool(exe)), *args],
        capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    after = shutil.disk_usage(drive).free
    output = (task.stdout + b"\n" + task.stderr).decode("oem" if os.name == "nt" else "utf-8",
                                                               errors="replace").strip()
    return SystemResult(task.returncode, output, before, after)
