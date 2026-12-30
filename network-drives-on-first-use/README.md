# Network drives that open on first use and never hold the PC back

**State: a recipe, in use on our own PCs with drives of a NAS and of a Windows server (SMB), and with a folder of a Linux server (sshfs).**

## Problem

A network drive in `/etc/fstab` can hold the start of the PC for minutes when the server is off, and can freeze a program that looks at it when the network goes away.

## Cause

The mount waits for the server, and by default it waits for ever.

## What this does

Two small systemd files per drive. The first ([`mnt-z.automount`](mnt-z.automount)) watches the folder and costs nothing. When a program looks into `/mnt/z`, systemd starts the second ([`mnt-z.mount`](mnt-z.mount)) and closes it again after 10 minutes without use. With the server off you get an error, at the latest after the 15 seconds of `TimeoutSec`.

## How to apply

You need `cifs-utils`. The **name of the files has to be the path** (`mnt-z` is `/mnt/z`; for other names ask `systemd-escape -p /mnt/my-drive`).

Write the account in a file that only root reads:

    sudo install -d -m 700 /etc/network-drives
    sudo install -m 600 /dev/null /etc/network-drives/z
    sudo nano /etc/network-drives/z

    username=you
    password=your password

Put your server and share in `mnt-z.mount`, then:

    sudo cp mnt-z.mount mnt-z.automount /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now mnt-z.automount

To see it at the side of Files, add a line to `~/.config/gtk-3.0/bookmarks`:

    file:///mnt/z Z · Projects

For a folder of a Linux server, `Type=fuse.sshfs` works in the same way. Three things are different there: root mounts it, so root needs a key and the server in a `known_hosts` of its own; `/etc/fuse.conf` needs `user_allow_other`; and `ServerAliveInterval=10,ServerAliveCountMax=2` is what notices a dead connection.

## How to undo

    sudo systemctl disable --now mnt-z.automount
    sudo systemctl stop mnt-z.mount
    sudo rm /etc/systemd/system/mnt-z.mount /etc/systemd/system/mnt-z.automount /etc/network-drives/z
    sudo systemctl daemon-reload

## To know

- **`noperm` lets every account of this PC read and write the drive with your password.** On a shared PC, take it out and use `file_mode=0600,dir_mode=0700`.
- `soft` means that a write gives an error when the server goes away in the middle, instead of waiting for ever. Look at the errors of the program that was saving.
- A new password only counts after `systemctl stop mnt-z.mount`.
- Do not put this folder in a backup or in a search: each look opens the drive. With restic, `--one-file-system` leaves it out.

## Tested

In use every day, on PCs where some drives are only reachable over a VPN. In a virtual machine with a pretend server: start of the PC, opening and closing.

## Not tested

- The two files here, exactly as written: ours are made by a template with the same options.
- Kerberos and domain accounts.
