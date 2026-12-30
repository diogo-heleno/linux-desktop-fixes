#!/usr/bin/env python3
"""python3 test/test_menu.py: the real generator and chooser, with stand-ins for Ubuntu's 10_linux and for grub."""
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent.parent
LINUX = """cat <<'G'
function gfxmode { true
}
menuentry 'Ubuntu' --class ubuntu {
	linux /boot/vmlinuz
}
submenu 'Advanced options for Ubuntu' {
	menuentry 'Ubuntu, with Linux 7' {
		linux /boot/vmlinuz-7
	}
}
G
"""


class Menu(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.t = pathlib.Path(d.name)
        (self.t / "10_linux").write_text(LINUX)
        self.windows = self.t / "EFI/Microsoft/Boot/bootmgfw.efi"
        self.windows.parent.mkdir(parents=True)
        self.windows.write_text("x")
        (self.t / "bin").mkdir()
        for n in ("update-grub", "grub-reboot"):
            f = self.t / "bin" / n
            f.write_text(f'#!/bin/sh\necho "{n} $*" >> {self.t}/done\n')
            f.chmod(0o755)
        self.env = dict(os.environ, PATH=f"{self.t}/bin:{os.environ['PATH']}", TEST_GRUBD=str(self.t), TEST_ESP=str(self.t),
                        TEST_ESP_UUID="1234-ABCD", TEST_CHOICE=str(self.t / "95.cfg"), TEST_GRUB=str(self.t / "grub.cfg"))

    def run_it(self, *a):
        return subprocess.run([str(x) for x in a], env=self.env, capture_output=True, text=True, timeout=20)

    def menu(self):
        r = self.run_it("sh", HERE / "09_two_line_menu")
        self.assertEqual(r.returncode, 0, r.stderr)
        (self.t / "grub.cfg").write_text(r.stdout)
        return r.stdout

    def test_two_lines(self):
        text = self.menu()
        usual = text[:text.index('if [ "${recordfail}" = 1 ]')]
        self.assertEqual(re.findall(r"^(?:menuentry|submenu) '([^']+)'", usual, re.M), ["Ubuntu", "Windows"])
        self.assertIn("--set=root 1234-ABCD", usual)
        self.assertGreater(text.index("Advanced options"), len(usual))      # kept, for after a failed start
        self.assertEqual(text.count("{"), text.count("}"))

    @unittest.skipUnless(shutil.which("grub-script-check"), "grub-script-check is not here")
    def test_grub_accepts_it(self):
        self.menu()
        r = self.run_it("grub-script-check", self.t / "grub.cfg")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_windows_writes_nothing(self):
        self.windows.unlink()
        r = self.run_it("sh", HERE / "09_two_line_menu")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        (self.t / "grub.cfg").write_text("menuentry 'Ubuntu' {\n}\n")
        self.assertEqual(self.run_it("bash", HERE / "start-first", "windows").returncode, 1)
        self.assertFalse((self.t / "95.cfg").exists())

    def test_choice(self):
        self.menu()
        chooser = HERE / "start-first"
        self.assertIn("Ubuntu", self.run_it("bash", chooser).stdout)
        self.assertIn("Windows", self.run_it(chooser, "windows").stdout)
        self.assertEqual((self.t / "95.cfg").read_text(), "GRUB_DEFAULT=two-line-windows\n")
        self.assertIn("Ubuntu", self.run_it(chooser, "ubuntu").stdout)
        self.assertFalse((self.t / "95.cfg").exists())
        self.run_it(chooser, "once", "windows")
        self.assertFalse((self.t / "95.cfg").exists())
        self.assertIn("grub-reboot two-line-windows", (self.t / "done").read_text())


if __name__ == "__main__":
    unittest.main()
