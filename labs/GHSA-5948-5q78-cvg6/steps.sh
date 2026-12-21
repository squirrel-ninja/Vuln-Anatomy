#!/bin/sh
# Lab steps against ONE pretalx lab instance: benign traffic, then our exploit, then the organiser bot.
# Marker requests (?lab-phase=...) split the server's access log into benign and exploit captures.
# Usage: sh steps.sh http://pretalx-vulnerable:8000   (lab hosts only; the scripts refuse anything else)
set -eu
BASE="$1"; HERE=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python3}
mark() { $PY -c "import urllib.request,sys; urllib.request.urlopen(sys.argv[1]).read()" "$BASE/labcon/?lab-phase=$1"; }
mark benign-start
$PY "$HERE/benign.py" --base "$BASE" --code BENIGN
node "$HERE/organiser_bot.js" --base "$BASE" --code BENIGN
mark exploit-start
$PY "$HERE/exploit.py" --base "$BASE" --code XSSLAB
node "$HERE/organiser_bot.js" --base "$BASE" --code XSSLAB ${SHOT:+--screenshot "$SHOT"}
# phase 3: gadget only (no uploads) -> shows whether the sanitiser fix alone stops htmx from acting
$PY "$HERE/exploit.py" --base "$BASE" --code XSSLAB --gadget-only /labcon/
node "$HERE/organiser_bot.js" --base "$BASE" --code XSSLAB
mark end
