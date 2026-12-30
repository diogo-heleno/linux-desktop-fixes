# Open a path that somebody sent you, also a Windows one

**State: a private version, with our own drives written in the code, is in use on our PCs. This one reads the drives from a file. It was tested with stand-ins for the clipboard and for the program that opens files; it has NOT run on a real desktop yet.**

The other direction of ["Copy path" in Files](../nautilus-copy-path/).

## Problem

A colleague on Windows writes "it is in `Z:\Projects\2026\a.docx`". On your PC that drive is `/mnt/z`. So you translate the path in your head and click through the folders.

## What this does

You copy the path and click on one icon, or press one key. The file or the folder opens.

It understands, with the drives of your list:

- `Z:\Projects\a.docx`, `z:/Projects/a.docx`, `\\server\photos\1.jpg`, `smb://server/photos/1.jpg`;
- `/home/you/a.pdf`, `~/a.pdf`, `file:///home/you/a%20b.pdf`;
- a path on a Linux server, if you have its disk mounted here. If the same path also exists on this PC, the one on this PC opens.

It also takes away what often comes along: quotes, a comma or a full stop at the end, a line number (`script.py:12`). It tries the path exactly as you copied it first, so `Report (1)` is safe. With several lines it opens the first.

It opens only files and folders, never a web address. If the file is not there, or the drive does not answer in 25 seconds, it says so.

## How to apply

    sudo apt install wl-clipboard zenity
    sudo install -m 755 open-copied-path /usr/local/bin/
    sudo install -m 644 open-copied-path.desktop /usr/share/applications/

**Your drives.** Copy [`example.json`](example.json) to `/etc/open-copied-path.json` and write yours in it, the folder here on the left and its name elsewhere on the right:

    [ { "label": "Windows", "folders": { "/mnt/z": "Z:\\", "/mnt/photos": "\\\\server\\photos" } } ]

It is the same format as in [Copy path](../nautilus-copy-path/). If you already have `/etc/nautilus-copy-path.json`, you need no second file: this program reads that one. In JSON each backslash is written twice.

If people write the same drive in two ways, put it in two groups, each with its own `label`: one with `Z:\\`, another with `\\\\server\\share`.

**A key for it.** Settings, Keyboard, View and Customise Shortcuts, Custom Shortcuts: the command is `open-copied-path`.

Try it without opening anything:

    open-copied-path --print 'Z:\Projects'

## How to undo

    sudo rm /usr/local/bin/open-copied-path /usr/share/applications/open-copied-path.desktop
    sudo rm -f /etc/open-copied-path.json

And take the key out of Settings.

## To know

Opening a copied path is the same as a double click on that file. If the path came from somebody you do not trust, look at it first.

## Tested

`python3 test/test_open.py`: the translations, names with spaces, accents, brackets and shell characters, a path outside the list, a clipboard with a picture, a bad settings file, and a drive that hangs.

## Not tested

- This version on a real desktop: the icon, the key, and the real clipboard.
- X11 sessions. It reads the clipboard with `wl-paste`, which is for Wayland.
