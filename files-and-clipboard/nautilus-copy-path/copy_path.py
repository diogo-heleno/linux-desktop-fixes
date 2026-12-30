"""Files (Nautilus): right-click, "Copy path". If /etc/nautilus-copy-path.json exists, more lines give the same path as other
computers write it, for example Z:\\Projects\\a.docx on Windows. Undo: delete this file and close the windows of Files."""
import json
import os
import sys

import gi

gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GObject, Nautilus

CONFIG = os.environ.get("NAUTILUS_COPY_PATH_CONFIG", "/etc/nautilus-copy-path.json")


def read_config(path):
    """-> [(label, [(folder here, folder there)])]. Without a file, or with a bad one, only the plain path is offered."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return [(str(e["label"]), [(str(a).rstrip("/"), str(b)) for a, b in e["folders"].items()]) for e in data]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print(f"nautilus-copy-path: {path} not understood: {e}", file=sys.stderr)
        return []


def elsewhere(path, folders):
    """/mnt/z/Projects/a.docx with {"/mnt/z": "Z:\\\\"} -> Z:\\Projects\\a.docx, or None outside those folders."""
    for here, there in folders:
        if path == here or path.startswith(here + "/"):
            rest, windows = path[len(here):].strip("/"), "\\" in there
            separator = "\\" if windows else "/"
            if not rest:
                return there
            return there.rstrip(separator) + separator + (rest.replace("/", "\\") if windows else rest)
    return None


def lines(paths, config):
    """-> [(name, label, text)] for the menu; several files give one path per line."""
    if not paths:
        return []
    out = [("path", "Copy path", "\n".join(paths))]
    for n, (label, folders) in enumerate(config):
        others = [elsewhere(p, folders) for p in paths]
        if all(others):
            out.append((f"other{n}", label, "\n".join(others)))
    return out


class CopyPath(GObject.GObject, Nautilus.MenuProvider):
    def _menu(self, files, where):
        paths = [f.get_location().get_path() for f in files]
        if not all(paths):
            return []           # the bin, a phone: there is no path to copy
        items = []
        for name, label, text in lines(paths, read_config(CONFIG)):
            item = Nautilus.MenuItem(name=f"CopyPath::{where}_{name}", label=label)
            item.connect("activate", lambda _item, t: Gdk.Display.get_default().get_clipboard().set_content(
                Gdk.ContentProvider.new_for_value(t)), text)
            items.append(item)
        return items

    def get_file_items(self, *args):
        return self._menu(args[-1], "file")

    def get_background_items(self, *args):
        return self._menu([args[-1]], "folder")
