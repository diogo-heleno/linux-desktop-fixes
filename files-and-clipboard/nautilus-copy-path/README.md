# "Copy path" in Files, also as Windows writes it

**State: a private version, with our own folders written in the code, is in use on our PCs and works. This one reads the folders from a file; it was tested with the real Files library, but NOT yet in a Files window.**

For Files (Nautilus) on GNOME. It adds "Copy path" to the right-click menu of a file, of several files, and of the empty space in a folder.

The other direction, opening a path that somebody sent you, is [open-copied-path](../open-copied-path/).

## Problem

Files has no "Copy path" in its menu. And if you share a network drive with people on Windows, the path you copy (`/mnt/z/Projects/a.docx`) means nothing to them: they need `Z:\Projects\a.docx`.

## How to apply

You need `python3-nautilus` (its name on Ubuntu and Debian).

    sudo apt install python3-nautilus
    sudo install -D -m 644 copy_path.py /usr/share/nautilus-python/extensions/copy_path.py
    nautilus -q

Open Files again. For the Windows lines, copy [`example.json`](example.json) to `/etc/nautilus-copy-path.json` and write your own folders in it. Each entry is one more line in the menu:

    [ { "label": "Copy Windows path", "folders": { "/mnt/z": "Z:\\", "/mnt/photos": "\\\\server\\photos" } } ]

- The line only shows when every selected file is inside one of its folders.
- With several files you get one path per line.
- A backslash in the right side means Windows. Without one, the path is written as on Linux, for example for a server mounted with sshfs.

## How to undo

    sudo rm /usr/share/nautilus-python/extensions/copy_path.py
    sudo rm -f /etc/nautilus-copy-path.json
    nautilus -q

## Tested

- `python3 test/test_copy_path.py`: the paths, a bad settings file, and the menu, with stand-ins for Files.
- With the real Nautilus 4.1 library of Ubuntu 26.04: the extension loads and builds its menu lines.

## Not tested

- This version in a Files window: the click, and what arrives in the clipboard.
- Links: a link that leads into one of the folders is copied as the link, not translated.
