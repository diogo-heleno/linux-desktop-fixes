#!/usr/bin/env python3
"""python3 test/test_launcher.py: where the window goes and what a second click does. No browser is started."""
import importlib.machinery
import importlib.util
import pathlib
import sys
import tempfile
import types
import unittest
import unittest.mock

sys.dont_write_bytecode = True
FILE = pathlib.Path(__file__).resolve().parent.parent / "page-on-second-monitor"
loader = importlib.machinery.SourceFileLoader("launcher", str(FILE))
L = importlib.util.module_from_spec(importlib.util.spec_from_loader("launcher", loader))
loader.exec_module(L)
TWO = "Monitors: 2\n 0: +*DP-1 1920/527x1080/296+1920+0  DP-1\n 1: +HDMI-1 1280/527x1024/296+0+0  HDMI-1\n"
ONE = "Monitors: 1\n 0: +*DP-1 1920/527x1080/296+0+0  DP-1\n"
PAGE = "http://127.0.0.1:8080/?a=1&b=2"


class Launcher(unittest.TestCase):
    def test_second_monitor_full_screen(self):
        self.assertEqual(L.beside(TWO), (0, 0, 1280, 1024))
        c = L.command(PAGE, L.beside(TWO))
        for want in ("--window-position=0,0", "--window-size=1280,1024", "--start-fullscreen"):
            self.assertIn(want, c)
        self.assertTrue(c[6].endswith("/waiting.html?page=http%3A%2F%2F127.0.0.1%3A8080%2F%3Fa%3D1%26b%3D2"), c[6])

    def test_one_monitor_normal_window(self):
        self.assertNotIn("--start-fullscreen", L.command(PAGE, L.beside(ONE)))

    def go(self, args, open_now):
        with unittest.mock.patch.object(L.os, "execvp") as start, unittest.mock.patch.object(L.os, "kill") as kill, \
                unittest.mock.patch.object(L, "running", return_value=open_now), unittest.mock.patch("builtins.print"), \
                unittest.mock.patch.object(L.subprocess, "run", return_value=types.SimpleNamespace(stdout=TWO)):
            return L.main(args), start.called, [c.args[0] for c in kill.call_args_list]

    def test_second_click_closes(self):
        self.assertEqual(self.go([PAGE], []), (None, True, []))
        self.assertEqual(self.go([PAGE], [123]), (0, False, [123]))

    def test_only_http(self):
        for bad in ([], ["file:///etc/passwd"], ["javascript:alert(1)"], [PAGE, "x"]):
            self.assertEqual(self.go(bad, []), (2, False, []))

    def test_finds_its_own_window_only(self):
        with tempfile.TemporaryDirectory() as t:
            ours = f"--user-data-dir={L.FOLDER}"
            for pid, line in (("10", f"/opt/edge {ours} --class=x"), ("11", f"/opt/edge\0{ours}\0--type=renderer\0"),
                              ("12", f"/opt/edge\0{ours}-other\0"), ("13", f"/opt/edge\0{ours}"), ("14", "/opt/edge\0")):
                d = pathlib.Path(t, pid)
                d.mkdir()
                (d / "cmdline").write_text(line)
            self.assertEqual(sorted(L.running(t)), [10, 13])


if __name__ == "__main__":
    unittest.main()
