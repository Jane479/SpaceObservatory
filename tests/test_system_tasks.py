import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.system_tasks import SystemAction, run


class SystemTaskTests(unittest.TestCase):
    @patch("core.system_tasks.is_admin", return_value=False)
    @patch("core.system_tasks.subprocess.run")
    def test_administrator_required(self, process, admin):
        with self.assertRaises(PermissionError):
            run(SystemAction.COMPONENTS, Path("C:/"))
        process.assert_not_called()

    @patch("core.system_tasks.is_admin", return_value=True)
    @patch("core.system_tasks.subprocess.run")
    def test_only_approved_system_switches(self, process, admin):
        expected = {
            SystemAction.COMPONENTS: ["/online", "/cleanup-image", "/startcomponentcleanup"],
            SystemAction.HIBERNATE_OFF: ["-h", "off"],
            SystemAction.HIBERNATE_ON: ["-h", "on"],
        }
        process.return_value = subprocess.CompletedProcess([], 0, b"OK", b"")
        with tempfile.TemporaryDirectory() as folder:
            for action, arguments in expected.items():
                self.assertTrue(run(action, Path(folder)).ok)
                self.assertEqual(arguments, process.call_args.args[0][1:])
