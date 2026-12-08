import base64
import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.mascot import Mood, scan_mood
from core.skin_presets import DEFAULT_SKIN_KEY, PRESETS, RETIRED_SKIN_FOLDERS
from core.skins import PoseImport, discover, load_skin, save_custom_skin
from utils.config import Settings, load, save
from utils.i18n import current_language, set_language
from utils.paths import AppPaths


RESOURCES = Path(__file__).resolve().parents[1]
TRANSPARENT_GIF = base64.b64decode("R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==")


class SkinTests(unittest.TestCase):
    def test_builtin_and_alert_moods(self):
        skins, errors = discover(AppPaths(RESOURCES, RESOURCES))
        self.assertFalse(errors)
        self.assertEqual(set(Mood), set(skins[DEFAULT_SKIN_KEY].states))
        self.assertEqual(Mood.SURPRISED, scan_mood(0, 2 * 1024 ** 3))
        self.assertEqual(Mood.IDLE, scan_mood(0, 1))

    def test_reject_resource_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = json.loads((RESOURCES / "assets" / "skins" / PRESETS[0].folder / "skin.json").read_text(
                encoding="utf-8"
            ))
            data["states"]["idle"]["voice"] = "../../outside.wav"
            (root / "skin.json").write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "资源路径"):
                load_skin(root, "invalid")

    def test_voice_settings_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            self.assertFalse(load(path).voice)
            save(path, Settings("builtin", True, 80))
            self.assertEqual(Settings("builtin", True, 80), load(path))
            save(path, Settings("builtin", False, 80))
            self.assertFalse(load(path).voice)

    def test_language_setting_defaults_and_persists(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text('{"volume": 80}', encoding="utf-8")
            self.assertEqual("zh-CN", load(path).language)
            save(path, Settings(language="en"))
            self.assertEqual("en", load(path).language)
            path.write_text('{"language": "invalid"}', encoding="utf-8")
            self.assertEqual("zh-CN", load(path).language)

    def test_all_presets_include_five_distinct_original_poses(self):
        skins, errors = discover(AppPaths(RESOURCES, RESOURCES))
        self.assertFalse(errors)
        self.assertEqual(9, len(PRESETS))
        self.assertEqual(DEFAULT_SKIN_KEY, Settings().skin)
        self.assertEqual([p.key for p in PRESETS], list(skins))
        for preset in PRESETS:
            with self.subTest(preset=preset.folder):
                skin = skins[preset.key]
                self.assertEqual(preset.accent, skin.accent)
                self.assertEqual(tuple(Mood), tuple(skin.states))
                self.assertEqual(5, len({skin.asset(p.image).read_bytes() for p in skin.states.values()}))
                for mood, lines in zip(Mood, preset.dialogue, strict=True):
                    self.assertEqual(lines, skin.states[mood].lines)

    def test_english_builtin_names_and_dialogue_cover_every_pose(self):
        self.addCleanup(set_language, current_language())
        set_language("en")
        skins, _ = discover(AppPaths(RESOURCES, RESOURCES))
        for skin in skins.values():
            with self.subTest(skin=skin.key):
                self.assertTrue(skin.display_name.isascii())
                for mood in Mood:
                    self.assertIn(skin.line_for(mood), skin.english_lines(mood))

    def test_sidecar_and_embedded_presets_are_not_listed_twice(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = AppPaths(Path(directory), RESOURCES)
            preset = PRESETS[0]
            paths.external_skins.mkdir(parents=True)
            sidecar = paths.external_skins / preset.folder
            shutil.copytree(paths.bundled_skins / preset.folder, sidecar)
            skins, errors = discover(paths)
            self.assertFalse(errors)
            self.assertEqual(len(PRESETS), len(skins))
            self.assertEqual(sidecar.resolve(), skins[preset.key].folder)

    def test_old_sidecar_folders_do_not_restore_retired_presets(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = AppPaths(Path(directory), RESOURCES)
            for folder in RETIRED_SKIN_FOLDERS:
                (paths.external_skins / folder).mkdir(parents=True)
            skins, errors = discover(paths)
            self.assertFalse(errors)
            self.assertEqual([preset.key for preset in PRESETS], list(skins))

    def test_import_copies_media_and_updates_a_saved_skin(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = AppPaths(Path(directory), RESOURCES)
            source = discover(paths)[0][DEFAULT_SKIN_KEY]
            image = paths.home / "idle.gif"
            image.write_bytes(TRANSPARENT_GIF)
            voice = paths.home / "prompt.mp3"
            voice.write_bytes(b"ID3" + bytes(7))
            skin = save_custom_skin(paths, source, "自定义看板", "#123456",
                                    {Mood.IDLE: PoseImport(image, voice)})
            self.assertEqual("#123456", skin.accent)
            self.assertEqual(skin.folder, (paths.external_skins / "自定义看板").resolve())
            self.assertEqual(TRANSPARENT_GIF, skin.asset(skin.states[Mood.IDLE].image).read_bytes())
            self.assertEqual(voice.read_bytes(), skin.asset(skin.states[Mood.IDLE].voice).read_bytes())
            self.assertIsNone(skin.states[Mood.IDLE].blink)
            self.assertEqual(source.states[Mood.HAPPY].lines, skin.states[Mood.HAPPY].lines)
            self.assertEqual(source.english_lines(Mood.HAPPY), skin.english_lines(Mood.HAPPY))
            self.assertEqual(skin, discover(paths)[0][skin.key])
            with self.assertRaises(FileExistsError):
                save_custom_skin(paths, source, "自定义看板", "#123456", {})
            updated = save_custom_skin(paths, skin, skin.name, "#654321", {Mood.IDLE: PoseImport(mute=True)})
            self.assertEqual(skin.folder, updated.folder)
            self.assertIsNone(updated.states[Mood.IDLE].voice)
            self.assertEqual(skin.states[Mood.IDLE].image, updated.states[Mood.IDLE].image)

    def test_invalid_import_does_not_create_a_skin(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = AppPaths(Path(directory), RESOURCES)
            source = discover(paths)[0][DEFAULT_SKIN_KEY]
            image = paths.home / "wrong.png"
            image.write_bytes(b"arbitrary data")
            with self.assertRaisesRegex(ValueError, "扩展名不符"):
                save_custom_skin(paths, source, "非法文件", "#123456", {Mood.IDLE: PoseImport(image)})
            with self.assertRaisesRegex(ValueError, "有效"):
                save_custom_skin(paths, source, "../outside", "#123456", {})
            self.assertFalse(paths.external_skins.exists())


class SkinInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])

    def test_language_pickers_sync_and_next_launch_applies_english(self):
        from PySide6.QtCore import QLockFile
        from ui.main_window import MainWindow
        from utils.paths import WindowsPaths

        self.addCleanup(set_language, current_language())
        with tempfile.TemporaryDirectory() as directory:
            paths = AppPaths(Path(directory), RESOURCES)
            paths.data.mkdir()
            lock = QLockFile(str(paths.data / "program.lock"))
            self.assertTrue(lock.tryLock(0))
            window = MainWindow(paths, WindowsPaths.current(), lock)
            try:
                self.assertEqual("空间观测站", window.windowTitle())
                window.quick_language.setCurrentIndex(window.quick_language.findData("en"))
                self.assertEqual("en", window.settings_page.language.currentData())
                self.assertEqual("en", load(window.settings_file).language)
                self.assertEqual("空间观测站", window.windowTitle())
            finally:
                window.close()
                lock.unlock()

            self.assertTrue(lock.tryLock(0))
            relaunched = MainWindow(paths, WindowsPaths.current(), lock)
            try:
                self.assertEqual("SpaceObservatory", relaunched.windowTitle())
                self.assertEqual("Safe Cleanup", relaunched.navigation.button(0).text())
                self.assertEqual("Plana-inspired", relaunched.mascot.chooser.currentText())
                self.assertEqual("en", relaunched.quick_language.currentData())
                self.assertEqual("Warning", relaunched.settings_page.editor.states.tabText(4))
            finally:
                relaunched.close()
                lock.unlock()

    def test_quick_switch_and_drag_import_activate_the_saved_skin(self):
        from PySide6.QtCore import QLockFile, QMimeData, QPointF, Qt, QUrl
        from PySide6.QtGui import QDropEvent
        from PySide6.QtTest import QTest
        from ui.main_window import MainWindow
        from utils.paths import WindowsPaths

        with tempfile.TemporaryDirectory() as directory:
            paths = AppPaths(Path(directory), RESOURCES)
            paths.data.mkdir()
            lock = QLockFile(str(paths.data / "program.lock"))
            self.assertTrue(lock.tryLock(0))
            window = MainWindow(paths, WindowsPaths.current(), lock)
            self.addCleanup(window.close)
            self.addCleanup(lock.unlock)
            window.show()
            QTest.qWait(30)
            self.assertEqual(DEFAULT_SKIN_KEY, window.mascot.chooser.currentData())
            for preset in PRESETS:
                window.mascot.chooser.setCurrentIndex(window.mascot.chooser.findData(preset.key))
                self.assertEqual(preset.key, window.mascot.skin.key)
                self.assertEqual(preset.key, window.settings_page.skins.currentData())
                self.assertFalse(window.mascot.portrait.icon().isNull())
            window.navigation.button(4).click()
            editor = window.settings_page.editor
            editor.template.setCurrentIndex(editor.template.findData(PRESETS[0].key))
            editor.name.setText("拖放测试")
            image = paths.home / "test.gif"
            image.write_bytes(TRANSPARENT_GIF)
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(image))])
            event = QDropEvent(QPointF(1, 1), Qt.DropAction.CopyAction, mime,
                               Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
            editor.fields[Mood.IDLE].image.dropEvent(event)
            self.assertTrue(event.isAccepted())
            with patch("ui.main_window.notice") as alert:
                editor.save.click()
                deadline = time.monotonic() + 5
                while window.task is not None and time.monotonic() < deadline:
                    self.app.processEvents()
                    time.sleep(.01)
                if window.task is not None:
                    lock.unlock()
                self.assertIsNone(window.task)
                alert.assert_not_called()
            self.assertEqual("拖放测试", window.mascot.skin.name)
            self.assertEqual("external:拖放测试", load(window.settings_file).skin)
            self.assertFalse(window.mascot.portrait.icon().isNull())
            window.close()


class VoiceTests(unittest.TestCase):
    def test_mp3_uses_player_and_mute_releases_playback(self):
        from ui.voice import Voice

        voice = Voice(True, 55)
        skin = Mock()
        skin.states = {Mood.IDLE: Mock(voice="idle.mp3")}
        skin.asset.return_value = RESOURCES / "idle.mp3"
        with patch("PySide6.QtMultimedia.QMediaPlayer") as player, \
                patch("PySide6.QtMultimedia.QAudioOutput") as output:
            voice.play(skin, Mood.IDLE)
            player.return_value.play.assert_called_once()
            voice.set_volume(24)
            output.return_value.setVolume.assert_called_with(.24)
            voice.set_enabled(False)
            player.return_value.stop.assert_called_once()
            player.return_value.setAudioOutput.assert_called_with(None)
            output.return_value.deleteLater.assert_called_once()

    def test_muting_stops_and_unloads_and_skips_future_asset_access(self):
        from ui.voice import Voice

        voice = Voice(True, 55)
        sound = Mock()
        voice._sound = sound
        voice.set_enabled(False)
        sound.stop.assert_called_once()
        sound.setSource.assert_called_once()
        sound.deleteLater.assert_called_once()
        skin = Mock()
        voice.play(skin, Mood.HAPPY)
        skin.asset.assert_not_called()
        self.assertFalse(skin.mock_calls)
