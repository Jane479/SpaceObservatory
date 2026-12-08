from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    home: Path
    resources: Path

    @classmethod
    def current(cls) -> AppPaths:
        source = Path(__file__).resolve().parents[1]
        if getattr(sys, "frozen", False):
            return cls(Path(sys.executable).resolve().parent, Path(sys._MEIPASS))
        return cls(source, source)

    @property
    def data(self) -> Path:
        return self.home / "data"

    @property
    def external_skins(self) -> Path:
        return self.home / "assets" / "skins"

    @property
    def bundled_skins(self) -> Path:
        return self.resources / "assets" / "skins"


@dataclass(frozen=True)
class WindowsPaths:
    drive: Path
    windows: Path
    profile: Path
    local: Path
    roaming: Path
    program_data: Path
    documents: Path
    downloads: Path
    temp: Path

    @classmethod
    def current(cls) -> WindowsPaths:
        from utils.windows import known_folder

        drive = Path("C:/")
        profile = Path.home()
        local = Path(os.environ.get("LOCALAPPDATA", profile / "AppData" / "Local"))
        roaming = Path(os.environ.get("APPDATA", profile / "AppData" / "Roaming"))
        return cls(
            drive,
            Path(os.environ.get("SystemRoot", drive / "Windows")),
            profile,
            local,
            roaming,
            Path(os.environ.get("ProgramData", drive / "ProgramData")),
            known_folder("FDD39AD0-238F-46AF-ADB4-6C85480369C7", profile / "Documents"),
            known_folder("374DE290-123F-4565-9164-39C4925E467B", profile / "Downloads"),
            Path(os.environ.get("TEMP", local / "Temp")),
        )
