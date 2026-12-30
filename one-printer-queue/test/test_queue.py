#!/usr/bin/env python3
"""python3 test/test_queue.py: the real script, with stand-ins for the commands of CUPS. No printer and no CUPS needed."""
import os
import pathlib
import subprocess
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "one-printer-queue"
URI, NAME = "ipps://192.0.2.10/ipp/print", "ACME_1000_Series"


class Queue(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.t = pathlib.Path(d.name)
        (self.t / "bin").mkdir()
        self.stand_in("lpstat", 'if [ -n "${2:-}" ]; then grep "^device for $2: " $T/queues; else cat $T/queues; fi')
        self.stand_in("lpadmin", 'case "$1 ${3:-}" in "-x "*) sed -i "/^device for $2: /d" $T/queues;; '
                      '"-p -E") [ ! -e $T/refuse ] || exit 1; sed -i "/^device for $2: /d" $T/queues; echo "device for $2: $5" >> $T/queues;; esac')
        self.stand_in("ipptool", "[ -e $T/on ]")
        self.stand_in("lpoptions", ":")
        self.stand_in("systemctl", 'case "$1" in mask) echo masked > $T/browsed;; is-enabled) cat $T/browsed 2>/dev/null || echo enabled;; esac')

    def stand_in(self, name, code):
        f = self.t / "bin" / name
        f.write_text("#!/bin/bash\n" + code + "\n")
        f.chmod(0o755)

    def queues(self, d):
        (self.t / "queues").write_text("".join(f"device for {n}: {u}\n" for n, u in d.items()))

    def names(self):
        return [x.split()[2][:-1] for x in (self.t / "queues").read_text().splitlines()]

    def run_it(self, *a):
        r = subprocess.run(["bash", SCRIPT, *a], capture_output=True, text=True,
                           env=dict(os.environ, T=str(self.t), PATH=f"{self.t}/bin:{os.environ['PATH']}"))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def both(self):
        return self.run_it(NAME, URI) + self.run_it("--only", NAME)

    def test_printer_off_keeps_the_old_queue(self):
        self.queues({"Old": URI})
        self.assertIn("MISSING", self.run_it(NAME, URI))
        self.assertEqual(self.names(), ["Old"])

    def test_refused_keeps_the_old_queue(self):
        self.queues({"Old": URI})
        (self.t / "on").touch()
        (self.t / "refuse").touch()
        self.assertIn("MISSING", self.run_it(NAME, URI))
        self.assertEqual(self.names(), ["Old"])

    def test_on_swaps_and_the_second_time_changes_nothing(self):
        self.queues({"Old": URI, "Other_printer": "ipps://192.0.2.99/ipp/print"})
        (self.t / "on").touch()
        self.assertIn("CHANGED", self.run_it(NAME, URI))
        self.assertEqual(self.names(), ["Other_printer", NAME])
        self.assertEqual(self.run_it(NAME, URI), "the same\n")

    def test_automatic_queue_goes_only_when_ours_exists(self):
        for name in ("Automatic", NAME):        # cups-browsed may pick the same name as ours
            self.queues({name: f"implicitclass://{name}/"})
            self.both()
            self.assertEqual(self.names(), [name])
            self.assertFalse((self.t / "browsed").exists())
        self.queues({"Automatic": "implicitclass://Automatic/"})
        (self.t / "on").touch()
        self.both()
        self.assertEqual(self.names(), [NAME])
        self.assertTrue((self.t / "browsed").exists())


if __name__ == "__main__":
    unittest.main()
