# Clipboard Indicator: copied images stored as text or as a broken GIF

**State: the same change is in daily use on our own PCs since late December 2026. Not submitted upstream yet.**

This is for [Clipboard Indicator](https://github.com/Tudmotu/gnome-shell-extension-clipboard-indicator), an extension for GNOME Shell.

## Problem

You copy an image with a program such as `wl-copy`, or with one that uses it, like the screenshot editor Satty. In the clipboard history the image is stored as text, or as a GIF that no program can paste.

## Cause

The extension asks the clipboard for a fixed list of types: text first, then GIF, then PNG and the others. It keeps the first answer it gets. `wl-copy` answers a request for any type with the same bytes, so a PNG is stored under the wrong type.

With the patch, when everything on offer is an image, the extension asks only for the types on offer. In all other cases it works as before.

Someone else reported the same problem upstream, in [issue 676](https://github.com/Tudmotu/gnome-shell-extension-clipboard-indicator/issues/676). The fix proposed there is simpler: always ask only for the types on offer. If upstream adopts it, use that one instead of this.

## How to apply

The patch is for `master` as of commit `4fc7bea`. It also applies to version 74, where `extension.js` is the same file.

    cd ~/.local/share/gnome-shell/extensions/clipboard-indicator@tudmotu.com
    patch -p1 < /path/to/0001-request-only-the-offered-image-types.patch

If the extension was installed for all users, it is in `/usr/share/gnome-shell/extensions` and you need `sudo`.

Log out and back in. Images already stored the wrong way stay wrong: delete them from the history. An update of the extension removes the patch.

## How to undo

In the same folder:

    patch -R -p1 < /path/to/0001-request-only-the-offered-image-types.patch

Log out and back in.

## Tested

- The same change, laid out differently in the code, is in daily use with version 74 on Ubuntu 26.04.
- The patch applies cleanly to `master` and to version 74, and the patched file has no syntax errors.
- The way it chooses a type was checked apart from the extension, with made-up lists of types.

## Not tested

- The patch exactly as it is here, running in GNOME Shell.
- Other versions of GNOME, and programs running under X11.
- Programs that offer an image together with text or HTML. The patch does not change what happens with them.
- Images in a format the extension does not know, such as BMP. Going by the code, they are now left out of the history when nothing else is on offer.
