"""Local mirror of the GitHub Advisory Database (github/advisory-database).

The REST /advisories endpoint is not reachable from cloud sessions, so we sparse-clone the public
database repo (github.com is reachable) and read the OSV-format JSON files directly.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

REPO_URL = "https://github.com/github/advisory-database.git"
CACHE = Path(__file__).resolve().parent.parent / ".cache" / "advisory-database"
ECOSYSTEMS = {"Maven", "PyPI", "Go"}


def _months(since: date, until: date) -> list[str]:
    out, d = [], date(since.year, since.month, 1)
    while d <= until:
        out.append(f"advisories/github-reviewed/{d.year}/{d.month:02d}")
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return out


def sync(since: date, until: date | None = None) -> Path:
    """Clone or update the sparse mirror so it covers every month in [since, until]."""
    until = until or date.today()
    paths = _months(since, until)
    if not (CACHE / ".git").exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
                        REPO_URL, str(CACHE)], check=True)
    else:
        # The upstream repo is rebuilt daily, so fetch the newest snapshot and reset to it (never merge).
        subprocess.run(["git", "-C", str(CACHE), "fetch", "-q", "--depth", "1", "origin", "main"], check=True)
        subprocess.run(["git", "-C", str(CACHE), "reset", "-q", "--hard", "FETCH_HEAD"], check=True)
    subprocess.run(["git", "-C", str(CACHE), "sparse-checkout", "set", *paths], check=True)
    return CACHE


@dataclass
class Advisory:
    raw: dict

    @property
    def id(self) -> str:
        return self.raw["id"]

    @property
    def cve(self) -> str | None:
        return next((a for a in self.raw.get("aliases", []) if a.startswith("CVE-")), None)

    @property
    def pack_id(self) -> str:
        return self.cve or self.id

    @property
    def published(self) -> str:
        return self.raw.get("published", "")[:10]

    @property
    def severity(self) -> str:
        return self.raw.get("database_specific", {}).get("severity", "")

    @property
    def cwes(self) -> list[str]:
        return self.raw.get("database_specific", {}).get("cwe_ids", [])

    @property
    def ecosystems(self) -> set[str]:
        return {a["package"]["ecosystem"] for a in self.raw.get("affected", [])}

    @property
    def packages(self) -> list[str]:
        return sorted({a["package"]["name"] for a in self.raw.get("affected", [])})

    @property
    def has_fix(self) -> bool:
        return any(e.get("fixed") for a in self.raw.get("affected", [])
                   for r in a.get("ranges", []) for e in r.get("events", []))

    @property
    def references(self) -> list[str]:
        return [r["url"] for r in self.raw.get("references", [])]

    @property
    def patch_commits(self) -> list[str]:
        return [u for u in self.references if "/commit/" in u and "github.com" in u]


def load(since: date, until: date | None = None, ecosystems: set[str] = ECOSYSTEMS) -> list[Advisory]:
    root = sync(since, until)
    until = until or date.today()
    out = []
    for f in (root / "advisories" / "github-reviewed").glob("*/*/*/*.json"):
        adv = Advisory(json.loads(f.read_text()))
        if not (since.isoformat() <= adv.published <= until.isoformat()):
            continue
        if adv.raw.get("withdrawn"):
            continue
        if ecosystems and not adv.ecosystems & ecosystems:
            continue
        out.append(adv)
    return out


def get(ghsa_id: str, around: date | None = None) -> Advisory:
    """Find an advisory; `around` is its publish date if known (defaults to the last two months)."""
    around = around or date.today()
    root = sync(around - timedelta(days=62), around)
    hits = list((root / "advisories" / "github-reviewed").glob(f"*/*/{ghsa_id}/{ghsa_id}.json"))
    if not hits:
        raise SystemExit(f"{ghsa_id} not found in the last two months of the mirror")
    return Advisory(json.loads(hits[0].read_text()))
