# gps-speedometer

Private backup of the GPS Speedometer HUD service that runs on the home
server (NUC, `/home/avanek/speedometer-hud`, OpenRC service
`speedometer-hud`). A persistent, ad-free GPS speed HUD served over
Tailscale HTTPS. Built December 3, 2026, alongside PaceRadar and the
Decibel Meter.

## Files

- `server.py` — the Python service (serves the page and the speed API)
- `index.html` — the single-page web UI
- `speedometer-hud.initd` — the OpenRC service definition (installed at
  `/etc/init.d/speedometer-hud` on the server)

## NOT in this repo (by design)

- `server.log`, `server-error.log` — runtime logs; they live only on the
  server.

## Audit note

Both code files were scanned for embedded credentials before pushing
(Dec 5, 2026): none found — the service uses no API keys, tokens, or
config files. Production code on the server remains the source of truth;
this repo is a safety copy, not a deploy source.
