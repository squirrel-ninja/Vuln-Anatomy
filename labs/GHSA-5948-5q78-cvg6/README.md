# Lab: pretalx stored XSS, speaker to organiser (GHSA-5948-5q78-cvg6)

> **Safety:** for learning and defence. Everything runs on an `internal: true` Docker network with no
> published ports. The scripts refuse any host that is not a lab container or localhost. The "payload" only
> sets a marker attribute and the page title; it reads nothing and sends nothing. The vulnerability is
> public and fixed in pretalx 2026.2.0.

## What it shows
| Phase | 2026.1.2 (vulnerable) | 2026.2.0 (fixed) |
|---|---|---|
| Benign: PDF/PNG/TXT/CSV resources, organiser browsing | works | works |
| Exploit: upload `.js` + `.html` resource, htmx gadget in the abstract, organiser opens the proposal | **script runs in the organiser session** | `.js` upload refused |
| Gadget only (no upload) | htmx swaps an attacker-chosen page into the DOM, no script | gadget stripped (`ALLOW_DATA_ATTR: false`) |

The organiser bot never clicks "Preview": the hidden preview is rendered on page load.

## Run
```sh
sh run.sh          # needs Docker; writes capture/ci/*
```
Local (no Docker): install both versions, seed with `setup_lab.py`, start `runserver`, then
`sh steps.sh http://127.0.0.1:8101` (see `entrypoint.sh` for the config).

## Files
- `exploit.py`: our speaker-side proof, written from the advisory and the patch diffs (no third-party PoC).
- `organiser_bot.js`: Playwright organiser that logs in and opens one proposal.
- `benign.py`: false-positive corpus. `steps.sh`: all phases with log markers. `split_log.py`: log splitter.
- Detection: `packs/GHSA-5948-5q78-cvg6/catch/rule.yml` (webserver) and `catch/hunt.sql` (database).
