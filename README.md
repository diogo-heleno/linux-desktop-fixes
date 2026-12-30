# linux-desktop-fixes

Fixes and improvements for Linux desktops, most of them made while moving PCs from Windows to Ubuntu with GNOME. We share them in case they help someone else.

Each folder has one of them, and a README with the problem, the cause when we know it, how to apply it, how to undo it, and what was and was not tested. There are two kinds:

- **Code**: a patch or a small program that you can use as it is.
- **Recipe**: settings, commands and traps, to follow by hand. Some have example files.

Most were made and tested on GNOME 50, Ubuntu 26.04.

"Private version" below means that we use the same thing on our own PCs under other names. The copy here was translated and made general, and where it says so, that copy has not run on a real desktop yet.

## Files and clipboard

| Improvement | Kind | State |
|---|---|---|
| [Copy path](nautilus-copy-path/): a line in the right-click menu of Files, also as Windows writes it (`Z:\...`) | Code | Private version in use. This copy tested with the real library, not in a Files window |
| [Open a path that somebody sent you](open-copied-path/), also a Windows one (`Z:\...`, `\\server\...`) | Code | Private version in use. **This copy NOT yet run on a real desktop** |
| [Copied images stored as text or GIF](clipboard-indicator-image-types/), in Clipboard Indicator | Code | In daily use on our own PCs |
| [Super+V](clipboard-history-super-v/): clipboard history as on Windows | Recipe | In use |
| [Copy on the phone, paste on the PC](phone-shared-clipboard/), with GSConnect | Recipe | Installed. **NOT tested with a real phone** |
| [Super+Shift+S](screenshot-drag-and-annotate/): drag, let go, paste, and draw arrows on it | Code | Private version in use. This copy tested in a container |
| [Network drives that open on first use](network-drives-on-first-use/) and never hold the PC back | Recipe | In use |

## Windows and Alt+Tab

| Improvement | Kind | State |
|---|---|---|
| [Edge tabs in Alt+Tab](edge-tabs-in-alt-tab/), with a small picture of each page. **For the pictures, the extension in the browser gets the right to see and change every page you open: read its README first** | Code | Private version in use on two of our PCs, the tabs since 29 December 2026 and the pictures since 30 December. **This copy only ran in a container** |
| [A web page full screen on the second monitor](page-on-second-monitor/), with one icon | Code | Private version in use. **This copy NOT yet run on a real desktop** |
| [One bar at the bottom](panel-like-windows/), on every monitor, as on Windows | Recipe | In use |
| [Icons](app-launchers-and-icons/): web apps in their own window, one per browser profile, no red crosses | Recipe | In use |

## Fonts and screens

| Improvement | Kind | State |
|---|---|---|
| [Letters as sharp as on Windows](sharper-fonts/) | Recipe | An earlier form in use on one PC. The file here tested in a container |
| [WezTerm on GNOME](wezterm-on-gnome/): title bar, sharper letters, Ctrl+C that copies | Recipe | In use |

## Windows programs on Linux

| Improvement | Kind | State |
|---|---|---|
| [FreeRDP: windows out of place with several monitors, panel covered](freerdp-remoteapp-monitors/) | Code | Tested with the real client and a pretend Windows. **NOT yet tested on a real desktop** |
| [Several Windows programs over one connection](several-remoteapps-one-connection/), each under its own icon | Recipe | In use |
| [SoftEther VPN](softether-vpn-client/): only for the company network, and a watchdog for when it says "Connected" and carries nothing | Recipe and code | Recipe in use. The watchdog: private version installed, not seen acting yet. **This copy only ran in its test** |
| [RustDesk](rustdesk-only-when-asked/) that does not wait for connections all day | Recipe | Turning it off: in use. **Keeping it off after an update: NOT tested** |

## Hardware

