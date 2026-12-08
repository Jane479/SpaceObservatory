import sys
import tempfile
import unittest
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.cleanup import Candidate, Cleaner, scan
from core.protection import SafetyPolicy
from core.scan_rules import CacheRule
from tests.fixtures import windows_tree, write_file
from utils.windows import RecycleBinState


class CleanupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.paths = windows_tree(root)
        self.policy = SafetyPolicy(self.paths, root / "tool")
        self.cleaner = Cleaner(self.policy)
        self.recycler = Mock()
        environment = patch.dict(sys.modules, {"send2trash": SimpleNamespace(send2trash=self.recycler)})
        environment.start()
        self.addCleanup(environment.stop)

    def test_radar_deletes_only_after_rechecking_stamp(self):
        path = write_file(self.paths.downloads / "file")
        candidate = Candidate(path, self.policy.radar(path))
        result = self.cleaner.large_file(candidate, False)
        self.assertEqual(1, result.files)
        self.recycler.assert_called_once_with(str(path))
        path.write_bytes(b"modified")
        result = self.cleaner.large_file(candidate, True)
        self.assertEqual(0, result.files)
        self.assertIn("已发生变化", result.failures[0])
        self.assertTrue(path.exists())

    def test_recycle_bin_is_explicit_and_rechecked(self):
        cache = self.paths.temp
        write_file(cache / "temp-file")
        rule = CacheRule("临时文件", "system", cache, default=True)
        with patch("core.cleanup.recycle_bin_info", return_value=RecycleBinState(10, 1)):
            report = scan((rule,), self.policy, Event(), lambda _: None)
        self.assertEqual(1, len(report.groups))
        cleaned = self.cleaner.selected(report, [0], False, False, lambda _: None)
        self.assertEqual(1, cleaned.files)
        self.recycler.assert_called_once_with(str(cache / "temp-file"))
        with patch("core.cleanup.empty_recycle_bin") as empty:
            self.cleaner.selected(report, [], False, False, lambda _: None)
            with patch("core.cleanup.recycle_bin_info", return_value=RecycleBinState(20, 1)):
                changed = self.cleaner.selected(report, [], False, True, lambda _: None)
            self.assertIn("内容已变化", changed.failures[0])
            empty.assert_not_called()
