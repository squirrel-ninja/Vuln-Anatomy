"""Render keyframes and a contact sheet from a pack's scenes.yaml (house style: animation/mix.py).

  python -m animation.render packs/<ID>/scenes.yaml              # every scene
  python -m animation.render packs/<ID>/scenes.yaml --only S07   # one scene (repeatable)
  python -m animation.render packs/<ID>/scenes.yaml --animate    # silent animatic: preview/animatic.mp4

Writes, inside the pack:
  render/keyframes/<scene>.png     one 1920x1080 still per main-video scene (pipeline.novelty hashes these)
  render/shorts/<scene>.png        1080x1920 stills for Short scenes (`short:` set in scenes.yaml)
  render/contact-sheet.png         every keyframe on one page, for Checkpoint B
Each scene names a `frame` builder in FRAMES. A builder lays out only the scene's own text and props; the
layout follows the bug, so a new bug shape gets a new builder rather than reusing an old one.
Fonts are vendored in animation/assets/fonts and registered here, so renders match on every machine.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import yaml
from manim import (DOWN, LEFT, RIGHT, UP, UL, UR, DR, DL, Arrow, Circle, Create, DashedLine, Dot, FadeIn, GrowArrow,
                   LaggedStart, Line, Polygon, Rectangle, RoundedRectangle, Scene, Star, Text, VGroup, Write, config,
                   rate_functions, tempconfig)

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"


def register_fonts() -> None:
    import manimpango
    for f in sorted(FONT_DIR.glob("*.[ot]tf")):
        manimpango.register_font(str(f))


from animation.mix import ATTACK, DEFEND, HIGHLIGHT, STRUCTURE, Story, Tech, laptop, proposal_stack, sketch  # noqa: E402
from animation.style_boards import analyst, fit, gremlin, patch_char  # noqa: E402

MUTED_LINE = "#2A4A66"
REFS: dict = {}  # builders leave named parts here for scene-specific motion in --animate


def vertical() -> bool:
    return config.frame_height > config.frame_width


def tone(name: str | None, st=Tech) -> str:
    return {"attack": ATTACK, "defend": DEFEND, "highlight": HIGHLIGHT, "muted": st.muted,
            "structure": STRUCTURE}.get(name or "", st.text)


# ---------------------------------------------------------------- shared furniture
def header(sc: dict, st, size=46):
    chap = Text(sc.get("chapter", ""), font=st.mono_font, weight="BOLD", font_size=20, color=ATTACK)
    head = Text(sc.get("head", ""), font=st.title_font,
                weight="HEAVY" if st is Story else "MEDIUM", font_size=size, color=st.text, line_spacing=0.9)
    g = VGroup(chap, head).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
    return fit(g, config.frame_width - 0.8).to_corner(UL, buff=0.4)


def tag_line(tag: str, st):
    return fit(Text(tag, font=st.mono_font, font_size=15, color=st.muted), config.frame_width - 0.8).to_edge(
        DOWN, buff=0.28)


def caption(text: str | None, st, above):
    if not text:
        return VGroup()
    c = Text(text, font=st.body_font, weight="MEDIUM", font_size=30, color=st.text, line_spacing=1.0)
    return fit(c, config.frame_width - 0.8).next_to(above, UP, buff=0.32).to_edge(LEFT, buff=0.4)


def grid_bg():
    fw, fh = config.frame_width, config.frame_height
    g = VGroup()
    for k in range(int(fw / 0.5) + 2):
        x = -fw / 2 + k * 0.5
        g.add(Line([x, -fh / 2, 0], [x, fh / 2, 0], stroke_color="#12304A", stroke_width=2 if k % 4 == 0 else 1))
    for k in range(int(fh / 0.5) + 2):
        y = -fh / 2 + k * 0.5
        g.add(Line([-fw / 2, y, 0], [fw / 2, y, 0], stroke_color="#12304A", stroke_width=2 if k % 4 == 0 else 1))
    return g


def stars():
    fw, fh = config.frame_width, config.frame_height
    pts = [(-0.42, 0.40), (-0.18, 0.45), (0.1, 0.41), (0.4, 0.46), (0.46, -0.3), (-0.46, -0.2), (0.27, 0.36),
           (-0.3, 0.3), (0.05, 0.33)]
    return VGroup(*[Dot([x * fw, y * fh, 0], radius=0.025, color="#3A3550") for x, y in pts])


def ticks(mob, color=STRUCTURE):
    return VGroup(*[Line(mob.get_corner(c) + d * 0.12, mob.get_corner(c) - d * 0.12, stroke_color=color,
                         stroke_width=2) for c, d in [(UL, UP + LEFT), (DR, DOWN + RIGHT)]])


def mono(text, color=Tech.text, size=24, t2c=None):
    return Text(text, font=Tech.mono_font, font_size=size, color=color, line_spacing=0.9, t2c=t2c or {})


def body_area(head, bottom):
    """Vertical centre and height of the free area between the header and a bottom element."""
    top, low = head.get_bottom()[1] - 0.3, bottom.get_top()[1] + 0.3
    return (top + low) / 2, top - low


def tech_panel(w, h, accent=STRUCTURE, width=1.5):
    return Rectangle(width=w, height=h, stroke_color=accent, stroke_width=width, fill_opacity=0)


def story_panel(w, h, accent=None):
    return RoundedRectangle(corner_radius=0.3, width=w, height=h, fill_color=Story.panel_fill, fill_opacity=1,
                            stroke_color=accent or Story.stroke, stroke_width=4)


def pill(text, color, size=22):
    t = Text(text, font=Story.title_font, weight="BOLD", font_size=size, color=Story.bg)
    p = RoundedRectangle(corner_radius=0.2, width=t.width + 0.4, height=t.height + 0.22, fill_color=color,
                         fill_opacity=1, stroke_width=0)
    return VGroup(p, t.move_to(p))


# ---------------------------------------------------------------- story frames
def f_desk(sc, tag):
    st, v, p = Story, vertical(), sc.get("props", {})
    head, tg = header(sc, st, 54), tag_line(tag, st)
    cap = caption(sc.get("caption"), st, tg)
    stack, lap = proposal_stack(), laptop()
    out = [stars(), head, tg, cap]
    grub = gremlin()
    note = grub[-1]
    if v:
        stack.scale(1.1).move_to([-1.2, 1.6, 0]); lap.scale(1.2).move_to([-0.9, -2.4, 0])
    else:
        stack.move_to([-2.6, -0.1, 0]); lap.move_to([2.6, -0.3, 0])
    if p.get("attacker", True):
        if v:
            grub.scale(0.8).next_to(stack, RIGHT, buff=0.3)
        else:
            grub.next_to(stack, LEFT, buff=0.3).shift(DOWN * 0.3)
    in_stack = p.get("note") == "in-stack"
    REFS.update(note=note, card=stack[0][-1][0], laptop=lap)
    if in_stack:
        grub.remove(note)
        card = stack[0][-1][0]
        note.scale(0.7).rotate(-0.35).move_to(card.get_corner(UR) + LEFT * 0.35 + DOWN * 0.45)
    if p.get("attacker", True):
        out.append(grub)
    out.append(stack)
    if in_stack:
        out.append(note)
    if p.get("screen") == "attack":
        lap[0].set_stroke(ATTACK, width=5)
        glow = RoundedRectangle(corner_radius=0.1, width=lap[0].width + 0.3, height=lap[0].height + 0.3,
                                stroke_color=ATTACK, stroke_width=2, stroke_opacity=0.5).move_to(lap[0])
        out.append(glow)
    out.append(lap)
    who = p.get("analyst", "tired")
    if who != "none":
        a = analyst(alarmed=(who == "alarmed"))
        a.scale(0.95 if v else 1).next_to(lap, RIGHT, buff=0.35).shift(UP * 0.15)
        desk = Line(lap.get_corner(DL) + LEFT * 0.5, a.get_corner(DR) + RIGHT * 0.3, stroke_color="#3A3550",
                    stroke_width=6).align_to(lap[3], DOWN)
        out += [desk, a]
    for i, lab in enumerate(p.get("labels", [])):
        pl = pill(lab, [ATTACK, HIGHLIGHT][i % 2], 20)
        anchor = grub if i == 0 else stack
        pl.next_to(anchor, UP, buff=0.25)
        out.append(pl)
    return out


def f_statement(sc, tag):
    st = Story
    head, tg = header(sc, st, 54), tag_line(tag, st)
    cap = caption(sc.get("caption"), st, tg)
    rows = VGroup()
    for i, line in enumerate(sc.get("lines", [])):
        num = VGroup(Circle(0.3, fill_color=[ATTACK, HIGHLIGHT, DEFEND][i % 3], fill_opacity=1, stroke_width=0),
                     Text(str(i + 1), font=st.title_font, weight="HEAVY", font_size=30, color=st.bg))
        num[1].move_to(num[0])
        rows.add(VGroup(num, Text(line, font=st.title_font, weight="BOLD", font_size=42, color=st.text)
                        ).arrange(RIGHT, buff=0.35))
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.45)
    cy, h = body_area(head, cap)
    fit(rows, config.frame_width - 1.6, h).move_to([0, cy, 0]).to_edge(LEFT, buff=1.0)
    return [stars(), head, rows, cap, tg]


def f_two_sides(sc, tag):
    st, v = Story, vertical()
    head, tg = header(sc, st, 50), tag_line(tag, st)
    cap = caption(sc.get("caption"), st, tg)
    sides = []
    for key in ("left", "right"):
        d = sc[key]
        col = tone(d.get("color"), st)
        w, h = (config.frame_width - 1.0, 2.4) if v else (4.6, 2.9)
        box = story_panel(w, h, col)
        lab = pill(d["label"], col, 24).next_to(box.get_top(), DOWN, buff=0.3)
        txt = fit(Text(d["text"], font=st.body_font, weight="MEDIUM", font_size=32, color=st.text,
                       line_spacing=1.0), w - 0.6).next_to(lab, DOWN, buff=0.35)
        sides.append(VGroup(box, lab, txt))
    pair = VGroup(*sides).arrange(DOWN if v else RIGHT, buff=1.4 if v else 2.2)
    cy, h = body_area(head, cap)
    fit(pair, config.frame_width - 0.8, h).move_to([0, cy, 0])
    a, b = sides
    arr = Arrow(a.get_bottom() if v else a.get_right(), b.get_top() if v else b.get_left(), buff=0.15,
                color=ATTACK, stroke_width=7)
    note = gremlin()[-1].copy().scale(0.7).next_to(arr, UP if not v else RIGHT, buff=0.1)
    lab = Text("proposal", font=st.mono_font, font_size=18, color=st.muted).next_to(arr, DOWN if not v else LEFT,
                                                                                 buff=0.12)
    return [stars(), head, pair, arr, note, lab, cap, tg]


def f_sting(sc, tag):
    st = Story
    tg = tag_line(tag, st)
    chap = Text(sc.get("chapter", ""), font=st.mono_font, weight="BOLD", font_size=20, color=ATTACK).to_corner(
        UL, buff=0.4)
    a = analyst(alarmed=True).scale(2.4)
    bubble_t = Text(sc["say"], font=st.title_font, weight="BOLD", font_size=40, color=st.bg, line_spacing=1.0)
    bubble = RoundedRectangle(corner_radius=0.35, width=bubble_t.width + 0.8, height=bubble_t.height + 0.6,
                              fill_color=st.text, fill_opacity=1, stroke_width=0)
    bubble_t.move_to(bubble)
    if vertical():
        a.move_to([0, -2.4, 0]); VGroup(bubble, bubble_t).next_to(a, UP, buff=0.9)
    else:
        a.move_to([-3.4, -0.6, 0]); VGroup(bubble, bubble_t).next_to(a, RIGHT, buff=0.6).shift(UP * 1.3)
    fit(VGroup(bubble, bubble_t), config.frame_width - 0.8)
    tail = Polygon(bubble.get_corner(DL) + RIGHT * 0.5, bubble.get_corner(DL) + RIGHT * 1.1,
                   a.get_corner(UR) + LEFT * 0.4 + DOWN * 0.3).set_fill(st.text, 1).set_stroke(width=0)
    burst = VGroup(Star(n=8, outer_radius=0.42, inner_radius=0.26, fill_color=HIGHLIGHT, fill_opacity=1,
                        stroke_width=0), Text("!", font=st.title_font, weight="HEAVY", font_size=40, color=st.bg))
    burst.move_to(a.get_corner(UL) + RIGHT * 0.2)
    return [stars(), chap, tail, bubble, bubble_t, a, burst, tg]


def f_patch_arrives(sc, tag):
    st = Story
    head, tg = header(sc, st, 54), tag_line(tag, st)
    p = patch_char().scale(2.2)
    ground = Line([-config.frame_width / 2 + 0.4, -1.9, 0], [config.frame_width / 2 - 0.4, -1.9, 0],
                  stroke_color="#3A3550", stroke_width=6)
    p.next_to(ground, UP, buff=0.05).shift(RIGHT * (0 if vertical() else 1.5))
    speed = VGroup(*[Line(p.get_left() + LEFT * (0.4 + 0.15 * k) + UP * (0.5 - 0.35 * k),
                          p.get_left() + LEFT * (1.6 + 0.3 * k) + UP * (0.5 - 0.35 * k),
                          stroke_color=st.muted, stroke_width=5) for k in range(3)])
    sign = VGroup(RoundedRectangle(corner_radius=0.12, width=2.3, height=0.7, fill_color=DEFEND, fill_opacity=1,
                                   stroke_width=0),
                  Text("2026.2.0", font=st.mono_font, weight="BOLD", font_size=28, color=st.bg))
    sign[1].move_to(sign[0])
    sign.next_to(p, UP, buff=0.4)
    return [stars(), head, ground, speed, p, sign, tg]


def f_take(sc, tag):
    st = Story
    tg = tag_line(tag, st)
    chap = Text(sc.get("chapter", ""), font=st.mono_font, weight="BOLD", font_size=20, color=ATTACK)
    head = Text(sc.get("head", ""), font=st.title_font, weight="HEAVY", font_size=60, color=st.text)
    g = fit(VGroup(chap, head).arrange(DOWN, buff=0.3), config.frame_width - 1.0).move_to([0, 1.0, 0])
    heights = [0.3, 0.7, 1.2, 0.5, 1.6, 0.9, 0.4, 1.3, 0.8, 0.35, 1.0, 0.6, 1.4, 0.45, 0.25]
    wave = VGroup(*[RoundedRectangle(corner_radius=0.06, width=0.14, height=h, fill_color=DEFEND if i % 4 else
                                     HIGHLIGHT, fill_opacity=1, stroke_width=0) for i, h in enumerate(heights)]
                  ).arrange(RIGHT, buff=0.12).next_to(g, DOWN, buff=0.8)
    return [stars(), g, wave, tg]


# ---------------------------------------------------------------- tech frames
def tech_base(sc, tag):
    st = Tech
    head, tg = header(sc, st), tag_line(tag, st)
    stamp = Text(f"SHEET {sc['id']}   SCALE: NTS", font=st.mono_font, font_size=12, color=st.muted).to_corner(
        UR, buff=0.4)
    return head, tg, [grid_bg(), head, tg, stamp]


def f_code(sc, tag):
    head, tg, out = tech_base(sc, tag)
    t2c = {h: ATTACK for h in sc.get("highlight", [])}
    code = mono(sc["code"].rstrip("\n"), Tech.text, 34, t2c)
    note = Text(sc.get("note", ""), font=Tech.mono_font, font_size=18, color=Tech.muted)
    cy, h = body_area(head, tg)
    fit(code, config.frame_width - 2.2, h - 1.6)
    frame = tech_panel(code.width + 1.0, code.height + 1.0).move_to([0, cy + 0.2, 0])
    code.move_to(frame)
    note.next_to(frame, DOWN, buff=0.3).align_to(frame, LEFT)
    tok = code.submobjects[0] if code.submobjects else code
    leader = VGroup(Line(frame.get_corner(UR) + LEFT * 1.4, frame.get_corner(UR) + LEFT * 1.4 + UP * 0.45,
                         stroke_color=ATTACK, stroke_width=1.5),
                    Text("the sticky note", font=Tech.mono_font, font_size=16, color=ATTACK))
    leader[1].next_to(leader[0], UP, buff=0.05)
    return out + [frame, ticks(frame), code, note, leader]


CHAIN = {
    "a1": ("1A", "Proposal abstract", "<div data-hx-get=...>"),
    "a2": ("2A", "DOMPurify, default config", "sanitises the preview"),
    "a3": ("3A", "htmx in the organiser backend", "GET slides.html, swap in"),
    "b1": ("1B", "Resources upload", "slides.js"),
    "b2": ("2B", "/media/ on the pretalx origin", "JavaScript content type"),
    "b3": ("3B", "CSP script-src 'self'", "same origin: allowed"),
    "out": ("4", "Script runs", "in the organiser session"),
}


def chain_node(key, lit, gap, w):
    num, title, sub = CHAIN[key]
    col = ATTACK if key == gap else (STRUCTURE if key in lit else MUTED_LINE)
    txt_col = Tech.text if key in lit else MUTED_LINE
    box = tech_panel(w, 1.5, col, 3 if key == gap else 1.5)
    n = VGroup(Circle(0.17, stroke_color=col, stroke_width=1.5),
               Text(num, font=Tech.mono_font, font_size=14, color=col))
    t = Text(title.upper(), font=Tech.mono_font, weight="MEDIUM", font_size=19, color=col)
    head = fit(VGroup(n, t).arrange(RIGHT, buff=0.12), w - 0.3)
    s = fit(Text(sub, font=Tech.mono_font, font_size=23, color=txt_col), w - 0.3)
    VGroup(head, s).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to(box).align_to(box, LEFT).shift(RIGHT * 0.18)
    return VGroup(box, head, s)


def f_chain(sc, tag):
    head, tg, out = tech_base(sc, tag)
    lit, gap = set(sc.get("lit", [])), sc.get("gap")
    v = vertical()
    w = 3.4 if v else 3.0
    nodes = {k: chain_node(k, lit, gap, w) for k in CHAIN}
    cy, h = body_area(head, tg)
    if v:
        xs, ys = (-1.85, 1.85), [cy + 3.6, cy + 1.4, cy - 0.8]
        for i, k in enumerate(["a1", "a2", "a3"]):
            nodes[k].move_to([xs[0], ys[i], 0])
        for i, k in enumerate(["b1", "b2", "b3"]):
            nodes[k].move_to([xs[1], ys[i], 0])
        nodes["out"].move_to([0, cy - 3.3, 0])
    else:
        xs = [-5.05, -1.7, 1.65]
        for i, k in enumerate(["a1", "a2", "a3"]):
            nodes[k].move_to([xs[i], cy + 1.25, 0])
        for i, k in enumerate(["b1", "b2", "b3"]):
            nodes[k].move_to([xs[i], cy - 1.25, 0])
        nodes["out"].move_to([5.15, cy, 0])
    arrows = VGroup()
    for chain in (["a1", "a2", "a3", "out"], ["b1", "b2", "b3", "out"]):
        for x, y in zip(chain, chain[1:]):
            on = x in lit and y in lit
            s, e = nodes[x][0], nodes[y][0]
            if y == "out":
                start = s.get_bottom() if v else s.get_right()
                end = e.get_top() if v else e.get_left()
            else:
                start, end = (s.get_bottom(), e.get_top()) if v else (s.get_right(), e.get_left())
            arrows.add(Arrow(start, end, buff=0.08, color=ATTACK if on else MUTED_LINE, stroke_width=5 if on else 3,
                             max_tip_length_to_length_ratio=0.25))
    out += [*nodes.values(), arrows]
    for k in nodes:
        if k in lit:
            out.append(ticks(nodes[k][0]))
    if gap and sc.get("gap_text"):
        g = nodes[gap][0]
        leader = Line(g.get_bottom() + DOWN * 0.04, g.get_bottom() + DOWN * 0.45, stroke_color=ATTACK,
                      stroke_width=1.5)
        lab = Text(sc["gap_text"], font=Tech.mono_font, font_size=17, color=ATTACK).next_to(leader, DOWN, buff=0.05)
        out += [leader, lab]
    if not v:
        b = DashedLine([xs[1] - 1.6, cy + 2.2, 0], [xs[1] + 1.6, cy + 2.2, 0], stroke_color=Tech.muted,
                       stroke_width=1.2)
        out += [b, Text("in the organiser's browser", font=Tech.mono_font, font_size=13, color=Tech.muted
                        ).next_to(b, UP, buff=0.05)]
    return out


def f_terminal(sc, tag):
    head, tg, out = tech_base(sc, tag)
    t2c = {h: ATTACK for h in sc.get("hot", [])}
    log = mono(sc["log"].rstrip("\n"), "#C9D8E8", 24, t2c)
    cy, h = body_area(head, tg)
    fit(log, config.frame_width - 2.0, h - 1.3)
    win = RoundedRectangle(corner_radius=0.08, width=log.width + 0.9, height=log.height + 1.0,
                           fill_color="#06111D", fill_opacity=1, stroke_color=STRUCTURE, stroke_width=1.5)
    win.move_to([0, cy, 0])
    bar = VGroup(*[Dot(radius=0.06, color=c) for c in ("#7F9BB5", "#7F9BB5", "#7F9BB5")]).arrange(RIGHT, buff=0.1)
    bar.next_to(win.get_corner(UL), DR, buff=0.18)
    title = Text("labs/GHSA-5948-5q78-cvg6 · run.sh", font=Tech.mono_font, font_size=14, color=Tech.muted
                 ).next_to(bar, RIGHT, buff=0.3)
    log.next_to(bar, DOWN, buff=0.3).align_to(bar, LEFT)
    foot = fit(Text("keyframe placeholder · full render uses our own lab screen recording", font=Tech.mono_font,
                    font_size=13, color=Tech.muted), config.frame_width - 1).next_to(win, DOWN, buff=0.15)
    return out + [win, bar, title, log, foot]


def f_results(sc, tag):
    head, tg, out = tech_base(sc, tag)
    v = vertical()
    rows = VGroup()
    cols = ["VERSION", "STORED", "RESULT"]
    hdr = VGroup(*[Text(c, font=Tech.mono_font, weight="MEDIUM", font_size=17, color=STRUCTURE) for c in cols])
    widths = [2.0, 3.9, 5.4] if not v else [1.6, 2.6, 3.0]
    def place(cells):
        x = 0
        for c, w in zip(cells, widths):
            c.move_to([x, 0, 0], aligned_edge=LEFT); x += w
        return VGroup(*cells)
    rows.add(place(list(hdr)))
    for ver, what, res, t in sc["rows"]:
        col = tone(t)
        dot = Dot(radius=0.1, color=col)
        cells = [Text(ver, font=Tech.mono_font, font_size=22, color=Tech.text),
                 Text(what, font=Tech.mono_font, font_size=22, color=Tech.text),
                 VGroup(dot, Text(res, font=Tech.mono_font, font_size=22, color=col)).arrange(RIGHT, buff=0.15)]
        rows.add(place(cells))
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.42)
    cy, h = body_area(head, tg)
    fit(rows, config.frame_width - 1.4, h - 0.6).move_to([0, cy, 0])
    lines = VGroup(*[Line([rows.get_left()[0] - 0.2, (a.get_bottom()[1] + b.get_top()[1]) / 2, 0],
                          [rows.get_right()[0] + 0.2, (a.get_bottom()[1] + b.get_top()[1]) / 2, 0],
                          stroke_color="#1D4566", stroke_width=1) for a, b in zip(rows, rows[1:])])
    return out + [lines, rows]


def f_rule(sc, tag):
    head, tg, out = tech_base(sc, tag)
    v = vertical()
    IND = 0.45  # Text trims leading spaces, so YAML indentation is drawn as an offset
    rows = [(0, mono("detection:", STRUCTURE, 22)), (1, mono("selection:", STRUCTURE, 22))]
    for k, val in sc["fields"]:
        rows.append((2, VGroup(mono(f"{k}:", Tech.muted, 22), mono(val, ATTACK if "media" in val else Tech.text, 22)
                               ).arrange(RIGHT, buff=0.15)))
    rows.append((1, mono("condition: selection", STRUCTURE, 22)))
    flines = VGroup(*[m for _, m in rows]).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
    for depth, m in rows:
        m.shift(RIGHT * IND * depth)
    left = VGroup(Text("SIGMA RULE · catch/rule.yml", font=Tech.mono_font, weight="MEDIUM", font_size=16,
                       color=STRUCTURE), flines).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
    proof = VGroup(Text("PROVEN IN CI", font=Tech.mono_font, weight="MEDIUM", font_size=16, color=STRUCTURE))
    for what, res, t in sc["proof"]:
        col = tone(t)
        proof.add(VGroup(Text(what, font=Tech.mono_font, font_size=24, color=Tech.text),
                         Text("→", font=Tech.mono_font, font_size=24, color=Tech.muted),
                         Text(res, font=Tech.mono_font, weight="BOLD", font_size=24, color=col)).arrange(RIGHT, buff=0.2))
    proof.arrange(DOWN, aligned_edge=LEFT, buff=0.35)
    cy, h = body_area(head, tg)
    if not v:
        proof[1:].arrange(RIGHT, buff=1.2)
        proof.arrange(DOWN, aligned_edge=LEFT, buff=0.3)
    pair = VGroup(left, proof).arrange(DOWN, buff=1.0, aligned_edge=LEFT)
    fit(pair, config.frame_width - 2.4, h - 1.4).move_to([0, cy + 0.1, 0])
    boxes = [tech_panel(m.width + 0.5, m.height + 0.5).move_to(m) for m in (left, proof)]
    note = Text(sc.get("note", ""), font=Tech.mono_font, font_size=17, color=Tech.muted).next_to(boxes[0], DOWN,
                                                                                               buff=0.25)
    note.align_to(boxes[0], LEFT)
    note.next_to(boxes[1], DOWN, buff=0.25).align_to(boxes[1], LEFT)
    a = sketch(analyst()).scale(0.8).next_to(boxes[1], RIGHT, buff=0.4).align_to(boxes[1], DOWN)
    return out + boxes + [ticks(boxes[0]), left, proof, note, a]


def f_diff(sc, tag):
    head, tg, out = tech_base(sc, tag)
    lines = VGroup()
    for raw in sc["diff"].rstrip("\n").splitlines():
        sign, rest = raw[:1], raw[2:]
        col = Tech.muted if sign == "-" else DEFEND
        t2c = {"ALLOW_DATA_ATTR: false": HIGHLIGHT, "DOCUMENT_UPLOAD_TYPES": HIGHLIGHT} if sign == "+" else {}
        row = VGroup(Text(sign, font=Tech.mono_font, weight="BOLD", font_size=26, color=col),
                     Text(rest, font=Tech.mono_font, font_size=26, color=col, t2c=t2c)).arrange(RIGHT, buff=0.3)
        if sign == "-":
            row.add(Line(row[1].get_left(), row[1].get_right(), stroke_color=Tech.muted, stroke_width=2))
        lines.add(row)
    lines.arrange(DOWN, aligned_edge=LEFT, buff=0.34)
    cy, h = body_area(head, tg)
    fit(lines, config.frame_width - 2.0, h - 1.2)
    frame = tech_panel(lines.width + 0.9, lines.height + 0.9, DEFEND).move_to([0, cy, 0])
    lines.move_to(frame)
    src = Text("pretalx commits 828d31a6, 87e23ae6", font=Tech.mono_font, font_size=15, color=Tech.muted
               ).next_to(frame, DOWN, buff=0.2).align_to(frame, RIGHT)
    return out + [frame, ticks(frame, DEFEND), lines, src]


def f_checklist(sc, tag):
    head, tg, out = tech_base(sc, tag)
    rows = VGroup()
    for i, item in enumerate(sc["items"]):
        box = Rectangle(width=0.42, height=0.42, stroke_color=DEFEND, stroke_width=2)
        tick = VGroup(Line([-0.12, 0, 0], [-0.03, -0.11, 0]), Line([-0.03, -0.11, 0], [0.15, 0.13, 0])
                      ).set_stroke(DEFEND, 4).move_to(box)
        num = Text(f"{i + 1:02d}", font=Tech.mono_font, font_size=18, color=Tech.muted)
        rows.add(VGroup(num, VGroup(box, tick),
                        Text(item, font=Tech.body_font, weight="MEDIUM", font_size=32,
                             color=Tech.text if i else HIGHLIGHT)).arrange(RIGHT, buff=0.3))
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.42)
    cy, h = body_area(head, tg)
    fit(rows, config.frame_width - 1.6, h - 0.4).move_to([0, cy, 0]).to_edge(LEFT, buff=0.9)
    bracket = Line(rows[1].get_corner(UL) + LEFT * 0.35 + UP * 0.1, rows[-1].get_corner(DL) + LEFT * 0.35 + DOWN * 0.1,
                   stroke_color=STRUCTURE, stroke_width=2)
    lab = Text("REVERSE PROXY", font=Tech.mono_font, font_size=13, color=STRUCTURE).rotate(1.5708).next_to(
        bracket, LEFT, buff=0.1)
    return out + [rows, bracket, lab]


def f_split(sc, tag):
    head, tg, out = tech_base(sc, tag)
    cap = caption(sc.get("caption"), Tech, tg)
    cols = []
    for key, col in (("left", DEFEND), ("right", Tech.muted)):
        d = sc[key]
        items = VGroup(*[VGroup(Dot(radius=0.07, color=col), Text(t, font=Tech.mono_font, font_size=22,
                                                                   color=Tech.text)).arrange(RIGHT, buff=0.2)
                         for t in d["items"]]).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        lab = Text(d["label"].upper(), font=Tech.mono_font, weight="MEDIUM", font_size=18, color=col)
        cols.append(VGroup(lab, items).arrange(DOWN, aligned_edge=LEFT, buff=0.35))
    pair = VGroup(*cols).arrange(DOWN if vertical() else RIGHT, buff=1.4, aligned_edge=UP)
    cy, h = body_area(head, cap)
    fit(pair, config.frame_width - 1.6, h - 0.8).move_to([0, cy, 0])
    boxes = [tech_panel(c.width + 0.6, c.height + 0.6, DEFEND if i == 0 else Tech.muted).move_to(c)
             for i, c in enumerate(cols)]
    boxes[1].set_stroke(opacity=0.8)
    dash = DashedLine(boxes[1].get_corner(UL), boxes[1].get_corner(UR), stroke_color=Tech.muted)
    return out + boxes + [dash, ticks(boxes[0], DEFEND), pair, cap]


def f_stakes(sc, tag):
    st, v = Story, vertical()
    head, tg = header(sc, st, 50), tag_line(tag, st)
    cards = VGroup()
    for c in sc["cards"]:
        col = tone(c.get("color"), st)
        w, h = (config.frame_width - 1.0, 1.9) if v else (3.9, 2.5)
        box = story_panel(w, h, col)
        lab = pill(c["label"], col, 24).next_to(box.get_top(), DOWN, buff=0.3)
        txt = fit(Text(c["text"], font=st.body_font, weight="MEDIUM", font_size=30, color=st.text,
                       line_spacing=1.0), w - 0.5).next_to(lab, DOWN, buff=0.3)
        cards.add(VGroup(box, lab, txt))
    cards.arrange(DOWN if v else RIGHT, buff=0.35 if v else 0.45)
    stops = VGroup()
    for i, r in enumerate(sc.get("route", [])):
        stops.add(VGroup(Dot(radius=0.09, color=HIGHLIGHT if i == 0 else st.muted),
                         Text(r, font=st.mono_font, font_size=18, color=st.muted)).arrange(DOWN, buff=0.12))
    stops.arrange(RIGHT, buff=0.9)
    track = Line(stops[0][0].get_center(), stops[-1][0].get_center(), stroke_color="#3A3550", stroke_width=4)
    route = fit(VGroup(track, stops), config.frame_width - 1.2).next_to(tg, UP, buff=0.4)
    cy, h = body_area(head, route)
    fit(cards, config.frame_width - 0.8, h).move_to([0, cy, 0])
    return [stars(), head, cards, track, stops, tg]


def f_recap(sc, tag):
    st = Story
    head, tg = header(sc, st, 54), tag_line(tag, st)
    rows = VGroup()
    for r in sc["rows"]:
        col = tone(r.get("color"), st)
        lab = pill(r["label"], col, 26)
        lab_w = 3.0
        slot = Rectangle(width=lab_w, height=lab.height, stroke_width=0, fill_opacity=0)
        lab.move_to(slot, aligned_edge=LEFT)
        txt = Text(r["text"], font=st.body_font, weight="MEDIUM", font_size=32, color=st.text, line_spacing=1.0)
        rows.add(VGroup(VGroup(slot, lab), txt).arrange(RIGHT, buff=0.4, aligned_edge=UP))
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.55)
    cy, h = body_area(head, tg)
    fit(rows, config.frame_width - 1.4, h - 0.4).move_to([0, cy, 0]).to_edge(LEFT, buff=0.9)
    rule = Line(rows.get_corner(UL) + LEFT * 0.35 + UP * 0.1, rows.get_corner(DL) + LEFT * 0.35 + DOWN * 0.1,
                stroke_color="#3A3550", stroke_width=6)
    return [stars(), head, rule, rows, tg]


def f_pack(sc, tag):
    head, tg, out = tech_base(sc, tag)
    v = vertical()
    tree = VGroup()
    for i, (path, what) in enumerate(sc["tree"]):
        branch = "└─" if i == len(sc["tree"]) - 1 else "├─"
        tree.add(VGroup(mono(f"{branch} {path}", STRUCTURE, 24), mono(what, Tech.muted, 20)))
    col_x = max(r[0].width for r in tree) + 0.5
    for r in tree:
        if v:
            r[1].next_to(r[0], DOWN, buff=0.12, aligned_edge=LEFT)
        else:
            r[1].move_to(r[0].get_left() + RIGHT * col_x, aligned_edge=LEFT)
    tree.arrange(DOWN, aligned_edge=LEFT, buff=0.24)
    root = mono(sc.get("root", "vuln-anatomy/"), Tech.text, 24)
    tree = VGroup(root, tree).arrange(DOWN, aligned_edge=LEFT, buff=0.24)
    q = Text(sc["question"], font=Tech.title_font, weight="MEDIUM", font_size=40, color=HIGHLIGHT, line_spacing=1.0)
    qmark = Text("?", font=Tech.title_font, weight="BOLD", font_size=120, color=ATTACK)
    qrow = VGroup(qmark, q).arrange(RIGHT, buff=0.4)
    cy, h = body_area(head, tg)
    body = VGroup(tree, qrow).arrange(DOWN, aligned_edge=LEFT, buff=0.7)
    fit(body, config.frame_width - 1.6, h - 0.4).move_to([0, cy, 0]).to_edge(LEFT, buff=0.8)
    frame = tech_panel(tree.width + 0.6, tree.height + 0.5).move_to(tree)
    return out + [frame, ticks(frame), tree, qrow]


FRAMES = {"desk": f_desk, "statement": f_statement, "two-sides": f_two_sides, "sting": f_sting,
          "patch-arrives": f_patch_arrives, "take": f_take, "code": f_code, "chain": f_chain,
          "terminal": f_terminal, "results": f_results, "rule": f_rule, "diff": f_diff, "checklist": f_checklist,
          "split": f_split, "stakes": f_stakes, "recap": f_recap, "pack": f_pack}


# ---------------------------------------------------------------- animation (--animate)
LAPTOP_SCREEN = dict(center=[2.6, -0.3, 0], width=1.9, height=1.15)  # where S04-style desks put the screen


def _anim(m):
    if isinstance(m, Arrow):
        return GrowArrow(m)
    if isinstance(m, (Line, DashedLine)):
        return Create(m)
    if isinstance(m, VGroup) and len(m) and all(isinstance(x, Arrow) for x in m):
        return LaggedStart(*[GrowArrow(x) for x in m], lag_ratio=0.35)
    return FadeIn(m, shift=UP * 0.08)


def animate_scene(scene: Scene, sc: dict, tag: str) -> None:
    """Build the frame up over the scene's length, then hold. Motion rules: docs/style-bible.md#motion."""
    REFS.clear()
    secs = float(sc.get("seconds", 6))
    story = sc.get("mode") == "story"
    items = [m for m in FRAMES[sc["frame"]](sc, tag) if m is not None and len(m.get_family()) > 0]
    used = 0.0
    if sc.get("enter") == "open-out":
        scene.camera.background_color = Story.bg
        scr = RoundedRectangle(corner_radius=0.06, width=LAPTOP_SCREEN["width"], height=LAPTOP_SCREEN["height"],
                               fill_color=Tech.bg, fill_opacity=1, stroke_color=STRUCTURE, stroke_width=2
                               ).move_to(LAPTOP_SCREEN["center"])
        scene.add(scr)
        scene.wait(0.3)
        scene.play(scr.animate.set(width=config.frame_width + 0.4).set(height=config.frame_height + 0.4)
                   .move_to([0, 0, 0]).set_stroke(width=0), run_time=0.9, rate_func=rate_functions.ease_in_out_cubic)
        scene.camera.background_color = Tech.bg
        scene.remove(scr)
        used += 1.2
    else:
        scene.camera.background_color = Story.bg if story else Tech.bg
    bg, rest = items[0], items[1:]
    scene.add(bg)
    # the header lands first, the rest builds in reading order
    build = min(max(1.2, 0.3 * len(rest)), secs * 0.45)
    scene.play(LaggedStart(*[_anim(m) for m in rest], lag_ratio=0.55), run_time=build,
               rate_func=rate_functions.ease_out_sine)
    used += build
    if sc.get("motion") == "note-into-stack" and "note" in REFS:
        note, card = REFS["note"], REFS["card"]
        scene.wait(0.8)
        scene.bring_to_front(note)
        scene.play(note.animate.scale(0.75).rotate(-0.45).move_to(card.get_corner(UR) + LEFT * 0.35 + DOWN * 0.45),
                   run_time=0.8, rate_func=rate_functions.ease_in_out_sine)
        used += 1.6
    scene.wait(max(secs - used, 2.0))


