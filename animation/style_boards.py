"""Style-bible candidate boards: the same beat (pretalx root cause) in three art directions.

Render one still per scene and aspect ratio:
  manim -s -qh animation/style_boards.py BoardBlueprint                 # 16:9
  manim -s -qh -r 1080,1920 animation/style_boards.py BoardBlueprint    # 9:16 (Shorts)
Scenes: BoardBlueprint, BoardNightShift, BoardPaperTrail, CharacterSheet.
Layout adapts to the frame: three columns in 16:9, a vertical stack in 9:16.
Fonts: Inter, Inter Display, JetBrains Mono, IBM Plex Serif (all SIL OFL); see animation/assets/fonts.
"""
from manim import (DOWN, LEFT, ORIGIN, RIGHT, UP, UL, UR, DR, Arc, Arrow, Circle, DashedLine, Dot, Ellipse, Line,
                   Polygon, Rectangle, RoundedRectangle, Scene, Star, Text, VGroup, config)

# ---- shared content: every direction shows exactly this, so only the look differs ----
CHAPTER = "ROOT CAUSE"
TITLE = "pretalx: the proposal that runs code"
LABELS = ["Speaker's proposal", "DOMPurify, default config", "Organiser's browser"]
B1_CODE = '<div data-hx-get=\n  "/media/.../slides.html"\n  data-hx-trigger="load">'
B2_DROP = "removed  <script>, onerror="
B2_KEEP = "kept     data-hx-get, data-hx-trigger"
B3_LINES = 'htmx GET slides.html\n<script src="/media/.../slides.js">\nscript-src \'self\' allows it'
CAPTION = "The sanitiser kept the data-* attributes,\nand htmx treats them as instructions."
TAG = "GHSA-5948-5q78-cvg6  ·  fixed in 2026.2.0  ·  lab only"


# Manim keeps a landscape frame when only the pixel size changes; for 9:16 make the frame portrait too.
# Frame width 8 in portrait = frame height in landscape, so type sizes read the same in both.
if config.pixel_height > config.pixel_width:
    config.frame_width = 8.0
    config.frame_height = 8.0 * config.pixel_height / config.pixel_width


def vertical() -> bool:
    return config.frame_height > config.frame_width


def fit(mob, max_w, max_h=None):
    if mob.width > max_w:
        mob.scale_to_fit_width(max_w)
    if max_h and mob.height > max_h:
        mob.scale_to_fit_height(max_h)
    return mob


class Style:
    bg = "#000000"; panel_fill = "#111111"; panel_opacity = 1.0; stroke = "#FFFFFF"; text = "#FFFFFF"
    muted = "#888888"; attack = "#FF9F43"; defend = "#4EA8DE"
    title_font = "Inter Display"; title_weight = "BOLD"; body_font = "Inter"; mono_font = "JetBrains Mono"
    radius = 0.12; stroke_w = 2

    @classmethod
    def label(cls, i, text, w, accent):
        return fit(Text(text, font=cls.body_font, weight="SEMIBOLD", font_size=26, color=accent or cls.text), w - 0.4)

    @classmethod
    def panel(cls, w, h, accent):
        return RoundedRectangle(corner_radius=cls.radius, width=w, height=h, fill_color=cls.panel_fill,
                                fill_opacity=cls.panel_opacity, stroke_color=accent or cls.stroke,
                                stroke_width=cls.stroke_w)

    @classmethod
    def chapter(cls):
        return Text(CHAPTER, font=cls.mono_font, weight="BOLD", font_size=20, color=cls.attack)


def mono(st, s, color, size=22):
    return Text(s, font=st.mono_font, font_size=size, color=color, line_spacing=0.85)


def block(st, i, body, w, h, accent=None):
    box = st.panel(w, h, accent)
    lab = st.label(i, LABELS[i], w, accent)
    lab.next_to(box.get_top(), DOWN, buff=0.22).align_to(box, LEFT).shift(RIGHT * 0.22)
    fit(body, w - 0.44, h - lab.height - 0.6)
    body.next_to(lab, DOWN, buff=0.22, aligned_edge=LEFT)
    return VGroup(box, lab, body)


