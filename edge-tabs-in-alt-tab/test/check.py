#!/usr/bin/python3
"""Inside the container: the installed fix on a real GNOME Shell with a real Edge, driven by key presses.
"Load unpacked" is done by writing what it writes in the profile, with the Edge closed: the click itself is not tested."""
import base64
import hashlib
import http.server
import json
import os
import struct
import subprocess
import sys
import threading
import time
import zlib

from gi.repository import Gio, GLib

HERE = os.path.dirname(os.path.abspath(__file__))
EXTENSION = "/usr/local/share/edge-tabs-alt-tab/extension"
UUID = "edge-tabs-alt-tab@linux-desktop-fixes"
PROFILE = os.path.expanduser("~/.config/microsoft-edge")
ALT, TAB, CTRL, SUPER, ESC = 0xffe9, 0xff09, 0xffe3, 0xffeb, 0xff1b
COLOURS = {"Alpha": (220, 40, 40), "Bravo": (40, 160, 60), "Charlie": (40, 90, 220), "Delta": (240, 160, 0),
           "Echo": (150, 60, 200), "Foxtrot": (0, 160, 170), "Hotel": (120, 80, 40), "login": (90, 90, 90),
           "Secret": (0, 0, 0)}
CAPTURES = []           # one entry per photograph the Edge extension asked for: the type of the window
# put in front of the installed copy of the Edge script, so that the test can count what it photographs
COUNTER = """const take_ = chrome.tabs.captureVisibleTab.bind(chrome.tabs);
chrome.tabs.captureVisibleTab = async (w, o) => {
    const win = await chrome.windows.get(w);
    fetch('http://127.0.0.1:8765/capture/' + win.type).catch(() => {});
    return take_(w, o);
};
"""
POPUP = ("Main.uiGroup.get_children().find(c => ['EdgeTabsSwitcher','AppSwitcherPopup','WindowSwitcherPopup']"
         ".includes(c.constructor.name))")
failures = []
bus = None


def png(colour):
    """32x32: the colour with a white rim, so that it shows on a page of the same colour."""
    white = bytes((255, 255, 255))
    margin = b"\0" + white * 32
    line = b"\0" + white * 4 + bytes(colour) * 24 + white * 4

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 32, 32, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(margin * 4 + line * 24 + margin * 4)) + chunk(b"IEND", b""))


