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
[redis]
location = redis://redis:6379/${LAB_REDIS_DB}
[mail]
from = lab@lab.test
CFG
mkdir -p /lab/data
python -m pretalx migrate >/dev/null
python -m pretalx rebuild >/dev/null
python -m pretalx shell --unsafe-disable-scopes < /lab/setup_lab.py
exec python -m pretalx runserver 0.0.0.0:8000 --noreload
