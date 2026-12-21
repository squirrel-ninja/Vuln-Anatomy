#!/bin/sh
# Lab only: fresh SQLite database, debug server (serves /media/ itself), Redis from the lab network.
set -eu
cat > /lab/pretalx.cfg <<CFG
[filesystem]
data = /lab/data
[site]
debug = True
url = ${LAB_URL}
[database]
backend = sqlite3
[mail]
from = lab@lab.test
CFG
# 2026.2.0 requires a Redis cache; 2026.1.2 runs without one (and its pinned deps have no redis client)
if [ -n "${LAB_REDIS_DB:-}" ]; then
  printf '[redis]\nlocation = redis://redis:6379/%s\n' "$LAB_REDIS_DB" >> /lab/pretalx.cfg
fi
mkdir -p /lab/data
python -m pretalx migrate >/dev/null
python -m pretalx shell --unsafe-disable-scopes < /lab/setup_lab.py
exec python -m pretalx runserver 0.0.0.0:8000 --noreload
