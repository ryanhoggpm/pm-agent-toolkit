import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.mock_unit import TOKEN, MockUnit
from tests.test_render import EXAMPLE_BYTES, EXAMPLE_PORTS

ROOT = Path(__file__).resolve().parent.parent


def run(*args, token=TOKEN, extra_env=None):
    env = {k: v for k, v in os.environ.items() if k != "CM900_TOKEN"}
    if token is not None:
        env["CM900_TOKEN"] = token
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, "-m", "port_export", *args],
        cwd=ROOT, env=env, capture_output=True, timeout=60,
    )


def closed_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    n = s.getsockname()[1]
    s.close()
    return n


class Success(unittest.TestCase):
    def test_48_ports_to_stdout(self):  # US1 scenarios 1, 6, 7; FR-008
        with MockUnit() as unit:
            r = run("--unit", unit.url)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.split(b"\r\n")
        self.assertEqual(lines[0], b"port,label,baud,connected")
        self.assertEqual(len(lines), 1 + 48 + 1)  # header, 48 rows, empty after the last CRLF
        self.assertEqual(lines[-1], b"")
        self.assertIn(b'12,"core, rack 12",115200,true', lines)
        self.assertIn(b"7,,9600,true", lines)
        self.assertEqual(r.stderr.strip(), b"48 ports exported")
        self.assertNotIn(TOKEN.encode(), r.stdout + r.stderr)

    def test_worked_example_end_to_end(self):  # US1 scenario 2
        with MockUnit(ports=[dict(p) for p in reversed(EXAMPLE_PORTS)]) as unit:
            r = run("--unit", unit.url)
        self.assertEqual(r.stdout, EXAMPLE_BYTES)

    def test_output_file(self):  # US1 scenario 6
        with MockUnit() as unit, tempfile.TemporaryDirectory() as d:
            out = Path(d) / "ports.csv"
            r = run("--unit", unit.url, "-o", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, b"")
            self.assertEqual(len(out.read_bytes().split(b"\r\n")), 50)
            self.assertEqual(os.listdir(d), ["ports.csv"])
            self.assertEqual(r.stderr.strip(), f"48 ports exported to {out}".encode())

    def test_zero_ports_is_header_only_with_a_note(self):  # edge case
        with MockUnit(mode="zero") as unit:
            r = run("--unit", unit.url)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, b"port,label,baud,connected\r\n")
        self.assertIn(b"0 ports", r.stderr)

    def test_null_connected_exports_as_unknown(self):  # Amendment 2; found on the lab unit, port 30
        ports = [{"port": 30, "label": "dev-30", "baud": 115200, "connected": None}]
        with MockUnit(ports=ports) as unit:
            r = run("--unit", unit.url)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, b"port,label,baud,connected\r\n30,dev-30,115200,unknown\r\n")

    def test_token_pasted_with_trailing_newline_works(self):
        with MockUnit() as unit:
            r = run("--unit", unit.url, token=TOKEN + "\n")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_only_get_requests(self):  # FR-001
        with MockUnit() as unit:
            run("--unit", unit.url)
        self.assertEqual({m for m, _, _ in unit.requests}, {"GET"})


