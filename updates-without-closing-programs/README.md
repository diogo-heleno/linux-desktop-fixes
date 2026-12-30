# Daily updates that never close or break an open program

**State: a recipe. Our own PCs update this way every day, with a program of ours that is not here because it is tied to our list of programs.**

## Problem

Swap the files of a program while it is open, and it may break: Firefox asks for a restart, LibreOffice may lose its way. So people put updates off for ever.

## The rule

| Kind of program | What to do |
|---|---|
| the system, and what nobody has open | update every day |
| breaks when swapped open (Firefox, LibreOffice, WezTerm, Obsidian, Zoom) | wait until it is closed, or for the next start of the PC |
| stands it (Signal, Spotify) | wait for 3 days at most |
| made for it (Edge, Chrome) | update open; the new version counts after the next start of the program |

Never restart the PC, never close a program. Take a [snapshot](../timeshift-on-a-small-disk/) before.

## How to do it with what Ubuntu has

`unattended-upgrades` does most of it. [`update-now.conf`](update-now.conf) shows the two settings that matter: which repositories it may update (by default only Ubuntu's security ones) and which programs wait today. Write the second list again before each run, from what is open:

    ls -l /proc/[0-9]*/exe 2>/dev/null | grep -q /usr/lib/firefox/ && echo "Firefox is open"

    sudo env APT_CONFIG=/path/to/update-now.conf unattended-upgrade -v

**At the next start.** Download what is waiting with `sudo apt-get install --download-only --only-upgrade firefox`. A service that runs before the login screen (`Before=display-manager.service`, with `TimeoutStartSec=180`) installs it with `--no-download`. Nothing is open at that moment and it takes seconds. The login screen comes even if it fails.

**Programs without a repository** (a `.deb` from GitHub): the answer of `https://api.github.com/repos/<owner>/<project>/releases/latest` has the version, the address and, for newer files, the SHA-256 in `digest`. Compare the version with `dpkg --compare-versions`, check the sum, and check with `dpkg-deb -f file.deb Package` that it is the package you expect.

## Traps

- `apt-get update` ends well even if a repository fails. With `-o APT::Update::Error-Mode=any` it does not. Otherwise "nothing new" may only mean "could not look".
- A PC that is switched off during an update: run `dpkg --configure -a` before the next one.
- **Two programs that write in the system at the same time.** Use one lock (`flock`) for the updates and for every other tool that changes the PC.
- The installers of Edge, Chrome and others add their own repository, and you get it twice. For Edge and Chrome, write `repo_add_once="false"` in `/etc/default/microsoft-edge` or `/etc/default/google-chrome` **before** you install them.

## How to undo

Nothing here changes the PC by itself. Take out the timer and the service that you made.

## Tested

In a virtual machine: 150 packages updated with a session open. On our own PCs: every day since the end of December 2026.

## Not tested

- The commands here one by one, outside our program.
- Several people using the same PC at the same time.
