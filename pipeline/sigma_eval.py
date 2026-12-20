"""Minimal Sigma evaluator for proving rules against captured log lines.

Supports: field|contains/startswith/endswith/re with |all, lists (OR), maps (AND), and conditions
using and/or/not, parentheses, '1 of x*', 'all of x*', 'all of them', '1 of them'.
Each log line becomes an event {"message": line} unless the rule's fields name JSON keys.
"""
from __future__ import annotations

import fnmatch
import json
import re

import yaml


def _match_value(val: str, pattern, mods: list[str]) -> bool:
    v = str(val)
    if "re" in mods:
        return re.search(str(pattern), v) is not None
    p, vl = str(pattern).lower(), v.lower()
    if "contains" in mods:
        return p in vl
    if "startswith" in mods:
        return vl.startswith(p)
    if "endswith" in mods:
        return vl.endswith(p)
    return vl == p


def _match_selection(event: dict, sel) -> bool:
    if isinstance(sel, list):
        return any(_match_selection(event, s) for s in sel)
    for key, pats in sel.items():
        field, *mods = key.split("|")
        if field not in event:
            return False
        pats = pats if isinstance(pats, list) else [pats]
        fn = all if "all" in mods else any
        if not fn(_match_value(event[field], p, mods) for p in pats):
            return False
    return True


def _eval_condition(cond: str, results: dict[str, bool]) -> bool:
    def group(quant: str, pat: str) -> str:
        names = list(results) if pat == "them" else [n for n in results if fnmatch.fnmatch(n, pat)]
        vals = [str(results[n]) for n in names] or ["False"]
        return f"({' or '.join(vals)})" if quant == "1" else f"({' and '.join(vals)})"

    expr = re.sub(r"\b(1|all) of (\S+?)(?=\)|\s|$)", lambda m: group(m.group(1), m.group(2)), cond)
    expr = re.sub(r"\b([A-Za-z_][\w]*)\b",
                  lambda m: m.group(1) if m.group(1) in ("and", "or", "not", "True", "False")
                  else str(results[m.group(1)]), expr)
    if not re.fullmatch(r"[\sA-Za-z()]*", expr):
        raise ValueError(f"unsupported condition: {cond}")
    return bool(eval(expr, {"__builtins__": {}}, {}))  # noqa: S307 — expr is only True/False/and/or/not


class Rule:
    def __init__(self, path):
        self.doc = yaml.safe_load(open(path))
        det = dict(self.doc["detection"])
        self.condition = det.pop("condition")
        self.selections = det

    def matches(self, line: str) -> bool:
        line = line.rstrip("\n")
        try:
            event = json.loads(line) if line.startswith("{") else {"message": line}
        except json.JSONDecodeError:
            event = {"message": line}
        res = {n: _match_selection(event, s) for n, s in self.selections.items()}
        return _eval_condition(self.condition, res)

    def hits(self, lines):
        return [l for l in lines if l.strip() and self.matches(l)]
