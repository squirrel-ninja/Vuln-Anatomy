#!/bin/sh
# One command: build both plumber versions, attack them offline, write fresh process events.
set -e
cd "$(dirname "$0")"
cp ../../pipeline/strace2events.py .
docker build -q -t vuln-anatomy/plumber-lab .
mkdir -p capture/ci
docker run --rm --network none --cap-add SYS_PTRACE -v "$PWD/capture/ci:/out" vuln-anatomy/plumber-lab
rm -f strace2events.py
