"""Quality gates for a pack. Exit code 1 on any failure.

Usage: python -m pipeline.lint packs/<ID> [--run RUN_ID]

Checks:
  brief     brief.yaml matches the schema; every claim's quote is an exact substring of its source
  script    script.md / shorts/*.md cite only existing claims ([C1]); no filler phrases; detail density
  policy    titles, descriptions and scripts avoid attack-framing terms; required chapters present
  novelty   the hook type differs from the previous episode; script isn't a near-duplicate of past ones
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

import jsonschema
import yaml

from . import metrics

ROOT = Path(__file__).resolve().parent.parent

FILLER = [
    "in today's digital landscape", "in today's world", "let's dive in", "dive deep", "delve",
    "game-changer", "game changer", "it's important to note", "in conclusion", "unlock the power",
    "buckle up", "without further ado", "a testament to", "ever-evolving", "navigating the",
    "in the realm of", "smash that like", "the world of cybersecurity", "stay tuned",
]
POLICY_BANNED = [
    "how to hack", "hack any", "hack into", "free access", "crack", "bypass paywall", "steal",
    "take over any", "own any server", "exploit any", "dox", "botnet", "undetectable",
]
REQUIRED_CHAPTERS = ["root cause", "detection", "fix"]


def _index_entry(pack: Path, name: str) -> dict | None:
    idx = pack / "sources" / "index.yaml"
    if not idx.is_file():
        return None
    return next((s for s in yaml.safe_load(idx.read_text()).get("sources", []) if s.get("file") == name), None)


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, area, msg):
        self.errors.append(f"[{area}] {msg}")

    def warn(self, area, msg):
        self.warnings.append(f"[{area}] {msg}")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def check_brief(pack: Path, r: Report) -> dict:
    f = pack / "brief.yaml"
    if not f.exists():
        r.err("brief", "brief.yaml missing")
        return {}
    brief = yaml.safe_load(f.read_text())
    schema = json.loads((ROOT / "schemas" / "brief.schema.json").read_text())
    for e in jsonschema.Draft202012Validator(schema).iter_errors(brief):
        r.err("brief", f"schema: {'/'.join(map(str, e.path))}: {e.message}")
    seen = set()
    for c in brief.get("claims", []):
        cid = c.get("id")
        if cid in seen:
            r.err("brief", f"duplicate claim id {cid}")
        seen.add(cid)
        src = pack / "sources" / c.get("source", "")
        if not src.is_file():
            entry = _index_entry(pack, c.get("source", ""))
            if entry and str(entry.get("status", "")).startswith("failed") and entry.get("last_ok"):
                r.warn("brief", f"{cid}: source '{c['source']}' unavailable in this run ({entry['status']}); "
                                f"quote last verified against a copy fetched {entry['last_ok']}")
            else:
                r.err("brief", f"{cid}: source file '{c.get('source')}' not found (run pipeline.research)")
            continue
        if norm(c.get("quote", "")) not in norm(src.read_text(errors="replace")):
            r.err("brief", f"{cid}: quote not found verbatim in {c['source']}: \"{c.get('quote','')[:80]}\"")
    return brief


def _flat(s: str) -> str:
    return re.sub(r"[\'\u2019]", "", s.lower())


def check_text(name: str, text: str, claim_ids: set[str], r: Report, need_chapters: bool) -> None:
    low = text.lower()
    for p in FILLER:
        if _flat(p) in _flat(text):
            r.err("slop", f"{name}: filler phrase \"{p}\"")
    for p in POLICY_BANNED:
        if re.search(rf"\b{re.escape(p)}\b", low):
            r.err("policy", f"{name}: attack-framing term \"{p}\"")
    cited = set(re.findall(r"\[(C\d+)\]", text))
    for c in cited - claim_ids:
        r.err("facts", f"{name}: cites unknown claim {c}")
    words = len(re.findall(r"\w+", text))
    if words > 80 and len(cited) < max(3, words // 150):
        r.warn("facts", f"{name}: only {len(cited)} claim citations for {words} words")
    if need_chapters:
        heads = " ".join(re.findall(r"^#+\s*(.+)$", text, flags=re.M)).lower()
        for ch in REQUIRED_CHAPTERS:
            if ch not in heads:
                r.err("policy", f"{name}: required chapter '{ch}' missing")
        first = norm(re.sub(r"^#.*$", "", text, flags=re.M))[:400].lower()
        if not re.search(r"\b(detect|fix|defend|patch|understand|learn)\w*", first):
            r.err("policy", f"{name}: opening doesn't state the educational purpose (detect/fix/learn)")


def check_novelty(pack: Path, r: Report) -> None:
    concept = pack / "creative" / "concept.md"
    script = pack / "script.md"
    if not concept.exists() or not script.exists():
        return
    hook = re.search(r"^hook_type:\s*(\S+)", concept.read_text(), flags=re.M)
    others = sorted(p for p in (ROOT / "packs").iterdir() if p != pack and (p / "script.md").exists())
    if hook and others:
        prev = others[-1] / "creative" / "concept.md"
        if prev.exists():
            ph = re.search(r"^hook_type:\s*(\S+)", prev.read_text(), flags=re.M)
            if ph and ph.group(1) == hook.group(1):
                r.err("novelty", f"hook type '{hook.group(1)}' repeats the previous episode ({others[-1].name})")
    mine = script.read_text()
    for o in others:
        ratio = difflib.SequenceMatcher(None, mine, (o / "script.md").read_text()).ratio()
        if ratio > 0.55:
            r.err("novelty", f"script is {ratio:.0%} similar to {o.name}")


def lint(pack: Path) -> Report:
    r = Report()
    brief = check_brief(pack, r)
    ids = {c["id"] for c in brief.get("claims", []) if "id" in c}
    if (pack / "script.md").exists():
        check_text("script.md", (pack / "script.md").read_text(), ids, r, need_chapters=True)
    for s in sorted((pack / "shorts").glob("*.md")) if (pack / "shorts").exists() else []:
        check_text(f"shorts/{s.name}", s.read_text(), ids, r, need_chapters=False)
    meta = pack / "publish.yaml"
    if meta.exists():
        m = yaml.safe_load(meta.read_text()) or {}
        for k in ("title", "description"):
            check_text(f"publish.{k}", str(m.get(k, "")), ids | {"C0"}, r, need_chapters=False)
    check_novelty(pack, r)
    return r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("--run")
    a = ap.parse_args()
    pack = Path(a.pack).resolve()
    with metrics.stage(a.run, "lint", pack.name) as m:
        r = lint(pack)
        m["errors"], m["warnings"] = len(r.errors), len(r.warnings)
        m["result"] = "pass" if not r.errors else "fail"
    for w in r.warnings:
        print("WARN ", w)
    for e in r.errors:
        print("ERROR", e)
    print(f"{pack.name}: {len(r.errors)} errors, {len(r.warnings)} warnings")
    sys.exit(1 if r.errors else 0)


if __name__ == "__main__":
    main()