def board(scene, st, decorate=None, add=True):
    """Build the beat; add it to the scene (stills) or just return the parts (animatics)."""
    if add:
        scene.camera.background_color = st.bg
    fw, v = config.frame_width, vertical()
    w = fw - 0.8 if v else (fw - 2.4) / 3
    h = 2.5 if v else 2.15
    filt = VGroup(mono(st, B2_DROP, st.muted), mono(st, B2_KEEP, st.attack)).arrange(DOWN, aligned_edge=LEFT,
                                                                                   buff=0.18)
    blocks = VGroup(block(st, 0, mono(st, B1_CODE, st.attack), w, h),
                    block(st, 1, filt, w, h),
                    block(st, 2, mono(st, B3_LINES, st.text), w, h, accent=st.attack)
                    ).arrange(DOWN if v else RIGHT, buff=0.6 if v else 0.7)
    head = VGroup(st.chapter(), Text(TITLE.replace(": ", ":\n") if v else TITLE, font=st.title_font, weight=st.title_weight, font_size=46,
                                     color=st.text)).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
    fit(head, fw - 0.8).to_corner(UL, buff=0.4)
    tag = fit(Text(TAG, font=st.mono_font, font_size=15, color=st.muted), fw - 0.8).to_edge(DOWN, buff=0.28)
    cap = fit(Text(CAPTION, font=st.body_font, weight="MEDIUM", font_size=30, color=st.text, line_spacing=1.0),
              fw - 0.8).next_to(tag, UP, buff=0.32)
    top, bottom = head.get_bottom()[1] - 0.3, cap.get_top()[1] + 0.3
    blocks.move_to([0, (top + bottom) / 2 + (0 if v else 0.15), 0])
    arrows = VGroup(*[Arrow(a.get_bottom() if v else a.get_right(), b.get_top() if v else b.get_left(), buff=0.06,
                            color=st.attack, stroke_width=6, max_tip_length_to_length_ratio=0.4)
                      for a, b in [(blocks[0], blocks[1]), (blocks[1], blocks[2])]])
    behind, front = decorate(st, blocks, head) if decorate else ([], [])
    if add:
        scene.add(*behind, blocks, arrows, head, cap, tag, *front)
    return dict(behind=behind, blocks=blocks, arrows=arrows, head=head, cap=cap, tag=tag, front=front)


# ---------------- A: Forensic Blueprint: engineering drawing, line work only ----------------
class Blueprint(Style):
    bg = "#0A1A2B"; panel_fill = "#0A1A2B"; panel_opacity = 0.0; stroke = "#5CC8FF"; text = "#E6F1FF"
    muted = "#7F9BB5"; attack = "#FF9F43"; defend = "#5CC8FF"; radius = 0.0; stroke_w = 1.5
    title_weight = "MEDIUM"

    @classmethod
    def label(cls, i, text, w, accent):
        num = VGroup(Circle(0.17, stroke_color=cls.defend, stroke_width=1.5),
                     Text(f"{i + 1}", font=cls.mono_font, font_size=16, color=cls.defend))
        t = Text(text.upper(), font=cls.mono_font, weight="MEDIUM", font_size=19, color=accent or cls.defend)
        return fit(VGroup(num, t).arrange(RIGHT, buff=0.15), w - 0.4)

    @classmethod
    def chapter(cls):
        return Text(f"FIG. 2 · {CHAPTER}", font=cls.mono_font, weight="BOLD", font_size=20, color=cls.attack)


def blueprint_deco(st, blocks, head):
    fw, fh = config.frame_width, config.frame_height
    grid = VGroup()
    for k in range(int(fw / 0.5) + 2):
        x = -fw / 2 + k * 0.5
        grid.add(Line([x, -fh / 2, 0], [x, fh / 2, 0], stroke_color="#12304A", stroke_width=2 if k % 4 == 0 else 1))
    for k in range(int(fh / 0.5) + 2):
        y = -fh / 2 + k * 0.5
        grid.add(Line([-fw / 2, y, 0], [fw / 2, y, 0], stroke_color="#12304A", stroke_width=2 if k % 4 == 0 else 1))
    b2 = blocks[1][0]
    boundary = VGroup(DashedLine(b2.get_corner(UL) + UP * 0.15 + LEFT * 0.2, b2.get_corner(UR) + UP * 0.15 + RIGHT * 0.2,
                                 stroke_color=st.muted, stroke_width=1.5),
                      Text("trust boundary (client-side)", font=st.mono_font, font_size=13, color=st.muted))
    boundary[1].next_to(boundary[0], UP, buff=0.05)
    ticks = VGroup(*[Line(b[0].get_corner(c) + d * 0.12, b[0].get_corner(c) - d * 0.12, stroke_color=st.defend,
                          stroke_width=2) for b in blocks for c, d in [(UL, UP + LEFT), (DR, DOWN + RIGHT)]])
    keep = blocks[1][2][1]
    leader = VGroup(Line(keep.get_bottom() + DOWN * 0.05, keep.get_bottom() + DOWN * 0.45, stroke_color=st.attack,
                         stroke_width=1.5),
                    Text("the gap", font=st.mono_font, font_size=14, color=st.attack))
    leader[1].next_to(leader[0], DOWN, buff=0.05)
    stamp = Text("SHEET 1/1   SCALE: NTS", font=st.mono_font, font_size=12, color=st.muted)
    stamp.to_corner(UR, buff=0.4)
    return [grid], [boundary, ticks, leader, stamp]


