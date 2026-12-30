# An unattended Ubuntu install that can only erase the right disk

**State: a private version was tested in virtual machines, with the whole install. This copy was NOT run inside an installer, nor on a real PC.**

## Problem

An unattended install erases a disk without asking. The usual ways of choosing that disk (the first one, the biggest one, the name of the maker) are fine until the stick is left in the wrong computer.

## What this does

[`pick-disk.py`](pick-disk.py) runs in the installer before anything is written. It goes on only if **all** of this is true:

- the model of the board is exactly the one you wrote down;
- there is exactly one internal SSD inside the size range you wrote down;
- the serial number of that SSD is exactly the one you wrote down.

Otherwise it stops and says why, and nothing is erased. An empty field never matches.

The start menu of the stick helps too: the first option starts the computer as it is, and the menu waits for ever.

## How to apply

**On the computer that will be erased, after you have a copy of its files:**

    cat /sys/class/dmi/id/board_name
    lsblk -d -o NAME,SIZE,ROTA,TRAN,MODEL,SERIAL

(On Windows: `Get-CimInstance Win32_BaseBoard` and `Get-Disk | Select SerialNumber, Size`. Some makers write the serial number in another way there: check it once in a live Ubuntu.)

**On another one:** write the values in a copy of [`target.example.json`](target.example.json), and your name, language and password hash in a copy of [`autoinstall.example.yaml`](autoinstall.example.yaml). Then build the image, with `xorriso`:

    mkdir autoinstall-disk
    cp pick-disk.py autoinstall-disk/
    cp my-target.json autoinstall-disk/target.json
    xorriso -indev ubuntu-26.04.1-desktop-amd64.iso -outdev my-pc.iso -boot_image any replay \
      -map my-autoinstall.yaml /autoinstall.yaml \
      -map grub.example.cfg /boot/grub/grub.cfg \
      -map autoinstall-disk /autoinstall-disk

Try the image in a virtual machine first. It should stop there, because the board is another one.

## How to undo

There is no way back from an erased disk. That is why the check exists. Label the stick.

## Tested

- `python3 test/test_pick_disk.py`: another board, another serial number, empty fields, two SSDs, none, a rotating disk, a USB disk.
- A private version, in two virtual machines that differ only in the serial number of the disk: it installed on the right one and wrote nothing on the other. In the right one, a second disk stayed the same byte for byte.

## Not tested

- A real PC, with this copy or with the private version.
- This copy inside an installer, and the example files as they are.
- NVMe disks behind RAID controllers, and disk encryption.