| Improvement | Kind | State |
|---|---|---|
| [nouveau: fan at full speed on GF108 cards](nouveau-gf108-fan-speed/) (GeForce GT 730) | Code, a kernel patch | Tested in user space and in a virtual machine. **NOT yet tested on the real card** |
| [The same fan, quiet without touching the driver](nouveau-gf108-fan-guard/) | Code | Private version in use on the real card |

## Printing and scanning

| Improvement | Kind | State |
|---|---|---|
| [One printer, one entry in the print window](one-printer-queue/) | Code | Private version in use. This copy tested without a printer |
| [A network scanner that saves to a server it cannot reach](network-scanner-through-the-pc/) | Recipe | In use |

## Setup and upkeep

| Improvement | Kind | State |
|---|---|---|
| [A start menu with two lines](grub-two-line-menu/): Ubuntu and Windows | Code | Private version in use. This copy tested in a container |
| [Slow start because of a serial port](boot-without-serial-console/) that nobody uses | Code | Private version in use. Time saved not measured |
| [An unattended install that can only erase the right disk](autoinstall-right-disk-only/) | Code | A private version was tested in virtual machines, with the whole install. **This copy was NOT run inside an installer, nor on a real PC** |
| [Ubuntu beside Windows, with no USB stick](ubuntu-beside-windows-unattended/) and nobody at the PC | Recipe | Done twice on real PCs |
| [Keyring that asks for the old password](keyring-after-forced-password-change/) after a forced change at the first login | Code | Tested in a container |
| [Firefox from Mozilla in place of the snap](firefox-without-snap/) | Recipe | In use |
| [No error windows, no welcome tour, no sleep](quiet-desktop/) | Recipe | In use |
| [Apply GNOME settings from a file](dconf-apply-changes/) without undoing what the user changed | Code | Private version in use. This copy tested with the real dconf |
| [Timeshift on a small disk](timeshift-on-a-small-disk/) | Recipe | From our own full disk |
| ["Go back"](go-back-to-a-snapshot/): an icon that puts the system as it was in a snapshot | Code | Private version installed, its command tested in a virtual machine. **This copy only ran with a pretend Timeshift** |
| [Daily updates that never close an open program](updates-without-closing-programs/) | Recipe | In use |
| [The same setup on every PC](same-setup-on-every-pc/), and a change that breaks one undoes itself | Recipe | In use |
| [The same personal folder on every PC](home-folder-on-every-pc/), with Syncthing | Recipe | In use |
| [The same Obsidian vault on every PC](obsidian-vault-on-every-pc/), without copies in conflict | Recipe | In use. The list tested between two real Syncthings |
| [A nightly backup with restic](nightly-backup-restic/) | Recipe | In use |

## Upstream

The aim is for each fix to a program of others to end up in that program, and to be removed from here once it does.

| Fix | Where it stands |
|---|---|
| nouveau, fan speed | Not submitted yet |
| Clipboard Indicator, image types | Not submitted yet; [reported by someone else](https://github.com/Tudmotu/gnome-shell-extension-clipboard-indicator/issues/676) |
| FreeRDP, several monitors | [Fix under discussion](https://github.com/FreeRDP/FreeRDP/pull/12598), by someone else |

## Before you use one

Read its README first, above all the part about what was not tested. Everything here comes as it is, with no warranty and no promise of support.

Be extra careful with the ones that touch the start of the PC, the disk or your password: the start menu, the two ways of installing Ubuntu, going back to a snapshot, and the keyring.

## How this was made

The code and the texts were written with Claude, an AI model made by Anthropic, at the request of the owner of this repository, who uses the fixes. Read them as you would read any code from a stranger.

## Licences

Each patch has the licence of the project it changes, which is MIT for both patches here. The notices are in the `LICENSE` file of those folders. The GNOME Shell extension in `edge-tabs-in-alt-tab` reuses code from GNOME Shell and is under GPL-2.0-or-later: the text is in [COPYING](edge-tabs-in-alt-tab/gnome-shell/COPYING). Everything else is under the MIT licence, in [LICENSE](LICENSE). Fonts, programs and icons of others are not included: get them from their makers.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
