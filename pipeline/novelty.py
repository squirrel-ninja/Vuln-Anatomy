"""Anti-template checks: no two recent episodes may share a format.

Compares a pack with the episodes published before it (by `episode` number in creative/fingerprint.yaml):
  fingerprint  creative choices (hook, opening, layout, motif, switch source, cast, beat order) must vary
  titles       the title's skeleton (with names, IDs and numbers removed) must not repeat recent ones
  keyframes    perceptual hashes of render/keyframes/*.png: the opening, the closing frame and most frames must
               not be near-copies of a recent episode (catches a reused intro, outro or layout even when the
               text changes)

Thresholds are provisional; recalibrate after the first 5 published episodes.
Usage: python -m pipeline.novelty packs/<ID>      (also run as part of pipeline.lint)
"""
from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
WINDOW = 3                 # episodes compared for fingerprint and keyframes
TITLE_WINDOW = 5
MIN_AXES_CHANGED = 3       # of the 7 axes, vs the previous episode
TITLE_MAX_RATIO = 0.75
HASH_SIZE = 16             # dHash grid: 16x16 = 256 bits
# <= this Hamming distance (of 256 bits) counts as a near-copy. Calibrated 2026-12-21 on 7 renders: the same
# template with new text scored <= 62, different layouts in the same house style >= 108. Midpoint, provisional.
NEAR_DUP_BITS = 85
BLUR = 8                   # blur at 480x270 before hashing, so the hash sees layout, not lettering
MAX_DUP_SHARE = 0.3        # share of keyframes allowed to have a near-copy in a recent episode
AXES = ["hook_type", "opening_mode", "tech_layout", "motif", "switch_source", "cast", "structure"]


def load_fp(pack: Path) -> dict | None:
    f = pack / "creative" / "fingerprint.yaml"
    return yaml.safe_load(f.read_text()) if f.is_file() else None


def history(pack: Path, fp: dict, root: Path = ROOT) -> list[tuple[Path, dict]]:
    """Earlier episodes, most recent first."""
    out = []
    for p in (root / "packs").iterdir():
        if p.resolve() == pack.resolve():
            continue
        o = load_fp(p)
        if o and isinstance(o.get("episode"), int) and o["episode"] < fp["episode"]:
            out.append((p, o))
    return sorted(out, key=lambda x: -x[1]["episode"])


def _axis(fp, k):
    v = fp.get(k)
    return tuple(sorted(v)) if k == "cast" else tuple(v) if isinstance(v, list) else v


def check_fingerprint(fp: dict, hist: list[tuple[Path, dict]], err, warn) -> None:
    schema = json.loads((ROOT / "schemas" / "fingerprint.schema.json").read_text())
    for e in jsonschema.Draft202012Validator(schema).iter_errors(fp):
        err(f"fingerprint schema: {'/'.join(map(str, e.path))}: {e.message}")
    if not hist:
        return
    recent = hist[:WINDOW]
    prev_p, prev = recent[0]
    if fp.get("hook_type") == prev.get("hook_type"):
        err(f"hook type '{fp['hook_type']}' repeats the previous episode ({prev_p.name})")
    if [o.get("hook_type") for _, o in recent].count(fp.get("hook_type")) >= 2:
        err(f"hook type '{fp['hook_type']}' used twice in the last {WINDOW} episodes")
    if len(recent) >= 2 and all(o.get("opening_mode") == fp.get("opening_mode") for _, o in recent[:2]):
        err(f"opening mode '{fp['opening_mode']}' would be the third in a row")
    if fp.get("switch_source") not in ("none", "hard-cut") and fp.get("switch_source") == prev.get("switch_source"):
        err(f"mode switch opens out of the same object ('{fp['switch_source']}') as {prev_p.name}")
    for p, o in recent:
        if o.get("motif") == fp.get("motif"):
            err(f"motif '{fp['motif']}' was used in {p.name}; pick a variant")
        if o.get("tech_layout") == fp.get("tech_layout") and o is prev:
            warn(f"tech layout '{fp['tech_layout']}' same as the previous episode; fine only if the bug's shape needs it")
    changed = [k for k in AXES if _axis(fp, k) != _axis(prev, k)]
    if len(changed) < MIN_AXES_CHANGED:
        err(f"only {len(changed)} of {len(AXES)} creative axes differ from {prev_p.name} ({', '.join(changed) or 'none'});"
            f" need {MIN_AXES_CHANGED}")
    casts = [_axis(o, "cast") for _, o in recent] + [_axis(fp, "cast")]
    if len(casts) > WINDOW and casts[0] and len(set(casts)) == 1:
        warn("same characters in every recent episode: the cast is turning into a mascot; leave them out once")


