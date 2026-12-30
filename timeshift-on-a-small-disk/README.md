# Timeshift snapshots on a small disk

**State: notes and commands from Timeshift 25.12.4 on Ubuntu 26.04 (rsync mode). Our own program that does this by itself is not here: it deletes snapshots, and it is tied to our other tools.**

[Timeshift](https://github.com/linuxmint/timeshift) keeps copies of the system on the same disk. A snapshot before each big update is a good idea, but one of them filled a 56 GB disk of ours to 99%, in the middle of 409 updates.

## Why it fills the disk

- **The first snapshot is as big as the system.** The next ones take what has changed since. After a big update, that is almost everything again.
- `du` on your folders does not show it: it is in `/timeshift`.
- Without help it also copies what does not need copying. Leave out at least these, in "Filters" or in the list `exclude` of `/etc/timeshift/timeshift.json`:

      /home/**
      /root/**
      /swap.img
      /var/cache/apt/archives/**
      /var/lib/flatpak/**

  Timeshift writes each Flatpak file twice, because it does not keep the links between equal files.

## Before a snapshot

Look at the free space first, and count what comes after it too: the downloads, and what the programs grow. We keep 8% of the disk free (3 GB at least, 10 at most) and start nothing without that.

    df -h /
    sudo du -shx --exclude=/home --exclude=/timeshift /

On a small disk the last snapshot and the new one may not fit together. Then the old one has to go first. Delete it with Timeshift:

    sudo timeshift --list
    sudo timeshift --delete --snapshot '2026-12-29_14-01-07'

## Traps

- **A snapshot cut in the middle stays on the disk and is not in the list.** After a power cut, compare `sudo timeshift --list` with `sudo ls /timeshift/snapshots`. A folder without `info.json` is a remainder: it can go, when no Timeshift is running.
- **A cut `info.json` still passes for a good snapshot.** Before you count on one, check that `python3 -m json.tool < info.json` can read it.
- **Without any snapshot, Timeshift may refuse to make the first one.** It compares the free space with `snapshot_size` in `/etc/timeshift/timeshift.json`, which may be old and too big. Take that line and `snapshot_count` out, and it measures again.
- `timeshift --list` ends with an error when there is none, and also when another Timeshift is running. A script has to read the text.

## If the disk is already full

    sudo apt clean

On ext4, 5% of the disk is kept for root. On a small disk, `sudo tune2fs -m 1 /dev/sdXN` gives most of it back, at once and without a restart.

## Going back

For an icon that asks which one, see [go-back-to-a-snapshot](../go-back-to-a-snapshot/). By hand:

    sudo timeshift --restore --snapshot '2026-12-29_14-01-07' --skip-grub

The PC restarts. With `/home` left out, your documents stay as they are now.

## Tested

In a virtual machine: a snapshot cut in the middle, and going back (the programs left, the PC started, and a document made meanwhile was still there). On a real PC: the full disk. The refusal because of an old `snapshot_size` we read in the code of Timeshift.

## Not tested

- Btrfs mode, which works in another way and does not have these problems with space.
- Going back on a disk with LVM.
