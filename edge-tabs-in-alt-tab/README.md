# Edge tabs in Alt+Tab, on GNOME

**State: a private version is in use on two of our PCs, the tabs since 29 December 2026 and the pictures since 30 December. THIS copy, with other names, only ran in a container, with a real GNOME Shell and a real Edge.**

**To take the pictures, the extension you add to Edge gets the right to see, and to change, every page you open.** Read [what it may do](#what-the-edge-extension-may-do-and-the-risk) first.

![Alt+Tab showing two windows and three Edge tabs, each with a small picture of its page](screenshot.png)

(The pages in the picture are made up for the test.)

## Problem

On Windows, Alt+Tab can show the recent tabs of Microsoft Edge next to the open windows. On Linux, GNOME only knows the windows, so the tabs are not there.

## Cause

Nothing is broken: a window manager cannot see inside a browser. The browser has to say which tabs it has, and something in GNOME Shell has to show them.

## What this does

Three small pieces:

- an extension for Edge, which knows the tabs and the order you used them in, and takes a small picture of the one on screen;
- an extension for GNOME Shell, which draws Alt+Tab with the windows and the last 5 tabs;
- a program between them ([native messaging](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/native-messaging) on one side, session D-Bus on the other).

No network port is opened. The titles and the pictures stay in memory and are never written to disk by it. Tabs of InPrivate windows are never sent.

How Alt+Tab behaves with it:

- When there are tabs to show, there is **one entry per window**, as on Windows, not one per application.
- A quick Alt+Tab goes to the previous window, never to a tab.
- The tab already on screen is not listed again: its window is.
- Super+Tab, and Alt+Tab while the Edge is closed, are GNOME's own.
- Each tab shows a small picture of its page, with the icon of the site in the corner. It is from **the last time you saw that tab**: Edge only lets the tab on screen be photographed. A tab you have not looked at yet has only its icon.

## What the Edge extension may do, and the risk

**Read this before you install it.** The pictures need a permission that is much wider than what the extension does with it. Edge says it as "Read and change all your data on all websites".

| It asks for | It uses it to |
|---|---|
| your tabs | read titles and addresses |
| all websites (`<all_urls>`) | photograph the tab on screen. Edge has no smaller permission that does this without a click each time |
| site icons, storage, alarms | show the icons, remember the order in memory, connect again |
| native messaging | talk to the small program on this computer |

What the code does: it photographs only the tab on screen of a normal Edge window, when you change tabs or windows and every 5 seconds while Edge is in front. The picture is made smaller (320 pixels wide) and kept in memory, and goes when the tab closes or moves to another page. It makes no request to any site and sends nothing out of the computer.

What the risk is:

- **A changed version of this extension could read and change every page you open.** You load it from a folder, so nobody checks it for you: read [the script](extension/background.js), and keep the folder writable only by root, as `install.sh` leaves it.
- **Any program running as you can read the titles and pictures as they pass on the session bus.**
- **Whoever sees your screen when you press Alt+Tab sees small pictures of the pages behind.** Think of screen sharing.

### Sites that are never photographed

The file [`host/no-photo.txt`](host/no-photo.txt) has some payment sites, webmail, messages, password managers, and addresses that look like a sign-in page. Those tabs keep their icon and their title. **The list is short and does not know your bank.** Add yours, one per line, in `~/.config/edge-tabs-alt-tab/no-photo.txt`, best before the first use. It counts at once, and a picture already taken goes away.

    bank.example       # this site and everything under it
    login.             # every address that starts like this
    /sign-in           # every page with this in its path

You can paste a whole address. A line that is not understood is noted in `journalctl -t edge-tabs-host`. If the list that comes with the program is missing or cut, nothing is photographed.

The list works by address. A private page whose address is not in it **is** photographed.

### Without pictures

Icons only, and nothing is photographed any more:

    gsettings --schemadir /usr/share/gnome-shell/extensions/edge-tabs-alt-tab@linux-desktop-fixes/schemas \
      set org.gnome.shell.extensions.edge-tabs-alt-tab previews false

The permission stays. To not give it at all, take the three lines of `host_permissions` (and the comma before them) out of `extension/manifest.json` before you install, and turn the pictures off as above. We did not test this second way.

## Made for

GNOME Shell 50 on Wayland (Ubuntu 26.04) and Microsoft Edge 159 from Microsoft's package. It uses internal parts of GNOME Shell, so **another version of GNOME needs checking**; the extension only declares version 50.

It needs `python3-gi` and `glib-compile-schemas`, which a GNOME desktop normally has.

## How to install

    sudo ./install.sh

Then, as your own user:

1. Write your bank and other private sites in your own list (see above), with their real addresses:

       mkdir -p ~/.config/edge-tabs-alt-tab
       echo bank.example >> ~/.config/edge-tabs-alt-tab/no-photo.txt

2. In Edge, open `edge://extensions`, turn on **Developer mode**, click **Load unpacked** and pick `/usr/local/share/edge-tabs-alt-tab/extension`. Do it once in each Edge profile.
3. Log out and back in, then run `gnome-extensions enable edge-tabs-alt-tab@linux-desktop-fixes`.

The number of tabs (0 to 20):

    gsettings --schemadir /usr/share/gnome-shell/extensions/edge-tabs-alt-tab@linux-desktop-fixes/schemas \
      set org.gnome.shell.extensions.edge-tabs-alt-tab tabs 8

## How to undo

At once, without removing anything:

    gnome-extensions disable edge-tabs-alt-tab@linux-desktop-fixes

For good:

    sudo ./uninstall.sh

Then remove "Edge tabs in Alt+Tab" in `edge://extensions`, delete `~/.config/edge-tabs-alt-tab`, and log out and back in.

## Tested

In the container, with key presses, by `test/run.sh`:

- the tabs listed, in order of use, without the one on screen;
- choosing a tab brings its window forward, also from a minimised window;
- a quick Alt+Tab goes to the previous window;
- InPrivate tabs are not listed;
- Super+Tab, the extension switched off and Edge closed all give GNOME's own switcher;
- each tab has the picture of its own page, and none of the pictures is found on disk;
- web apps in a window of their own, sign-in pages and listed sites are not photographed, and a site added to the list loses its picture;
- no picture is taken with the pictures turned off, with the extension switched off, or behind the lock screen;
- `install.sh` and `uninstall.sh`, which leaves none of the files behind.

## Not tested

- The **Load unpacked** click itself: the test writes into the profile what the click writes.
- These files on a real desktop, with a graphics card and more than one monitor.
- How much the pictures cost on a slow PC. In the container, opening Alt+Tab with the private version took about 3 ms more.
- Languages other than English for the Edge window titles. The tab is found by the title of its window.
- Chromium, Google Chrome, the Flatpak of Edge, X11 sessions, other versions of GNOME.
- Other GNOME extensions that change Alt+Tab. It was used next to Dash to Panel and Tiling Assistant in a private version, not in this test.

## Licence

What is in `gnome-shell` reuses code from GNOME Shell (`js/ui/altTab.js`) and is under GPL-2.0-or-later: see [COPYING](gnome-shell/COPYING). The rest of this folder is under the MIT licence, as the rest of the repository.

## If you change the Edge extension

Give the script a new name, in the folder and in `manifest.json`, **and** a higher version number. In our tests Edge 159 kept running the old code of an unpacked extension whose script had the same name, even with a new version number. With a new name and a lower version it ran nothing at all. This also counts for going back to older code.

## Test it yourself

It needs Docker and builds an image of about 3 GB.

    test/run.sh /tmp/edge-tabs-test