class BoardBlueprint(Scene):
    def construct(self):
        board(self, Blueprint, blueprint_deco)


# ---------------- B: Night Shift: character comedy, chunky and warm ----------------
class NightShift(Style):
    bg = "#17151F"; panel_fill = "#24212F"; stroke = "#3A3550"; text = "#F5F3FF"; muted = "#9A93B5"
    attack = "#FF8A3D"; defend = "#2EC4B6"; radius = 0.3; stroke_w = 4; title_weight = "HEAVY"
    TAB_COLORS = ["#FF8A3D", "#9A93B5", "#2EC4B6"]

    @classmethod
    def label(cls, i, text, w, accent):
        t = Text(text, font=cls.title_font, weight="BOLD", font_size=22, color=cls.bg)
        pill = RoundedRectangle(corner_radius=0.2, width=t.width + 0.4, height=t.height + 0.22,
                                fill_color=cls.TAB_COLORS[i], fill_opacity=1, stroke_width=0)
        return fit(VGroup(pill, t.move_to(pill)), w - 0.4)


def gremlin(color="#FF8A3D", eye="#FFFFFF"):
    body = Ellipse(width=1.3, height=1.1, fill_color=color, fill_opacity=1, stroke_width=0)
    ears = VGroup(Polygon([-0.55, 0.3, 0], [-0.85, 0.85, 0], [-0.25, 0.5, 0]),
                  Polygon([0.55, 0.3, 0], [0.85, 0.85, 0], [0.25, 0.5, 0])).set_fill(color, 1).set_stroke(width=0)
    eyes = VGroup(*[VGroup(Circle(0.17, fill_color=eye, fill_opacity=1, stroke_width=0),
                           Dot(radius=0.07, color="#17151F").shift(RIGHT * 0.05 + UP * 0.02)
                           ).shift(RIGHT * x + UP * 0.12) for x in (-0.24, 0.24)])
    grin = Arc(radius=0.25, start_angle=3.6, angle=2.2, stroke_color="#17151F", stroke_width=4).shift(DOWN * 0.05)
    tooth = Polygon([0.02, -0.3, 0], [0.14, -0.3, 0], [0.08, -0.43, 0]).set_fill(eye, 1).set_stroke(width=0)
    note = VGroup(Rectangle(width=0.45, height=0.55, fill_color="#FFD166", fill_opacity=1, stroke_width=0)
                  .rotate(0.25).shift(RIGHT * 0.85 + DOWN * 0.15))
    note.add(*[Line([0.68 + 0.02 * k, -0.05 - 0.12 * k, 0], [0.98 + 0.02 * k, 0.03 - 0.12 * k, 0],
                    stroke_color="#7A5C00", stroke_width=2) for k in range(3)])
    return VGroup(ears, body, eyes, grin, tooth, note)


