# linux-desktop-fixes

Fixes and improvements for Linux desktops, most of them made while moving PCs from Windows to Ubuntu with GNOME. We share them in case they help someone else.

The fixes are in seven groups, one folder for each group. Inside, each fix has its own folder, and a README with the problem, the cause when we know it, how to apply it, how to undo it, and what was and was not tested. There are two kinds:

- **Code**: a patch or a small program that you can use as it is.
- **Recipe**: settings, commands and traps, to follow by hand. Some have example files.

Most were made and tested on GNOME 50, Ubuntu 26.04.

"Private version" below means that we use the same thing on our own PCs under other names. The copy here was translated and made general, and where it says so, that copy has not run on a real desktop yet.

## The groups

| Group | What is in it |
|---|---|
| **[Files and clipboard](files-and-clipboard/)** | [Copy path](files-and-clipboard/nautilus-copy-path/) · [Open a path that somebody sent you](files-and-clipboard/open-copied-path/) · [Copied images stored as text or GIF](files-and-clipboard/clipboard-indicator-image-types/) · [Super+V](files-and-clipboard/clipboard-history-super-v/) · [Copy on the phone, paste on the PC](files-and-clipboard/phone-shared-clipboard/) · [Super+Shift+S](files-and-clipboard/screenshot-drag-and-annotate/) · [Network drives that open on first use](files-and-clipboard/network-drives-on-first-use/) |
| **[Desktop and fonts](desktop-and-fonts/)** | [Edge tabs in Alt+Tab](desktop-and-fonts/edge-tabs-in-alt-tab/) · [A web page full screen on the second monitor](desktop-and-fonts/page-on-second-monitor/) · [One bar at the bottom](desktop-and-fonts/panel-like-windows/) · [Icons](desktop-and-fonts/app-launchers-and-icons/) · [Letters as sharp as on Windows](desktop-and-fonts/sharper-fonts/) · [WezTerm on GNOME](desktop-and-fonts/wezterm-on-gnome/) · [No error windows, no welcome tour, no sleep](desktop-and-fonts/quiet-desktop/) |
| **[Windows programs and remote access](windows-programs-and-remote-access/)** | [FreeRDP: windows out of place with several monitors, panel covered](windows-programs-and-remote-access/freerdp-remoteapp-monitors/) · [Several Windows programs over one connection](windows-programs-and-remote-access/several-remoteapps-one-connection/) · [SoftEther VPN](windows-programs-and-remote-access/softether-vpn-client/) · [RustDesk](windows-programs-and-remote-access/rustdesk-only-when-asked/) |
| **[Hardware and printing](hardware-and-printing/)** | [Fan at full speed on GF108 cards](hardware-and-printing/nouveau-gf108-fan-speed/) · [The same fan, quiet without touching the driver](hardware-and-printing/nouveau-gf108-fan-guard/) · [One printer, one entry in the print window](hardware-and-printing/one-printer-queue/) · [A network scanner that saves to a server it cannot reach](hardware-and-printing/network-scanner-through-the-pc/) |
| **[Install and start](install-and-start/)** | [An unattended install that can only erase the right disk](install-and-start/autoinstall-right-disk-only/) · [Ubuntu beside Windows, with no USB stick](install-and-start/ubuntu-beside-windows-unattended/) · [A start menu with two lines](install-and-start/grub-two-line-menu/) · [Slow start because of a serial port](install-and-start/boot-without-serial-console/) · [Keyring that asks for the old password](install-and-start/keyring-after-forced-password-change/) · [Firefox from Mozilla in place of the snap](install-and-start/firefox-without-snap/) |
| **[Updates and backups](updates-and-backups/)** | [Daily updates that never close an open program](updates-and-backups/updates-without-closing-programs/) · [Timeshift on a small disk](updates-and-backups/timeshift-on-a-small-disk/) · [Go back](updates-and-backups/go-back-to-a-snapshot/) · [A nightly backup with restic](updates-and-backups/nightly-backup-restic/) |
| **[The same on every PC](same-on-every-pc/)** | [The same setup on every PC](same-on-every-pc/same-setup-on-every-pc/) · [Apply GNOME settings from a file](same-on-every-pc/dconf-apply-changes/) · [The same personal folder on every PC](same-on-every-pc/home-folder-on-every-pc/) · [The same Obsidian vault on every PC](same-on-every-pc/obsidian-vault-on-every-pc/) |

The page of each group says, for each one, whether it is code or a recipe, and what was and was not tested.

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

Each patch has the licence of the project it changes, which is MIT for both patches here. The notices are in the `LICENSE` file of those folders. The GNOME Shell extension in `edge-tabs-in-alt-tab` reuses code from GNOME Shell and is under GPL-2.0-or-later: the text is in [COPYING](desktop-and-fonts/edge-tabs-in-alt-tab/gnome-shell/COPYING). Everything else is under the MIT licence, in [LICENSE](LICENSE). Fonts, programs and icons of others are not included: get them from their makers.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
