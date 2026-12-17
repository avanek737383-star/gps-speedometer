import pathlib
s=pathlib.Path("index.html").read_text()
assert "uMph" not in s and "unit-switch" not in s
assert "max(92px" in s
assert "speedAlt" in s and "unit === 'mph' ? 'kmh' : 'mph'" in s
assert "btnMirror" in s and "btnResetTrip" in s
assert pathlib.Path("VERSION").read_text().strip()=="1.1.2"
assert "90 : 150" in s and 'width="76"' in s
print("ok")

assert 'body.stale' in s and 'text-align: center' in s
