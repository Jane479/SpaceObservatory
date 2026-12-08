import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from core.cleanup import scan
from core.protection import SafetyPolicy
from core.scan_rules import discover
from tests.fixtures import windows_tree, write_file


class ScanRuleTests(unittest.TestCase):
    def test_browser_and_wechat_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            p = windows_tree(root)
            chrome = p.local / "Google" / "Chrome" / "User Data" / "Default"
            wechat = p.documents / "WeChat Files" / "wxid"
            browser_cache = write_file(chrome / "Cache" / "entry")
            wechat_cache = write_file(wechat / "FileStorage" / "Cache" / "entry")
            for path in (
                chrome / "Network" / "Cookies", chrome / "Login Data", chrome / "Bookmarks",
                wechat / "Msg" / "database.db", wechat / "FileStorage" / "File" / "document.zip",
                wechat / "FileStorage" / "Cache" / "account.json",
            ):
                write_file(path)
            with patch("core.cleanup.recycle_bin_info", return_value=None):
                report = scan(discover(p), SafetyPolicy(p, root / "tool"), Event(), lambda _: None)
            found = {item.path: group.rule.default for group in report.groups for item in group.entries}
            self.assertEqual({browser_cache: True, wechat_cache: False}, found)

    def test_preserve_locally_installed_maven_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            p = windows_tree(root)
            folder = p.profile / ".m2" / "repository" / "group" / "artifact"
            download = write_file(folder / "remote.jar")
            write_file(folder / "local.jar")
            write_file(folder / "_remote.repositories", b"remote.jar>central=\nlocal.jar>=\n")
            with patch("core.cleanup.recycle_bin_info", return_value=None):
                report = scan(discover(p), SafetyPolicy(p, root / "tool"), Event(), lambda _: None)
            self.assertEqual([download], [item.path for group in report.groups for item in group.entries])
