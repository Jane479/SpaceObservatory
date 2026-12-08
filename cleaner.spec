import sys
from importlib.metadata import distribution
from pathlib import Path
from runpy import run_path

from PySide6.QtCore import QLibraryInfo


root = Path(SPECPATH)
presets = run_path(str(root / "core" / "skin_presets.py"))["PRESET_FOLDERS"]
datas = [
    (str(root / "README.md"), "."),
    (str(root / "README.en.md"), "."),
    (str(root / "README.zh-CN.md"), "."),
    (str(root / "LICENSE"), "."),
    (str(root / "THIRD_PARTY_NOTICES.md"), "."),
    (str(root / "assets" / "observatory.ico"), "assets"),
]
qt_translations = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
datas.append((str(qt_translations / "qtbase_zh_CN.qm"), "PySide6/translations"))
datas.extend((str(root / "assets" / "skins" / skin), f"assets/skins/{skin}") for skin in presets)

send2trash = distribution("send2trash")
for item in send2trash.files or ():
    if item.name == "LICENSE" and ".dist-info" in str(item):
        datas.append((str(send2trash.locate_file(item)), "licenses/Send2Trash"))
        break
python_license = Path(sys.base_prefix) / "LICENSE.txt"
if python_license.is_file():
    datas.append((str(python_license), "licenses/Python"))

a = Analysis(
    [str(root / "main.py")],
    pathex=[str(root)],
    datas=datas,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SpaceObservatory",
    icon=str(root / "assets" / "observatory.ico"),
    console=False,
    upx=False,
)
