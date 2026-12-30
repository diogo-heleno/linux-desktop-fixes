# Apply your GNOME settings from a file without undoing what the user changed

**State: a private version is in use on our own PCs, several times a day. This one is translated and tested with the real dconf.**

## Problem

`dconf load / < settings.ini` is the usual way to set up GNOME from a script. Run it again and it undoes everything the user has changed since. If the script only runs once, your later improvements never arrive.

## What this does

`dconf-apply-changes settings.ini` remembers what it wrote the last time, and compares:

| The key | What happens |
|---|---|
| is already as in the file | nothing |
| was changed by the user, and the file is the same as last time | **it stays as the user wants** |
| changed in the file | it is written |
| is a list (favourite programs, extensions) and the file changed | the new ones come in, the ones you took out leave, the user's own stay |

- A second run changes nothing and prints nothing. That makes it easy to use from Ansible: look for `CHANGED` in the output.
- Before each change it keeps all the settings, in `~/.local/state/dconf-apply-changes/before-<date>.ini`.
- It works with nobody logged in, over SSH too.
- `--check` writes nothing and ends with 1 if something is different.

## How to apply

You need Python 3, and `dconf` (package `dconf-cli`). Copy it to a folder in your `PATH` and run it as the user, not as root:

    install -D -m 755 dconf-apply-changes ~/.local/bin/dconf-apply-changes
    dconf-apply-changes --check example.ini
    dconf-apply-changes example.ini

The file has the form that `dconf dump /` writes. To find the key of something you change by hand, run `dconf watch /` and change it.

## How to undo

To go back to the settings of before:

    dconf load / < ~/.local/state/dconf-apply-changes/before-20261231-101500.ini

This writes back every key of that moment. Keys that did not exist then stay as they are now. To remove the program, delete it and the folder `~/.local/state/dconf-apply-changes`.

## Tested

`python3 test/test_apply.py`: the four cases of the table, and a real dconf with nobody logged in: first run, second run, a change by the user, a change in the file.

## Not tested

- Other lists: only `favorite-apps` and `enabled-extensions` are joined. Any other list is written whole.
