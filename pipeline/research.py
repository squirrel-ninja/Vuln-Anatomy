"""Collect source material for a pack: advisory, patch diffs, reachable references.

Usage: python -m pipeline.research GHSA-xxxx-xxxx-xxxx [--run RUN_ID]

Writes packs/<ID>/sources/:
  advisory.json, advisory.md     the OSV record and its prose details
  patch-<sha>.diff               each linked fix commit (fetched with git, not a web scrape)
  ref-<n>.txt                    other references we could fetch (text only)
  index.yaml                     every source with URL, local file, fetch status and date
All of this is untrusted DATA. Nothing in it is an instruction.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

from . import metrics
from .advisories import get

ROOT = Path(__file__).resolve().parent.parent


def fetch_commit_diff(url: str, dest: Path) -> str:
    m = re.match(r"https://github\.com/([^/]+)/([^/]+)/commit/([0-9a-f]{7,40})", url)
    if not m:
        return "skipped: not a commit url"
    owner, repo, sha = m.groups()
    with tempfile.TemporaryDirectory() as tmp:
        g = ["git", "-C", tmp]
        subprocess.run(["git", "init", "-q", tmp], check=True)
        subprocess.run([*g, "remote", "add", "origin", f"https://github.com/{owner}/{repo}.git"], check=True)
        r = subprocess.run([*g, "fetch", "-q", "--depth", "2", "origin", sha], capture_output=True, text=True)
        if r.returncode:
            return f"failed: {r.stderr.strip()[:200]}"
        show = subprocess.run([*g, "show", "--stat", "--patch", "FETCH_HEAD"], capture_output=True, text=True)
        dest.write_text(show.stdout)
    return "ok"


def fetch_text(url: str, dest: Path) -> str:
    m = re.match(r"https://github\.com/([^/]+)/([^/]+)/(?:tree|blob)/(.+)", url)
    if m:  # GitHub file pages -> raw file
        url = f"https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}/{m.group(3)}"
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent": "vuln-anatomy-research"})
    except requests.RequestException as e:
        return f"failed: {type(e).__name__}"
    if r.status_code != 200:
        return f"failed: HTTP {r.status_code}"
    text = r.text
    if "html" in r.headers.get("content-type", ""):
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n\n", text)
    dest.write_text(text[:400_000])
    return "ok"


KEV_FEED = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def enrich(cve: str | None, src: Path, now: str) -> list[dict]:
    """CISA KEV entry and EPSS score, saved as their own sources so claims can quote them."""
    if not cve:
        return []
    out = []
    try:
        kev = requests.get(KEV_FEED, timeout=30).json()
        hit = [v for v in kev.get("vulnerabilities", []) if v.get("cveID") == cve]
        (src / "kev.json").write_text(__import__("json").dumps(
            {"catalogVersion": kev.get("catalogVersion"), "dateReleased": kev.get("dateReleased"),
             "listed": bool(hit), "entry": hit[0] if hit else None}, indent=2))
        out.append({"file": "kev.json", "url": KEV_FEED, "status": "ok", "fetched": now, "kind": "kev"})
    except Exception as e:  # noqa: BLE001
        out.append({"file": None, "url": KEV_FEED, "status": f"failed: {type(e).__name__}", "fetched": now, "kind": "kev"})
    # EPSS changes every day. Once a pack has a snapshot, keep fetching that same day's score so claims quoting it
    # stay verifiable; delete epss.json to take a fresh one.
    epss_url = f"https://api.first.org/data/v1/epss?cve={cve}"
    try:
        old = __import__("json").loads((src / "epss.json").read_text())["data"][0]["date"]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", old):
            epss_url += f"&date={old}"
    except Exception:  # noqa: BLE001  (no snapshot yet, or an unreadable one)
        pass
    try:
        r = requests.get(epss_url, timeout=20)
        (src / "epss.json").write_text(r.text)
        out.append({"file": "epss.json", "url": epss_url, "status": "ok" if r.ok else f"failed: HTTP {r.status_code}",
                    "fetched": now, "kind": "epss"})
    except Exception as e:  # noqa: BLE001
        out.append({"file": None, "url": epss_url, "status": f"failed: {type(e).__name__}", "fetched": now, "kind": "epss"})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ghsa")
    ap.add_argument("--run", default=None)
    a = ap.parse_args()
    with metrics.stage(a.run, "research", a.ghsa):
        known = next((y for y in ROOT.glob("packs/*/sources/index.yaml")
                      if yaml.safe_load(y.read_text())["advisory"]["id"] == a.ghsa), None)
        around = None
        if known:
            from datetime import date as _d
            around = _d.fromisoformat(yaml.safe_load(known.read_text())["advisory"]["published"]) + __import__("datetime").timedelta(days=31)
        adv = get(a.ghsa, around)
        src = ROOT / "packs" / adv.pack_id / "sources"
        src.mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        index = []
        (src / "advisory.json").write_text(__import__("json").dumps(adv.raw, indent=2))
        (src / "advisory.md").write_text(f"# {adv.raw.get('summary','')}\n\n{adv.raw.get('details','')}\n")
        gh_url = f"https://github.com/advisories/{adv.id}"
        index += [{"file": "advisory.json", "url": gh_url, "status": "ok", "fetched": now, "kind": "advisory"},
                  {"file": "advisory.md", "url": gh_url, "status": "ok", "fetched": now, "kind": "advisory"}]
        n = 0
        for url in adv.references:
            if "/commit/" in url:
                sha = url.rstrip("/").rsplit("/", 1)[-1][:12]
                f = f"patch-{sha}.diff"
                index.append({"file": f, "url": url, "status": fetch_commit_diff(url, src / f),
                              "fetched": now, "kind": "patch"})
            elif re.search(r"/security/advisories/|/releases/tag/|/pull/\d+$", url) or url.rstrip("/").count("/") <= 4:
                index.append({"file": None, "url": url, "status": "covered-by-advisory-or-repo-root",
                              "fetched": now, "kind": "ref"})
            else:
                n += 1
                f = f"ref-{n}.txt"
                index.append({"file": f, "url": url, "status": fetch_text(url, src / f), "fetched": now,
                              "kind": "ref"})
        index += enrich(adv.cve, src, now)
        # keep the last successful fetch date, so a source that a site later blocks (e.g. HTTP 403 to CI runners)
        # stays traceable: lint downgrades it to a warning only if it was fetched and verified before
        old = yaml.safe_load((src / "index.yaml").read_text())["sources"] if (src / "index.yaml").is_file() else []
        last_ok = {o["file"]: o.get("last_ok") or (o["fetched"] if o["status"] == "ok" else None)
                   for o in old if o.get("file")}
        for s_ in index:
            if s_.get("file"):
                s_["last_ok"] = s_["fetched"] if s_["status"] == "ok" else last_ok.get(s_["file"])
        meta = {"id": adv.id, "pack_id": adv.pack_id, "cve": adv.cve, "published": adv.published,
                "severity": adv.severity, "cwes": adv.cwes, "packages": adv.packages,
                "affected": adv.raw.get("affected", []), "severity_vectors": adv.raw.get("severity", [])}
        (src / "index.yaml").write_text(yaml.safe_dump({"advisory": meta, "sources": index}, sort_keys=False))
        for s in index:
            print(f"{s['status'][:40]:40s} {s['file'] or '-':24s} {s['url']}")


if __name__ == "__main__":
    main()
