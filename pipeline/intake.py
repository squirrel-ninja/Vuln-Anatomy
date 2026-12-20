"""Score recent advisories and list candidates for packs and videos.

Usage: python -m pipeline.intake [--days 4] [--json]
"""
from __future__ import annotations

import argparse
import json
from datetime import date, timedelta

from .advisories import Advisory, load

SEVERITY = {"CRITICAL": 40, "HIGH": 25, "MODERATE": 8, "LOW": 0}
# Bug classes that make strong, labbable episodes (CWE -> weight)
CLASS_BONUS = {"CWE-22": 12, "CWE-78": 15, "CWE-94": 15, "CWE-502": 15, "CWE-918": 12,
               "CWE-89": 12, "CWE-434": 8, "CWE-400": 6, "CWE-409": 8, "CWE-770": 6,
               "CWE-79": 2, "CWE-73": 8}


def score(adv: Advisory) -> tuple[int, list[str]]:
    why = []
    s = SEVERITY.get(adv.severity, 0)
    why.append(f"severity {adv.severity}")
    bonus = max((CLASS_BONUS.get(c, 0) for c in adv.cwes), default=0)
    if bonus:
        s += bonus
        why.append(f"bug class {','.join(adv.cwes)}")
    if adv.has_fix:
        s += 10
        why.append("fix available")
    else:
        why.append("NO FIX: explainer + workaround only")
    if adv.patch_commits:
        s += 10
        why.append("patch commit linked")
    if adv.cve:
        s += 3
    return s, why


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=4)
    ap.add_argument("--min-severity", default="HIGH")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    floor = SEVERITY[a.min_severity]
    advs = [x for x in load(date.today() - timedelta(days=a.days)) if SEVERITY.get(x.severity, 0) >= floor]
    rows = sorted(((score(x), x) for x in advs), key=lambda r: -r[0][0])
    if a.json:
        print(json.dumps([{"id": x.id, "pack_id": x.pack_id, "score": s, "why": w, "published": x.published,
                           "severity": x.severity, "packages": x.packages, "summary": x.raw.get("summary")}
                          for (s, w), x in rows], indent=2))
        return
    for (s, w), x in rows:
        print(f"{s:3d}  {x.pack_id:22s} {x.published}  {'/'.join(sorted(x.ecosystems)):10s} "
              f"{x.raw.get('summary','')[:70]}\n     {'; '.join(w)}")


if __name__ == "__main__":
    main()
