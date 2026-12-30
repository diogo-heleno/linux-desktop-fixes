# A start menu with two lines: Ubuntu and Windows

**State: a private version, installed by another tool, is in use on our own PCs with Ubuntu and Windows. This one was tested in a container; install.sh was NOT yet run on a real PC.**

## Problem

With two systems on a PC, the start menu of Ubuntu is either hidden or full of lines that nobody uses: advanced options, memory tests, firmware settings, "Windows Boot Manager (on /dev/nvme0n1p1)".

## What this does

The menu shows for 10 seconds at every start, with two lines: **Ubuntu** and **Windows**.

- The Ubuntu line comes from Ubuntu's own script, so new kernels arrive by themselves.
- **If a start of Ubuntu fails, the next menu has a third line**, "Advanced options", with the older kernels and the recovery mode.
- `start-first windows` (or `ubuntu`) chooses the one that starts by itself. `start-first once windows` is only for the next start.
- If Windows is not where it should be, nothing is written and the menu of before stays.

## Made for

Ubuntu 26.04 with GRUB, on a PC with UEFI, with Windows on the same EFI partition (`/boot/efi/EFI/Microsoft`).

## How to apply

**Have a live USB stick at hand**, as with every change to the start of a PC.

    sudo ./install.sh

For another time: `sudo SECONDS_SHOWN=5 ./install.sh`.

## How to undo

    sudo ./uninstall.sh

If the PC does not start, choose Windows or the USB stick in the boot menu of the board (often F8, F11 or F12).

## To know

- The computer always starts GRUB. If the board starts Windows directly, change the order there: `sudo efibootmgr` shows it.
- Other systems on the disk lose their line, because `30_os-prober` is switched off. `40_custom` still works.

## Tested

- `python3 test/test_menu.py`: the two lines, the third one, the choice, and a missing Windows.
- `install.sh`, `start-first` and `uninstall.sh` in an Ubuntu 26.04 container with its real GRUB tools and pretend disks. `grub-script-check` accepts the menu, and after `uninstall.sh` it is the same as before, byte for byte.
- The private version: on a real PC, starts of both systems from the menu. The menu was up for about 12 seconds, by the clock of the board.

## Not tested

- `install.sh` on a real PC.
- A real failed start with the third line.
- Computers without UEFI, encrypted `/boot`, and Windows on another disk.
