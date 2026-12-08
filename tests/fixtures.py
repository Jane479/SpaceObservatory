from tempfile import TemporaryDirectory
from pathlib import Path

from core.protection import is_link
from utils.paths import WindowsPaths


def work_directory() -> TemporaryDirectory:
    work = Path(__file__).resolve().parents[1] / "work"
    work.mkdir(exist_ok=True)
    if is_link(work.lstat()) or work.resolve(strict=True) != work:
        raise ValueError(f"测试临时目录必须位于项目内：{work}")
    return TemporaryDirectory(dir=work, prefix="unit-")


def windows_tree(root: Path) -> WindowsPaths:
    profile = root / "Users" / "test"
    paths = WindowsPaths(
        root, root / "Windows", profile, profile / "AppData" / "Local",
        profile / "AppData" / "Roaming", root / "ProgramData", profile / "Documents",
        profile / "Downloads", profile / "AppData" / "Local" / "Temp",
    )
    for path in (paths.windows, paths.local, paths.roaming, paths.program_data,
                 paths.documents, paths.downloads, paths.temp):
        path.mkdir(parents=True, exist_ok=True)
    return paths


def write_file(path: Path, data: bytes = b"test") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path
