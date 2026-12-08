from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, QLockFile, QTimer, QTranslator
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

from core.skin_presets import PRESETS
from core.skins import discover
from ui.dialogs import notice
from ui.main_window import MainWindow
from utils import config
from utils.paths import AppPaths, WindowsPaths
from utils.i18n import DEFAULT_LANGUAGE, LANGUAGES, set_language, tr


def smoke_skins(window: MainWindow, runtime: AppPaths) -> None:
    choice = window.mascot.chooser
    for use_sidecar in (False, True):
        if use_sidecar:
            if runtime.external_skins == runtime.bundled_skins or not runtime.external_skins.is_dir():
                return
            window.skins, window.skin_errors = discover(runtime)
            if window.skin_errors:
                raise RuntimeError("\n".join(window.skin_errors))
            window._refresh_settings()
        if choice.findData("builtin:miku") >= 0 or choice.findData("external:miku") >= 0:
            raise RuntimeError("The removed Miku preset is still selectable.")
        for preset in PRESETS:
            index = choice.findData(preset.key)
            if index < 0:
                raise RuntimeError(tr("角色列表缺少预设：{0}", preset.name))
            choice.setCurrentIndex(index)
            if window.mascot.skin.key != preset.key or window.mascot.portrait.icon().isNull():
                raise RuntimeError(tr("无法切换预设或绘制立绘：{0}", preset.name))


def run(args: list[str]) -> int:
    smoke = "--smoke-test" in args
    if os.name != "nt":
        print(tr("空间观测站仅支持 Windows。"), file=sys.stderr)
        return 1
    app = QApplication([args[0]])
    app.setFont(QFont("Microsoft YaHei UI", 10))
    runtime = AppPaths.current()
    icon = QIcon(str(runtime.resources / "assets" / "observatory.ico"))
    app.setWindowIcon(icon)
    paths = runtime
    scratch = tempfile.TemporaryDirectory(prefix="kiori-smoke-") if smoke else None
    if scratch:
        paths = AppPaths(Path(scratch.name), paths.resources)
    translator = QTranslator(app)
    try:
        if smoke:
            language = next((arg.partition("=")[2] for arg in args if arg.startswith("--language=")),
                            DEFAULT_LANGUAGE)
            if language not in LANGUAGES:
                raise ValueError(f"Invalid smoke-test language: {language}")
            config.save(paths.data / "settings.json", config.Settings(language=language))
        settings = config.load(paths.data / "settings.json")
        set_language(settings.language)
        app.setApplicationName(tr("空间观测站"))
        QLocale.setDefault(QLocale(settings.language))
        if settings.language == "zh-CN":
            qt_translations = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
            if translator.load("qtbase_zh_CN", qt_translations):
                app.installTranslator(translator)
        paths.data.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(paths.data / "program.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(4500):
            raise OSError(tr("已有程序实例正在使用这份便携数据，或数据目录不可写。"))
        window = MainWindow(paths, WindowsPaths.current(), lock, settings=settings)
    except (OSError, ValueError, sqlite3.Error) as error:
        if smoke:
            print(str(error), file=sys.stderr)
        else:
            notice(None, tr("空间观测站启动失败"), str(error), error=True)
        return 1
    window.show()
    if smoke:
        app.setQuitOnLastWindowClosed(False)

        def check_startup():
            result = 0
            try:
                expected_caption = "Safe Cleanup" if language == "en" else "安全清理"
                if window.navigation.button(0).text().casefold() != expected_caption.casefold():
                    raise RuntimeError(f"Visible navigation did not load the {language} language.")
                if icon.isNull():
                    raise RuntimeError("The SpaceObservatory window icon is missing.")
                smoke_skins(window, runtime)
            except (OSError, RuntimeError, ValueError) as error:
                print(str(error), file=sys.stderr)
                result = 1
            window.close()
            app.exit(result)

        QTimer.singleShot(0, check_startup)
    try:
        return app.exec()
    finally:
        if scratch:
            scratch.cleanup()


if __name__ == "__main__":
    sys.exit(run(sys.argv))