def analyst(color="#2EC4B6", alarmed=False):
    body = RoundedRectangle(corner_radius=0.3, width=1.1, height=0.9, fill_color=color, fill_opacity=1,
                            stroke_width=0).shift(DOWN * 0.55)
    head = Circle(0.38, fill_color="#F2D7C0", fill_opacity=1, stroke_width=0).shift(UP * 0.25)
    hair = Polygon([-0.38, 0.32, 0], [-0.3, 0.58, 0], [0.05, 0.68, 0], [0.36, 0.52, 0], [0.4, 0.3, 0],
                   [0.1, 0.45, 0]).set_fill("#3B2F2F", 1).set_stroke(width=0)
    headset = VGroup(Arc(radius=0.46, start_angle=0.1, angle=2.9, stroke_color="#17151F", stroke_width=5)
                     .shift(UP * 0.25), Dot([0.44, 0.2, 0], radius=0.09, color="#17151F"))
    if alarmed:
        eyes = VGroup(*[Circle(0.07, fill_color="#FFFFFF", fill_opacity=1, stroke_color="#17151F", stroke_width=2)
                        .move_to([x, 0.25, 0]) for x in (-0.13, 0.13)])
    else:  # tired, half-closed
        eyes = VGroup(*[Line([x - 0.06, 0.25, 0], [x + 0.06, 0.25, 0], stroke_color="#17151F", stroke_width=4)
                        for x in (-0.13, 0.13)])
    mug = VGroup(RoundedRectangle(corner_radius=0.05, width=0.3, height=0.34, fill_color="#FFFFFF", fill_opacity=1,
                                  stroke_width=0),
                 Arc(radius=0.1, start_angle=-1.4, angle=2.8, stroke_color="#FFFFFF", stroke_width=5).shift(RIGHT * 0.17)
                 ).shift(RIGHT * 0.75 + DOWN * 0.45)
    steam = VGroup(*[Arc(radius=0.08, start_angle=1.6, angle=3.0, stroke_color="#9A93B5", stroke_width=3)
                     .shift(RIGHT * (0.7 + 0.1 * k) + DOWN * (0.12 - 0.1 * k)) for k in range(2)])
    return VGroup(body, head, hair, headset, eyes, mug, steam)


def patch_char(color="#FFD166"):
    band = RoundedRectangle(corner_radius=0.3, width=1.5, height=0.62, fill_color=color, fill_opacity=1,
                            stroke_width=0)
    pad = RoundedRectangle(corner_radius=0.1, width=0.55, height=0.42, fill_color="#F7E3A1", fill_opacity=1,
                           stroke_width=0)
    holes = VGroup(*[Dot([x, y, 0], radius=0.025, color="#C9A227") for x in (-0.55, -0.45, 0.45, 0.55)
                     for y in (-0.1, 0.1)])
    eyes = VGroup(*[Dot([x, 0.05, 0], radius=0.05, color="#17151F") for x in (-0.1, 0.1)])
    mouth = Arc(radius=0.08, start_angle=0.3, angle=2.5, stroke_color="#17151F", stroke_width=3).shift(DOWN * 0.07)
    legs = VGroup(Line([-0.2, -0.3, 0], [-0.4, -0.65, 0]), Line([0.2, -0.3, 0], [0.35, -0.62, 0])
                  ).set_stroke(color, 6)
    sweat = Polygon([0.85, 0.35, 0], [0.92, 0.2, 0], [0.78, 0.2, 0]).set_fill("#4EA8DE", 1).set_stroke(width=0)
    clock = VGroup(Circle(0.16), Line(ORIGIN, UP * 0.11), Line(ORIGIN, RIGHT * 0.08)
                   ).set_stroke("#F5F3FF", 3).shift(LEFT * 0.95 + UP * 0.35)
    return VGroup(legs, band, pad, holes, eyes, mouth, sweat, clock).rotate(0.12)


def nightshift_deco(st, blocks, head):
    v = vertical()
    g = gremlin().scale(0.6 if v else 0.85)
    a = analyst(alarmed=True).scale(0.8 if v else 0.85)
    burst = VGroup(Star(n=8, outer_radius=0.42, inner_radius=0.26, fill_color="#FFD166", fill_opacity=1,
                        stroke_width=0), Text("!", font=st.title_font, weight="HEAVY", font_size=40, color=st.bg))
    burst.scale(0.7 if v else 1)
    b1, b3 = blocks[0][0], blocks[2][0]
    # characters stand below their box and peek over its bottom edge; they never cover text
    g.next_to(b1, DOWN, buff=-0.25).align_to(b1, LEFT).shift(RIGHT * 0.3)
    a.next_to(b3, DOWN, buff=-0.3).align_to(b3, RIGHT).shift(LEFT * 0.3)
    if v:  # in the vertical stack, box 1's gremlin sits at the right edge, clear of the arrow
        g.align_to(b1, RIGHT).shift(LEFT * 0.3)
    burst.move_to(b3.get_corner(UR) + LEFT * 0.2 + UP * 0.05)
    stars = VGroup(*[Dot([x, y, 0], radius=0.025, color="#3A3550") for x, y in
                     [(-6, 3.2), (-2.5, 3.6), (1.5, 3.3), (5.8, 3.7), (6.5, -2.4), (-6.6, -1.6), (3.9, 2.9),
                      (-1.8, 7.2), (1.6, 6.4), (-1.9, -6.5)]])
    # 9:16: one character per screen, so the phone frame stays readable
    return [stars], ([g, burst] if v else [g, a, burst])


