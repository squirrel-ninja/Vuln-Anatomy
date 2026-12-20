"""Per-stage timing and pass/fail, so the pilot tells us what the cycle should be."""
from __future__ import annotations

import json
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _file(run: str) -> Path:
    p = ROOT / "runs" / run / "metrics.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def record(run: str | None, entry: dict) -> None:
    if not run:
        return
    f = _file(run)
    data = json.loads(f.read_text()) if f.exists() else []
    data.append(entry)
    f.write_text(json.dumps(data, indent=2))


@contextmanager
def stage(run: str | None, name: str, pack: str, **extra):
    t0 = time.time()
    entry = {"stage": name, "pack": pack, "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             **extra}
    try:
        yield entry
        entry["result"] = entry.get("result", "pass")
    except BaseException as e:
        entry["result"] = f"fail: {type(e).__name__}: {str(e)[:200]}"
        raise
    finally:
        entry["seconds"] = round(time.time() - t0, 1)
        record(run, entry)


def note(run: str, pack: str, stage_name: str, seconds: float, result: str = "pass", **extra) -> None:
    """Record work done outside a script (e.g. a Claude session writing the brief, or a human checkpoint)."""
    record(run, {"stage": stage_name, "pack": pack, "seconds": seconds, "result": result, **extra,
                 "recorded": datetime.now(timezone.utc).isoformat(timespec="seconds")})


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Record a manual stage")
    ap.add_argument("run"); ap.add_argument("pack"); ap.add_argument("stage"); ap.add_argument("seconds", type=float)
    ap.add_argument("--result", default="pass"); ap.add_argument("--who", default="claude")
    a = ap.parse_args()
    note(a.run, a.pack, a.stage, a.seconds, a.result, who=a.who)
