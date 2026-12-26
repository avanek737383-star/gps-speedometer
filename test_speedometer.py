import pathlib
s=pathlib.Path("index.html").read_text()
assert "uMph" not in s and "unit-switch" not in s
assert "max(7rem, calc(env(safe-area-inset-top) + 4.75rem))" in s
assert "speedAlt" in s and "unit === 'mph' ? 'kmh' : 'mph'" in s
assert "btnMirror" not in s and "Mirror HUD" not in s and "mirrored" not in s and "btnResetTrip" in s
assert "justify-content: center" in s and "width: 100%" in s  # Reset Trip centered
assert pathlib.Path("VERSION").read_text().strip()=="1.1.5"
assert "90 : 150" in s and 'width="76"' in s
print("ok")

assert 'body.stale' in s and 'text-align: center' in s
# v1.1.3: 0 until location is allowed and a real fix arrives; no placeholder speed
assert "v1.1.5" in s
assert "demo" not in s.lower()
assert "let smoothMps = 0" in s and "let hasFix = false" in s
assert 'id="dialDigital"' in s and ">0</text>" in s
assert 'transform="rotate(-135 150 150)"' in s
assert ">0 km/h</button>" in s
assert "Waiting for location permission" in s
assert "Location denied" in s and "speed 0" in s
assert "const val = showSpeed ? toUnit(smoothMps) : 0" in s
assert "hasFix && !locationDenied" in s
assert "clearWatch" in s
assert "d > (lastFix.acc || 0) + c.accuracy" in s
print("ok v1.1.5 mirror-removed reset-centered")