def skeleton(title: str, specific: list[str]) -> str:
    t = title.lower()
    for s in sorted({x.lower() for x in specific if x}, key=len, reverse=True):
        t = t.replace(s, " ")
    t = re.sub(r"\b(cve|ghsa)-[\w-]+", " ", t)
    t = re.sub(r"\d[\d.]*", "#", t)
    return re.sub(r"\s+", " ", re.sub(r"[^\w#]+", " ", t)).strip()


def _title(pack: Path) -> str | None:
    f = pack / "publish.yaml"
    return (yaml.safe_load(f.read_text()) or {}).get("title") if f.is_file() else None


def _specific(pack: Path) -> list[str]:
    b = pack / "brief.yaml"
    brief = yaml.safe_load(b.read_text()) if b.is_file() else {}
    return [brief.get("package", ""), pack.name, str(brief.get("fixed_in", "")),
            *(re.findall(r"^([\w.-]+):", brief.get("title", "")) or [])]


def check_titles(pack: Path, hist, err) -> None:
    mine = _title(pack)
    if not mine:
        return
    sk = skeleton(mine, _specific(pack))
    prev_titles = [(p, _title(p)) for p, _ in hist[:TITLE_WINDOW]]
    for i, (p, t) in enumerate([x for x in prev_titles if x[1]]):
        osk = skeleton(t, _specific(p))
        ratio = difflib.SequenceMatcher(None, sk, osk).ratio()
        if ratio > TITLE_MAX_RATIO:
            err(f"title follows the same pattern as {p.name} ({ratio:.0%}): '{sk}' vs '{osk}'")
        if i == 0 and sk.split()[:3] == osk.split()[:3] and len(sk.split()) >= 3:
            err(f"title starts like the previous episode's ('{' '.join(sk.split()[:3])}')")


def dhash(path: Path, n: int = HASH_SIZE) -> int:
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("L").resize((480, 270), Image.LANCZOS).filter(ImageFilter.GaussianBlur(BLUR))
    px = list(im.resize((n + 1, n), Image.LANCZOS).tobytes())
    bits = 0
    for y in range(n):
        for x in range(n):
            bits = (bits << 1) | (px[y * (n + 1) + x] > px[y * (n + 1) + x + 1])
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def _keyframes(pack: Path) -> list[Path]:
    d = pack / "render" / "keyframes"
    return sorted(d.glob("*.png")) if d.is_dir() else []


def check_keyframes(pack: Path, hist, err) -> None:
    mine = [dhash(f) for f in _keyframes(pack)]
    if not mine:
        return
    others = [(p, [dhash(f) for f in _keyframes(p)]) for p, _ in hist[:WINDOW]]
    others = [(p, h) for p, h in others if h]
    for p, hs in others:
        for i, h in enumerate(mine[:3]):
            d = min(hamming(h, o) for o in hs[:3])
            if d <= NEAR_DUP_BITS:
                err(f"opening keyframe {i + 1} is a near-copy of {p.name}'s opening (distance {d}): no reused intros")
    for p, hs in others:
        d = min(hamming(mine[-1], o) for o in hs[-2:])
        if d <= NEAR_DUP_BITS:
            err(f"closing keyframe is a near-copy of {p.name}'s ending (distance {d}): no reused outros")
    if others:
        dup = sum(1 for h in mine if any(min(hamming(h, o) for o in hs) <= NEAR_DUP_BITS for _, hs in others))
        if dup / len(mine) > MAX_DUP_SHARE:
            err(f"{dup} of {len(mine)} keyframes are near-copies of recent episodes: the layout is being reused")


def check_scenes(pack: Path, err) -> None:
    f = pack / "scenes.yaml"
    if not f.is_file():
        return
    scenes = (yaml.safe_load(f.read_text()) or {}).get("scenes", [])
    if scenes and not scenes[0].get("claims"):
        err("scenes.yaml: the first scene cites no claim; openings must be built from this episode's facts")
    for s in scenes:
        for a in s.get("assets", []) or []:
            ap = (pack / a).resolve()
            if not (str(ap).startswith(str(pack.resolve())) or str(ap).startswith(str((ROOT / "animation").resolve()))):
                err(f"scenes.yaml: asset '{a}' comes from outside this pack: no reused footage")


def check(pack: Path, err, warn, root: Path = ROOT) -> None:
    fp = load_fp(pack)
    if fp is None:
        if (pack / "script.md").exists():
            err("creative/fingerprint.yaml missing: every scripted episode records its creative choices")
        return
    hist = history(pack, fp, root)
    check_fingerprint(fp, hist, err, warn)
    check_titles(pack, hist, err)
    check_keyframes(pack, hist, err)
    check_scenes(pack, err)


if __name__ == "__main__":
    errs, warns = [], []
    check(Path(sys.argv[1]).resolve(), errs.append, warns.append)
    for w in warns:
        print("WARN ", w)
    for e in errs:
        print("ERROR", e)
    sys.exit(1 if errs else 0)
