# Copy on the phone, paste on the PC

**State: a recipe, installed on our own PCs. Tested with a stand-in for the phone. We found no record of a test with a real phone.**

[GSConnect](https://github.com/GSConnect/gnome-shell-extension-gsconnect) connects GNOME to the KDE Connect app of an Android phone: files, notifications and the clipboard.

## Problem

- The shared clipboard is off in both directions, separately for each phone.
- A firewall that is on blocks the phone, and nothing says so.
- On a VPN such as Tailscale the PC never shows up in the phone's list: the search does not cross it.

## How to apply

    sudo apt install gnome-shell-extension-gsconnect
    gnome-extensions enable gsconnect@andyholmes.github.io
    sudo ufw allow 1714:1764/tcp comment 'KDE Connect'
    sudo ufw allow 1714:1764/udp comment 'KDE Connect'

Only paired devices get any further than that port.

To have the clipboard on for every phone you pair from now on, write `/usr/share/glib-2.0/schemas/90_gsconnect-clipboard.gschema.override`:

    [org.gnome.Shell.Extensions.GSConnect.Plugin.Clipboard]
    receive-content=true
    send-content=true

and then run `sudo glib-compile-schemas /usr/share/glib-2.0/schemas`.

On a VPN, add the PC by hand in the app: the three dots, "Add devices by IP", and the name or address of the PC.

## How to undo

    gnome-extensions disable gsconnect@andyholmes.github.io
    sudo rm /usr/share/glib-2.0/schemas/90_gsconnect-clipboard.gschema.override
    sudo glib-compile-schemas /usr/share/glib-2.0/schemas
    sudo ufw delete allow 1714:1764/tcp
    sudo ufw delete allow 1714:1764/udp

## To know

With the clipboard shared, a password copied on one side is on the other too.

## Tested

A program that talks like the phone app, over a VPN: pairing, and files in both directions.

## Not tested

- A real phone: notifications and the clipboard. Recent versions of Android limit what an app can read from the clipboard.
