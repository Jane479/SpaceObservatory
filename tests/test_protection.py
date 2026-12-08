import os
import unittest
from pathlib import Path

from core.migration import _junction
from core.protection import ProtectedPathError, SafetyPolicy, plain_path
from tests.fixtures import windows_tree, work_directory, write_file


class ProtectionTests(unittest.TestCase):
    def setUp(self):
        folder = work_directory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.paths = windows_tree(self.root)
        self.policy = SafetyPolicy(self.paths, self.root / "tool")

    def test_windows_core_and_root_files_are_hard_blocked(self):
        system = write_file(self.paths.windows / "WinSxS" / "component")
        for path in (system, write_file(self.root / "hiberfil.sys")):
            with self.subTest(path=path):
                with self.assertRaises(ProtectedPathError):
                    self.policy.radar(path)
                with self.assertRaises(ProtectedPathError):
                    self.policy.cache(path, path.parent, "system")

    def test_only_current_user_regular_files_can_be_deleted_from_radar(self):
        file = write_file(self.paths.downloads / "archive.zip", b"data")
        self.assertEqual(4, self.policy.radar(file).size)
        blocked = (
            write_file(self.paths.documents / "WeChat Files" / "test" / "Msg" / "mail.db"),
            write_file(self.paths.local / "Google" / "Chrome" / "User Data" / "Default" / "Bookmarks"),
            write_file(self.root / "Users" / "different" / "Downloads" / "personal.zip"),
        )
        for path in blocked:
            with self.subTest(path=path):
                with self.assertRaises(ProtectedPathError):
                    self.policy.radar(path)

    def test_cache_rules_protect_credentials_databases_and_scope(self):
        cache = self.paths.local / "DingTalk" / "Cache"
        self.assertEqual(4, self.policy.cache(write_file(cache / "entry"), cache, "messaging").size)
        for name in ("Msg/data", "config/user", "data.sqlite", "Cookies", "logins.json"):
            path = write_file(cache / name)
            with self.subTest(path=path):
                with self.assertRaises(ProtectedPathError):
                    self.policy.cache(path, cache, "messaging")
        with self.assertRaises(ProtectedPathError):
            self.policy.cache(write_file(cache.parent / "private"), cache, "messaging")

    def test_hardlink_is_blocked(self):
        file = write_file(self.paths.downloads / "file")
        os.link(file, self.paths.downloads / "hardlink")
        with self.assertRaises(ProtectedPathError):
            self.policy.radar(file)

    def test_reparse_ancestor_is_blocked(self):
        target_file = write_file(self.paths.windows / "WinSxS" / "component")
        junction = self.paths.downloads / "junction"
        _junction(junction, target_file.parent)
        try:
            self.assertTrue(junction.is_junction())
            with self.assertRaises(ProtectedPathError):
                plain_path(junction / target_file.name)
            with self.assertRaises(ProtectedPathError):
                self.policy.radar(junction / target_file.name)
        finally:
            junction.rmdir()
        self.assertTrue(target_file.is_file())

    def test_alternate_stream_and_parent_traversal_are_blocked(self):
        for path in (self.paths.downloads / "a:stream", self.paths.downloads / ".." / "a"):
            with self.subTest(path=path):
                with self.assertRaises(ProtectedPathError):
                    plain_path(path)
