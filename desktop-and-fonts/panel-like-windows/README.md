# One bar at the bottom, as on Windows

**State: a recipe, in use on our own PCs (GNOME 50 on Ubuntu 26.04, Dash to Panel 74).**

[Dash to Panel](https://github.com/home-sweet-gnome/dash-to-panel) joins the top bar and the dock of GNOME in one bar. With these settings it looks like Windows 11: programs in the middle, clock on the right, one bar on each monitor with only the windows of that monitor.

## How to apply

Install Dash to Panel and turn it on. The dock of Ubuntu has to go, or you get two:

    gnome-extensions disable ubuntu-dock@ubuntu.com
    gnome-extensions enable dash-to-panel@jderose9.github.com

Keep your settings of before, and load [`settings.ini`](settings.ini):

    dconf dump / > ~/settings-before.ini
    dconf load / < settings.ini

It also turns off the hot corner, puts back the minimise and maximise buttons, makes Super+D show the desktop and hides the icons of the bin and the home folder on the desktop. Take out the parts you do not want before you load it.

## How to undo

    gnome-extensions disable dash-to-panel@jderose9.github.com
    gnome-extensions enable ubuntu-dock@ubuntu.com

`dconf load` puts old values back but does not take new ones out, so clear them first:

    dconf reset -f /org/gnome/shell/extensions/dash-to-panel/
    dconf reset -f /org/gnome/shell/extensions/ding/
    dconf reset /org/gnome/desktop/interface/enable-hot-corners
    dconf reset /org/gnome/desktop/interface/clock-show-date
    dconf reset /org/gnome/desktop/interface/clock-show-weekday
    dconf reset /org/gnome/desktop/wm/preferences/button-layout
    dconf reset /org/gnome/desktop/wm/keybindings/show-desktop
    dconf load / < ~/settings-before.ini

The last line puts **every** setting back to that day, also those you changed since for another reason.

## To know

- The layout is written for screens "0" and "1". At login Dash to Panel changes those names to the ids of your real monitors. A script that compares the settings has to expect that; [dconf-apply-changes](../../same-on-every-pc/dconf-apply-changes/) does.
- `enabled-extensions` is one single list. A script that writes the whole list switches off every extension it does not know.
- A window that covers the whole monitor hides the bar. For Windows programs over FreeRDP see [freerdp-remoteapp-monitors](../../windows-programs-and-remote-access/freerdp-remoteapp-monitors/).

## Tested

In use every day on two PCs, each with two monitors.

## Not tested

- This file loaded by itself on a fresh account: ours is a longer one, written by a script.
- The commands to undo, one after the other.
- More than two monitors, and other versions of GNOME.
