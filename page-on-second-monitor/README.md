# One icon that shows a web page full screen on the second monitor

**State: a private version is in use on two of our PCs. This one takes the address as an argument; its logic is tested, but it was NOT yet run on a real desktop.**

Click the icon and a page of yours (a dashboard, a calendar, a camera) fills the monitor that is not the main one. Click again and it closes.

## Problem

- On Wayland a program cannot choose where its window opens, so `--window-position` does nothing in a normal browser window.
- If the browser is already open, a second start hands the page to it and ignores the position too.
- If the server is not reachable yet, you are left with the error page of the browser, for ever.

## What this does

- It starts a browser made from Chromium through Xwayland (`--ozone-platform=x11`), where the position counts, and with a folder of its own, so that your normal browser is not touched.
- It opens a small page of your computer first, [`waiting.html`](waiting.html). That page tries the address every 5 seconds and goes there when it answers.
- With one monitor it opens as a normal window.

## How to apply

You need Python 3, `xrandr` (package `x11-xserver-utils`) and Microsoft Edge, Chrome or Chromium.

    sudo install -m 755 page-on-second-monitor /usr/local/bin/
    sudo install -D -m 644 waiting.html /usr/local/share/page-on-second-monitor/waiting.html

Change the address in [`second-monitor.desktop`](second-monitor.desktop) and copy it:

    install -D -m 644 second-monitor.desktop ~/.local/share/applications/second-monitor.desktop

For another browser, put `env BROWSER_COMMAND=google-chrome-stable` before the program in the `Exec` line.

## How to undo

    sudo rm /usr/local/bin/page-on-second-monitor /usr/local/share/page-on-second-monitor/waiting.html
    rm ~/.local/share/applications/second-monitor.desktop
    rm -r ~/.config/page-on-second-monitor

## To know

- The page is logged out the first time: the folder is new and has none of your cookies.
- Edge writes its own command line again with spaces instead of zeros between the words. A program that looks for it by `--user-data-dir=` has to expect both.

## Tested

- `python3 test/test_launcher.py`: which monitor is chosen, the second click, which addresses are refused, and finding its own window among others. No browser is started.
- The private version, on two PCs with GNOME on Ubuntu 26.04 and Edge: full screen on the second monitor.
- The waiting page of the private version, in a Chrome without a screen: server off, on, off and on again.

## Not tested

- These files on a real desktop.
- More than two monitors (the first one that is not the main one is used), and monitors with scaling.
- Browsers from Flatpak or snap.
