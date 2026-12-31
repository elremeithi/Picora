"""Linux integration tests. Run with python -m unittest discover -s tests."""

import os
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QLockFile, QObject, QProcess
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from picora import app, mainwindow


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux desktop integration")
class LinuxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication(["picora", "-platform", "offscreen"])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def wait_until(self, condition, timeout):
        for _ in range(timeout // 10):
            QTest.qWait(10)
            if condition():
                return True
        return False

    def test_locked_socket_is_untouched(self):
        with patch.dict(os.environ, XDG_RUNTIME_DIR=str(self.root)):
            name = self.root / "picora.socket"
            name.touch()
            lock = QLockFile(str(name) + ".lock")
            self.assertTrue(lock.tryLock(0))
            try:
                self.assertIsNone(app._start_server(QObject()))
                self.assertTrue(name.exists())
            finally:
                lock.unlock()

    def test_second_listener_keeps_original_socket(self):
        try:
            socket.socket(socket.AF_UNIX).close()
        except PermissionError:
            self.skipTest("Unix sockets blocked by the runtime")
        window = QObject()
        received = []
        window.receive_args = received.append
        with patch.dict(os.environ, XDG_RUNTIME_DIR=str(self.root)):
            name = self.root / "picora.socket"
            name.touch()  # stale socket
            server = app._start_server(window)
            self.assertIsNotNone(server)
            self.assertTrue(name.is_socket())
            self.assertIsNone(app._start_server(QObject()))
            self.assertTrue(app._send_to_running(["/tmp/one.jpg"]))
            self.assertTrue(self.wait_until(lambda: bool(received), 2000))
            self.assertEqual(received, [["/tmp/one.jpg"]])
            server.close()

    def test_file_manager(self):
        window = QObject()
        window._current_entry = lambda: 0
        window.src = QObject(window)
        window.src.file_path = lambda entry: "/tmp/a,b #é.jpg"
        command = self.root / "dbus-send"
        args = self.root / "args"
        with patch.dict(os.environ, PATH=str(self.root)), patch.object(mainwindow, "QDesktopServices") as desktop:
            for code in (0, 1):
                command.write_text(f'#!/bin/sh\necho "$@" > "{args}"\nexit {code}\n')
                command.chmod(0o700)
                mainwindow.MainWindow.show_in_folder(window)
                self.assertTrue(self.wait_until(lambda: not window.findChildren(QProcess), 2000))
                self.assertIn("array:string:file:///tmp/a%2Cb%20%23%C3%A9.jpg", args.read_text())
                self.assertEqual(desktop.openUrl.call_count, code)
            self.assertEqual(desktop.openUrl.call_args.args[0].toLocalFile(), "/tmp")
