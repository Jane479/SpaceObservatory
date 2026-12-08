import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from core.migration import MigrationResult, migrate, prepare, reclaim
from core.protection import ProtectedPathError
from tests.fixtures import windows_tree, work_directory, write_file


class MigrationTests(unittest.TestCase):
    def setUp(self):
        temp = work_directory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.paths = windows_tree(self.root)
        self.home = self.root / "tool"
        self.source = self.paths.downloads
        self.file = write_file(self.source / "saved", b"original")
        parent = self.root / "target"
        parent.mkdir()
        self.destination = parent / self.source.name
        self._patch("_preflight")
        self._patch("named_streams", return_value=())
        self.occupancy = self._patch("check_migration_file")

    def _patch(self, member, **kwargs):
        manager = patch(f"core.migration.{member}", **kwargs)
        mock = manager.start()
        self.addCleanup(manager.stop)
        return mock

    def test_insufficient_capacity(self):
        self._patch("shutil.disk_usage", return_value=shutil._ntuple_diskusage(10, 9, 1))
        with self.assertRaisesRegex(OSError, "可用空间不足"):
            prepare(self.source, self.destination, self.paths, self.home)

    def test_locked_source(self):
        self.occupancy.side_effect = PermissionError("busy")
        with self.assertRaisesRegex(OSError, "关闭正在占用"):
            prepare(self.source, self.destination, self.paths, self.home)

    def test_junction_failure_restores_source(self):
        self._patch("_copy", side_effect=lambda source, stage: shutil.copytree(
            source, stage, dirs_exist_ok=True,
        ))
        self._patch("_junction", side_effect=OSError("simulated failure"))
        plan = prepare(self.source, self.destination, self.paths, self.home)
        with self.assertRaisesRegex(OSError, "迁移未完成"):
            migrate(plan, self.paths, self.home, lambda _: None)
        self.assertEqual(b"original", self.file.read_bytes())
        self.assertEqual(b"original", (self.destination / "saved").read_bytes())

    def test_reclaim_keeps_backup_if_copy_changed(self):
        self._patch("_expected_link", return_value=True)
        self.destination.mkdir()
        write_file(self.destination / "saved", b"different")
        info = self.source.stat()
        result = MigrationResult(self.source, self.destination, self.source, (info.st_dev, info.st_ino))
        with self.assertRaisesRegex(ProtectedPathError, "保留 C 盘备份"):
            reclaim(result, lambda _: None)
        self.assertEqual(b"original", self.file.read_bytes())