def render_clip(sc: dict, tag: str, out_mp4: Path, tmp: Path, quality: str) -> None:
    portrait = sc.get("aspect") == "9:16"
    w, h = {"high": (1920, 1080), "low": (1280, 720)}[quality]
    if portrait:
        w, h = h, w
    fw, fh = (8.0, 8.0 * h / w) if portrait else (8.0 * w / h, 8.0)

    class Clip(Scene):
        def construct(self):
            animate_scene(self, sc, tag)

    with tempconfig({"pixel_width": w, "pixel_height": h, "frame_width": fw, "frame_height": fh, "frame_rate": 30,
                     "media_dir": str(tmp), "write_to_movie": True, "disable_caching": True,
                     "output_file": sc["id"], "verbosity": "WARNING", "progress_bar": "none"}):
        Clip().render()
        mp4 = sorted(tmp.rglob(f"{sc['id']}.mp4"), key=lambda p: p.stat().st_mtime)[-1]
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(mp4, out_mp4)


def join(clips: list[Path], out: Path) -> None:
    import subprocess
    out.parent.mkdir(parents=True, exist_ok=True)
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags",
                    "+faststart", "-an", str(out)], check=True)
    lst.unlink()


# ---------------------------------------------------------------- rendering
def render_scene(sc: dict, tag: str, out_png: Path, tmp: Path) -> None:
    portrait = sc.get("aspect") == "9:16"
    w, h = (1080, 1920) if portrait else (1920, 1080)
    fw, fh = (8.0, 8.0 * 1920 / 1080) if portrait else (8.0 * 1920 / 1080, 8.0)
    builder = FRAMES[sc["frame"]]
    bg = Story.bg if sc.get("mode") == "story" else Tech.bg

    class Still(Scene):
        def construct(self):
            self.camera.background_color = bg
            self.add(*[m for m in builder(sc, tag) if m is not None])

    with tempconfig({"pixel_width": w, "pixel_height": h, "frame_width": fw, "frame_height": fh,
                     "media_dir": str(tmp), "save_last_frame": True, "write_to_movie": False,
                     "disable_caching": True, "output_file": sc["id"], "verbosity": "WARNING",
                     "progress_bar": "none"}):
        Still().render()
        png = sorted(tmp.rglob(f"{sc['id']}*.png"), key=lambda p: p.stat().st_mtime)[-1]
    out_png.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(png, out_png)


