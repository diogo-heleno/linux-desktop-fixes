# Slow start because of a serial port that nobody uses

**State: a private version is in use on our own PCs. We did not measure how many seconds it saves.**

## Problem

The PC takes long to start, with the screen black or without the logo. In `cat /proc/cmdline` there is `console=ttyS0`.

## Cause

`console=ttyS0` sends every line of the start through a serial port, one letter at a time, also when nothing is connected to it. On our PC the driver of the graphics card only came up after 76 seconds.

How it gets there: somebody starts the Ubuntu installer with that option, to follow an unattended install. **The installer copies every `console=` to the installed system.** Ready-made images for servers and virtual machines often have it too, and there it may be needed.

## How to apply

    sudo ./remove-serial-console
    sudo update-grub

It changes the two `GRUB_CMDLINE_LINUX` lines of `/etc/default/grub` and nothing else. The file of before stays as `/etc/default/grub.before-serial`. If the option comes from a file in `/etc/default/grub.d`, give that file as the argument.

**Do not do this on a server that you reach by its serial console.**

## How to undo

    sudo cp /etc/default/grub.before-serial /etc/default/grub
    sudo update-grub

## Tested

`python3 test/test_remove.py`: ten forms of the line, comments left alone, a second run that changes nothing.

## Not tested

The time saved. `systemd-analyze` before and after will tell you yours: please open an issue with the numbers.
