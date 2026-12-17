"""Mock CM-900 console manager (fictional). Read-only. GET /api/v1/ports?page=N, Bearer token 'demo-token'."""
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
PORTS = [{"port": i, "label": "" if i == 7 else (f"core, rack {i}" if i == 12 else f"dev-{i:02d}"),
          "baud": 9600 if i % 3 else 115200, "connected": None if i == 30 else i % 5 != 0} for i in range(1, 49)]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, body):
        b = json.dumps(body).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/v1/version": return self.out(200, {"model": "CM-900", "firmware": "4.2.1", "ports": 48})
        if self.headers.get("Authorization") != "Bearer demo-token": return self.out(401, {"error": "unauthorized"})
        if u.path != "/api/v1/ports": return self.out(404, {"error": "not found"})
        page = int(parse_qs(u.query).get("page", ["1"])[0]); s = (page - 1) * 24
        self.out(200, {"ports": PORTS[s:s + 24], "page": page, "pages": 2})
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
