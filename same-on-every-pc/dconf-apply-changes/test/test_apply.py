#!/usr/bin/env python3
"""python3 test/test_apply.py: what is written and what is left alone. With dconf and dbus installed it also tries the real thing,
in a home folder of its own."""
import importlib.machinery
import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
FILE = pathlib.Path(__file__).resolve().parent.parent / "dconf-apply-changes"
loader = importlib.machinery.SourceFileLoader("apply", str(FILE))
A = importlib.util.module_from_spec(importlib.util.spec_from_loader("apply", loader))
loader.exec_module(A)
S = "org/gnome/shell"


def k(name):
    return S, name


def apps(*names):
    return str([n + ".desktop" for n in names])


class Decisions(unittest.TestCase):
    wants = {k("theme"): "'dark'", k("favorite-apps"): apps("browser", "mail", "notes")}
    written = {S + "/theme": "'dark'", S + "/favorite-apps": apps("browser", "mail", "notes")}

    def test_the_users_changes_stay(self):
        self.assertEqual(A.what_changes({k("theme"): "'light'", k("favorite-apps"): apps("browser", "paint")}, self.wants, self.written), {})

    def test_the_first_time_everything_goes_in(self):
        self.assertEqual(A.what_changes({k("theme"): "'light'"}, self.wants, {}), self.wants)

    def test_a_changed_file_wins(self):
        self.assertEqual(A.what_changes({k("theme"): "'light'"}, {k("theme"): "'blue'"}, self.written), {k("theme"): "'blue'"})

    def test_lists_are_joined(self):
        new = {k("favorite-apps"): apps("browser", "notes", "calendar")}
        self.assertEqual(A.what_changes({k("favorite-apps"): apps("paint", "browser", "mail", "notes")}, new, self.written),
                         {k("favorite-apps"): apps("paint", "browser", "notes", "calendar")})

    def test_the_name_of_the_screen_does_not_count(self):
        wants = """'{"0":[{"element":"a"}],"1":[{"element":"a"}]}'"""
        key = "panel-element-positions"
        self.assertTrue(A.same(key, """'{"1":[{"element":"a"}],"DEL-123":[{"element":"a"}]}'""", wants))
        self.assertFalse(A.same(key, """'{"1":[{"element":"a"}],"DEL-123":[{"element":"b"}]}'""", wants))
        for v in (None, "'{}'", "'rubbish'", "'[]'"):
            self.assertFalse(A.same(key, v, wants), v)


@unittest.skipUnless(shutil.which("dconf") and shutil.which("dbus-run-session"), "dconf or dbus is not here")
class Real(unittest.TestCase):
    def test_twice(self):
        with tempfile.TemporaryDirectory() as t:
            env = {"HOME": t, "PATH": os.environ["PATH"], "XDG_RUNTIME_DIR": t + "/none", "LC_ALL": "C.UTF-8"}
            ini = pathlib.Path(t, "x.ini")
            ini.write_text("[org/gnome/desktop/interface]\ncolor-scheme='prefer-dark'\n")

            def go(*a):
                r = subprocess.run([sys.executable, FILE, *a, ini], env=env, capture_output=True, text=True)
                return r.returncode, r.stdout.strip()
            name = "org/gnome/desktop/interface/color-scheme"
            self.assertEqual(go("--check"), (1, "DIFFERENT " + name))
            self.assertEqual(go(), (0, "CHANGED " + name))
            self.assertEqual(go(), (0, ""))
            self.assertEqual(go("--check"), (0, ""))
            subprocess.run(["dbus-run-session", "--", "dconf", "write", "/" + name, "'default'"], env=env, check=True)
            self.assertEqual(go(), (0, ""))            # changed by the user: left alone
            ini.write_text("[org/gnome/desktop/interface]\ncolor-scheme='prefer-light'\n")
            self.assertEqual(go(), (0, "CHANGED " + name))


if __name__ == "__main__":
    unittest.main()
