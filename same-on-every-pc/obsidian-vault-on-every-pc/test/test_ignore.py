#!/usr/bin/env python3
"""python3 test/test_ignore.py: two real Syncthings on this machine, in temporary homes, talking only to each other.
A vault goes from one to the other with stignore.example in place. SYNCTHING=<path> if it is not in the PATH."""
import json
import os
import pathlib
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.request
import xml.etree.ElementTree as ET

ST = os.environ.get("SYNCTHING") or shutil.which("syncthing")
RULES = pathlib.Path(__file__).resolve().parent.parent / "stignore.example"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Device:
    def __init__(self, test, name):
        t = tempfile.TemporaryDirectory()
        test.addCleanup(t.cleanup)
        self.vault = pathlib.Path(t.name, "vault")
        (self.vault / ".obsidian").mkdir(parents=True)
        home, env = t.name + "/st", dict(os.environ, HOME=t.name, STNOUPGRADE="1")
        subprocess.run([ST, "generate", "--home=" + home, "--no-port-probing"], env=env, check=True, capture_output=True)
        gui, self.port = free_port(), free_port()
        x = ET.parse(home + "/config.xml")
        r = x.getroot()
        r.find("gui/address").text = f"127.0.0.1:{gui}"
        options = r.find("options")
        for e in options.findall("listenAddress"):
            e.text = f"tcp://127.0.0.1:{self.port}"
        for n in ("globalAnnounceEnabled", "localAnnounceEnabled", "relaysEnabled", "natEnabled", "crashReportingEnabled", "startBrowser"):
            options.find(n).text = "false"
        x.write(home + "/config.xml")
        self.url, self.key = f"http://127.0.0.1:{gui}", r.find("gui/apikey").text
        p = subprocess.Popen([ST, "serve", "--no-browser", "--home=" + home], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        test.addCleanup(lambda: (p.terminate(), p.wait()))
        for _ in range(100):
            try:
                self.id = self.api("GET", "/rest/system/status")["myID"]
                return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError(f"Syncthing {name} did not start")

    def api(self, method, path, body=None):
        q = urllib.request.Request(self.url + path, method=method, headers={"X-API-Key": self.key},
                                   data=json.dumps(body).encode() if body is not None else None)
        with urllib.request.urlopen(q, timeout=10) as r:
            t = r.read()
        return json.loads(t) if t else None

    def share(self, other):
        self.api("POST", "/rest/config/devices", {"deviceID": other.id, "addresses": [f"tcp://127.0.0.1:{other.port}"]})
        self.api("POST", "/rest/config/folders", {"id": "vault", "path": str(self.vault), "devices": [{"deviceID": other.id}]})


@unittest.skipUnless(ST, "no Syncthing here")
class Vault(unittest.TestCase):
    def travels(self, rules):
        a, b = Device(self, "a"), Device(self, "b")
        for d, mine in ((a, "a"), (b, "b")):
            if rules:
                shutil.copy(RULES, d.vault / ".stignore")
            (d.vault / ".obsidian/workspace.json").write_text(mine)
        (a.vault / ".git").mkdir()
        (a.vault / ".git/HEAD").write_text("x")
        (a.vault / ".obsidian/app.json").write_text("{}")
        (a.vault / "Note.md").write_text("hello")
        a.share(b)
        b.share(a)
        (a.vault / "Last.md").write_text("last")
        a.api("POST", "/rest/db/scan?folder=vault")
        for _ in range(300):
            s = b.api("GET", "/rest/db/status?folder=vault")
            if (b.vault / "Last.md").exists() and s["state"] == "idle" and s["needTotalItems"] == 0:
                break
            time.sleep(0.2)
        else:
            self.fail("the notes did not arrive: nothing was measured")
        return {str(p.relative_to(b.vault)) for p in b.vault.rglob("*") if p.is_file()}, (b.vault / ".obsidian/workspace.json").read_text()

    def test_with_the_list(self):
        files, layout = self.travels(True)
        self.assertLessEqual({"Note.md", ".obsidian/app.json"}, files)
        self.assertEqual(layout, "b", "each device keeps its own layout")
        self.assertFalse([f for f in files if "conflict" in f or f.startswith(".git/")], files)

    def test_without_it_the_problem_is_there(self):
        files, layout = self.travels(False)
        self.assertTrue(layout == "a" or [f for f in files if "workspace.sync-conflict" in f], (files, layout))


if __name__ == "__main__":
    unittest.main()
