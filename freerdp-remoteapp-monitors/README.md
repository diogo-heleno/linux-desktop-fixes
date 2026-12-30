# FreeRDP RemoteApp on several monitors: windows out of place, clicks that miss, panel covered

**State: tested with the real client and a pretend Windows, in a container. The same method, in another program of ours, also works on a real PC. The program as it is here is NOT yet tested on a real desktop.**

This is for `xfreerdp3` (the X11 client of [FreeRDP](https://github.com/FreeRDP/FreeRDP)) when it shows single Windows programs as windows of your desktop, with `/app`. It is not a patch: it is a small program that starts `xfreerdp3` with the right options.

## Problem

1. With `/multimon`, when the main monitor is not the one in the top left corner, windows open in the wrong place or off the screen, and clicks land one monitor away.
2. A window maximized with its own button goes to full screen and covers the panel. This happens with one monitor too.

## Cause

**Place and clicks.** Windows counts window positions from its main monitor. FreeRDP draws the windows as if those positions counted from the top left corner of the whole desktop. The two agree only when the main monitor is the one in that corner. The sum that is missing is `MonitorLocalShiftX` and `MonitorLocalShiftY`: in 3.33.1 and 3.35.1 the X11 client uses them only for a whole desktop in full screen.

Windows takes the first monitor in `/monitors` as its main one. So this program lists first the monitor in the top left corner. If there is none exactly there, as with two monitors of different heights, it describes the whole desktop as one monitor while the client starts, and then removes that description.

**Panel.** Windows makes the window as big as the monitor. The window manager sees a window that fills the monitor and turns it into a full screen one. The program looks at the windows twice a second and takes them out of full screen. If a window goes back to full screen more than three times in 30 seconds, it is left alone.

## Upstream

- [Issue 11403](https://github.com/FreeRDP/FreeRDP/issues/11403) describes the first problem. It was closed for lack of activity, not because it was fixed.
- [Pull request 12598](https://github.com/FreeRDP/FreeRDP/pull/12598) is a fix in FreeRDP itself. It is still open: the first version put the windows in place but broke the mouse on three monitors, and the discussion there explains why. When it is merged, use FreeRDP by itself instead of this.
- [Pull request 13147](https://github.com/FreeRDP/FreeRDP/pull/13147), already in the versions above, handles a similar panel problem on Cinnamon. In our test with the window manager of GNOME the window still covered the panel.

We have not reported anything there yet.

## Try it by hand first

If the windows are out of place and you do not mind the panel, you need nothing from here. See the monitors:

    xfreerdp3 /list:monitor

Then list first the one at `+0+0`, and after it the others. If that is number 1:

    xfreerdp3 /multimon /monitors:1,0 /v:server /u:user "/app:program:||notepad"

Making the top left monitor the main one in the settings of your desktop also works.

## How to apply

You need Python 3, `xfreerdp3` and `xrandr` (package `x11-xserver-utils` on Ubuntu and Debian). Copy the program to a folder in your `PATH`:

    install -D -m 755 xfreerdp-remoteapp ~/.local/bin/xfreerdp-remoteapp

Then use it in place of `xfreerdp3`, with the same options and without `/multimon` or `/monitors`:

    xfreerdp-remoteapp /v:server /u:user "/app:program:||notepad"

- `--print` shows the command and starts nothing.
- `--keep-fullscreen` leaves full screen windows alone. Use it for slide shows and videos.
- `XFREERDP=/path/to/xfreerdp` uses another client.

## How to undo

    rm ~/.local/bin/xfreerdp-remoteapp

It changes no settings. If it was killed while starting, a monitor called `xfreerdp-remoteapp` may be left behind. The next start removes it, or you can:

    xrandr --delmonitor xfreerdp-remoteapp

## What to expect

- Windows believes that the top left monitor is the main one, so programs may open there.
- All the monitors are used. A `/monitors` of your own is ignored.
- The monitors are read at the start. After plugging or unplugging one, close the programs and open them again.
- With no monitor in the top left corner, Windows sees one big monitor. A window that maximizes itself may cross from one monitor to the next.

## Tested

With the `xfreerdp3` 3.33.1 and the `mutter` 50.1 of Ubuntu 26.04, under Xwayland, in a container with monitors that do not exist and a pretend Windows that says where each click landed:

| Monitors | `xfreerdp3 /multimon` | With this program |
|---|---|---|
| two, main one on the right | 10 of 12 checks fail | all 12 pass |
| three, main one on the right | 13 of 15 fail | all 15 pass |
| two, main one below | 10 of 12 fail | all 12 pass |
| two of different heights, main one on the right | 7 of 12 fail | all 10 pass |
| two, main one on the left | 4 of 12 fail (the panel) | all 12 pass |
| one | 4 of 9 fail (the panel) | all 9 pass |

With two monitors of different heights there are fewer checks, because Windows then sees one monitor.

FreeRDP 3.35.1, built from source, passes the same checks with this program. Without it we ran the first two layouts and the last one, and they fail in the same way.

The checks are the panel with a big and with a maximized window, and clicks on windows, menus and dialogs on every monitor, also after moving them.

On a real PC with two monitors, the main one on the right, and a real Windows 11: giving the monitors in this order by hand put the windows in place and the clicks landed. Another program of ours, which starts `xfreerdp3` and takes windows out of full screen in the same way, is in use on that PC: there a maximized window leaves the panel in sight.

## Not tested

- This program, as it is here, on a real desktop.
- KDE, Cinnamon, Xfce and other window managers, and a session that is X11 and not Wayland.
- Scaling, rotated monitors, and gaps between monitors.
- `/dynamic-resolution`. FreeRDP then reads the monitors again when they change, which may undo the first part.
- `.rdp` files, a gateway, and versions other than the two above.

## The test

It needs Docker, and no Windows. You can use it to try a fix for FreeRDP itself.

    docker build -t freerdp-remoteapp-test test
    docker run --rm --network none --shm-size 512m -v "$PWD":/fix:ro freerdp-remoteapp-test \
      python3 /fix/test/check.py main-right

Add `plain` at the end to run `xfreerdp3 /multimon` by itself and see the problem. The other layouts are `main-left`, `main-below`, `different-heights`, `three-main-right` and `one`.
