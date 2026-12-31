"""Windows shell integration without changing the runner's file associations."""

import os
import sys
import unittest
from unittest.mock import patch

from picora import winassoc
from picora.util import normalize_target


class WindowsTests(unittest.TestCase):
    def test_open_with_plan(self):
        exe = os.path.abspath("Picora Viewer/Picora.exe")
        with patch.object(sys, "executable", exe):
            writes = winassoc.plan()
        commands = [value for key, _, value in writes if key.endswith(r"\open\command")]
        self.assertEqual(commands, [f'"{exe}" "%1"'] * 3)
        types = {name for key, name, _ in writes if key.endswith(r"\FileAssociations")}
        self.assertTrue({".jpg", ".cb7", ".cbr", ".cbz"} <= types)
        self.assertFalse(types & {".zip", ".rar", ".7z"})

    @unittest.skipUnless(sys.platform == "win32", "Windows paths")
    def test_windows_file_urls(self):
        # Avoid contacting a real network share.
        with patch("pathlib.Path.resolve", lambda path: path):
            self.assertEqual(normalize_target("file://server/photos/a%20%23%C3%A9.jpg"),
                             r"\\server\photos\a #é.jpg")
            self.assertEqual(normalize_target("file://localhost/C:/My%20Photos/a.png"),
                             r"C:\My Photos\a.png")
            self.assertEqual(normalize_target("file:///D:/a.jpg"), r"D:\a.jpg")
