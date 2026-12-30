"""python3 test_no_photo.py: the list of sites never photographed, as the host reads it."""
import importlib.machinery
import importlib.util
import pathlib
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("host", str(HERE.parent / "host" / "edge-tabs-host"))
host = importlib.util.module_from_spec(importlib.util.spec_from_loader("host", loader))
loader.exec_module(host)
SHIPPED = HERE.parent / "host" / "no-photo.txt"


class NoPhoto(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.shipped, self.own = pathlib.Path(folder.name, "shipped"), pathlib.Path(folder.name, "own")
        host.SHIPPED, host.OWN = str(self.shipped), str(self.own)
        host.warned.clear()
        host.syslog.syslog = lambda *a: None               # nothing of a test goes to the journal

    def given(self, shipped, own=None):
        self.shipped.write_bytes(shipped.encode() if isinstance(shipped, str) else shipped)
        if own is not None:
            self.own.write_bytes(own.encode() if isinstance(own, str) else own)
        return host.no_photo()

    def test_the_list_that_comes_with_the_program(self):
        sites = self.given(SHIPPED.read_text())
        for r in ("paypal.com", "web.whatsapp.com", "outlook.cloud.microsoft", "login.", "mail.", "/password"):
            self.assertIn(r, sites)
        self.assertEqual(host.warned, set())

    def test_missing_empty_cut_or_unreadable_nothing_is_photographed(self):
        self.assertIsNone(host.no_photo())                 # missing
        whole = SHIPPED.read_text()
        for shipped in ("", "# end\n", whole[:len(whole) // 2], whole.replace("# end", "# en"), b"\xff\xfe paypal.com\n# end\n"):
            self.assertIsNone(self.given(shipped), shipped[:40])
        self.assertIsNone(self.given(whole, b"bank.example\n\xff\xfe\n"))       # the user's, with what is not text

    def test_own_lines(self):
        sites = self.given("x.example\n# end\n", "https://bank.example/account?a=1\ntwo.example/\n*.three.example\n.four.example\n"
                                                 "BÄNK.example\nfive.example.\nsix.example:443   # comment\n/Sign-In\nmail.\n")
        self.assertEqual(sites, sorted(["x.example", "bank.example", "two.example", "three.example", "four.example",
                                        "xn--bnk-qla.example", "five.example", "five.example.", "six.example", "/sign-in", "mail."]))

    def test_what_is_not_understood_is_noted(self):
        self.assertEqual(self.given("x.example\n# end\n", "my own bank\nbankname\n"), ["bankname", "x.example"])
        for text in ("my own bank", "bankname"):
            self.assertTrue(any(text in a for a in host.warned), host.warned)

    def test_an_address_with_www_protects_the_whole_site(self):
        for line in ("https://www.bank.example/x", "www.bank.example", "*.www.bank.example", "WWW.Bank.example."):
            self.assertIn("bank.example", self.given("# end\n", line + "\n"), line)

    def test_an_accent_in_a_path_goes_as_the_edge_writes_it(self):
        self.assertEqual(self.given("# end\n", "/início\n"), ["/in%c3%8dcio", "/in%c3%adcio"])      # capital and small letter
        self.assertEqual(self.given("# end\n", "/in%C3%ADcio\n"), ["/in%c3%adcio"])                 # pasted already encoded

    def test_a_path_with_a_question_mark_would_match_nothing(self):
        self.assertEqual(self.given("x.example\n# end\n", "/signin?from=1\n"), ["x.example"])
        self.assertTrue(any("/signin?from=1" in a for a in host.warned), host.warned)

    def test_the_order_to_photograph_carries_the_list(self):
        class Answer:
            def __init__(self, v):
                self.v = v

            def unpack(self):
                return self.v

        class Bus:
            wants = True

            def call(self, *a):
                a[-1](self, None)

            def call_finish(self, _result):
                return Answer((self.wants,))

        said = []
        host.bus, host.to_edge, host.previews = Bus(), said.append, None
        self.given("x.example\n# end\n")
        host.call("Publish", None)
        self.assertEqual(said, [{"noPhoto": ["x.example"], "previews": True}])
        said.clear()
        host.bus.wants = False
        host.call("Publish", None)
        self.assertEqual(said, [{"previews": False}])
        said.clear()
        host.bus.wants = True
        self.shipped.write_text("x.example\n")                         # cut: nothing is taken
        host.call("Publish", None)
        self.assertEqual(said, [{"previews": False}])


if __name__ == "__main__":
    unittest.main()
