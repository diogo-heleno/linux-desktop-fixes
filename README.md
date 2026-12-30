# linux-desktop-fixes

Small fixes for problems we met on Linux desktops, shared in case they help someone else. Each folder has one fix: a patch or a small program, and a README with the cause, how to apply it, how to undo it, and what was and was not tested.

| Fix | Made for | State | Upstream |
|---|---|---|---|
| [nouveau: fan at full speed on GF108 cards](nouveau-gf108-fan-speed/) | Linux 7.0 (Ubuntu 7.0.0-56), GeForce GT 730 | Tested in user space and in a virtual machine. **NOT yet tested on the real card.** | Not submitted yet |
| [Clipboard Indicator: copied images stored as text or GIF](clipboard-indicator-image-types/) | Clipboard Indicator 74, Ubuntu 26.04 | In daily use on our own PCs | Not submitted yet; [reported by someone else](https://github.com/Tudmotu/gnome-shell-extension-clipboard-indicator/issues/676) |
| [FreeRDP: RemoteApp windows out of place with several monitors, panel covered](freerdp-remoteapp-monitors/) | xfreerdp3 3.33.1 and 3.35.1, GNOME on Ubuntu 26.04 | Tested with the real client and a pretend Windows. **The program is NOT yet tested on a real desktop.** | [Fix under discussion](https://github.com/FreeRDP/FreeRDP/pull/12598), by someone else |

The aim is for each fix to end up in the original project, and to be removed from here once it does.

## Before you use one

Read the README of the fix first, above all the part about what was not tested. Everything here comes as it is, with no warranty and no promise of support.

## How this was made

The code and the texts were written with Claude, an AI model made by Anthropic, at the request of the owner of this repository, who uses the fixes. Read the patches as you would read any code from a stranger.

## Licences

Each patch has the licence of the project it changes, which is MIT for both patches here. The notices are in the `LICENSE` file of each folder. Everything else is also under the MIT licence, in [LICENSE](LICENSE).

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
