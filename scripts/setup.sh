#!/usr/bin/env bash
# One-step, idempotent setup for any fresh session or machine (Linux, Debian/Ubuntu).
#   bash scripts/setup.sh          # system libs (if missing) + .venv with pinned Python packages
# Safe to re-run: skips what is already there. Also run by the Claude Code SessionStart hook (.claude/settings.json).
set -euo pipefail
cd "$(dirname "$0")/.."

need_apt=()
for pkg in libpango1.0-dev libcairo2-dev pkg-config ffmpeg; do
  dpkg -s "$pkg" >/dev/null 2>&1 || need_apt+=("$pkg")
done
if [ ${#need_apt[@]} -gt 0 ] && command -v apt-get >/dev/null; then
  SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
  $SUDO apt-get update -q && $SUDO apt-get install -y -q "${need_apt[@]}"
fi

PY=${PYTHON:-python3}
[ -x .venv/bin/python ] || "$PY" -m venv .venv
stamp=.venv/.requirements.sha
want=$(cat requirements.txt $([ -f requirements.lock ] && echo requirements.lock) | sha256sum | cut -d" " -f1)
if [ "$(cat "$stamp" 2>/dev/null)" != "$want" ]; then
  .venv/bin/pip install -q --upgrade pip
  if [ -f requirements.lock ]; then .venv/bin/pip install -q -r requirements.lock
  else .venv/bin/pip install -q -r requirements.txt; fi
  echo "$want" > "$stamp"
fi
.venv/bin/python -c "import manim, yaml, jsonschema, PIL; print('setup ok: manim', manim.__version__)"
