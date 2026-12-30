#!/usr/bin/env python3
"""Runs inside the container of the Dockerfile.

    check.py <layout> [plain]

Starts the window manager with the monitors of that layout, a panel at the
bottom, the pretend Windows (fake-rail-server.c) and the real client, and says
where the windows are and where the clicks land. With "plain" it starts
xfreerdp /multimon by itself, to show the problem. Licence: MIT."""
import glob
import os
import pathlib
import re
import subprocess
import sys
import threading
import time

# (width, height, x, y). The main monitor of the desktop comes first.
LAYOUTS = {
    "main-right": [(1920, 1080, 1920, 0), (1920, 1080, 0, 0)],
    "main-left": [(1920, 1080, 0, 0), (1920, 1080, 1920, 0)],
    "main-below": [(1920, 1080, 0, 1080), (1920, 1080, 0, 0)],
    "different-heights": [(1920, 1080, 1280, 0), (1280, 1024, 0, 56)],
    "three-main-right": [(1920, 1080, 3200, 0), (1280, 1080, 1920, 0), (1920, 1080, 0, 0)],
    "one": [(1920, 1080, 0, 0)],
}
PANEL = 48
HERE = pathlib.Path(__file__).resolve().parent
QUIET = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
layout = LAYOUTS[sys.argv[1]]
plain = "plain" in sys.argv[2:]
said, failures = [], 0


def sh(command):
    r = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
    return r.stdout + r.stderr


def wait(condition, seconds=8):
    end = time.monotonic() + seconds
    while not (value := condition()) and time.monotonic() < end:
        time.sleep(0.2)
    return value


def check(name, good, seen):
    global failures
    failures += not good
    print("ok  " if good else "FAIL", name, seen, flush=True)


def window(name):
    """(id, width, height, x, y, state) as the screen has it."""
    for line in sh("xwininfo -root -tree").splitlines():
        m = re.search(r"(0x\S+) .*?(\d+)x(\d+)\+\S+\s+\+(-?\d+)\+(-?\d+)", line)
        if m and f'"{name}": (' in line:
            return m[1], *map(int, m.groups()[1:]), sh(f"xprop -id {m[1]} _NET_WM_STATE").strip()
    return None


def on_a_monitor(w):
    _, width, height, left, top, _ = w
    return any(x <= left and y <= top and left + width <= x + mw and top + height <= y + mh for mw, mh, x, y in layout)


def tell(command):
    server.stdin.write(command + "\n")
    server.stdin.flush()
    time.sleep(3.5)


def click(name, case, where=None):
    """where: the place of the window; without it, the one the pretend Windows gave it."""
    w, before = window(name), len(said)
    where = where or tuple(map(int, [s for s in said if s.startswith(f"SHOWN {name} ")][-1].split()[2:]))
    if not w or not on_a_monitor(w):
        return check(case, False, f"off screen: {w and w[1:5]}")
    sh(f"xdotool mousemove {w[3] + w[1] // 2} {w[4] + w[2] // 2}; sleep .3; xdotool click 1")
    hit = wait(lambda: [s for s in said[before:] if s.startswith("CLICK")])
    check(case, w[3:5] == where and bool(hit) and hit[0].endswith(" " + name), f"window at {w[3:5]}, should be {where}, {hit}")


def panel_visible(case):
    w = window("Main")
    if not w:
        return check(case, False, None)
    covered = any(w[4] + w[2] > y + mh - PANEL and w[3] < x + mw and w[3] + w[1] > x for mw, mh, x, y in with_panel)
    check(case, "FULLSCREEN" not in w[5] and not covered, w[1:])


# The desktop
with open("/etc/hosts", "a") as hosts:
    hosts.write("127.0.0.1 fakewindows\n")
home, runtime = pathlib.Path("/tmp/home"), pathlib.Path("/tmp/runtime")
home.mkdir()
runtime.mkdir(mode=0o700)
os.environ.update(HOME=str(home), XDG_RUNTIME_DIR=str(runtime))
bus = subprocess.Popen(["dbus-daemon", "--session", "--print-address", "--nofork"], stdout=subprocess.PIPE, text=True)
os.environ["DBUS_SESSION_BUS_ADDRESS"] = bus.stdout.readline().strip()
virtual = [o for w, h, x, y in layout for o in ("--virtual-monitor", f"{w}x{h}")]
subprocess.Popen(["mutter", "--headless", *virtual], **QUIET)
auth = wait(lambda: glob.glob(str(runtime / ".mutter-Xwaylandauth*")), 20)
os.environ.update(DISPLAY=":0", XAUTHORITY=auth[0])
names = list(dict.fromkeys(re.findall(r"Monitor (\S+)", wait(lambda: sh("gdctl show")))))
sh("gdctl set " + " ".join(f"--logical-monitor {'' if i else '--primary'} --monitor {names[i]} --x {x} --y {y}"
                           for i, (w, h, x, y) in enumerate(layout)))
bottom = max(y + h for w, h, x, y in layout)
with_panel = [m for m in layout if m[3] + m[1] == bottom]
for w, h, x, y in with_panel:
    subprocess.Popen(["panel", str(x), str(w), str(bottom)])
wait(lambda: f", {bottom - PANEL}" in sh("xprop -root _NET_WORKAREA"))
before_start = sh("xrandr --listmonitors")

# The pretend Windows and the client
sh("cd /tmp && openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 30 -subj /CN=fakewindows")
server = subprocess.Popen(["fake-rail-server", "/tmp/cert.pem", "/tmp/key.pem", "user", "secret"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
threading.Thread(target=lambda: [said.append(line.strip()) for line in server.stdout], daemon=True).start()
wait(lambda: "LISTENING" in said)
client = os.environ.get("XFREERDP", "xfreerdp3")
start = [client, "/multimon"] if plain else [str(HERE.parent / "xfreerdp-remoteapp")]
log = open("/tmp/client.log", "w")
running = subprocess.Popen([*start, "/v:fakewindows", "/u:user", "/p:secret", "/cert:ignore", "/app:program:||test"],
                           stdout=log, stderr=log)
if not wait(lambda: "READY" in said, 25):
    print(pathlib.Path("/tmp/client.log").read_text()[-2000:])
    sys.exit("the client did not connect")
print(sys.argv[1], [s for s in said if s.startswith("MONITOR")])

# The main window
tell("full")
panel_visible("window as big as the monitor leaves the panel in sight")
tell("max")
panel_visible("maximized window leaves the panel in sight")
tell("normal")
w = window("Main")
check("window goes back to its size", w and w[1:3] == (900, 600), w and w[1:])
click("Main", "click on the main window")

# A menu and a dialog on each monitor Windows knows of
for i in range(len([s for s in said if s.startswith("MONITOR")])):
    tell(f"menu {i}")
    click("Menu", f"click on a menu on monitor {i}")
    tell(f"dialog {i}")
    click("Dialog", f"click on a dialog on monitor {i}")
for i, (mw, mh, x, y) in enumerate(layout):
    sh(f"wmctrl -r Dialog -e 0,{x + 300},{y + 300},-1,-1")
    time.sleep(2)
    click("Dialog", f"click on a dialog moved to monitor {i}", (x + 300, y + 300))
check("monitors as they were", sh("xrandr --listmonitors") == before_start, "")
running.terminate()
check("the client ends", wait(lambda: running.poll() is not None, 10), running.poll())
print("all good" if not failures else f"{failures} failed")
sys.stdout.flush()
os._exit(bool(failures))
