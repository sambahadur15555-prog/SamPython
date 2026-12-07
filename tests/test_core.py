
"""Tests for SamPython."""

import subprocess
import sys
import unittest

from sampython import __version__
from sampython.webui import PAGE


class SamPythonTests(unittest.TestCase):

    def test_version(self):
        self.assertEqual(__version__, "1.0.0")

    def test_gui_contains_editor(self):
        self.assertIn("Python Code Editor", PAGE)
        self.assertIn('id="editor"', PAGE)

    def test_gui_contains_run_button(self):
        self.assertIn("runCode()", PAGE)

    def test_cli_version(self):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "sampython",
                "--version"
            ],
            capture_output=True,
            text=True,
            check=False
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("1.0.0", result.stdout)


if __name__ == "__main__":
    unittest.main()
