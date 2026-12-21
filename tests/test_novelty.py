"""Self-contained tests for pipeline.novelty (no pytest needed): python -m tests.test_novelty"""
import random
import tempfile
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from pipeline import novelty

BASE = dict(episode=1, hook_type="cold-open", opening_mode="story", tech_layout="flow-chain",
            motif="sticky-note-in-stack", switch_source="laptop", cast=["attacker", "analyst"],
            structure=["hook", "context", "root-cause", "lab", "detection", "fix", "take"])


def make_pack(root: Path, name: str, fp=None, title=None, frames=None):
    p = root / "packs" / name
    (p / "creative").mkdir(parents=True)
    if fp:
        (p / "creative" / "fingerprint.yaml").write_text(yaml.safe_dump(fp))
    if title:
        (p / "publish.yaml").write_text(yaml.safe_dump({"title": title}))
    for i, im in enumerate(frames or []):
        (p / "render" / "keyframes").mkdir(parents=True, exist_ok=True)
        im.save(p / "render" / "keyframes" / f"{i:02d}.png")
    return p


def three_panels(seed):
    """Same template every time, different 'text' (random line lengths) per seed."""
    rnd = random.Random(seed)
    im = Image.new("RGB", (1920, 1080), "#0A1A2B")
    d = ImageDraw.Draw(im)
    d.rectangle([60, 60, 1300, 140], fill="#E6F1FF")
    for k in range(3):
        x = 80 + k * 610
        d.rectangle([x, 330, x + 540, 760], outline="#5CC8FF", width=4)
        for j in range(4):
            d.rectangle([x + 30, 380 + 70 * j, x + 30 + rnd.randint(150, 480), 410 + 70 * j], fill="#FF8A3D")
    d.rectangle([420, 860, 420 + rnd.randint(700, 1080), 930], fill="#E6F1FF")
    return im


def other_layout():
    im = Image.new("RGB", (1920, 1080), "#17151F")
    d = ImageDraw.Draw(im)
    d.ellipse([200, 250, 800, 850], fill="#FF8A3D")
    d.rounded_rectangle([1100, 200, 1800, 600], radius=40, fill="#24212F")
    d.rectangle([1150, 700, 1750, 980], fill="#2EC4B6")
    return im


def run(pack, root):
    errs, warns = [], []
    novelty.check(pack, errs.append, warns.append, root=root)
    return errs, warns


def test_copy_of_previous_fingerprint_fails():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        make_pack(root, "EP1", BASE)
        p2 = make_pack(root, "EP2", {**BASE, "episode": 2})
        errs, _ = run(p2, root)
        joined = " | ".join(errs)
        for needle in ("repeats the previous episode", "same object", "motif", "creative axes differ"):
            assert needle in joined, (needle, errs)


def test_varied_fingerprint_passes():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        make_pack(root, "EP1", BASE)
        p2 = make_pack(root, "EP2", {**BASE, "episode": 2, "hook_type": "developer-pov", "opening_mode": "lab-footage",
                                     "tech_layout": "floor-plan", "motif": "footprints-out-the-side-door",
                                     "switch_source": "ci-log", "cast": [],
                                     "structure": ["hook", "root-cause", "variants", "detection", "fix", "limits"]})
        errs, _ = run(p2, root)
        assert errs == [], errs


def test_schema_requires_root_cause_detection_fix():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        p = make_pack(root, "EP1", {**BASE, "structure": ["hook", "context", "lab", "take"]})
        errs, _ = run(p, root)
        assert any("structure" in e for e in errs), errs


def test_order_is_by_episode_number_not_folder_name():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        make_pack(root, "ZZZ-older", BASE)  # episode 1, sorts last alphabetically
        make_pack(root, "AAA-newer", {**BASE, "episode": 3, "hook_type": "question", "motif": "m3",
                                      "switch_source": "phone", "opening_mode": "tech", "tech_layout": "timeline"})
        p = make_pack(root, "MMM", {**BASE, "episode": 4, "hook_type": "question", "motif": "m4",
                                    "switch_source": "terminal", "opening_mode": "lab-footage", "tech_layout": "gauge"})
        errs, _ = run(p, root)
        assert any("repeats the previous episode (AAA-newer)" in e for e in errs), errs


def test_title_skeleton_repeat_fails():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        make_pack(root, "EP1", BASE, title="CVE-2026-1111 explained: how pretalx breaks and how to detect it")
        p2 = make_pack(root, "EP2", {**BASE, "episode": 2, "hook_type": "analogy", "motif": "x", "switch_source": "phone",
                                     "opening_mode": "tech"},
                       title="CVE-2026-2222 explained: how plumber breaks and how to detect it")
        errs, _ = run(p2, root)
        assert any("same pattern" in e for e in errs), errs


def blobs(seed):
    """A distinct layout per seed: a few big random shapes."""
    rnd = random.Random(seed)
    im = Image.new("RGB", (1920, 1080), "#17151F")
    d = ImageDraw.Draw(im)
    for _ in range(4):
        x, y = rnd.randint(0, 1500), rnd.randint(0, 800)
        d.ellipse([x, y, x + rnd.randint(200, 600), y + rnd.randint(150, 400)], fill="#FF8A3D")
    return im


def test_reused_outro_fails():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        a = [blobs(k) for k in (1, 2, 3)] + [three_panels(1)]
        b = [blobs(k) for k in (11, 12, 13)] + [three_panels(2)]
        make_pack(root, "A", BASE, frames=a)
        fp = dict(BASE, episode=2, hook_type="lab-first", motif="x-motif", switch_source="ci-log")
        p = make_pack(root, "B", fp, frames=b)
        errs = []
        novelty.check(p, errs.append, lambda m: None, root=root)
        assert any("closing keyframe" in e for e in errs), errs
        assert not any("opening keyframe" in e for e in errs), errs


def test_reused_layout_with_new_text_fails_and_new_layout_passes():
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        varied = dict(hook_type="analogy", motif="other", switch_source="phone", opening_mode="tech",
                      tech_layout="gauge")
        make_pack(root, "EP1", BASE, frames=[three_panels(s) for s in range(4)])
        same = make_pack(root, "EP2", {**BASE, "episode": 2, **varied}, frames=[three_panels(s) for s in range(10, 14)])
        errs, _ = run(same, root)
        assert any("near-copy" in e for e in errs), errs
        fresh = make_pack(root, "EP3", {**BASE, "episode": 2, **varied}, frames=[other_layout()] * 4)
        errs, _ = run(fresh, root)
        assert not any("near-copy" in e for e in errs), errs


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for f in tests:
        f()
        print("PASS", f.__name__)
    print(f"{len(tests)} tests passed")
