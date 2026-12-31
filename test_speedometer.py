import pathlib
s=pathlib.Path("index.html").read_text()
assert "uMph" not in s and "unit-switch" not in s
assert "max(3.25rem, calc(env(safe-area-inset-top) + 2.5rem))" in s  # v1.3.0 header up
assert "speedAlt" in s and "unit === 'mph' ? 'kmh' : 'mph'" in s
assert "btnMirror" not in s and "Mirror HUD" not in s and "mirrored" not in s and "btnResetTrip" in s
assert "justify-content: center" in s and "width: 100%" in s  # Reset Trip centered
assert pathlib.Path("VERSION").read_text().strip()=="1.3.0"
assert "90 : 150" in s and 'width="76"' in s
print("ok")

assert 'body.stale' in s and 'text-align: center' in s
# v1.1.3: 0 until location is allowed and a real fix arrives; no placeholder speed
assert "v1.3.0" in s
assert "demo" not in s.lower()
assert "let targetMps = 0" in s and "let displayMps = 0" in s and "let hasFix = false" in s
assert "smoothMps" not in s  # per-fix decay average is gone (3-2-1-0 lag)
assert 'id="dialDigital"' in s and ">0</text>" in s
assert 'transform="rotate(-135 150 150)"' in s
assert 'id="speedAltValue">0 km/h</span>' in s and "Tap to switch" in s
assert "Waiting for location permission" in s
assert "Location denied" in s and "speed 0" in s
assert "const val = showSpeed ? toUnit(displayMps) : 0" in s
assert "hasFix && !locationDenied" in s
assert "clearWatch" in s
assert "d > (lastFix.acc || 0) + c.accuracy" in s
print("ok v1.1.9 mirror-removed reset-centered")

# v1.1.7: universally smooth needle. Andrew's Dec 26 road test of v1.1.6:
# it smoothly jumped reading-to-reading but paused between 1Hz GPS fixes,
# unlike a real car. Now: predict speed between fixes (smoothed/clamped
# acceleration, decaying horizon) + critically damped spring needle, loop
# running while GPS is live. Exercise the actual code from index.html.
assert "requestAnimationFrame(animateNeedle)" in s and "kickNeedle()" in s
assert "maximumAge: 0" in s
assert "stepDisplay" not in s  # exponential chase (rush-pause-rush) is gone
import json, re, shutil, subprocess
if shutil.which("node"):
    fns = ""
    for name in ("filterSpeed", "gateSpeed", "estimateAccel", "predictSpeed", "stepNeedle"):
        m = re.search(r"function " + name + r"\b.*?^  }", s, re.S | re.M)
        assert m, name
        fns += m.group(0) + "\n"
    js = fns + """
const mph = m => m * 2.236936, mps = v => v / 2.236936;
// True speed profile, GPS fix once per second, needle at 60fps.
function sim(trueMph, secs, startMph) {
  let target = mps(startMph), accel = 0;
  let hist = [], raw = [], lastFix = -9; let prevTarget = target;
  let st = { pos: mps(startMph), vel: 0 };
  const rows = []; let pause = 0, maxVelJump = 0;
  for (let f = 0; f <= secs * 60; f++) {
    const t = f / 60;
    if (Math.abs(t - Math.round(t)) < 1e-9) {
      lastFix = t;
      let spd = mps(trueMph(t)); if (spd < 0.4) spd = 0;
      const gated = gateSpeed(hist, spd, raw); raw.push(spd); hist.push(gated);
      prevTarget = target;
      target = filterSpeed(target, gated, 1);
      accel = estimateAccel(accel, prevTarget, target, 1);
    }
    const pred = predictSpeed(target, accel, t - lastFix);
    const before = st.pos, velBefore = st.vel;
    st = stepNeedle(st.pos, st.vel, pred, 1 / 60);
    if (t >= 2 && t < 6 && Math.abs(st.pos - before) < 0.0008) pause++;
    if (t >= 1) maxVelJump = Math.max(maxVelJump, Math.abs(st.vel - velBefore));
    rows.push(+mph(st.pos).toFixed(3));
  }
  return { rows, pause, maxVelJump, peak: Math.max(...rows),
           final: rows[rows.length - 1], at: sec => rows[Math.round(sec * 60)] };
}
const acc = sim(t => Math.min(45, t * 6), 12, 0);    // brisk accel to cruise
const brk = sim(t => Math.max(0, 45 - t * 8), 8, 45); // hard braking to stop
const cruise = sim(() => 30, 4, 30);
console.log(JSON.stringify({
  stopTarget: filterSpeed(mps(3), 0, 1),
  predStop: predictSpeed(0, 3, 2),
  predAsymptote: +mph(predictSpeed(mps(30), 2, 60)).toFixed(2),
  accelClamp: estimateAccel(0, 0, 50, 1),
  accPause: acc.pause, brkPause: brk.pause,
  accMaxVelJump: +acc.maxVelJump.toFixed(3),
  accMono: acc.rows.slice(60, 420).every((v, i, a) => i === 0 || v >= a[i-1] - 0.001),
  brkMono: brk.rows.slice(60, 360).every((v, i, a) => i === 0 || v <= a[i-1] + 0.001),
  accAt5: acc.at(5), accPeak: acc.peak, accFinal: acc.final,
  brkAt3: brk.at(3), brkFinal: brk.final, brkZeroAt: brk.rows.indexOf(0) / 60,
  cruisePeak: cruise.peak, cruiseFinal: cruise.final,
}));
"""
    out = json.loads(subprocess.check_output(["node", "-e", js], text=True))
    assert out["stopTarget"] == 0 and out["predStop"] == 0
    assert out["predAsymptote"] < 36, out          # prediction cannot run away
    assert out["accelClamp"] <= 2.2, out             # clamped to car-plausible
    assert out["accPause"] == 0 and out["brkPause"] == 0, out  # never pauses mid-change
    assert out["accMono"] and out["brkMono"], out  # sweeps one way, no wobble
    assert 22 < out["accAt5"] < 30, out            # tracking brisk accel (true 30)
    assert out["accPeak"] < 46.5, out              # small overshoot into cruise
    assert abs(out["accFinal"] - 45) < 0.5, out    # settles on cruise speed
    assert 20 < out["brkAt3"] < 32, out  # calmer needle lags hard braking ~1s            # tracking hard braking (true 21)
    assert out["brkFinal"] == 0 and out["brkZeroAt"] < 7.5, out  # exactly 0, no tail
    assert out["cruisePeak"] == 30 and out["cruiseFinal"] == 30, out
    print("ok v1.1.7 smooth-needle", {k: out[k] for k in
          ("accPause", "brkPause", "accAt5", "accPeak", "brkAt3", "brkZeroAt")})
