@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=venv\Scripts\python.exe"
set "BUNDLE_BUILD=%CD%\work\pyinstaller-build"
set "BUNDLE_STAGE=%CD%\work\pyinstaller-dist"
set "BUNDLE_EXE=%BUNDLE_STAGE%\SpaceObservatory.exe"
set "BUNDLE_NAME=SpaceObservatory"
if not "%~1"=="" set "BUNDLE_NAME=%~1"
set "PYINSTALLER_CONFIG_DIR=%CD%\work\pyinstaller-cache"

if not exist "%PY%" (
    echo Project venv is missing. See README.md.
    exit /b 1
)
"%PY%" -B -m scripts.publish_release --check "%BUNDLE_NAME%" || exit /b 1
"%PY%" -B scripts\generate_default_skin.py || exit /b 1
"%PY%" -B scripts\generate_app_icon.py || exit /b 1
"%PY%" -I -m PyInstaller --workpath "%BUNDLE_BUILD%" --distpath "%BUNDLE_STAGE%" cleaner.spec || exit /b 1

set "QT_QPA_PLATFORM=offscreen"
for %%L in (zh-CN en) do (
    start "" /b /wait "%BUNDLE_EXE%" --smoke-test --language=%%L
    if errorlevel 1 (
        echo The standalone startup test failed for %%L. See the staged build in work.
        exit /b 1
    )
)

"%PY%" -B -m scripts.publish_release "%BUNDLE_EXE%" "%BUNDLE_NAME%" || exit /b 1