class BoardNightShift(Scene):
    def construct(self):
        board(self, NightShift, nightshift_deco)


class CharacterSheet(Scene):
    def construct(self):
        st = NightShift
        self.camera.background_color = st.bg
        chars = [(gremlin(), "Grub", "the attacker gremlin. Mischievous, never menacing.\nCarries the payload as a sticky note."),
                 (analyst(), "Shift", "the on-call analyst. Tired, sharp, coffee.\nSays the detection line."),
                 (patch_char(), "Pat", "the patch. Always running, often late.\nArrives in the Fix chapter.")]
        cols = VGroup()
        for mob, name, desc in chars:
            mob.scale(1.4)
            n = Text(name, font=st.title_font, weight="HEAVY", font_size=44, color=st.text)
            d = Text(desc, font=st.body_font, font_size=18, color=st.muted, line_spacing=1.0)
            cols.add(VGroup(mob, n, d).arrange(DOWN, buff=0.35))
        cols.arrange(RIGHT, buff=1.0, aligned_edge=DOWN)
        fit(cols, config.frame_width - 1)
        head = Text("Running cast (original, ours)  ·  names are placeholders", font=st.mono_font, font_size=18,
                    color=st.attack).to_corner(UL, buff=0.4)
        rules = fit(Text("No hoodies, skulls or real logos  ·  attacker = orange, defender = teal (colour-blind safe pair)",
                         font=st.body_font, font_size=16, color=st.muted), config.frame_width - 1).to_edge(DOWN, buff=0.4)
        self.add(cols, head, rules)


# ---------------- C: Paper Trail: editorial investigation, paper and ink ----------------
class PaperTrail(Style):
    bg = "#F3EEE4"; panel_fill = "#FBF8F2"; stroke = "#1C1B19"; text = "#1C1B19"; muted = "#6B655C"
    attack = "#C8102E"; defend = "#1F4E79"; radius = 0.0; stroke_w = 1.2
    title_font = "IBM Plex Serif"; title_weight = "BOLD"

    @classmethod
    def label(cls, i, text, w, accent):
        return fit(Text(text, font="IBM Plex Serif", weight="SEMIBOLD", font_size=26, color=accent or cls.text),
                   w - 0.4)

    @classmethod
    def chapter(cls):
        return Text(f"PART II  ·  {CHAPTER}", font=cls.body_font, weight="BOLD", font_size=18, color=cls.attack)


def paper_deco(st, blocks, head):
    fw = config.frame_width
    y = head.get_bottom()[1] - 0.15
    rules = VGroup(Line([-fw / 2 + 0.4, y, 0], [fw / 2 - 0.4, y, 0], stroke_color=st.text, stroke_width=2.5),
                   Line([-fw / 2 + 0.4, y - 0.07, 0], [fw / 2 - 0.4, y - 0.07, 0], stroke_color=st.text,
                        stroke_width=0.8))
    shadows = VGroup(*[Rectangle(width=b[0].width, height=b[0].height, fill_color="#D9D1C3", fill_opacity=1,
                                 stroke_width=0).move_to(b[0]).shift(RIGHT * 0.08 + DOWN * 0.08) for b in blocks])
    keep = blocks[1][2][1]
    mark = Rectangle(width=keep.width + 0.16, height=keep.height + 0.1, fill_color="#F6D04D", fill_opacity=0.9,
                     stroke_width=0).move_to(keep)
    stamp = VGroup(Rectangle(width=2.0, height=0.44, stroke_color=st.attack, stroke_width=3),
                   Text("EVIDENCE · LAB", font=st.mono_font, weight="BOLD", font_size=17, color=st.attack)
                   ).rotate(0.1)
    stamp.move_to(blocks[2][0].get_corner(DR) + LEFT * 1.25 + UP * 0.4)
    return [rules, shadows], [mark, keep.copy(), stamp]


class BoardPaperTrail(Scene):
    def construct(self):
        board(self, PaperTrail, paper_deco)
