"""Read the CM-900 port list, page by page, with read-only GET requests.

Uses http.client directly: it never follows redirects and never consults proxy settings, so the
token goes only to the address the user gave. Each request is also cut off by a wall-clock timer,
because a socket timeout alone restarts every time the server sends another byte.
"""
import http.client
import json
import socket
import threading
import time
from urllib.parse import urlparse

USAGE, UNREACHABLE, AUTH, MALFORMED = 2, 3, 4, 5

MAX_PAGES = 100
MAX_BODY = 5_000_000


class ExportError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def check_unit_url(unit):
    """Return the parsed address, or raise a usage error. Never echoes the value (it may hold credentials)."""
    bad = ExportError(USAGE, "--unit must be an http:// or https:// address, for example http://192.0.2.10:8931")
    try:
        parts = urlparse(unit)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise bad
        parts.port  # raises ValueError when out of range
    except ValueError:
        raise bad from None
    return parts


def check_token(token):
    """Strip surrounding whitespace (a pasted token often ends in a newline); reject anything a header can't carry."""
    token = token.strip()
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ExportError(USAGE, "CM900_TOKEN is empty or contains characters that cannot be sent in a header")
    return token


def _shown(parts):
    return f"{parts.scheme}://{parts.hostname}" + (f":{parts.port}" if parts.port else "")


def _get_page(parts, token, page, timeout, deadline_at):
    remaining = deadline_at - time.monotonic()
    if remaining <= 0:
        raise ExportError(UNREACHABLE, "overall time limit reached before the export finished")
    limit = min(timeout, remaining)
    overall = remaining <= timeout
    cls = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    conn = cls(parts.hostname, parts.port, timeout=limit)
    expired = threading.Event()
    timer = None
    sock = None

    def cut():
        # Keep our own reference: http.client drops conn.sock once the headers say the connection will close.
        expired.set()
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except (OSError, AttributeError):
            pass

    timed_out = ExportError(
        UNREACHABLE,
        "overall time limit reached while waiting for the unit" if overall
        else f"timed out waiting for the unit at {_shown(parts)}",
    )
    try:
        conn.connect()
        sock = conn.sock
        timer = threading.Timer(limit, cut)
        timer.daemon = True
        timer.start()
        conn.request(
            "GET",
            f"{parts.path.rstrip('/')}/api/v1/ports?page={page}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        resp = conn.getresponse()
        status = resp.status
        body = resp.read(MAX_BODY + 1)
    except (socket.timeout, TimeoutError):
        raise timed_out from None
    except (OSError, http.client.HTTPException):
        if expired.is_set():
            raise timed_out from None
        raise ExportError(UNREACHABLE, f"could not reach the unit at {_shown(parts)}") from None
    finally:
        if timer:
            timer.cancel()
        conn.close()
    if expired.is_set():
        raise timed_out
    if status in (401, 403):
        raise ExportError(AUTH, f"the unit rejected the token (HTTP {status})")
    if 300 <= status < 400:
        raise ExportError(UNREACHABLE, f"the unit redirected the request (HTTP {status}); redirects are not followed")
    if status != 200:
        raise ExportError(UNREACHABLE, f"the unit answered with HTTP {status}")
    if len(body) > MAX_BODY:
        raise ExportError(MALFORMED, "response from the unit is far larger than expected")
    try:
        return json.loads(body)
    except ValueError:
        raise ExportError(MALFORMED, "response from the unit is not valid JSON") from None


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _check_envelope(data, page):
    if not isinstance(data, dict) or not isinstance(data.get("ports"), list):
        raise ExportError(MALFORMED, "response has no list of ports")
    pages = data.get("pages")
    if not _is_int(pages) or pages < 0 or (pages == 0 and data["ports"]):
        raise ExportError(MALFORMED, "response has no valid page count")
    if pages > MAX_PAGES:
        raise ExportError(MALFORMED, f"unit reports {pages} pages, more than the limit of {MAX_PAGES}")
    if data.get("page") != page:
        raise ExportError(MALFORMED, f"asked for page {page} but the unit answered with page {data.get('page')!r}")
    for p in data["ports"]:
        if not isinstance(p, dict) or not _is_int(p.get("port")):
            raise ExportError(MALFORMED, "a port entry has no port number")
    return pages


def fetch_ports(unit, token, timeout=5.0, deadline=30.0):
    parts = check_unit_url(unit)
    token = check_token(token)
    deadline_at = time.monotonic() + deadline
    ports, seen = [], set()
    pages = 1
    page = 1
    while page <= max(pages, 1):
        try:
            data = _get_page(parts, token, page, timeout, deadline_at)
            page_count = _check_envelope(data, page)
            if page == 1:
                pages = page_count
            elif page_count != pages:
                raise ExportError(MALFORMED, "the unit's page count changed while reading")
            for p in data["ports"]:
                if p["port"] in seen:
                    raise ExportError(MALFORMED, f"port {p['port']} appears more than once")
                seen.add(p["port"])
                ports.append(p)
        except ExportError as e:
            if page > 1:
                e.message += f" (stopped on page {page} of {pages}, after reading {len(ports)} ports)"
            raise
        page += 1
    return ports
