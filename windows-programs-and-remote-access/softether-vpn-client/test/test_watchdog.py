#!/usr/bin/env python3
"""python3 test/test_watchdog.py: the watchdog in a pretend world. Every command, the network and the clocks are fakes."""
import contextlib, importlib.machinery, importlib.util, io, json, os, sys, tempfile, unittest
from unittest import mock

sys.dont_write_bytecode = True
V = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vpn-watchdog")
_loader = importlib.machinery.SourceFileLoader("watchdog", V)
M = importlib.util.module_from_spec(importlib.util.spec_from_loader("watchdog", _loader))
_loader.exec_module(M)

DHCP, FILES, OTHER = "10.20.30.1", "10.20.30.10", "10.20.30.11"
ACT = ["AccountDisconnect", "AccountConnect", "renew"]
MIN = 60


class Done:
    def __init__(s, rc, out=""): s.returncode, s.stdout, s.stderr = rc, out, ""


class World:
    """The PC as the watchdog sees it."""
    def __init__(s):
        s.ip, s.internet, s.logged_in = "10.20.30.112", True, True
        s.pings = {DHCP, FILES, OTHER}      # who answers to ping
        s.ports = {FILES, OTHER}            # who answers on its port
        s.broken = set()                    # tools that fail by themselves: "ip", "ping", "tcp"
        s.cures = True                      # a reconnection brings the VPN back
        s.acts, s.notes = [], []
        s.t, s.slept, s.boot = 1000.0, 0.0, "boot-1"

    def dead(s, ip="10.20.30.112"):
        s.ip, s.pings, s.ports = ip, set(), set()

    def alive(s):
        s.ip, s.pings, s.ports = "10.20.30.112", {DHCP, FILES, OTHER}, {FILES, OTHER}

    def run(s, cmd, timeout=None, **_):
        if cmd[0] == "ip":
            if "ip" in s.broken: raise OSError("no ip")
            return Done(0, f"4: vpn_work    inet {s.ip}/24 brd x scope global dynamic vpn_work\n" if s.ip else "")
        if cmd[0] == "ping":
            s.t += 1
            if "ping" in s.broken: return Done(2, "ping: something is wrong")
            return Done(0 if cmd[-1] in s.pings else 1)
        if cmd[0] == "vpncmd":
            if cmd[-2] == "AccountStatusGet": return Done(0, "Session Status |Connection Completed (Session Established)")
            s.acts.append(cmd[-2]); return Done(0)      # exit 0 whether it cures or not
        if cmd[0] == "networkctl":
            s.acts.append("renew")
            if s.cures: s.alive()
            return Done(0)
        if cmd[0] == "id": return Done(0, "1000\n")
        if cmd[0] == "runuser":
            if not s.logged_in: return Done(1, "no bus")
            s.notes.append(cmd[-1]); return Done(0)
        raise AssertionError(f"command the watchdog should not run: {cmd}")

    def connect(s, address, timeout=None):
        host, port = address
        s.t += 1
        if "tcp" in s.broken: raise OSError(24, "too many open files")
        if (port == 5555 and s.internet) or (port != 5555 and host in s.ports):
            return mock.Mock()
        raise TimeoutError()

    def sleep(s, seconds): s.t += seconds


class Base(unittest.TestCase):
    def setUp(s):
        s.w = w = World()
        d = tempfile.TemporaryDirectory(); s.addCleanup(d.cleanup); s.d = d.name
        s.config()
        for p in (mock.patch.object(M, "CONFIG", s.d + "/cfg"), mock.patch.object(M, "STATE", s.d + "/state"),
                  mock.patch.object(M.subprocess, "run", w.run), mock.patch.object(M.socket, "create_connection", w.connect),
                  mock.patch.object(M.time, "sleep", w.sleep), mock.patch.object(M.time, "time", lambda: 1_800_000_000 + w.t),
                  mock.patch.object(M, "clock", lambda: w.t), mock.patch.object(M, "suspended", lambda: w.slept),
                  mock.patch.object(M, "boot_id", lambda: w.boot)):
            p.start(); s.addCleanup(p.stop)
        s.out = io.StringIO()

    def config(s, **changes):
        c = {"interface": "vpn_work", "account": "Work", "server": "vpn.example:5555", "ping": [DHCP, FILES, OTHER],
             "ports": [FILES + ":445", OTHER + ":3389"], "notify": "you", **changes}
        with open(s.d + "/cfg", "w") as f: json.dump(c, f)

    def main(s, *args):
        with contextlib.redirect_stdout(s.out):
            return M.main(list(args))

    def rounds(s, minutes):
        """The timer: a round, then 3 minutes."""
        end = s.w.t + minutes * MIN
        while s.w.t < end:
            s.main(); s.w.t += 3 * MIN

    def state(s):
        with open(s.d + "/state") as f: return json.load(f)