def contact_sheet(pack: Path, scenes: list[dict]) -> Path:
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(str(FONT_DIR / "JetBrainsMono-Medium.ttf"), 22)
    small = ImageFont.truetype(str(FONT_DIR / "JetBrainsMono-Regular.ttf"), 18)
    main = [s for s in scenes if not s.get("short")]
    shorts = [s for s in scenes if s.get("short")]
    tw, th, pad, cols = 640, 360, 24, 4
    rows = -(-len(main) // cols)
    sh_w, sh_h = 270, 480
    W = cols * tw + (cols + 1) * pad
    H = pad + rows * (th + 60 + pad) + (sh_h + 60 + pad * 2 if shorts else 0) + 60
    sheet = Image.new("RGB", (W, H), "#101014")
    d = ImageDraw.Draw(sheet)
    d.text((pad, 18), f"{pack.name} · contact sheet · {len(main)} keyframes + {len(shorts)} Short", font=font,
           fill="#E6F1FF")
    y0 = 70
    for i, s in enumerate(main):
        r, c = divmod(i, cols)
        x, y = pad + c * (tw + pad), y0 + r * (th + 60 + pad)
        im = Image.open(pack / "render" / "keyframes" / f"{s['id']}.png").convert("RGB").resize((tw, th))
        sheet.paste(im, (x, y))
        d.text((x, y + th + 8), f"{s['id']} · {s['beat']} · {s['mode']} · {s.get('seconds', '?')} s", font=small,
               fill="#9A93B5")
    if shorts:
        y = y0 + rows * (th + 60 + pad) + pad
        d.text((pad, y - 10), "Short 1 (9:16)", font=font, fill="#E6F1FF")
        for i, s in enumerate(shorts):
            x = pad + i * (sh_w + pad)
            im = Image.open(pack / "render" / "shorts" / f"{s['id']}.png").convert("RGB").resize((sh_w, sh_h))
            sheet.paste(im, (x, y + 30))
            d.text((x, y + 30 + sh_h + 8), f"{s['id']} · {s['mode']}", font=small, fill="#9A93B5")
    out = pack / "render" / "contact-sheet.png"
    sheet.save(out, optimize=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes")
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--animate", action="store_true",
                    help="render clips and join them into preview/animatic.mp4 (+ preview/short-N.mp4)")
    ap.add_argument("--quality", choices=["high", "low"], default="high", help="--animate only: 1080p or 720p")
    a = ap.parse_args()
    sf = Path(a.scenes).resolve()
    pack = sf.parent
    spec = yaml.safe_load(sf.read_text())
    scenes = spec["scenes"]
    for sc in scenes:
        if sc["frame"] not in FRAMES:
            sys.exit(f"{sc['id']}: unknown frame '{sc['frame']}' (known: {', '.join(FRAMES)})")
    register_fonts()
    todo = [sc for sc in scenes if not a.only or sc["id"] in a.only]
    with tempfile.TemporaryDirectory() as td:
        for sc in todo:
            if a.animate:
                render_clip(sc, spec["tag"], pack / "render" / "clips" / f"{sc['id']}.mp4", Path(td), a.quality)
                print(f"animated {sc['id']} ({sc['frame']}, {sc.get('seconds')} s)")
            else:
                sub = "shorts" if sc.get("short") else "keyframes"
                render_scene(sc, spec["tag"], pack / "render" / sub / f"{sc['id']}.png", Path(td))
                print(f"rendered {sc['id']} ({sc['frame']})")
    if a.only:
        return
    if a.animate:
        clips = pack / "render" / "clips"
        join([clips / f"{s['id']}.mp4" for s in scenes if not s.get("short")], pack / "preview" / "animatic.mp4")
        for n in sorted({s["short"] for s in scenes if s.get("short")}):
            join([clips / f"{s['id']}.mp4" for s in scenes if s.get("short") == n], pack / "preview" / f"short-{n}.mp4")
        print("previews:", ", ".join(str(p.relative_to(pack)) for p in sorted((pack / "preview").glob("*.mp4"))))
    else:
        print("contact sheet:", contact_sheet(pack, scenes))


if __name__ == "__main__":
    main()
