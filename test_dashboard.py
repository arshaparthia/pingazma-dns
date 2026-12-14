"""Offline regression tests for the terminal and browser measurement paths."""
import json
import threading
import time
import unittest
from unittest.mock import patch

import dashboard
import ping


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.session = dashboard.Session()
        self.params = dict(ips=["8.8.8.8", "1.1.1.1"], rounds=1, timeout=1.5, icmp=True)
        system = patch.object(ping, "system_dns", return_value={"8.8.8.8"})
        system.start()
        self.addCleanup(system.stop)

    def finished(self):
        end = time.monotonic() + 3
        while time.monotonic() < end:
            snapshot = self.session.snapshot()
            if snapshot["status"] not in ("running", "stopping"):
                return snapshot
            time.sleep(0.01)
        self.fail("Background test did not finish")

    def test_catalog_skips_unrouted_ipv6_and_identifies_current(self):
        with patch.object(ping, "has_ipv6_route", return_value=False):
            rows = dashboard.catalog()["servers"]
        self.assertTrue(all(":" not in r["ip"] for r in rows))
        self.assertEqual(["8.8.8.8"], [r["ip"] for r in rows if r["current"]])
        self.assertEqual(len(rows), len({r["ip"] for r in rows}))

    def test_custom_ips_and_settings(self):
        self.assertEqual(dashboard.addresses({"ips": ["::1", "0:0:0:0:0:0:0:1"]}), ["::1"])
        for bad in ({"ips": []}, {"ips": ["bad"]}, {"ips": ["0.0.0.0"]},
                    {"ips": ["1.1.1.1"] * 129}, {"rounds": False}, {"timeout": float("nan")},
                    {"rounds": 0}, {"icmp": "yes"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.session.start(dict(self.params, **bad))

    def test_independent_winners_and_portable_report(self):
        def answer(ip, domain, timeout, negative=False):
            return ((10 if ip == "8.8.8.8" else 30, {domain}), None)

        def pings(ip):
            return [40, 42] if ip == "8.8.8.8" else [25, 30]

        with patch.object(ping, "attempt", side_effect=answer), patch.object(ping, "ping_times", side_effect=pings):
            self.session.start(self.params)
            state = self.finished()
        self.assertEqual(state["status"], "complete")
        self.assertEqual(state["done"], 4)
        self.assertEqual(state["best"], "8.8.8.8")
        self.assertEqual(state["fastest"], "1.1.1.1")
        self.assertTrue(state["comparable"])
        self.assertEqual(state["metrics"]["1.1.1.1"]["ping"], 27.5)
        self.assertEqual(self.session.results()[0], state)
        filename, report = self.session.report("/report/1")
        self.assertTrue(filename.endswith(".html"))
        self.assertIn("data:font/woff2;base64,", report)
        self.assertIn("8.8.8.8", report)

    def test_no_ping_unreachable_and_json_safe(self):
        with patch.object(ping, "attempt", return_value=(None, "timeout")), patch.object(ping, "ping_times") as icmp:
            self.session.start(dict(self.params, icmp=False))
            state = self.finished()
        icmp.assert_not_called()
        self.assertIsNone(state["best"])
        self.assertIsNone(state["metrics"]["8.8.8.8"]["median"])
        self.assertEqual(state["done"], 2)
        json.dumps(state, allow_nan=False)

    def test_stop_and_reject_concurrent_run(self):
        started = threading.Event()

        def wait_for_stop(row, rounds, timeout, stop):
            started.set()
            stop.wait(2)
            return row

        with patch.object(ping, "measure", side_effect=wait_for_stop):
            self.session.start(self.params)
            self.assertTrue(started.wait(1))
            with self.assertRaises(ValueError):
                self.session.start(self.params)
            self.session.cancel()
            self.assertEqual(self.finished()["status"], "cancelled")
        self.assertEqual(self.session.results(), [])


if __name__ == "__main__":
    unittest.main()