class Good(Base):
    def test_good_vpn_is_left_alone(s):
        s.rounds(24 * 60)
        s.assertEqual((s.w.acts, s.w.notes), ([], []))
        s.assertEqual(s.state()["result"], "ok")
        s.assertLess(s.out.getvalue().count("\n"), 3, "a healthy VPN does not fill the log")

    def test_one_answer_is_enough(s):
        s.w.pings, s.w.ports = {DHCP}, set()
        s.rounds(60)
        s.assertEqual(s.w.acts, [])

    def test_ping_blocked_but_the_port_answers(s):
        s.w.pings = set()
        s.rounds(60)
        s.assertEqual(s.w.acts, [])

    def test_a_refused_port_is_an_answer(s):
        s.w.pings = set()
        with mock.patch.object(M.socket, "create_connection", side_effect=ConnectionRefusedError()):
            s.assertEqual(M.measure(M.config()), "ok")


class Down(Base):
    def cured(s):
        s.assertEqual(s.w.acts, ACT)
        s.assertEqual((s.state()["result"], s.w.notes), ("ok", []), "it corrected itself: nobody is bothered")
        s.assertEqual(s.main("--status"), 0)

    def test_no_address_like_in_the_incident(s):
        s.w.dead(ip="")
        s.rounds(15)
        s.assertEqual(s.w.acts, [], "nothing before 15 minutes")
        s.rounds(6)
        s.cured()

    def test_address_but_no_data(s):
        s.w.dead()
        s.rounds(15)
        s.assertEqual(s.w.acts, [])
        s.rounds(6)
        s.cured()

    def test_a_short_hiccup_is_not_acted_on(s):
        for _ in range(10):
            s.w.dead(); s.rounds(9); s.w.alive(); s.rounds(3)
        s.assertEqual(s.w.acts, [])

    def test_judged_by_the_final_state_not_the_exit_codes(s):
        s.w.dead(); s.w.cures = False
        s.rounds(21)
        s.assertEqual(s.w.acts, ACT)
        s.assertEqual(s.state()["result"], "no-data")
        s.assertIn("still carries no data", s.out.getvalue())

    def test_the_attempt_counts_even_if_the_round_is_cut(s):
        s.w.dead()
        s.rounds(15)
        with mock.patch.object(M, "reconnect", side_effect=KeyboardInterrupt), s.assertRaises(KeyboardInterrupt):
            s.rounds(6)
        s.assertEqual(s.state()["attempts"], 1)


class NothingToDo(Base):
    def test_internet_down(s):
        s.w.dead(ip=""); s.w.internet = False
        s.rounds(24 * 60)
        s.assertEqual((s.w.acts, s.w.notes, s.state()["result"]), ([], [], "no-internet"))
        s.w.internet = True
        s.rounds(15)
        s.assertEqual(s.w.acts, [], "after the internet returns SoftEther gets the full time to come back")
        s.rounds(6)
        s.assertEqual(s.w.acts, ACT)

    def test_a_broken_probe_is_not_a_vpn_down(s):
        for broken, ip in (({"ip"}, ""), ({"ping", "tcp"}, "10.20.30.112"), ({"ping", "tcp"}, "")):
            with s.subTest(broken=broken, ip=ip):
                s.w.dead(ip=ip); s.w.broken = broken
                s.rounds(6 * 60)
                s.assertEqual((s.w.acts, s.w.notes, s.state()["result"]), ([], [], "unknown"))

    def test_one_clean_no_answer_is_not_enough(s):
        s.w.dead(); s.w.broken = {"tcp"}
        s.config(ping=[DHCP], ports=[FILES + ":445"])        # only the ping gives a clean answer
        s.rounds(60)
        s.assertEqual((s.w.acts, s.state()["result"]), ([], "unknown"))

    def test_after_waking_up_the_count_starts_again(s):
        s.w.dead()
        s.rounds(12)
        s.w.slept += 3600; s.w.t += 3600
        s.rounds(15)
        s.assertEqual(s.w.acts, [])
        s.assertIn("just woken up", s.out.getvalue())
        s.rounds(9)
        s.assertEqual(s.w.acts, ACT)

    def test_a_gap_between_rounds_starts_the_count_again(s):
        s.w.dead()
        s.rounds(12)
        s.w.t += 2 * 3600
        s.rounds(12)
        s.assertEqual(s.w.acts, [])

    def test_a_bad_config_does_nothing(s):
        s.w.dead()
        for bad in ({"server": "vpn.example"}, {"ports": ["10.20.30.10"]}, {"ping": [DHCP], "ports": []}, {"ping": 3}, {"ping": "10.20.30.1"}):
            with s.subTest(bad):
                s.config(**bad)
                s.assertEqual(s.main(), 1)
        os.remove(s.d + "/cfg")
        s.assertEqual(s.main(), 1)
        s.assertEqual((s.w.acts, s.w.notes, os.path.exists(s.d + "/state")), ([], [], False))


