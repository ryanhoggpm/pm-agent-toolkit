import socket
import time
import unittest

from port_export.client import AUTH, MALFORMED, UNREACHABLE, USAGE, ExportError, fetch_ports
from tests.mock_unit import TOKEN, MockUnit, make_ports


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class HappyPath(unittest.TestCase):
    def test_reads_both_pages_in_port_order(self):  # US1 scenarios 1 and 4
        with MockUnit() as unit:
            ports = fetch_ports(unit.url, TOKEN)
        self.assertEqual(len(ports), 48)
        self.assertEqual([p["port"] for p in ports], list(range(1, 49)))
        self.assertEqual(len({p["port"] for p in ports}), 48)

    def test_labels_come_through_unchanged(self):  # US1 scenario 3
        with MockUnit() as unit:
            ports = fetch_ports(unit.url, TOKEN)
        by_port = {p["port"]: p for p in ports}
        self.assertEqual(by_port[7]["label"], "")
        self.assertEqual(by_port[12]["label"], "core, rack 12")

    def test_single_page_unit(self):
        with MockUnit(ports=make_ports(10)) as unit:
            self.assertEqual(len(fetch_ports(unit.url, TOKEN)), 10)
            self.assertEqual(len(unit.requests), 1)

    def test_zero_ports(self):
        with MockUnit(mode="zero") as unit:
            self.assertEqual(fetch_ports(unit.url, TOKEN), [])

    def test_only_get_is_sent_and_token_goes_in_bearer_header(self):  # FR-001
        with MockUnit() as unit:
            fetch_ports(unit.url, TOKEN)
        self.assertEqual({m for m, _, _ in unit.requests}, {"GET"})
        self.assertEqual({a for _, _, a in unit.requests}, {f"Bearer {TOKEN}"})
        self.assertEqual([p for _, p, _ in unit.requests], ["/api/v1/ports?page=1", "/api/v1/ports?page=2"])

    def test_trailing_slash_on_unit_is_fine(self):
        with MockUnit() as unit:
            self.assertEqual(len(fetch_ports(unit.url + "/", TOKEN)), 48)


class Failures(unittest.TestCase):
    def assertFails(self, mode, code, **kw):
        with MockUnit(mode=mode) as unit:
            with self.assertRaises(ExportError) as cm:
                fetch_ports(unit.url, kw.pop("token", TOKEN), **kw)
        self.assertEqual(cm.exception.code, code, cm.exception.message)
        return cm.exception

    def test_nothing_listening(self):  # US2 scenario 1
        with self.assertRaises(ExportError) as cm:
            fetch_ports(f"http://127.0.0.1:{free_port()}", TOKEN, timeout=1)
        self.assertEqual(cm.exception.code, UNREACHABLE)
        self.assertIn("could not reach", cm.exception.message)

    def test_wrong_token_is_exit_4_and_never_echoed(self):  # US2 scenario 2
        e = self.assertFails(None, AUTH, token="secret-wrong-token-value")
        self.assertNotIn("secret-wrong-token-value", e.message)
        self.assertIn("rejected", e.message)

    def test_timeout(self):  # US2 scenario 5
        e = self.assertFails("hang", UNREACHABLE, timeout=0.3)
        self.assertIn("timed out", e.message)

    def test_overall_deadline(self):
        self.assertFails("hang", UNREACHABLE, timeout=5, deadline=0.3)

    def test_redirect_is_refused(self):  # FR-010
        e = self.assertFails("redirect", UNREACHABLE)
        self.assertIn("redirect", e.message)

    def test_not_json(self):
        self.assertFails("badjson", MALFORMED)

    def test_missing_pages(self):
        self.assertFails("no_pages", MALFORMED)

    def test_missing_ports_list(self):
        self.assertFails("no_ports", MALFORMED)

    def test_page_count_over_the_cap(self):
        self.assertFails("many_pages", MALFORMED)

    def test_wrong_page_echoed(self):
        self.assertFails("wrong_page", MALFORMED)

    def test_duplicate_port_across_pages(self):
        e = self.assertFails("dup", MALFORMED)
        self.assertIn("more than once", e.message)

    def test_failure_on_page_two_names_ports_read(self):  # US2 scenario 4
        e = self.assertFails("fail_page2", UNREACHABLE)
        self.assertIn("after reading 24 ports", e.message)

    def test_slow_trickle_is_cut_off_by_the_wall_clock(self):  # FR-009
        started = time.monotonic()
        self.assertFails("trickle", UNREACHABLE, timeout=1.0)
        self.assertLess(time.monotonic() - started, 4)

    def test_trickle_is_cut_off_by_the_overall_deadline(self):  # FR-009
        started = time.monotonic()
        self.assertFails("trickle", UNREACHABLE, timeout=30.0, deadline=1.0)
        self.assertLess(time.monotonic() - started, 4)

    def test_page_count_changing_between_pages(self):
        self.assertFails("pages_change", MALFORMED)

    def test_token_with_trailing_newline_is_accepted(self):
        with MockUnit() as unit:
            self.assertEqual(len(fetch_ports(unit.url, TOKEN + "\r\n")), 48)
            self.assertEqual({a for _, _, a in unit.requests}, {f"Bearer {TOKEN}"})

    def test_token_with_control_characters_is_a_usage_error(self):
        for bad in ("abc\ndef", "abc def", "tok\x00en", "t\u00f6ken", "  \n"):
            with self.assertRaises(ExportError) as cm:
                fetch_ports("http://127.0.0.1:9", bad)
            self.assertEqual(cm.exception.code, USAGE)
            self.assertNotIn("abc", cm.exception.message)

    def test_out_of_range_port_in_unit_url(self):
        with self.assertRaises(ExportError) as cm:
            fetch_ports("http://127.0.0.1:99999", TOKEN)
        self.assertEqual(cm.exception.code, USAGE)

    def test_bad_url_scheme(self):
        for bad in ("file:///etc/passwd", "192.0.2.5", "ftp://x"):
            with self.assertRaises(ExportError) as cm:
                fetch_ports(bad, TOKEN)
            self.assertEqual(cm.exception.code, USAGE)


if __name__ == "__main__":
    unittest.main()
