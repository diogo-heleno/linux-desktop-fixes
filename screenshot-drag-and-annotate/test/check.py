#!/usr/bin/python3
"""Inside the container: the installed extension on a real GNOME Shell, driven by key presses and a mouse that does not exist."""
import glob
import json
import os
import subprocess
import sys
import time

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib

UUID = "snip-and-annotate@linux-desktop-fixes"
SUPER, SHIFT, ESC, S, PRINT = 0xffeb, 0xffe1, 0xff1b, ord("s"), 0xff61
failures = []
bus = None


def ev(js):
    ok, r = bus.call_sync("org.gnome.Shell", "/org/gnome/Shell", "org.gnome.Shell", "Eval", GLib.Variant("(s)", (js,)),
                          None, 0, 10000, None).unpack()
    if not ok:
        raise RuntimeError(f"Eval: {r}\n{js}")
    return json.loads(r) if r else None


def wait(condition, what, seconds=20):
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


def move(x, y):
    def there():        # the very first move of a mouse just made only counts in one direction: asked again until it is there
        ev(f"_mouse.notify_absolute_motion(imports.gi.GLib.get_monotonic_time(), {x}, {y}); 1")
        time.sleep(0.1)
        return ev("global.get_pointer().slice(0, 2)") == [x, y]
    wait(there, f"the mouse at {x}, {y}")


def button(down):
    ev(f"_mouse.notify_button(imports.gi.GLib.get_monotonic_time(), 1, imports.gi.Clutter.ButtonState."
       f"{'PRESSED' if down else 'RELEASED'}); 1")
    time.sleep(0.15)


def drag(a, b):
    move(*a)
    button(True)
    for i in range(1, 6):
        move(a[0] + (b[0] - a[0]) * i // 5, a[1] + (b[1] - a[1]) * i // 5)
    button(False)


def on_screen():
    return ev("Main.screenshotUI.visible")


def pictures():
    return glob.glob(os.path.expanduser("~/**/*.png"), recursive=True)


def snip():
    tap(S, SUPER, SHIFT)
    wait(on_screen, "the capture on screen")
    time.sleep(1)


def scenario():
    state = ev(f"(e => e && [e.state, String(e.error)])(Main.extensionManager.lookup('{UUID}'))")
    check("the extension is on", state and state[0] == 1, state)

    snip()
    check("Super+Shift+S opens the capture with nothing selected", ev("Main.screenshotUI._areaSelector._startX") == -200)
    drag((500, 400), (502, 401))
    check("a click, or a hand that shook, takes nothing", on_screen() and not pictures(), pictures())
    drag((400, 300), (720, 500))
    made = wait(pictures, "a picture")
    wait(lambda: not on_screen(), "the capture gone")
    size = GdkPixbuf.Pixbuf.new_from_file(made[0])
    check("drag and let go takes that piece", abs(size.get_width() - 320) <= 4 and abs(size.get_height() - 200) <= 4,
          (size.get_width(), size.get_height()))
    kinds = ev("global.display.get_selection().get_mimetypes(imports.gi.Meta.SelectionType.SELECTION_CLIPBOARD)")
    check("the picture is copied", "image/png" in kinds, kinds)

    notices = ("Main.messageTray.getSources().flatMap(s => s.notifications).filter(n => n.body?.includes('arrows'))")
    buttons = ev(f"{notices}.map(n => n.actions.map(a => a.label))")
    check("one notice, with our button", len(buttons) == 1 and buttons[0].count("Arrows and text") == 1, buttons)
    ev(f"{notices}[0].activate(); 1")
    asked = wait(lambda: os.path.exists("/tmp/satty-asked") and open("/tmp/satty-asked").read().splitlines(), "the editor")
    check("a click on the notice opens the picture in the editor",
          asked == ["--filename", made[0], "--output-filename", made[0][:-4] + " annotated.png"], asked)

    snip()
    tap(ESC)
    check("Esc leaves without a picture", not on_screen() and len(pictures()) == 1, pictures())
    tap(PRINT)
    time.sleep(1)
    check("PrtScn is GNOME's own, with an area already selected", on_screen()
          and ev("Main.screenshotUI._areaSelector._startX") != -200)
    tap(ESC)

    ev(f"Main.extensionManager.disableExtension('{UUID}'); 1")
    time.sleep(1)
    tap(S, SUPER, SHIFT)
    time.sleep(1)
    check("switched off, the key does nothing", not on_screen())
    with open("/out/shell.log") as f:
        ours = [b[:300] for b in f.read().split("JS ERROR")[1:] if "snip-and-annotate" in b[:1500]]
    check("no error of ours in the shell log", not ours, ours[:3])


def main():
    global bus
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    for k, v in [("enabled-extensions", f"['{UUID}']"), ("welcome-dialog-last-shown-version", "'99'")]:
        subprocess.run(["gsettings", "set", "org.gnome.shell", k, v], check=True)
    with open("/out/shell.log", "w") as log:
        shell = subprocess.Popen(["gnome-shell", "--headless", "--no-x11", "--unsafe-mode", "--virtual-monitor",
                                  "1920x1080"], stdout=log, stderr=subprocess.STDOUT)
    try:
        wait(lambda: ev("!Main.layoutManager._startingUp"), "gnome-shell", 60)
        ev("Main.overview.hide(); const C = imports.gi.Clutter, seat = C.get_default_backend().get_default_seat();"
           "globalThis._kb = seat.create_virtual_device(C.InputDeviceType.KEYBOARD_DEVICE);"
           "globalThis._mouse = seat.create_virtual_device(C.InputDeviceType.POINTER_DEVICE); 1")
        time.sleep(2)
        tap(SHIFT)              # the first keys of a device just made can be lost
        scenario()
    finally:
        shell.terminate()
    print(f"{len(failures)} FAILURES: {failures}" if failures else "TEST: all good")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
