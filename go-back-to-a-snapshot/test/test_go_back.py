#!/usr/bin/env python3
"""python3 test/test_go_back.py: the questions and the refusals, with a pretend Timeshift. Nothing is restored."""
import os
import pathlib
import subprocess
import tempfile
import unittest

PROGRAM = pathlib.Path(__file__).resolve().parent.parent / "go-back"
A, B = "2026-12-28_10-00-00", "2026-12-29_14-01-07"
LIST = f"""Device : /dev/sda2
Num     Name                 Tags  Description
------------------------------------------------------------------------------
0    >  {A}  O     before the updates
1    >  {B}  O
"""


class GoBack(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = pathlib.Path(t.name)
        (self.t / "bin").mkdir()
        self.fake("id", "echo 0")
        self.fake("pgrep", "exit 1")
        self.fake("timeshift", 'if [ "$1" = --list ]; then cat "$T/list"; exit "$(cat "$T/exit")"; fi; echo "$*" >> "$T/restored"; exit "$(cat "$T/exit")"')
        self.timeshift(LIST, 0)
        for name in (A, B):
            (self.t / "s" / name).mkdir(parents=True)
            (self.t / "s" / name / "info.json").write_text('{"created": "1"}')

    def fake(self, name, body):
        p = self.t / "bin" / name
        p.write_text("#!/bin/bash\n" + body + "\n")
        p.chmod(0o755)

    def timeshift(self, text, code):
        (self.t / "list").write_text(text)
        (self.t / "exit").write_text(str(code))

    def go(self, *args, typed=""):
        env = dict(os.environ, T=str(self.t), SNAPSHOTS=str(self.t / "s"), PATH=f"{self.t}/bin:{os.environ['PATH']}")
        r = subprocess.run(["bash", str(PROGRAM), *args], env=env, input=typed, capture_output=True, text=True, timeout=20)
        done = self.t / "restored"
        return r.returncode, r.stdout, done.read_text().splitlines() if done.exists() else []

    def restored(self, name):
        return [f"--restore --snapshot {name} --skip-grub --scripted --yes"]

    def test_choose_and_confirm(self):
        rc, out, done = self.go(typed="1\nYES\n")
        self.assertEqual((rc, done), (0, self.restored(A)))
        self.assertIn("before the updates", out)

    def test_anything_else_changes_nothing(self):
        for typed in ("", "\n", "0\nYES\n", "3\nYES\n", "x\nYES\n", "1\n", "1\nyes\n", "1\n\n", "08\nYES\n"):
            rc, _, done = self.go(typed=typed)
            self.assertEqual((rc, done), (0, []), typed)

    def test_by_name(self):
        for bad in ((), ("2026-12-29",), ("2026-12-29_14-01-0",), (".*",)):
            rc, _, done = self.go("--yes", *bad)
            self.assertEqual((rc, done), (2, []), bad)
        self.assertEqual(self.go("--yes", B)[::2], (0, self.restored(B)))

    def test_a_cut_snapshot_is_refused(self):
        (self.t / "s" / B / "info.json").write_text('{"created": ')
        self.assertEqual(self.go(typed="2\nYES\n")[::2], (3, []))
        (self.t / "s" / B / "info.json").unlink()
        self.assertEqual(self.go("--yes", B)[::2], (3, []))

    def test_not_during_an_update(self):
        self.fake("pgrep", "exit 0")
        self.assertEqual(self.go("--yes", B)[::2], (4, []))

    def test_none_or_busy(self):
        for text in ("No snapshots found\n", "Another instance of timeshift is currently running!\n"):
            self.timeshift(text, 1)
            for args in ((), ("--list",)):
                rc, out, done = self.go(*args)
                self.assertEqual((rc, done), (1, []))
                self.assertIn(text.strip(), out)

    def test_an_error_of_timeshift_is_said(self):
        self.timeshift(LIST, 1)
        rc, out, _ = self.go("--yes", B)
        self.assertEqual(rc, 5)
        self.assertIn("ended with an error", out)

    def test_list_and_unknown(self):
        self.assertEqual(self.go("--list")[1].count("\n"), 2)
        self.assertEqual(self.go("--delete")[::2], (2, []))


if __name__ == "__main__":
    unittest.main()
