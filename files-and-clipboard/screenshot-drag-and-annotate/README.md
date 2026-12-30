# Super+Shift+S as on Windows: drag, let go, paste, and draw on it

**State: tested in a container with a real GNOME Shell. A private version of it, with other names, is in use on our own PCs.**

## Problem

GNOME's own capture is good, but it takes more steps than on Windows: an area is already selected, you adjust it and then press a button. And there is nothing to draw an arrow with.

## What this does

A small extension on top of GNOME's own capture:

- **Super+Shift+S** opens it with nothing selected. You drag, let go, and the picture is taken. It is copied and also saved, as GNOME does.
- A click that did not drag takes nothing.
- The notice stays 9 seconds instead of 4. Clicking on it, or on "Arrows and text", opens the picture in [Satty](https://github.com/Satty-org/Satty), to draw arrows and text. Enter copies the drawn picture and closes. The original file is never changed.
- **PrtScn** stays as GNOME made it.

## Made for

GNOME Shell 50 (Ubuntu 26.04). It uses inner names of GNOME Shell, so **another version needs checking**; the extension only declares version 50. If the names change, the key should open GNOME's normal capture and nothing else is lost.

## How to apply

For the arrows, install Satty and put `satty` in your `PATH` (we use 0.23.1, from its releases page), and `wl-clipboard`. Without them the capture still works.

    sudo ./install.sh

Log out and back in, then:

    gnome-extensions enable snip-and-annotate@linux-desktop-fixes

Another key:

    gsettings --schemadir /usr/share/gnome-shell/extensions/snip-and-annotate@linux-desktop-fixes/schemas \
      set org.gnome.shell.extensions.snip-and-annotate snip "['<Super>F12']"

## How to undo

    gnome-extensions disable snip-and-annotate@linux-desktop-fixes
    sudo ./uninstall.sh

## Tested

In the container, with key presses and a mouse that does not exist, by `test/run.sh`: the key, a shaky click, the size of the piece taken, the clipboard, the notice and its button, Esc, PrtScn left alone, the extension switched off, and `uninstall.sh`.

The drawing itself was tested on a real PC with the private version.

## Not tested

- These files on a real desktop, and with Satty (the test has a stand-in that only writes down what it was asked to open).
- Several monitors, scaling, touch screens.

## Test it yourself

It needs Docker and builds an image of about 1.4 GB.

    test/run.sh /tmp/snip-test
