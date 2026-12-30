#!/usr/bin/env python3
"""python3 test/test_open.py: real folders in a temporary place, and stand-ins for wl-paste, xdg-open and zenity."""
import importlib.machinery
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

sys.dont_write_bytecode = True
PROGRAM = str(pathlib.Path(__file__).resolve().parent.parent / "open-copied-path")
loader = importlib.machinery.SourceFileLoader("ocp", PROGRAM)
M = importlib.util.module_from_spec(importlib.util.spec_from_loader("ocp", loader))
loader.exec_module(M)
PAIRS = M.read_config([str(pathlib.Path(PROGRAM).parent / "example.json")])


class Translate(unittest.TestCase):
    def test_paths(self):
        for text, want in {
            r"Z:\Projects\2026 June\ã.docx": ["/mnt/z/Projects/2026 June/ã.docx"], r"z:\a": ["/mnt/z/a"], "Z:": ["/mnt/z"], "Z:\\": ["/mnt/z"],
            "Z:/a/b": ["/mnt/z/a/b"], r"\\SERVER\Photos\x\1.jpg": ["/mnt/photos/x/1.jpg"], r"\\server\photos": ["/mnt/photos"],
            "smb://server/photos/a%20b": ["/mnt/photos/a b"], r"\\server\photos2\x": [], r"\\other\photos": [], r"Q:\x": [],
            "/srv/x": ["/srv/x", "/mnt/server/srv/x"], "file:///home/me/a%20b.pdf": ["/home/me/a b.pdf", "/mnt/server/home/me/a b.pdf"],
            "not a path": [], "https://example.com/a": [], "a/b": [], "": []}.items():
            self.assertEqual(M.here(text, PAIRS), want, text)
        self.assertEqual(M.here("~/a", PAIRS), [os.path.expanduser("~/a")])

    def test_the_longest_folder_first(self):
        pairs = sorted([("/mnt/z", "Z:\\"), ("/mnt/team", "Z:\\Team")], key=lambda p: -len(p[1]))
        self.assertEqual(M.here(r"Z:\Team\a", pairs), ["/mnt/team/a", "/mnt/z/Team/a"])

    def test_what_comes_along(self):
        self.assertEqual(M.spellings('"Z:\\a b.txt"\nsecond')[1], "Z:\\a b.txt")
        self.assertIn("/srv/f.py", M.spellings("«/srv/f.py:12:3»,"))
        self.assertEqual(M.spellings("/a/Report (1)")[0], "/a/Report (1)", "as it is comes first")
        self.assertEqual(M.spellings(" \n"), [])


class WholeProgram(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = pathlib.Path(t.name)
        (self.t / "z/Team").mkdir(parents=True)
        for name in ("Report (1)", "Report (1", "a:12", "$(touch x); b"):
            (self.t / "z/Team" / name).write_text("x")
        (self.t / "bin").mkdir()
        self.fake("xdg-open", 'printf %s "$1" > "$T/opened"')
        self.fake("zenity", 'for a; do :; done; printf %s "$a" > "$T/said"')
        self.config([{"label": "x", "folders": {str(self.t / "z"): "Z:\\"}}])

    def fake(self, name, body):
        p = self.t / "bin" / name
        p.write_text("#!/bin/bash\n" + body + "\n")
        p.chmod(0o755)

    def config(self, data):
        (self.t / "c.json").write_text(data if isinstance(data, str) else json.dumps(data))

    def run_it(self, *args, copied=None):
        for f in ("opened", "said"):
            (self.t / f).unlink(missing_ok=True)
        if copied is not None:
            (self.t / "clip").write_bytes(copied)
            self.fake("wl-paste", 'cat "$T/clip"')
        env = dict(os.environ, T=str(self.t), PATH=f"{self.t}/bin:{os.environ['PATH']}", WAYLAND_DISPLAY="none",
                   OPEN_COPIED_PATH_CONFIG=str(self.t / "c.json"))
        r = subprocess.run([sys.executable, "-B", PROGRAM, *args], env=env, capture_output=True, text=True, timeout=20, cwd=self.t)
        read = lambda f: (self.t / f).read_text() if (self.t / f).exists() else None
        return r.returncode, r.stdout.strip(), read("opened"), read("said")

    def test_opens_what_was_copied(self):
        for copied, want in {rb"Z:\Team": "z/Team", rb'"z:\Team\Report (1)"': "z/Team/Report (1)", rb"Z:\Team\a:12": "z/Team/a:12",
                             b"Z:\\Team\\$(touch x); b\r\nZ:\\other": "z/Team/$(touch x); b"}.items():
            self.assertEqual(self.run_it(copied=copied), (0, "", str(self.t / want), None), copied)
        self.assertFalse((self.t / "x").exists())

    def test_print_opens_nothing(self):
        self.assertEqual(self.run_it("--print", r"Z:\Team"), (0, str(self.t / "z/Team"), None, None))

    def test_says_why_not(self):
        rc, _, opened, said = self.run_it(copied=rb"Z:\gone")
        self.assertEqual((rc, opened), (1, None))
        self.assertIn("z/gone", said)
        for copied in (b"hello", b"", b"\x89PNG\x00\xff", b"https://example.com/"):
            rc, _, opened, said = self.run_it(copied=copied)
            self.assertEqual((rc, opened), (1, None))
            self.assertIn("Copy the path", said)

    def test_a_bad_list_is_said(self):
        self.config("{half")
        rc, _, opened, said = self.run_it("Z:\\Team")
        self.assertEqual((rc, opened), (1, None))
        self.assertIn("not understood", said)

    def test_a_drive_that_hangs(self):
        old, M.WAIT = M.WAIT, 0.3
        real, M.subprocess.Popen = M.subprocess.Popen, lambda *a: real(["sleep", "5"])
        try:
            start = time.monotonic()
            self.assertFalse(M.exists("/x"))
            self.assertLess(time.monotonic() - start, 3)
        finally:
            M.WAIT, M.subprocess.Popen = old, real


if __name__ == "__main__":
    unittest.main()