else:
    print("node not found; smooth-needle simulation skipped")

# v1.1.9: MPH 5s mid ticks/labels + obvious unit-toggle affordance.
assert "const stepMid = unit === 'mph' ? 5 : 10" in s
assert "isMid ? '2.2'" in s  # between minor 1.1 and major 3.2
assert "isMajor ? '18' : '11'" in s  # 5s labels same small size as KM/H mids
assert 'id="speedAltValue"' in s and "alt-unit-swap" in s
assert "Tap to switch speed units" in s and ".alt-unit-pill:active" in s
print("ok v1.1.9 mph-5s unit-toggle-affordance")

# v1.1.9: synced Jukebox mini-player under the dial.
assert 'id="juke"' in s and "/api/jukebox/api/playback" in s
print("ok v1.1.9 jukebox mini-player")

# v1.2.1: equal tick spacing -- no odd-mph skip around the 5s mid ticks.
assert "v % 2 !== 0" not in s, "uneven tick skip still present"
assert "Equal angular spacing" in s
print("ok v1.2.1 equal-tick-spacing")

assert "volumechange" not in s
print(1)
assert chr(39)+chr(115)+chr(101)+chr(101)+chr(107) in s

# v1.2.1 posted-limit sign + OSM lookup + manifest identity
assert 'id="limitSign"' in s and "border-radius: 14px" in s
assert "number only, no unit text" in s
assert "/api/speed-limit" in s and "overpass-api.de" in s and "valhalla1.openstreetmap.de/locate" in s and "limitMph * 1.609344" in s
srv = open("server.py").read()
assert '"id": "speedometer-hud"' in srv and "parse_maxspeed" in srv
assert "maxspeed:forward" in srv and "overpass" in srv
import importlib.util
spec = importlib.util.spec_from_file_location("spdsrv", "server.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
assert mod.parse_maxspeed("55 mph") == 55
assert abs(mod.parse_maxspeed("90") - 55.92) < 0.1
assert mod.parse_maxspeed("none") is None
print("ok v1.2.1 limit-sign")

# v1.3.0: heading badge mirroring limit sign + calm speed (Dec 31 drive
# 0->18->23->40->45->37) + header moved up.
assert 'id="headingSign"' in s and 'id="headingDir"' in s and "cardinalOf" in s
assert "right: 14px; top: 14px" in s and "#headingSign.held" in s
assert "headingHeld = true" in s and "spd > 1.4" in s  # held when stopped
assert "function gateSpeed" in s and "maxUp = 3.2 * dt" in s  # slew limit
assert "prev === 0 || !(dtSec > 0)) return spd" not in s  # no jump from 0
print("ok v1.3.0 heading-badge calm-speed header-up")
