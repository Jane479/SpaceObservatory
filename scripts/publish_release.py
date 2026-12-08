"""Publish the tested stand-alone executable with its editable preset templates."""

import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from core.skin_presets import PRESET_FOLDERS
from core.skins import load_skin


PROJECT = Path(__file__).resolve().parents[1]


def release_path(name: str) -> Path:
    output = PROJECT / "outputs"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}", name):
        raise ValueError("Use only letters, numbers, hyphens and underscores in the release name.")
    if output.resolve() != output:
        raise ValueError("The release directory must stay inside the project.")
    release = output / name
    if release.is_reserved():
        raise ValueError(f"Windows reserves the directory name {name}.")
    if os.path.lexists(release):
        raise FileExistsError(f"Release directory already exists: {release}")
    return release


def publish(executable: Path, name: str = "SpaceObservatory") -> Path:
    release = release_path(name)
    work = PROJECT / "work"
    release.parent.mkdir(exist_ok=True)
    if work.resolve(strict=True) != work:
        raise ValueError("The staging directory must stay inside the project.")
    executable = executable.resolve(strict=True)
    if not executable.is_relative_to(work) or executable.name != "SpaceObservatory.exe":
        raise ValueError("Could not find the tested executable in the staging directory.")

    with tempfile.TemporaryDirectory(dir=work, prefix="publish-") as directory:
        temporary = Path(directory).resolve(strict=True)
        if temporary.parent != work:
            raise ValueError("临时发布目录超出项目。")
        staged = temporary / release.name
        skins = staged / "assets" / "skins"
        skins.mkdir(parents=True)
        shutil.copy2(executable, staged / executable.name)
        for name in PRESET_FOLDERS:
            shipped = skins / name
            shutil.copytree(PROJECT / "assets" / "skins" / name, shipped)
            load_skin(shipped, name)
        staged.rename(release)
    return release / executable.name


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        release_path(sys.argv[2])
    else:
        print(publish(Path(sys.argv[1]), *sys.argv[2:]))
