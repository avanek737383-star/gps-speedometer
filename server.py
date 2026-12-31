#!/usr/bin/env python3
"""Speedometer HUD: Persistent Tailscale HTTPS Ad-Free GPS Speedometer."""

import json
import math
import os
import re
import time
import urllib.parse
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
    "id": "speedometer-hud",
    "scope": "/",
    "start_url": "/?source=pwa",
    "display": "standalone",
    "background_color": "#070b12",
    "theme_color": "#070b12",
    "icons": [
        {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"}
    ],
}



# --- OSM speed-limit lookup (v1.2.0, Andrew Dec 31 2026) ---
# Nearest tagged road wins; directional maxspeed honoured via heading.
_LIMIT_CACHE = {}
_OVERPASS = ("https://overpass-api.de/api/interpreter",
             "https://overpass.kumi.systems/api/interpreter")

def parse_maxspeed(raw):
    """OSM maxspeed -> mph float, or None. Bare numbers are km/h per OSM
    convention outside mph-tagged countries; US roads tag '55 mph'."""
    if not raw:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(mph|km/h|kmh)?", str(raw), re.I)
    if not m:
        return None
    v = float(m.group(1)); unit = (m.group(2) or "").lower()
    if unit == "mph":
        return v
    return v / 1.609344

def _seg_dist_m(lat, lon, a, b):
    kx = 111320 * math.cos(math.radians(lat)); ky = 110540
    ax, ay = (a[1]-lon)*kx, (a[0]-lat)*ky
    bx, by = (b[1]-lon)*kx, (b[0]-lat)*ky
    dx, dy = bx-ax, by-ay
    L = dx*dx + dy*dy
    s = 0 if L == 0 else max(0, min(1, -(ax*dx+ay*dy)/L))
    px, py = ax+s*dx, ay+s*dy
    return math.hypot(px, py), math.degrees(math.atan2(dx, dy)) % 360

def speed_limit(lat, lon, heading=None):
    key = (round(lat, 3), round(lon, 3))
    hit = _LIMIT_CACHE.get(key)
    if hit and time.time() - hit[0] < 120:
        return hit[1]
    q = ("[out:json][timeout:8];way(around:80,%f,%f)[highway]"
         "[~'^maxspeed'~'.'];out tags geom;" % (lat, lon))
    data = None
    for url in _OVERPASS:
        try:
            req = urllib.request.Request(
                url, data=urllib.parse.urlencode({"data": q}).encode(),
                headers={"User-Agent": "VanEkSpeedometer/1.2 (tailnet personal)"})
            with urllib.request.urlopen(req, timeout=9) as r:
                data = json.loads(r.read())
            break
        except Exception:
            continue
    best = None
    for el in (data or {}).get("elements", []):
        tags = el.get("tags", {}); geom = el.get("geometry") or []
        pts = [(g["lat"], g["lon"]) for g in geom]
        for a, b in zip(pts, pts[1:]):
            dist, bearing = _seg_dist_m(lat, lon, a, b)
            if best is None or dist < best[0]:
                best = (dist, bearing, tags)
    out = {"ok": False, "source": "OpenStreetMap"}
    if best and best[0] <= 80:
        dist, bearing, tags = best
        raw = tags.get("maxspeed")
        if heading is not None:
            diff = abs((heading - bearing + 180) % 360 - 180)
            raw = tags.get("maxspeed:forward" if diff <= 90
                           else "maxspeed:backward", raw)
        mph = parse_maxspeed(raw)
        if mph:
            out = {"ok": True, "limit_mph": round(mph, 1),
                   "limit_kmh": round(mph * 1.609344, 1),
                   "road": tags.get("name") or tags.get("ref") or "",
                   "distance_m": round(dist), "source": "OpenStreetMap"}
    _LIMIT_CACHE[key] = (time.time(), out)
    return out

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
        elif path == "/api/speed-limit":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try:
                lat = float(qs["lat"][0]); lon = float(qs["lon"][0])
                heading = float(qs["heading"][0]) if "heading" in qs else None
                assert -90 <= lat <= 90 and -180 <= lon <= 180
            except Exception:
                self._send(400, "application/json", json.dumps({"ok": False, "error": "bad lat/lon"}))
                return
            self._send(200, "application/json", json.dumps(speed_limit(lat, lon, heading)))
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
