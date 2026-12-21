#!/bin/sh
# Runs inside the lab container with --network none. Writes process events to /out.
set -e
T="strace -f -qq -e trace=execve,clone,clone3,fork,vfork"
prep() { rm -rf /work/$1 && cp -r /lab/$2 /work/$1 && cd /work/$1 && git init -q && \
  git remote add origin https://github.com/lab-org/lab-repo.git && git add -A && \
  git -c user.name=lab -c user.email=lab@lab.test commit -qm lab && cd /work; }
prep fork fork
for v in v0.3.85 v0.3.87; do
  rm -f /tmp/plumber-lab-PWNED.txt
  (cd /work/fork && GITHUB_TOKEN=lab-dummy-token $T -o /tmp/tr-exploit-$v.log /opt/plumber/$v/plumber analyze --print=false >/dev/null 2>&1 || true)
  echo "== $v RCE marker:"; cat /tmp/plumber-lab-PWNED.txt 2>/dev/null || echo "(none: not executed)"
done
prep benign fork && rm -rf /work/benign/tools && sed -i 's#gitleaksPath: ./tools/gitleaks#gitleaksPath: gitleaks#' /work/benign/.plumber.yaml
(cd /work/benign && $T -o /tmp/tr-benign.log /opt/plumber/v0.3.85/plumber analyze --print=false >/dev/null 2>&1 || true)
for f in exploit-v0.3.85 exploit-v0.3.87 benign; do python3 /lab/strace2events.py /tmp/tr-$f.log > /out/$f.jsonl; done
mkdir -p /tmp/plumber-lab-secret && echo "CI_JOB_TOKEN=lab-fake-token-123" > /tmp/plumber-lab-secret/token.env
for v in v0.3.85 v0.3.87; do echo "== $v include:local"; /opt/plumber/$v/labinclude /lab/glfork 2>/dev/null | grep -v "^time=" | head -4; done