class Cap(Base):
    def give_up(s):
        s.w.dead(); s.w.cures = False
        when = []
        for _ in range(12 * 20):
            before = s.w.acts.count("AccountConnect")
            s.rounds(3)
            if s.w.acts.count("AccountConnect") > before: when.append(s.w.t)
        return when

    def test_growing_waits_then_stops_and_warns_once(s):
        when = s.give_up()
        s.assertEqual(len(when), M.MAX_ATTEMPTS)
        gaps = [b - a for a, b in zip(when, when[1:])]
        for gap, least in zip(gaps, (10, 20, 40)):
            s.assertGreaterEqual(gap, least * MIN)
            s.assertLess(gap, (least + 8) * MIN)
        s.assertEqual(len(s.w.notes), 1)
        s.assertEqual(s.main("--status"), 1)
        s.assertIn("gave up", s.out.getvalue())

    def test_no_notice_when_not_asked_for(s):
        s.config(notify="")
        s.assertEqual(len(s.give_up()), M.MAX_ATTEMPTS)
        s.assertEqual(s.w.notes, [])

    def test_warning_waits_for_somebody_at_the_screen(s):
        s.w.logged_in = False
        s.give_up()
        s.assertEqual(s.w.notes, [])
        s.w.logged_in = True
        s.rounds(60)
        s.assertEqual(len(s.w.notes), 1)

    def test_recovery_after_the_cap(s):
        s.give_up()
        s.w.alive(); s.rounds(36)
        s.assertEqual((s.state()["attempts"], s.main("--status")), (0, 0))
        s.w.acts.clear()
        s.w.dead(); s.w.cures = True
        s.rounds(24)
        s.assertEqual(s.w.acts, ACT, "a new failure gets its attempts again")
        s.w.alive(); s.rounds(36)
        s.give_up()
        s.assertEqual(len(s.w.notes), 2, "one warning for each time it gives up")

    def test_quick_flapping_reaches_the_cap(s):
        for _ in range(20):
            s.w.dead(); s.rounds(21)
        s.assertEqual(s.w.acts.count("AccountConnect"), M.MAX_ATTEMPTS)
        s.assertEqual(len(s.w.notes), 1)

    def test_a_restart_gives_new_attempts_but_no_second_warning(s):
        s.give_up()
        s.w.boot, s.w.t = "boot-2", 100.0
        s.w.acts.clear()
        s.rounds(6 * 60)
        s.assertEqual((s.w.acts.count("AccountConnect"), len(s.w.notes)), (M.MAX_ATTEMPTS, 1))


class DryRunAndHealth(Base):
    def test_dry_run_measures_says_and_touches_nothing(s):
        s.w.dead(ip="")
        s.assertEqual(s.main("--dry-run"), 0)
        s.assertEqual((s.w.acts, s.w.notes, os.path.exists(s.d + "/state")), ([], [], False))
        for text in ("no IPv4", "VPN: no-address", "AccountDisconnect Work", "networkctl renew vpn_work"):
            s.assertIn(text, s.out.getvalue())

    def test_dry_run_of_a_good_vpn(s):
        s.main("--dry-run")
        s.assertIn("would do: nothing", s.out.getvalue())

    def test_a_dead_watchdog_is_seen(s):
        s.assertEqual(s.main("--status"), 1, "never ran")
        s.rounds(3)
        s.assertEqual(s.main("--status"), 0)
        s.w.t += 60 * MIN
        s.assertEqual(s.main("--status"), 1)
        s.assertIn("stopped: last round", s.out.getvalue())

    def test_a_damaged_state_does_not_stop_it(s):
        with open(s.d + "/state", "w") as f: f.write("{half")
        s.rounds(3)
        s.assertEqual(s.state()["result"], "ok")

    def test_unknown_argument_does_nothing(s):
        s.w.dead()
        s.assertEqual(s.main("--dry-rum"), 2)
        s.assertEqual((s.w.acts, os.path.exists(s.d + "/state")), ([], False))


if __name__ == "__main__":
    unittest.main()
