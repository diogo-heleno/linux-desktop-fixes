#!/usr/bin/env python3
"""python3 test/test_pick_disk.py: which disk is chosen, and every reason to stop. All the names and numbers are invented."""
import importlib.util
import pathlib
import tempfile
import unittest

FILE = pathlib.Path(__file__).resolve().parent.parent / "pick-disk.py"
spec = importlib.util.spec_from_file_location("pick_disk", FILE)
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
TARGET = {"board": "X100-A II", "disk_serial": "SER0123456", "disk_gb_min": 200, "disk_gb_max": 260}


def disk(path, gb, rota=False, rm=False, tran="sata", serial="other"):
    return {"path": path, "size": gb * 10**9, "type": "disk", "rota": rota, "rm": rm, "tran": tran, "serial": serial}


SSD = disk("/dev/sdb", 240, serial="SER0123456 ")
PC = [disk("/dev/sda", 1000, True), SSD, disk("/dev/sdc", 1000, True), disk("/dev/sdd", 240, tran="usb"),
      disk("/dev/sde", 32, rm=True, tran="usb")]


class PickDisk(unittest.TestCase):
    def stops(self, board, blocks, target=TARGET, why=""):
        path, reason = P.decide(board, blocks, target)
        self.assertIsNone(path, (board, reason))
        self.assertIn(why, reason)

    def test_the_right_one(self):
        self.assertEqual(P.decide("X100-A II", PC, TARGET), ("/dev/sdb", ""))

    def test_another_computer(self):
        for board in ("X100-A", "X100-DELUXE", "ASUS", "All Series", ""):
            self.stops(board, PC, why="is not the one of this stick")

    def test_same_board_another_disk(self):
        for serial in ("SER0123457", "", None):
            self.stops("X100-A II", [disk("/dev/sda", 240, serial=serial)], why="serial number")

    def test_not_filled_in_never_passes(self):
        for key in ("board", "disk_serial"):
            for empty in ("", None):
                self.stops("" if key == "board" else "X100-A II",
                           [disk("/dev/sda", 240, serial=None if key == "disk_serial" else "SER0123456")], {**TARGET, key: empty})

    def test_two_none_rotating_usb(self):
        self.stops("X100-A II", PC + [disk("/dev/nvme0n1", 250, tran="nvme")], why="one SSD")
        self.stops("X100-A II", [disk("/dev/sda", 1000)])
        self.stops("X100-A II", [dict(SSD, rota=True)])
        self.stops("X100-A II", [dict(SSD, tran="usb")])

    def test_the_board_comes_from_the_right_field(self):
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            (t / "product_name").write_text("All Series\n")
            self.assertEqual(P.read_board(t), "All Series")
            (t / "board_name").write_text("X100-A II\n")
            self.assertEqual(P.read_board(t), "X100-A II")


if __name__ == "__main__":
    unittest.main()
