#!/usr/bin/env python3
"""python3 test/test_remove.py: the real script on copies of /etc/default/grub."""
import pathlib
import subprocess
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "remove-serial-console"
D = "GRUB_CMDLINE_LINUX_DEFAULT="


class Remove(unittest.TestCase):
    def clean(self, line):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "grub"
            before = f"# console=ttyS0 in a comment stays\nGRUB_DEFAULT=0\n{line}\n"
            f.write_text(before)
            r = subprocess.run(["bash", SCRIPT, f], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            lines = f.read_text().splitlines()
            self.assertEqual(lines[0], "# console=ttyS0 in a comment stays")
            changed = lines[2] != line
            self.assertEqual("CHANGED" in r.stdout, changed)
            if changed:
                self.assertEqual((f.parent / "grub.before-serial").read_text(), before)
            self.assertIn("nothing", subprocess.run(["bash", SCRIPT, f], capture_output=True, text=True).stdout)
            return lines[2]

    def test_lines(self):
        for was, want in (('"console=tty0 console=ttyS0"', '"quiet splash"'),
                          ('"quiet splash console=tty0 console=ttyS0,115200n8"', '"quiet splash"'), ("'console=ttyS0 quiet'", "'quiet'"),
                          ('"nouveau.modeset=1 console=tty0 console=ttyS0 quiet"', '"nouveau.modeset=1 quiet"'), ("console=ttyS0", '"quiet splash"'),
                          ('"quiet splash"', '"quiet splash"'), ('"console=tty0"', '"console=tty0"'), ('""', '""')):
            with self.subTest(was):
                self.assertEqual(self.clean(D + was), D + want)
        self.assertEqual(self.clean('GRUB_CMDLINE_LINUX="console=ttyS1 panic=30"'), 'GRUB_CMDLINE_LINUX="panic=30"')


if __name__ == "__main__":
    unittest.main()
