#!/usr/bin/env python3
"""python3 test/test_copy_path.py: the paths and the menu, with stand-ins for the pieces of Nautilus."""
import importlib.util
import json  # noqa: F401 (loaded before sys.modules is patched below, or its C half breaks)
import pathlib
import sys
import tempfile
import types
import unittest
import unittest.mock

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True


class MenuItem:
    def __init__(self, **k):
        self.k = k

    def connect(self, *a):
        self.connected = a


class File:
    def __init__(self, path):
        self.path = path

    def get_location(self):
        return types.SimpleNamespace(get_path=lambda: self.path)


def load():
    gi, repository = types.ModuleType("gi"), types.ModuleType("gi.repository")
    gi.require_version = lambda *a: None
    repository.Gdk = types.SimpleNamespace()
    repository.GObject = types.SimpleNamespace(GObject=type("GObject", (), {}))
    repository.Nautilus = types.SimpleNamespace(MenuItem=MenuItem, MenuProvider=type("MenuProvider", (), {}))
    gi.repository = repository
    spec = importlib.util.spec_from_file_location("copy_path", HERE / "copy_path.py")
    module = importlib.util.module_from_spec(spec)
    with unittest.mock.patch.dict(sys.modules, {"gi": gi, "gi.repository": repository}):
        spec.loader.exec_module(module)
    return module


M = load()
EXAMPLE = M.read_config(HERE / "example.json")


class Paths(unittest.TestCase):
    def test_paths(self):
        self.assertEqual(M.lines([], EXAMPLE), [])
        self.assertEqual(M.lines(["/home/me/a b.txt"], EXAMPLE), [("path", "Copy path", "/home/me/a b.txt")])
        z = dict(EXAMPLE)["Copy Windows path"]
        for here, there in (("/mnt/z/Projects/2026 June/ã.docx", "Z:\\Projects\\2026 June\\ã.docx"), ("/mnt/z", "Z:\\"),
                            ("/mnt/photos/x/1.jpg", "\\\\server\\photos\\x\\1.jpg"), ("/mnt/zz/a", None), ("/home/z", None)):
            self.assertEqual(M.elsewhere(here, z), there)
        server = dict(EXAMPLE)["Copy path on the server"]
        self.assertEqual(M.elsewhere("/mnt/server/srv/x", server), "/srv/x")
        self.assertEqual(M.elsewhere("/mnt/server", server), "/")

    def test_one_file_outside_takes_the_line_away(self):
        self.assertEqual(M.lines(["/mnt/y/a", "/home/b"], EXAMPLE), [("path", "Copy path", "/mnt/y/a\n/home/b")])
        self.assertEqual(M.lines(["/mnt/y/a", "/mnt/z/b"], EXAMPLE)[1][2], "Y:\\a\nZ:\\b")

    def test_no_config_or_a_bad_one(self):
        self.assertEqual(M.read_config("/does/not/exist"), [])
        with tempfile.NamedTemporaryFile("w") as f, unittest.mock.patch("sys.stderr"):
            for bad in ("", "{", '{"label": 1}', '[{"label": "x"}]', '[{"label": "x", "folders": []}]'):
                f.seek(0)
                f.truncate()
                f.write(bad)
                f.flush()
                self.assertEqual(M.read_config(f.name), [], bad)

    def test_menu(self):
        with unittest.mock.patch.object(M, "CONFIG", str(HERE / "example.json")):
            p = M.CopyPath()
            self.assertEqual([i.k["label"] for i in p.get_file_items([File("/mnt/z/a")])], ["Copy path", "Copy Windows path"])
            self.assertEqual([i.k["name"] for i in p.get_background_items(File("/home/me"))], ["CopyPath::folder_path"])
            self.assertEqual(p.get_file_items([File(None)]), [])


if __name__ == "__main__":
    unittest.main()
