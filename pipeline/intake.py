"""Score recent advisories and list candidates for packs and videos.

Usage: python -m pipeline.intake [--days 4] [--json]
"""
from __future__ import annotations

import argparse
import json
from datetime import date, timedelta

import requests

from .advisories import Advisory, load

SEVERITY = {"CRITICAL": 40, "HIGH": 25, "MODERATE": 8, "LOW": 0}
# Bug classes that make strong, labbable episodes (CWE -> weight)
CLASS_BONUS = {"CWE-22": 12, "CWE-78": 15, "CWE-94": 15, "CWE-502": 15, "CWE-918": 12,
               "CWE-89": 12, "CWE-434": 8, "CWE-400": 6, "CWE-409": 8, "CWE-770": 6,
               "CWE-79": 2, "CWE-73": 8}


OSV = "https://api.osv.dev/v1/vulns/"


def first_public(adv: Advisory) -> tuple[str, str]:
    """Earliest publish date across the GHSA record and its aliases in OSV (CVE, PYSEC, GO-...).

    GitHub's reviewed date can lag the real disclosure by weeks, so freshness uses this instead.
    """
    dates = [(adv.published, adv.id)]
    for alias in adv.raw.get("aliases", []):
        try:
            r = requests.get(OSV + alias, timeout=15)
            if r.ok and r.json().get("published"):
                dates.append((r.json()["published"][:10], alias))
        except requests.RequestException:
            pass
    try:  # related records (e.g. a PYSEC entry) only appear on the alias side
        r = requests.get(OSV + adv.id, timeout=15)
        for rel in (r.json().get("aliases", []) + r.json().get("related", [])) if r.ok else []:
            rr = requests.get(OSV + rel, timeout=15)
            if rr.ok and rr.json().get("published"):
                dates.append((rr.json()["published"][:10], rel))
    except requests.RequestException:
        pass
    return min(dates)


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
    since = (date.today() - timedelta(days=a.days)).isoformat()
    advs = [x for x in load(date.today() - timedelta(days=a.days)) if SEVERITY.get(x.severity, 0) >= floor]
    fresh = []
    for x in advs:
        fp, src = first_public(x)
        x.raw["_first_public"], x.raw["_first_public_source"] = fp, src
        if fp >= since:
            fresh.append(x)
        else:
            print(f"skip {x.pack_id}: first public {fp} via {src} (older than {since})")
    rows = sorted(((score(x), x) for x in fresh), key=lambda r: -r[0][0])
    if a.json:
        print(json.dumps([{"id": x.id, "pack_id": x.pack_id, "score": s, "why": w, "published": x.published, "first_public": x.raw["_first_public"],
                           "severity": x.severity, "packages": x.packages, "summary": x.raw.get("summary")}
                          for (s, w), x in rows], indent=2))
        return
    for (s, w), x in rows:
        print(f"{s:3d}  {x.pack_id:22s} {x.raw['_first_public']}  {'/'.join(sorted(x.ecosystems)):10s} "
              f"{x.raw.get('summary','')[:70]}\n     {'; '.join(w)}")


if __name__ == "__main__":
    main()
