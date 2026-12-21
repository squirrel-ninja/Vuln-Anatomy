# pretalx lab server. Build args pick the version: 2026.1.2 (vulnerable, py3.12) or 2026.2.0 (fixed, needs py3.13).
ARG PY=3.12
FROM python:${PY}-slim
ARG VERSION=2026.1.2
RUN apt-get update && apt-get install -y --no-install-recommends gettext && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
COPY requirements-${VERSION}.txt /lab/requirements.txt
RUN pip install --no-cache-dir -r /lab/requirements.txt
COPY setup_lab.py entrypoint.sh /lab/
ENV PRETALX_CONFIG_FILE=/lab/pretalx.cfg
HEALTHCHECK --interval=5s --timeout=5s --retries=60 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/labcon/')"
CMD ["sh", "/lab/entrypoint.sh"]
