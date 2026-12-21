# pretalx lab server. Build args pick the version: 2026.1.2 (vulnerable, py3.12) or 2026.2.0 (fixed, needs py3.13).
ARG PY=3.12
FROM python:${PY}-slim
ARG VERSION=2026.1.2
RUN apt-get update && apt-get install -y --no-install-recommends gettext && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
COPY requirements-${VERSION}.txt /lab/requirements.txt
RUN pip install --no-cache-dir -r /lab/requirements.txt
# 2026.1.2 builds its schedule-editor frontend with npm during `rebuild` (2026.2.0 ships it prebuilt).
# Static files land in the package's static.dist, so build them here, where the network is available.
COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && printf '[filesystem]\ndata = /lab/data\n[site]\ndebug = True\nurl = http://build.test\n[database]\nbackend = sqlite3\n' > /lab/build.cfg \
 && mkdir -p /lab/data && PRETALX_CONFIG_FILE=/lab/build.cfg python -m pretalx rebuild \
 && rm -rf /lab/data /lab/build.cfg
COPY setup_lab.py entrypoint.sh /lab/
ENV PRETALX_CONFIG_FILE=/lab/pretalx.cfg
# pretalx routes by host name, so the check must send the configured site host
HEALTHCHECK --interval=5s --timeout=5s --retries=60 \
  CMD python -c "import os, urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:8000/labcon/', headers={'Host': os.environ['LAB_URL'].split('//')[1]}))"
CMD ["sh", "/lab/entrypoint.sh"]
