#!/usr/bin/env python3
"""python3 test/test_guard.py: the real script, with files standing in for the card."""
import os
import pathlib
import signal
import subprocess
import tempfile
import time
import unittest

GUARD = pathlib.Path(__file__).resolve().parent.parent / "gf108-fan-guard"
STOPPED, SLOW, AUTO = ("1", "0", "0"), ("1", "0", "1"), ("2", "40")


class Guard(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.t = pathlib.Path(d.name)
        self.h = self.t / "sys/class/hwmon/hwmon3"
        self.card("0x0f02")
        (self.t / "proc").mkdir()
        (self.t / "proc/kallsyms").write_text("0 t nvbios_fan_parse\t[nouveau]\n")

    def card(self, device):
        c = self.t / "sys/bus/pci/devices/0000:01:00.0"
        c.mkdir(parents=True, exist_ok=True)
        (c / "vendor").write_text("0x10de\n")
        (c / "device").write_text(device + "\n")

    def nouveau(self, degrees=30):
        self.h.mkdir(parents=True)
        self.degrees(degrees)
        for f, v in (("pwm1", 40), ("pwm1_min", 40), ("pwm1_enable", 2)):
            (self.h / f).write_text(f"{v}\n")
        (self.h / "name").write_text("nouveau\n")

    def degrees(self, n):
        (self.h / "temp1_input").write_text(f"{n * 1000}\n" if isinstance(n, int) else n)

    def start(self, wait=5, **more):
        self.p = subprocess.Popen(["bash", GUARD], env=dict(os.environ, ROOT=str(self.t), STEP="0.05", WAIT=str(wait), **more),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.addCleanup(self.p.stdout.close)
        self.addCleanup(self.p.wait)
        self.addCleanup(self.p.kill)

    def read(self):
        return tuple((self.h / f).read_text().strip() for f in ("pwm1_enable", "pwm1_min", "pwm1"))

    def becomes(self, want, why=""):
        end = time.time() + 10
        while time.time() < end:
            if self.read()[:len(want)] == want:
                return
            time.sleep(0.02)
        self.fail(f"{why}: {self.read()} instead of {want}")

    def stays(self, want):
        time.sleep(0.4)
        self.assertEqual(self.read()[:len(want)], want)

    def test_up_and_down(self):
        self.nouveau()
        self.start()
        self.becomes(STOPPED, "cool")
        for degrees, want, why in ((69, STOPPED, "still cool"), (70, SLOW, "warm"), (51, SLOW, "cooling"), (50, STOPPED, "cool again"),
                                   (79, SLOW, "warm"), (80, AUTO, "hot"), (66, AUTO, "still hot"), (65, SLOW, "eased")):
            self.degrees(degrees)
            self.becomes(want, why)
            self.stays(want)

    def test_never_stopped(self):
        self.nouveau()
        self.start(SLOW="0")
        self.becomes(SLOW)
        self.degrees(80)
        self.becomes(AUTO, "hot")

    def test_no_reading_is_the_drivers_control(self):
        self.nouveau()
        self.start()
        for bad in ("", "0\n", "-5000\n", "error\n"):
            self.degrees(30)
            self.becomes(STOPPED, "cool")
            self.degrees(bad)
            self.becomes(AUTO, repr(bad))
        self.degrees(30)
        self.becomes(STOPPED, "reading again")
        (self.h / "temp1_input").unlink()
        self.becomes(AUTO, "no file")

    def test_leaves_the_drivers_control_behind(self):
        self.nouveau()
        self.start()
        self.becomes(STOPPED)
        self.p.send_signal(signal.SIGTERM)
        self.assertEqual(self.p.wait(10), 0)
        self.assertEqual(self.read()[:2], AUTO)

    def test_driver_refuses_its_control_full_speed(self):       # /dev/full opens, and refuses every write
        self.nouveau(60)
        self.start()
        self.becomes(STOPPED)
        (self.h / "pwm1_enable").unlink()
        (self.h / "pwm1_enable").symlink_to("/dev/full")
        self.degrees(85)
        end = time.time() + 10
        while (self.h / "pwm1").read_text().strip() != "100" and time.time() < end:
            time.sleep(0.02)
        self.assertEqual((self.h / "pwm1").read_text().strip(), "100")

    def test_waits_for_nouveau(self):
        self.start()
        time.sleep(1.2)
        self.assertIsNone(self.p.poll())
        self.nouveau()
        self.becomes(STOPPED)

    def test_nouveau_never_comes(self):
        self.start(wait=1)
        self.assertEqual(self.p.wait(15), 1)

    def needed(self):
        return subprocess.run(["bash", GUARD, "--needed"], env=dict(os.environ, ROOT=str(self.t))).returncode

    def test_only_this_card_without_the_correction(self):
        self.assertEqual(self.needed(), 0)
        (self.t / "proc/kallsyms").write_text("0 t nvbios_fan_cooler_parse\t[nouveau]\n")
        self.assertEqual(self.needed(), 1)
        self.nouveau()
        before = self.read()
        self.start()
        self.assertEqual(self.p.wait(10), 0)
        self.assertEqual(self.read(), before)
        (self.t / "proc/kallsyms").write_text("")
        self.card("0x1287")     # the other GT 730 (GK208)
        self.assertEqual(self.needed(), 1)


if __name__ == "__main__":
    unittest.main()
