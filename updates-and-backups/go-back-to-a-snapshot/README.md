# "Go back": the system as it was before the last change, with one icon

**State: a private version is installed on our own PCs, and going back with the same Timeshift command was tested in a virtual machine. THIS copy only ran with a pretend Timeshift. Try it in a virtual machine first.**

## Problem

[Timeshift](https://github.com/linuxmint/timeshift) can put the system back as it was. But the person at the PC, with something broken in front of them, has to know which snapshot, which options and what happens to their documents.

## What this does

An icon that opens a terminal with a numbered list. You choose a number, write `YES`, and the PC goes back and restarts. Anything else leaves without changing a thing.

Before it starts, it refuses:

- a name that is not exactly one of the list;
- a snapshot that was cut in the middle. Timeshift can still list it. This is only checked when the snapshots are in `/timeshift`, on the disk of the system;
- to start while `apt` or `dpkg` is installing something.

It makes no snapshots and deletes none. For that, and for a small disk, see [timeshift-on-a-small-disk](../timeshift-on-a-small-disk/).

## Your documents

**They stay only if your snapshots leave `/home` out.** Timeshift does that unless you changed it. Look before you give this icon to somebody: `/home` must be left out in "Users" and "Filters", or in `exclude` in `/etc/timeshift/timeshift.json`. If your snapshots have `/home` in them, going back also takes the documents back, and what was written since is lost.

Everything else goes back in time: programs, updates, `/etc`, and the data of services in `/var`, databases included.

## How to apply

You need Timeshift in rsync mode, with at least one snapshot.

    sudo install -m 755 go-back /usr/local/sbin/
    sudo install -m 644 go-back.desktop /usr/share/applications/

See that it finds your snapshots. This changes nothing:

    sudo go-back --list

From another machine, over SSH, `sudo go-back --yes <name>` does not ask.

## How to undo

    sudo rm /usr/local/sbin/go-back /usr/share/applications/go-back.desktop

To undo a trip back, you need a snapshot made just before it. Make one, if the PC still can: `sudo timeshift --create --comments "before going back"`.

## Tested

- `python3 test/test_go_back.py`: the questions, wrong numbers and names, a cut snapshot, an update in the middle, no snapshot, Timeshift busy, Timeshift failing.
- The private version uses the same Timeshift command. In a virtual machine with a clean Ubuntu 26.04 the programs left, the PC started, and a document made meanwhile was still there.

## Not tested

- This copy with a real Timeshift.
- A PC that no longer starts. There this does not help: start from an Ubuntu USB stick and use Timeshift from it.
- Btrfs mode, disks with LVM, and `/home` on a disk of its own.
- The start menu: `--skip-grub` leaves GRUB as it is, which is what we want on the same disk.
