"""Command line for port_export: read the CM-900 port list and write it as CSV."""
import argparse
import math
import os
import sys
import tempfile

from port_export.client import MALFORMED, USAGE, ExportError, check_token, check_unit_url, fetch_ports
from port_export.render import render_csv

PROG = "port-export"
WRITE_FAILED = 1


def _fail(code, message):
    print(f"{PROG}: {message}", file=sys.stderr)
    return code


def _write_file(path, data):
    """Write to a temp file beside the target, then rename, so a failure leaves the target untouched."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".port-export-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp, 0o666 & ~umask)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def build_parser():
    p = argparse.ArgumentParser(
        prog=PROG,
        description="Export a CM-900's port inventory as CSV (port, label, baud, connected). "
        "Read-only. The token is read from the CM900_TOKEN environment variable.",
    )
    p.add_argument("--unit", metavar="URL", help="address of the CM-900, for example http://192.0.2.10:8931")
    p.add_argument("-o", "--output", metavar="FILE", help="write the CSV to FILE instead of standard output")
    p.add_argument("--timeout", type=float, default=5.0, metavar="SECONDS", help="per-request time limit (default 5)")
    return p


def main(argv=None):
    try:
        return _main(argv)
    except Exception as e:  # last resort: one line, never a traceback, never the value
        return _fail(WRITE_FAILED, f"unexpected error ({type(e).__name__})")


def _main(argv):
    args = build_parser().parse_args(argv)
    token = os.environ.get("CM900_TOKEN", "")
    missing = [name for name, value in (("--unit", args.unit), ("CM900_TOKEN", token)) if not value]
    if missing:
        return _fail(USAGE, "missing " + " and ".join(missing))
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        return _fail(USAGE, "--timeout must be a number greater than 0")
    try:
        check_unit_url(args.unit)
        token = check_token(token)
        ports = fetch_ports(args.unit, token, timeout=args.timeout)
    except ExportError as e:
        return _fail(e.code, e.message)

    try:
        data = render_csv(ports)
    except UnicodeEncodeError:
        return _fail(MALFORMED, "a label from the unit cannot be written as UTF-8")
    if args.output:
        try:
            _write_file(args.output, data)
        except OSError as e:
            return _fail(WRITE_FAILED, f"could not write {args.output}: {e.strerror}")
        where = f" to {args.output}"
    else:
        try:
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()
        except BrokenPipeError:
            return WRITE_FAILED
        where = ""
    if ports:
        print(f"{len(ports)} ports exported{where}", file=sys.stderr)
    else:
        print(f"0 ports exported{where} (the unit reported no ports)", file=sys.stderr)
    return 0