class Failures(unittest.TestCase):
    def assertOneLineFailure(self, r, code):
        self.assertEqual(r.returncode, code, r.stderr)
        self.assertEqual(r.stdout, b"")
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)
        self.assertNotIn(b"Traceback", r.stderr)

    def test_unreachable(self):  # US2 scenario 1
        r = run("--unit", f"http://127.0.0.1:{closed_port()}", "--timeout", "1")
        self.assertOneLineFailure(r, 3)
        self.assertIn(b"could not reach the unit", r.stderr)

    def test_token_rejected_and_never_printed(self):  # US2 scenario 2
        secret = "super-secret-wrong-token"
        with MockUnit() as unit:
            r = run("--unit", unit.url, token=secret)
        self.assertOneLineFailure(r, 4)
        self.assertIn(b"rejected", r.stderr)
        self.assertNotIn(secret.encode(), r.stdout + r.stderr)

    def test_missing_unit_and_token_make_no_request(self):  # US2 scenario 3
        with MockUnit() as unit:
            r1 = run(token=TOKEN)
            r2 = run("--unit", unit.url, token=None)
            r3 = run("--unit", unit.url, token="")
            self.assertEqual(unit.requests, [])
        self.assertOneLineFailure(r1, 2)
        self.assertIn(b"--unit", r1.stderr)
        self.assertOneLineFailure(r2, 2)
        self.assertIn(b"CM900_TOKEN", r2.stderr)
        self.assertOneLineFailure(r3, 2)
        self.assertOneLineFailure(run(token=None), 2)

    def test_token_with_newline_inside_is_one_line_exit_2_and_not_printed(self):
        r = run("--unit", "http://127.0.0.1:9", token="sekret123\nmore")
        self.assertOneLineFailure(r, 2)
        self.assertNotIn(b"sekret123", r.stdout + r.stderr)

    def test_bad_timeout_values(self):
        for bad in ("nan", "inf", "0", "-1", "abc"):
            r = run("--unit", "http://127.0.0.1:9", "--timeout", bad)
            self.assertEqual(r.returncode, 2, (bad, r.stderr))
            self.assertNotIn(b"Traceback", r.stderr)

    def test_unit_port_out_of_range(self):
        self.assertOneLineFailure(run("--unit", "http://127.0.0.1:99999"), 2)

    def test_label_that_cannot_be_utf8_is_exit_5_not_a_traceback(self):
        ports = [{"port": 1, "label": "\ud800", "baud": 9600, "connected": True}]
        with MockUnit(ports=ports) as unit:
            self.assertOneLineFailure(run("--unit", unit.url), 5)

    def test_trickling_unit_is_cut_off(self):  # FR-009
        import time
        started = time.monotonic()
        with MockUnit(mode="trickle") as unit:
            r = run("--unit", unit.url, "--timeout", "1")
        self.assertOneLineFailure(r, 3)
        self.assertLess(time.monotonic() - started, 6)

    def test_bad_scheme_makes_no_request(self):
        r = run("--unit", "file:///etc/passwd")
        self.assertOneLineFailure(r, 2)

    def test_timeout(self):  # US2 scenario 5
        with MockUnit(mode="hang") as unit:
            r = run("--unit", unit.url, "--timeout", "0.3")
        self.assertOneLineFailure(r, 3)
        self.assertIn(b"timed out", r.stderr)

    def test_malformed(self):
        with MockUnit(mode="badjson") as unit:
            self.assertOneLineFailure(run("--unit", unit.url), 5)

    def test_page_two_failure_writes_nothing_to_stdout(self):  # US2 scenario 4
        with MockUnit(mode="fail_page2") as unit:
            r = run("--unit", unit.url)
        self.assertOneLineFailure(r, 3)
        self.assertIn(b"after reading 24 ports", r.stderr)

    def test_page_two_failure_leaves_no_file(self):  # US2 scenario 4, FR-011
        with MockUnit(mode="fail_page2") as unit, tempfile.TemporaryDirectory() as d:
            out = Path(d) / "ports.csv"
            r = run("--unit", unit.url, "-o", str(out))
            self.assertEqual(r.returncode, 3)
            self.assertEqual(os.listdir(d), [])

    def test_existing_file_untouched_on_failure(self):  # edge case, FR-011
        with MockUnit(mode="fail_page2") as unit, tempfile.TemporaryDirectory() as d:
            out = Path(d) / "ports.csv"
            out.write_bytes(b"old audit\r\n")
            run("--unit", unit.url, "-o", str(out))
            self.assertEqual(out.read_bytes(), b"old audit\r\n")
            self.assertEqual(os.listdir(d), ["ports.csv"])

    def test_existing_file_replaced_on_success(self):  # edge case
        with MockUnit() as unit, tempfile.TemporaryDirectory() as d:
            out = Path(d) / "ports.csv"
            out.write_bytes(b"old\r\n")
            self.assertEqual(run("--unit", unit.url, "-o", str(out)).returncode, 0)
            self.assertTrue(out.read_bytes().startswith(b"port,label,baud,connected"))

    def test_unwritable_output_path(self):
        with MockUnit() as unit:
            r = run("--unit", unit.url, "-o", "/nonexistent-dir-for-test/x.csv")
        self.assertOneLineFailure(r, 1)


if __name__ == "__main__":
    unittest.main()
