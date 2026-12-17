"""A local stand-in for a CM-900, serving the response shape verified on the lab unit.

Envelope: {"ports": [...], "page": N, "pages": M}, 24 ports per page, ?page=N (1-based),
401 without the right Bearer token, 200 with an empty list for an out-of-range page.
Every request is recorded so tests can assert that only GET was sent.
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = "test-token-not-real"
PAGE_SIZE = 24


def make_ports(count=48):
    ports = []
    for n in range(1, count + 1):
        ports.append(
            {
                "port": n,
                "label": f"dev-{n:02d}",
                "baud": 115200 if n % 3 == 0 else 9600,
                "connected": n % 5 != 0,
            }
        )
    if count >= 12:
        ports[6]["label"] = ""
        ports[11]["label"] = "core, rack 12"
    return ports


class MockUnit:
    """mode: None (normal), 'redirect', 'hang', 'badjson', 'no_pages', 'no_ports',
    'fail_page2', 'dup', 'wrong_page', 'many_pages', 'zero', 'trickle', 'pages_change'."""

    def __init__(self, ports=None, mode=None):
        self.ports = make_ports() if ports is None else ports
        self.mode = mode
        self.requests = []  # (method, path, authorization header)
        self.hang_seconds = 1.0
        self._stop = threading.Event()
        unit = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _handle(self):
                unit.requests.append((self.command, self.path, self.headers.get("Authorization")))
                if self.command != "GET":
                    return self._send(405, {"error": "method not allowed"})
                if self.headers.get("Authorization") != f"Bearer {TOKEN}":
                    return self._send(401, {"error": "unauthorized"})
                url = urlparse(self.path)
                if url.path != "/api/v1/ports":
                    return self._send(404, {"error": "not found"})
                page = int(parse_qs(url.query).get("page", ["1"])[0])
                return unit._ports(self, page)

            do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = _handle

            def _send(self, code, body, raw=None, headers=None):
                data = raw if raw is not None else json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)

        self._handler = Handler
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def _ports(self, h, page):
        mode = self.mode
        if mode == "redirect":
            return h._send(302, {}, headers={"Location": "http://127.0.0.1:9/elsewhere"})
        if mode == "hang":
            self._stop.wait(self.hang_seconds)
            return
        if mode == "trickle":  # headers, then one byte every 0.2 s: defeats a plain socket timeout
            try:
                h.send_response(200)
                h.send_header("Content-Type", "application/json")
                h.send_header("Content-Length", "1000000")
                h.end_headers()
                for _ in range(100):
                    if self._stop.wait(0.2):
                        break
                    h.wfile.write(b" ")
                    h.wfile.flush()
            except OSError:
                pass
            return
        if mode == "badjson":
            return h._send(200, None, raw=b"<html>not json</html>")
        pages = max(1, -(-len(self.ports) // PAGE_SIZE))
        chunk = self.ports[(page - 1) * PAGE_SIZE : page * PAGE_SIZE] if page >= 1 else []
        body = {"ports": chunk, "page": page, "pages": pages}
        if mode == "no_pages":
            del body["pages"]
        elif mode == "no_ports":
            del body["ports"]
        elif mode == "fail_page2" and page == 2:
            return h._send(500, {"error": "boom"})
        elif mode == "dup" and page == 2:
            body["ports"] = [dict(self.ports[0])] + chunk[1:]
        elif mode == "pages_change" and page == 2:
            body["pages"] = 3
        elif mode == "wrong_page" and page == 2:
            body["page"] = 1
        elif mode == "many_pages":
            body["pages"] = 1000
        elif mode == "zero":
            body = {"ports": [], "page": 1, "pages": 0}
        h._send(200, body)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._server.shutdown()
        self._server.server_close()
