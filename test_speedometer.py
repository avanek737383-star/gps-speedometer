import pathlib
s=pathlib.Path("index.html").read_text()
assert "uMph" not in s and "unit-switch" not in s
assert "max(7rem, calc(env(safe-area-inset-top) + 4.75rem))" in s
assert "speedAlt" in s and "unit === 'mph' ? 'kmh' : 'mph'" in s
assert "btnMirror" not in s and "Mirror HUD" not in s and "mirrored" not in s and "btnResetTrip" in s
assert "justify-content: center" in s and "width: 100%" in s  # Reset Trip centered
assert pathlib.Path("VERSION").read_text().strip()=="1.1.6"
assert "90 : 150" in s and 'width="76"' in s
print("ok")

assert 'body.stale' in s and 'text-align: center' in s
# v1.1.3: 0 until location is allowed and a real fix arrives; no placeholder speed
assert "v1.1.6" in s
assert "demo" not in s.lower()
assert "let targetMps = 0" in s and "let displayMps = 0" in s and "let hasFix = false" in s
assert "smoothMps" not in s  # per-fix decay average is gone (3-2-1-0 lag)
assert 'id="dialDigital"' in s and ">0</text>" in s
assert 'transform="rotate(-135 150 150)"' in s
assert ">0 km/h</button>" in s
assert "Waiting for location permission" in s
assert "Location denied" in s and "speed 0" in s
assert "const val = showSpeed ? toUnit(displayMps) : 0" in s
assert "hasFix && !locationDenied" in s
assert "clearWatch" in s
assert "d > (lastFix.acc || 0) + c.accuracy" in s
print("ok v1.1.6 mirror-removed reset-centered")

# v1.1.6: needle flows, stopped reads 0 without the 3-2-1 countdown.
# Exercise the actual filterSpeed/stepDisplay code from index.html in node.
assert "requestAnimationFrame(animateNeedle)" in s and "kickNeedle()" in s
assert "maximumAge: 0" in s
import json, re, shutil, subprocess
if shutil.which("node"):
    fns = ""
    for name in ("filterSpeed", "stepDisplay"):
        m = re.search(r"function " + name + r"\b.*?^  }", s, re.S | re.M)
        assert m, name
        fns += m.group(0) + "\n"
    js = fns + """
const mph = mps => mps * 2.236936, mps = v => v / 2.236936;
// Stopped reading zeroes the target immediately, from any speed.
console.log(JSON.stringify({
  stopTarget: filterSpeed(mps(3), 0, 1),
  // 7 -> 12 MPH: needle passes through in-between values, settles < 1s.
  rise: (() => { let d = mps(7); const seen = [];
    for (let t = 0; t < 90; t++) { d = stepDisplay(d, mps(12), 1/60); seen.push(+mph(d).toFixed(2)); }
    return seen; })(),
  // 3 MPH -> stopped: display reaches exactly 0 fast, no seconds-long tail.
  stop: (() => { let d = mps(3); const seen = [];
    for (let t = 0; t < 60; t++) { d = stepDisplay(d, 0, 1/60); seen.push(+mph(d).toFixed(2)); }
    return seen; })(),
}));
"""
    out = json.loads(subprocess.check_output(["node", "-e", js], text=True))
    assert out["stopTarget"] == 0
    rise = out["rise"]
    assert rise[0] > 7 and rise[0] < 8, rise[:3]          # flows, does not jump
    assert all(b >= a for a, b in zip(rise, rise[1:]))    # monotonic
    assert any(9 < v < 11 for v in rise)                  # passes through middle
    assert round(rise[59]) == 12                           # digital reads 12 within 1s
    assert rise[-1] == 12 and rise.index(12) < 75         # needle settles exactly <1.25s
    stop = out["stop"]
    assert stop.index(0) < 30, stop                       # 0 within 0.5s at 60fps
    assert all(v == 0 for v in stop[stop.index(0):])
    print("ok v1.1.6 needle-flow stop-zero", "rise[:5]=", rise[:5], "stop[:8]=", stop[:8])
else:
    print("node not found; needle-flow simulation skipped")