class Pages(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/capture/"):
            CAPTURES.append(self.path.rsplit("/", 1)[1])
            self.send_response(204)
            self.end_headers()
            return
        kind, name = self.path.strip("/").split("/", 1) if self.path.count("/") > 1 else ("", "")
        if name not in COLOURS:
            self.send_error(404)
            return
        if kind == "i":
            body, mime = png(COLOURS[name]), "image/png"
        else:
            body = (f"<!doctype html><title>{name}</title><link rel=icon href=/i/{name}>"
                    f"<body style='margin:0;height:100vh;background:rgb{COLOURS[name]}'><h1>{name}</h1>").encode()
            mime = "text/html"
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def url(name):
    return f"http://127.0.0.1:8765/p/{name}"


def ev(js):
    ok, r = bus.call_sync("org.gnome.Shell", "/org/gnome/Shell", "org.gnome.Shell", "Eval", GLib.Variant("(s)", (js,)),
                          None, 0, 10000, None).unpack()
    if not ok:
        raise RuntimeError(f"Eval: {r}\n{js}")
    return json.loads(r) if r else None


def wait(condition, what, seconds=30):
    end = time.time() + seconds
    while True:
        try:
            value = condition()
        except (GLib.Error, RuntimeError):
            value = None
        if value:
            return value
        if time.time() > end:
            raise TimeoutError(what)
        time.sleep(0.2)


def check(name, condition, seen=""):
    print(("ok     " if condition else "FAIL   ") + name + ("" if condition else f"  -> {seen}"), flush=True)
    if not condition:
        failures.append(name)


def key(code, down):
    ev(f"_kb.notify_keyval(imports.gi.GLib.get_monotonic_time(), {code}, imports.gi.Clutter.KeyState."
       f"{'PRESSED' if down else 'RELEASED'}); 1")
    time.sleep(0.05)


def tap(code, *held):
    for m in held:
        key(m, True)
    key(code, True)
    key(code, False)
    for m in reversed(held):
        key(m, False)
    time.sleep(0.6)


def open_switcher(modifier=ALT):
    """Holds the modifier and presses Tab once; returns (class of the switcher, its entries)."""
    key(modifier, True)
    key(TAB, True)
    key(TAB, False)
    end = time.time() + 4
    time.sleep(0.5)
    while not ev(f"!!{POPUP}") and time.time() < end:
        time.sleep(0.2)
    return ev(f"""(() => {{ const p = {POPUP}; if (!p) return [null, []];
        return [p.constructor.name, p.constructor.name !== 'EdgeTabsSwitcher' ? [] :
            p._items.map(e => e.window ? ['window', e.window.get_title()] : ['tab', e.tab.title])]; }})()""")


def close_switcher(modifier=ALT):
    tap(ESC)
    key(modifier, False)
    time.sleep(0.4)


def switcher():
    result = open_switcher()
    close_switcher()
    return result


def choose(title):
    kind, entries = open_switcher()
    i = next(i for i, (t, n) in enumerate(entries) if t == "tab" and n == title)
    for _ in range((i - ev(f"{POPUP}._selectedIndex")) % len(entries)):
        tap(TAB)
    key(ALT, False)
    time.sleep(1.5)


def focus():
    return ev("global.display.focus_window?.get_title() ?? ''")


WINDOWS = "global.display.get_tab_list(imports.gi.Meta.TabList.NORMAL_ALL, null)"


def edge(*args):
    with open("/out/edge.log", "a") as log:
        return subprocess.Popen(["microsoft-edge-stable", "--ozone-platform=wayland", "--no-sandbox", "--no-first-run",
                                 "--disable-gpu", "--password-store=basic", *args], stdout=log,
                                stderr=subprocess.STDOUT, env={**os.environ, "WAYLAND_DISPLAY": "wayland-0"})


def edge_running():
    return subprocess.run(["pgrep", "-x", "msedge"], capture_output=True, check=False).returncode == 0


def close_edge():
    """By its windows, as a person does."""
    ev(f"{WINDOWS}.filter(w => w.get_wm_class() === 'microsoft-edge').forEach(w => w.delete(global.get_current_time())); 1")
    wait(lambda: not edge_running(), "Edge closed")
    time.sleep(2)


def load_unpacked():
    with open(f"{EXTENSION}/background.js") as f:
        script = f.read()
    with open(f"{EXTENSION}/background.js", "w") as f:
        f.write(COUNTER + script)
    with open(f"{EXTENSION}/manifest.json") as f:
        manifest = json.load(f)
    digest = hashlib.sha256(base64.b64decode(manifest["key"])).hexdigest()[:32]
    ident = "".join(chr(ord("a") + int(c, 16)) for c in digest)
    preferences = f"{PROFILE}/Default/Preferences"
    with open(preferences) as f:
        data = json.load(f)
    granted = {"api": manifest["permissions"], "manifest_permissions": [],
               "explicit_host": manifest.get("host_permissions", []), "scriptable_host": []}
    extensions = data.setdefault("extensions", {})
    extensions.setdefault("ui", {})["developer_mode"] = True
    extensions.setdefault("settings", {})[ident] = {
        "location": 4, "path": EXTENSION, "state": 1, "disable_reasons": [], "creation_flags": 38,
        "from_webstore": False, "active_permissions": granted, "granted_permissions": granted}
    with open(preferences, "w") as f:
        json.dump(data, f)


def screenshot():
    open_switcher()
    time.sleep(2)           # the pictures are opened one at a time after the switcher is up
    bus.call_sync("org.gnome.Shell.Screenshot", "/org/gnome/Shell/Screenshot", "org.gnome.Shell.Screenshot",
                  "Screenshot", GLib.Variant("(bbs)", (False, False, "/out/screenshot.png")), None, 0, 20000, None)
    close_switcher()


TABS = f"[...Main.extensionManager.lookup('{UUID}').stateObj._profiles.values()].flatMap(p => p.tabs)"


def pictures():
    """What the GNOME half holds: title -> colour of the picture (a point low in the page), or None."""
    found = {}
    for title, colour in ev(f"""(() => {TABS}.map(t => {{ if (!t.photo) return [t.title, null];
            const {{GLib, Gio, GdkPixbuf}} = imports.gi;      // opened here only to look at its colour
            const f = GdkPixbuf.Pixbuf.new_from_stream(Gio.MemoryInputStream.new_from_bytes(
                new GLib.Bytes(GLib.base64_decode(t.photo.preview))), null);
            const i = Math.floor(f.height * 0.75) * f.rowstride + Math.floor(f.width / 2) * f.n_channels;
            return [t.title, Array.from(f.get_pixels().slice(i, i + 3))]; }}))()"""):
        found[title] = colour or found.get(title)
    return found


def of(name, seen):
    colour = seen.get(name)
    return colour is not None and all(abs(a - b) < 40 for a, b in zip(colour, COLOURS[name]))


def opened():
    """How many pictures the GNOME half has turned into pixels."""
    return ev(f"{TABS}.filter(t => t.photo?.pixbuf).length")


def drawn():
    """How many pictures of tabs the switcher on screen draws (the windows draw live copies, not these)."""
    key(ALT, True)
    tap(TAB)
    time.sleep(3)           # they are opened after the switcher is up
    n = ev(f"""(() => {{ let n = 0; const walk = a => {{ if (a.gicon instanceof imports.gi.St.ImageContent) n++;
        a.get_children().forEach(walk); }}; walk({POPUP}); return n; }})()""")
    close_switcher()
    return n


def setting(name, value):
    subprocess.run(["gsettings", "--schemadir", f"/usr/share/gnome-shell/extensions/{UUID}/schemas", "set",
                    "org.gnome.shell.extensions.edge-tabs-alt-tab", name, value], check=True)


def captures(seconds):
    """Photographs the Edge takes while two tabs are used in turn for a while."""
    del CAPTURES[:]
    end = time.time() + seconds
    while time.time() < end:
        tap(ord("1"), CTRL)
        time.sleep(1.5)
        tap(ord("2"), CTRL)
        time.sleep(1.5)
    return list(CAPTURES)


def on_disk(data):
    """Files that hold a piece of this picture, as text or as bytes, wherever a program of this user could have written."""
    pieces = [data[400:480].encode(), base64.b64decode(data)[300:348]]
    found = []
    for root in ("/home/tester", "/tmp", "/run/user/1000", "/out"):
        for folder, _, files in os.walk(root):
            for f in files:
                try:
                    with open(os.path.join(folder, f), "rb") as fh:
                        everything = fh.read()
                except OSError:
                    continue
                if any(p in everything for p in pieces):
                    found.append(os.path.join(folder, f))
    return found


def focus_edge():
    ev(f"Main.activateWindow({WINDOWS}.find(w => w.get_wm_class() === 'microsoft-edge')); 1")
    time.sleep(1)


def previews():
    """With one normal Edge window: what gets a picture, what does not, and when it goes."""
    focus_edge()
    for name in ("Echo", "Foxtrot"):
        edge(url(name))
        time.sleep(4)
    seen = pictures()
    check("pictures: a tab seen has the picture of its own page", of("Echo", seen), seen)
    check("pictures: the switcher draws them", drawn() >= 2)
    data = ev(f"{TABS}.find(t => t.photo).photo.preview")
    written = on_disk(data)
    check("pictures: none is written to disk", not written, written)
    check("pictures: the counter of the test sees them taken", len(captures(6)) > 0)

    edge(f"--app={url('Hotel')}")
    time.sleep(3)
    del CAPTURES[:]
    time.sleep(12)
    check("pictures: a web app in its own window is never photographed", focus().startswith("Hotel") and not CAPTURES,
          (focus(), CAPTURES))
    ev("global.display.focus_window.delete(global.get_current_time()); 1")
    time.sleep(2)
    focus_edge()

    before = sum(1 for v in pictures().values() if v)
    ev("Main.sessionMode.pushMode('unlock-dialog'); 1")
    time.sleep(3)
    del CAPTURES[:]
    time.sleep(12)
    check("pictures: behind the lock screen none is taken", not CAPTURES, CAPTURES)
    ev("Main.sessionMode.popMode('unlock-dialog'); 1")
    time.sleep(3)
    seen = pictures()
    check("pictures: and after it the ones kept are still there", before and sum(1 for v in seen.values() if v) >= before, seen)
    focus_edge()

    edge("http://localhost:8765/p/Hotel")       # a site before it is on the user's list
    time.sleep(4)
    edge(url("login"))                          # a sign-in page: on the list that comes with the program
    time.sleep(4)
    edge(url("Echo"))
    time.sleep(4)
    seen = pictures()
    check("pictures: a sign-in page keeps its icon", "login" in seen and seen["login"] is None, seen)
    check("pictures: a site is photographed while not listed", of("Hotel", seen), seen)
    with open(os.path.expanduser("~/.config/edge-tabs-alt-tab/no-photo.txt"), "a") as f:
        f.write("localhost    # added by the test\n")
    time.sleep(3)
    seen = pictures()
    check("pictures: once listed, the one it had goes at once", "Hotel" in seen and seen["Hotel"] is None, seen)

    setting("previews", "false")
    time.sleep(3)
    seen, taken = pictures(), captures(9)
    check("pictures: switched off, icons only and none taken", seen and not any(seen.values()) and not taken, (seen, taken))
    setting("previews", "true")
    time.sleep(3)
    check("pictures: on again, they are taken again", len(captures(6)) > 0 and any(pictures().values()), pictures())


def scenario():
    subprocess.Popen(["python3", f"{HERE}/window.py", "org.example.Notes", "Notes"])
    wait(lambda: focus() == "Notes", "the other window")
    time.sleep(3)
    for _ in range(3):          # on a headless GNOME the very first switcher of a session sometimes does not come up
        kind, _entries = switcher()
        if kind:
            break
    check("no Edge: GNOME's own Alt+Tab", kind == "AppSwitcherPopup", kind)

    edge("about:blank")         # makes the profile
    wait(edge_running, "Edge")
    time.sleep(8)
    close_edge()
    load_unpacked()
    ev("Main.activateWindow(" + WINDOWS + ".find(w => w.get_title() === 'Notes')); 1")
    edge(url("Alpha"), url("Bravo"), url("Charlie"), url("Delta"))
    wait(lambda: focus().startswith(("Alpha", "Delta")), "Edge window", 60)
    time.sleep(5)
    for n in "1234":
        tap(ord(n), CTRL)
    tap(ord("1"), CTRL)
    tap(ord("2"), CTRL)
    time.sleep(2)

    check("pictures: none is opened before the switcher shows it", opened() == 0, opened())
    kind, entries = switcher()
    screenshot()
    tabs = [n for t, n in entries if t == "tab"]
    check("our switcher", kind == "EdgeTabsSwitcher", (kind, entries))
    check("tabs behind, by last use, without the one on screen", tabs == ["Alpha", "Delta", "Charlie"], entries)
    check("the previous window is second", entries[1:2] == [["window", "Notes"]], entries)
    tap(TAB, ALT)
    check("quick Alt+Tab goes to the previous window", focus() == "Notes", focus())
    ev(f"{WINDOWS}.find(w => w.get_title().startsWith('Bravo')).minimize(); 1")
    time.sleep(1)
    choose("Charlie")
    check("a chosen tab comes to the front, from a minimised window", focus().startswith("Charlie"), focus())

    edge("--inprivate", url("Secret"), url("Delta"))
    wait(lambda: focus().startswith(("Secret", "Delta")), "InPrivate")
    time.sleep(3)
    tap(ord("2"), CTRL)
    tap(ord("1"), CTRL)
    time.sleep(2)
    _kind, entries = switcher()
    check("InPrivate tabs never appear", ["tab", "Secret"] not in entries, entries)

    key(SUPER, True)
    key(TAB, True)
    key(TAB, False)
    time.sleep(1)
    kind = ev(f"{POPUP}?.constructor.name ?? null")
    close_switcher(SUPER)
    check("Super+Tab stays GNOME's", kind == "AppSwitcherPopup", kind)

    ev(f"{WINDOWS}.filter(w => w.get_title().startsWith('Secret')).forEach(w => w.delete(global.get_current_time())); 1")
    time.sleep(2)
    previews()

    ev(f"Main.extensionManager.disableExtension('{UUID}'); 1")
    time.sleep(1)
    kind, _entries = switcher()
    check("switched off: GNOME's own", kind == "AppSwitcherPopup", kind)
    focus_edge()
    taken = captures(9)
    check("switched off: the Edge takes no pictures", not taken, taken)
    ev(f"Main.extensionManager.enableExtension('{UUID}'); 1")
    time.sleep(2)
    seen = pictures()
    check("switched off: the pictures kept are gone", seen and not any(seen.values()), seen)
    kind, _entries = switcher()
    check("on again: the tabs come back", kind == "EdgeTabsSwitcher", kind)

    close_edge()
    kind, _entries = switcher()
    check("Edge closed: GNOME's own", kind in ("AppSwitcherPopup", None), kind)
    with open("/out/shell.log") as f:
        log = f.read()
    ours = [b[:300] for b in log.split("JS ERROR")[1:] if "edge-tabs-alt-tab" in b[:1500]]
    check("no error of ours in the shell log", not ours, ours[:3])


def main():
    global bus
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), Pages)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for k, v in [("enabled-extensions", f"['{UUID}']"), ("welcome-dialog-last-shown-version", "'99'")]:
        subprocess.run(["gsettings", "set", "org.gnome.shell", k, v], check=True)
    with open("/out/shell.log", "w") as log:
        shell = subprocess.Popen(["gnome-shell", "--headless", "--no-x11", "--unsafe-mode", "--virtual-monitor",
                                  "1920x1080"], stdout=log, stderr=subprocess.STDOUT)
    try:
        wait(lambda: ev("!Main.layoutManager._startingUp"), "gnome-shell", 60)
        ev("Main.overview.hide(); globalThis._kb = imports.gi.Clutter.get_default_backend().get_default_seat()"
           ".create_virtual_device(imports.gi.Clutter.InputDeviceType.KEYBOARD_DEVICE); 1")
        time.sleep(2)
        scenario()
    finally:
        shell.terminate()
    print(f"{len(failures)} FAILURES: {failures}" if failures else "TEST: all good")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
