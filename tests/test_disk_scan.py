import os
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from core.disk_scan import scan_disk
from tests.fixtures import work_directory, write_file


class DiskScanTests(unittest.TestCase):
    def test_top_100_sorted_and_directory_totals(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index in range(1, 111):
                write_file(root / "files" / f"{index}.bin", bytes(index))
            write_file(root / "loose.bin", b"abcd")
            report = scan_disk(root, Event(), lambda _: None)
            self.assertEqual(111, report.file_count)
            self.assertEqual([*range(110, 10, -1)],
                             [item.stamp.size for item in report.large_files])
            self.assertEqual(sum(range(1, 111)), dict(report.directories)[root / "files"])
            self.assertEqual(4, dict(report.directories)[root])

    def test_permission_error_and_shared_files(self):
        with work_directory() as directory:
            root = Path(directory)
            source = write_file(root / "visible" / "first")
            os.link(source, root / "visible" / "second")
            hidden = root / "hidden"
            hidden.mkdir()
            scandir = os.scandir

            def sometimes_denied(path):
                if path == hidden:
                    raise PermissionError(path)
                return scandir(path)

            with patch("core.disk_scan.os.scandir", sometimes_denied):
                report = scan_disk(root, Event(), lambda _: None)
            self.assertEqual(1, report.file_count)
            self.assertEqual(1, report.skipped)
            self.assertEqual(source.stat().st_ino, report.large_files[0].stamp.inode)

    def test_cancelled(self):
        with tempfile.TemporaryDirectory() as directory:
            cancel = Event()
            cancel.set()
            self.assertTrue(scan_disk(Path(directory), cancel, lambda _: None).cancelled)
