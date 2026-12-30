#!/usr/bin/env python3
"""Runs inside the Ubuntu installer, before anything is written. Finds the ONE disk that may be erased, or stops.

Stops (exit 1, nothing erased) when the board is not exactly the one in target.json, or there is not exactly one internal SSD
inside the size range, or that SSD is not the very one (serial number) written there.
A maker's name is never enough: "ASUS" and "All Series" are on thousands of computers. A USB disk, a rotating disk and the
stick itself are never candidates.
"""
import json
import os
import pathlib
import subprocess
import sys

TARGET = os.environ.get("PICK_DISK_TARGET", "/cdrom/autoinstall-disk/target.json")
AUTOINSTALL = os.environ.get("PICK_DISK_AUTOINSTALL", "/autoinstall.yaml")


def candidates(blocks, target):
    good = []
    for d in blocks:
        gb = int(d["size"]) / 1e9
        if (d["type"] == "disk" and not d.get("rota") and not d.get("rm") and d.get("tran") != "usb"
                and target["disk_gb_min"] <= gb <= target["disk_gb_max"]):
            good.append(d)
    return good


def same(a, b):
    """The same text, but for spaces and capitals. Nothing is never equal to anything."""
    a, b = ("".join(str(x or "").split()).lower() for x in (a, b))
    return bool(a) and a == b


def decide(board, blocks, target):
    """-> (path, "") or (None, reason)."""
    if not same(board, target.get("board")):
        return None, f"this computer (board \"{board}\") is not the one of this stick (board \"{target.get('board')}\")"
    good = candidates(blocks, target)
    if len(good) != 1:
        return None, (f"expected one SSD of {target['disk_gb_min']} to {target['disk_gb_max']} GB and found "
                      f"{len(good)}: {[d['path'] for d in good]}")
    if not same(good[0].get("serial"), target.get("disk_serial")):
        return None, (f"the SSD of this computer has the serial number \"{good[0].get('serial')}\" and the one of this "
                      f"stick is \"{target.get('disk_serial')}\"")
    return good[0]["path"], ""


def read_board(dmi=pathlib.Path("/sys/class/dmi/id")):
    """The board's own model. Only a machine without that field (a virtual one) is known by its product name."""
    for f in ("board_name", "product_name"):
        if (dmi / f).exists() and (dmi / f).read_text().strip():
            return (dmi / f).read_text().strip()
    return ""


def main():
    with open(TARGET, encoding="utf-8") as f:
        target = json.load(f)
    blocks = json.loads(subprocess.check_output(
        ["lsblk", "-J", "-b", "-d", "-o", "PATH,SIZE,TYPE,ROTA,RM,TRAN,MODEL,SERIAL"]))["blockdevices"]
    disk, why = decide(read_board(), blocks, target)
    if not disk:
        sys.exit("STOPPED, NOTHING ERASED: " + why)
    with open(AUTOINSTALL, encoding="utf-8") as f:
        text = f.read()
    if text.count("@@DISK@@") != 1:
        sys.exit("STOPPED, NOTHING ERASED: the configuration has no place for the disk")
    with open(AUTOINSTALL, "w", encoding="utf-8") as f:
        f.write(text.replace("@@DISK@@", disk))
    print("disk chosen:", disk)


if __name__ == "__main__":
    main()
