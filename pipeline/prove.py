"""Prove Catch-lane rules against their lab captures, and generate SIEM conversions.

Usage: python -m pipeline.prove [labs/<ID> ...] [--run RUN_ID]
Fails (exit 1) if a rule misses an exploit capture or alerts on benign traffic.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from . import metrics
from .sigma_eval import Rule

ROOT = Path(__file__).resolve().parent.parent


def convert(rule_path: Path) -> dict[str, str]:
    from sigma.collection import SigmaCollection
    out = {}
    coll = SigmaCollection.from_yaml(rule_path.read_text())
    backends = []
    try:
        from sigma.backends.splunk import SplunkBackend
        backends.append(("splunk.spl", SplunkBackend()))
    except ImportError:
        pass
    try:
        from sigma.backends.elasticsearch import LuceneBackend
        backends.append(("elastic.lucene", LuceneBackend()))
    except ImportError:
        pass
    for name, be in backends:
        try:
            out[name] = "\n".join(map(str, be.convert(coll)))
        except Exception as e:  # noqa: BLE001
            out[name] = f"# conversion failed: {type(e).__name__}: {e}"
    return out


def prove(lab: Path) -> list[str]:
    errs = []
    exp = yaml.safe_load((lab / "capture" / "expected.yaml").read_text())
    rule_path = ROOT / exp["rule"]
    rule = Rule(rule_path)
    for f, req in exp.get("must_alert", {}).items():
        if req.get("optional") and not (lab / "capture" / f).exists():
            print(f"  SKIP {f}: not captured in this run")
            continue
        n = len(rule.hits((lab / "capture" / f).read_text().splitlines()))
        ok = n >= req["min_hits"]
        print(f"  {'PASS' if ok else 'FAIL'} {f}: {n} alerts (need >= {req['min_hits']})")
        if not ok:
            errs.append(f"{lab.name}: {f} only {n} alerts")
    for f in exp.get("must_not_alert", []):
        if f.startswith("ci/") and not (lab / "capture" / f).exists():
            print(f"  SKIP {f}: not captured in this run")
            continue
        hits = rule.hits((lab / "capture" / f).read_text().splitlines())
        print(f"  {'PASS' if not hits else 'FAIL'} {f}: {len(hits)} false positives")
        if hits:
            errs.append(f"{lab.name}: {len(hits)} false positives in {f}")
    conv_dir = rule_path.parent / "conversions"
    conv_dir.mkdir(exist_ok=True)
    for name, q in convert(rule_path).items():
        (conv_dir / name).write_text(q + "\n")
        print(f"  converted -> {conv_dir.relative_to(ROOT)}/{name}")
    return errs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("labs", nargs="*")
    ap.add_argument("--run")
    a = ap.parse_args()
    labs = [Path(x) for x in a.labs] or sorted(p for p in (ROOT / "labs").iterdir()
                                                if (p / "capture" / "expected.yaml").exists())
    errs = []
    for lab in labs:
        print(lab.name)
        with metrics.stage(a.run, "prove", lab.name) as m:
            e = prove(lab.resolve())
            m["result"] = "pass" if not e else "fail"
            errs += e
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
