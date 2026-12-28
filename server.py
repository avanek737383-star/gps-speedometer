#!/usr/bin/env python3
"""Speedometer HUD: Persistent Tailscale HTTPS Ad-Free GPS Speedometer."""

import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = 8107
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
  <rect width="128" height="128" rx="28" fill="#070b12"/>
  <path d="M26 88 A44 44 0 1 1 102 88" fill="none" stroke="#1e293b" stroke-width="10" stroke-linecap="round"/>
  <path d="M26 88 A44 44 0 0 1 92 34" fill="none" stroke="#22c55e" stroke-width="10" stroke-linecap="round"/>
  <path d="M64 68 L88 42" stroke="#38bdf8" stroke-width="6" stroke-linecap="round"/>
  <circle cx="64" cy="68" r="7" fill="#f8fafc"/>
</svg>"""

MANIFEST = {
    "name": "Speedometer HUD - Ad-Free",
    "short_name": "Speedometer",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#070b12",
    "theme_color": "#070b12",
    "icons": [
        {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"}
    ],
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _send(self, status, content_type, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()
        self.wfile.write(data)

    def _proxy_jukebox(self):
        rest = self.path[len("/api/jukebox"):]
        body = None
        if self.command == "POST":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length) if length else b"{}"
        headers = {"Content-Type": "application/json"} if body else {}
        if self.headers.get("Range"):
            headers["Range"] = self.headers["Range"]
        req = urllib.request.Request("http://127.0.0.1:8116" + rest,
                                     data=body, headers=headers,
                                     method=self.command)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type",
                                 resp.headers.get("Content-Type",
                                                  "application/json"))
                self.send_header("Content-Length", str(len(data)))
                for h in ("Content-Range", "Accept-Ranges"):
                    if resp.headers.get(h):
                        self.send_header(h, resp.headers[h])
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as e:
            self._send(e.code, "application/json", e.read())
        except OSError:
            self._send(502, "application/json",
                       json.dumps({"error": "jukebox unavailable"}))

    def do_POST(self):
        if self.path.startswith("/api/jukebox/"):
            self._proxy_jukebox()
        else:
            self._send(404, "text/plain; charset=utf-8", "Not Found")

    def do_GET(self):
        if self.path.startswith("/api/jukebox/"):
            return self._proxy_jukebox()
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(BASE_DIR, "index.html"), "rb") as f:
                self._send(200, "text/html; charset=utf-8", f.read())
        elif path == "/healthz":
            self._send(200, "application/json", json.dumps({"ok": True, "service": "speedometer-hud", "version": open(os.path.join(BASE_DIR,"VERSION")).read().strip(), "port": PORT}))
        elif path == "/icon.svg":
            self._send(200, "image/svg+xml", ICON_SVG)
        elif path == "/manifest.webmanifest":
            self._send(200, "application/manifest+json", json.dumps(MANIFEST))
        else:
            self._send(404, "text/plain; charset=utf-8", "Not Found")


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Speedometer HUD listening on http://{HOST}:{PORT}")
    server.serve_forever()
