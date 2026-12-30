# Super+V: clipboard history, as on Windows

**State: a recipe, in use on our own PCs (GNOME 50 on Ubuntu 26.04, Clipboard Indicator 74).**

[Clipboard Indicator](https://github.com/Tudmotu/gnome-shell-extension-clipboard-indicator) keeps what you copied. These settings make it behave like Windows+V: the key opens the list by the mouse, and choosing something pastes it.

## Problem

- Super+V already belongs to GNOME: it opens the notifications.
- The extension can keep the history on disk. That includes the passwords you copy.
- Copied pictures pass through a folder on disk and stay there.

## How to apply

Install the extension and turn it on. Then, as your own user:

    dconf load / < settings.ini

The notifications move to Super+M. The history has 25 entries and only the ones you mark as favourites are written to disk.

To throw away pictures not used for a month, copy the second file and turn the cleaning on:

    sudo install -D -m 644 clean-old-pictures.conf /usr/share/user-tmpfiles.d/clipboard-indicator.conf
    systemctl --user enable --now systemd-tmpfiles-clean.timer

If copied pictures end up as text, see [clipboard-indicator-image-types](../clipboard-indicator-image-types/).

If your language is missing but a close one is there, a link is enough. For Portuguese, inside the folder of the extension: `ln -s pt_BR locale/pt`.

## How to undo

    dconf reset -f /org/gnome/shell/extensions/clipboard-indicator/
    dconf reset /org/gnome/shell/keybindings/toggle-message-tray
    sudo rm -f /usr/share/user-tmpfiles.d/clipboard-indicator.conf

## Tested

On a real PC, in a session made for the test: the key, text and pictures in the list, and pasting.

## Not tested

- The cleaning after a whole month.
- Other versions of the extension: the names of the settings may change.
