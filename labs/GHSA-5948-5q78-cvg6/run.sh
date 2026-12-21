#!/bin/sh
# CI entry point: build, start, run the lab steps against both versions, save split access logs.
set -eu
cd "$(dirname "$0")"
mkdir -p capture/ci
trap 'echo "--- container logs (last 60 lines each)"; for s in pretalx-vulnerable pretalx-patched; do docker compose logs --no-log-prefix "$s" 2>&1 | tail -60; done' EXIT
docker compose up -d --build --wait redis pretalx-vulnerable pretalx-patched
docker compose --profile attack build attacker
for t in vulnerable patched; do
  docker compose --profile attack run --rm attacker sh /lab/steps.sh "http://pretalx-$t:8000" | tee "capture/ci/steps-$t.txt"
  docker compose logs --no-log-prefix "pretalx-$t" > "capture/ci/server-$t.log" 2>&1
  python3 split_log.py "capture/ci/server-$t.log" "capture/ci/benign-$t.log" "capture/ci/exploit-$t.log"
  (cd ../.. && python3 -m pipeline.access2events "labs/GHSA-5948-5q78-cvg6/capture/ci/benign-$t.log") > "capture/ci/benign-$t.jsonl"
  (cd ../.. && python3 -m pipeline.access2events "labs/GHSA-5948-5q78-cvg6/capture/ci/exploit-$t.log") > "capture/ci/exploit-$t.jsonl"
done
grep -q "SCRIPT EXECUTED" capture/ci/steps-vulnerable.txt || { echo "FAIL: exploit did not run on 2026.1.2"; exit 1; }
if grep -q "SCRIPT EXECUTED" capture/ci/steps-patched.txt; then echo "FAIL: script ran on 2026.2.0"; exit 1; fi
docker compose --profile attack down -v
trap - EXIT
echo "lab GHSA-5948-5q78-cvg6: vulnerable executes, patched blocks"
