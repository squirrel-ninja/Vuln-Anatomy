"""House style: Blueprint x Night Shift, two modes of one show.

Story mode (Night Shift): cold open, context, the attacker's move, the analyst's line, the patch arriving.
Tech mode (Blueprint): root cause mechanics, code, data flow, detection logic, the patch diff.
Shared across both: fonts, attacker orange, defender teal, highlight yellow. In tech mode the cast appears as
cyan line sketches. Mode switch = the analyst's laptop screen opens out into the blueprint.

  manim -s -qh animation/mix.py StoryColdOpen      # story-mode still (add -r 1080,1920 for 9:16)
  manim -s -qh animation/mix.py TechRootCause      # tech-mode still
  manim -qm animation/mix.py MixTransition         # animatic of the mode switch (16:9)
"""
from manim import (DOWN, LEFT, RIGHT, UP, UL, Create, FadeIn, FadeOut, GrowArrow, Line, Rectangle,
                   RoundedRectangle, Scene, Text, VGroup, Write, config, rate_functions)

from animation.style_boards import (TAG, Blueprint, NightShift, analyst, blueprint_deco, board, fit, gremlin,
                                    vertical)

ATTACK, DEFEND, HIGHLIGHT, STRUCTURE = "#FF8A3D", "#2EC4B6", "#FFD166", "#5CC8FF"


class Story(NightShift):
    attack = ATTACK; defend = DEFEND


class Tech(Blueprint):
    attack = ATTACK; defend = STRUCTURE  # blueprint line work stays cyan; "defender" meaning uses DEFEND


def sketch(mob, color=STRUCTURE, width=2.5):
    """The cast as blueprint line drawings: same shapes, no fill."""
    s = mob.copy()
    for m in s.family_members_with_points():
        m.set_fill(opacity=0).set_stroke(color, width=width, opacity=1)
    return s


def laptop():
    screen = RoundedRectangle(corner_radius=0.06, width=1.9, height=1.15, fill_color=Tech.bg, fill_opacity=1,
                              stroke_color=STRUCTURE, stroke_width=2)
    grid = VGroup(*[Line(screen.get_left() + RIGHT * 0.25 * k + UP * 0.5, screen.get_left() + RIGHT * 0.25 * k
                         + DOWN * 0.5, stroke_color="#12304A", stroke_width=1) for k in range(1, 8)])
    mini = VGroup(*[Rectangle(width=0.45, height=0.3, stroke_color=STRUCTURE, stroke_width=1.2)
                    for _ in range(3)]).arrange(RIGHT, buff=0.12).move_to(screen)
    base = RoundedRectangle(corner_radius=0.04, width=2.3, height=0.1, fill_color="#3A3550", fill_opacity=1,
                            stroke_width=0).next_to(screen, DOWN, buff=0.02)
    return VGroup(screen, grid, mini, base)


def proposal_stack():
    cards = VGroup()
    for k in range(3):
        c = VGroup(RoundedRectangle(corner_radius=0.08, width=1.6, height=2.0, fill_color="#F5F3FF", fill_opacity=1,
                                    stroke_color="#17151F", stroke_width=2))
        c.add(*[Line(c[0].get_corner(UL) + RIGHT * 0.2 + DOWN * (0.35 + 0.25 * j),
                     c[0].get_corner(UL) + RIGHT * (1.4 - 0.3 * (j % 2)) + DOWN * (0.35 + 0.25 * j),
                     stroke_color="#9A93B5", stroke_width=3) for j in range(6)])
        cards.add(c.rotate(0.12 * (k - 1)).shift(RIGHT * 0.12 * k + UP * 0.05 * k))
    label = Text("Talk proposals", font=Story.body_font, weight="SEMIBOLD", font_size=22, color=Story.muted)
    return VGroup(cards, label.next_to(cards, DOWN, buff=0.25))


def story_frame():
    st, fw, v = Story, config.frame_width, vertical()
    head = VGroup(Text("COLD OPEN", font=st.mono_font, weight="BOLD", font_size=20, color=st.attack),
                  Text("A proposal arrives", font=st.title_font, weight="HEAVY", font_size=50, color=st.text)
                  ).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
    fit(head, fw - 0.8).to_corner(UL, buff=0.4)
    tag = fit(Text(TAG, font=st.mono_font, font_size=15, color=st.muted), fw - 0.8).to_edge(DOWN, buff=0.28)
    cap = fit(Text("A speaker sends a talk proposal.\nAn organiser opens it.", font=st.body_font, weight="MEDIUM",
                   font_size=30, color=st.text, line_spacing=1.0), fw - 0.8).next_to(tag, UP, buff=0.32)
    stack, grub, lap, shift = proposal_stack(), gremlin().scale(1.0), laptop(), analyst()
    note = grub[-1]
    if v:
        stack.scale(0.9).move_to([-1.3, 2.0, 0]); grub.scale(0.8).next_to(stack, RIGHT, buff=0.2)
        lap.move_to([-0.9, -2.2, 0]); shift.scale(0.9).next_to(lap, RIGHT, buff=0.3).shift(UP * 0.1)
    else:
        stack.move_to([-3.0, 0.1, 0]); grub.next_to(stack, LEFT, buff=0.25).shift(DOWN * 0.2)
        lap.move_to([2.6, -0.2, 0]); shift.next_to(lap, RIGHT, buff=0.35).shift(UP * 0.15)
    desk = Line(lap.get_corner(DOWN + LEFT) + LEFT * 0.5, shift.get_corner(DOWN + RIGHT) + RIGHT * 0.3,
                stroke_color="#3A3550", stroke_width=6).align_to(lap[3], DOWN)
    return dict(head=head, cap=cap, tag=tag, stack=stack, grub=grub, note=note, laptop=lap, shift=shift, desk=desk)


class StoryColdOpen(Scene):
    def construct(self):
        self.camera.background_color = Story.bg
        f = story_frame()
        self.add(*f.values())


def tech_deco(st, blocks, head):
    behind, front = blueprint_deco(st, blocks, head)
    g = sketch(gremlin()).scale(0.6 if vertical() else 0.75)
    g.next_to(blocks[0], DOWN, buff=-0.25).align_to(blocks[0], LEFT).shift(RIGHT * 0.3)
    if vertical():
        g.align_to(blocks[0], RIGHT).shift(LEFT * 0.3)
    return behind, front + [g]


class TechRootCause(Scene):
    def construct(self):
        board(self, Tech, tech_deco)


class MixTransition(Scene):
    """~9 s animatic: story mode -> laptop screen opens out -> tech-mode root cause."""

    def construct(self):
        self.camera.background_color = Story.bg
        f = story_frame()
        story = VGroup(*[m for k, m in f.items() if k != "note"])
        self.play(FadeIn(story), run_time=0.6)
        self.wait(0.8)
        # the attacker slips the sticky note into the stack
        self.play(f["note"].animate.move_to(f["stack"][0][-1].get_center()).scale(0.6).rotate(-0.3),
                  run_time=0.9, rate_func=rate_functions.ease_in_out_sine)
        self.wait(0.4)
        # the organiser opens it: screen flashes the attacker colour
        screen = f["laptop"][0]
        self.play(screen.animate.set_stroke(ATTACK, width=5), run_time=0.35)
        # mode switch: the screen opens out to fill the frame and becomes the blueprint
        big = screen.copy()
        self.add(big)
        self.play(big.animate.set(width=config.frame_width + 0.2).set(height=config.frame_height + 0.2)
                  .move_to([0, 0, 0]).set_stroke(width=0), FadeOut(story), run_time=0.9,
                  rate_func=rate_functions.ease_in_out_cubic)
        parts = board(self, Tech, tech_deco, add=False)
        grid, *front = parts["behind"] + parts["front"]
        self.play(FadeIn(grid), Write(parts["head"]), run_time=0.7)
        b, a = parts["blocks"], parts["arrows"]
        for i in range(3):
            self.play(Create(b[i][0]), FadeIn(b[i][1:], shift=UP * 0.1), run_time=0.55)
            if i < 2:
                self.play(GrowArrow(a[i]), run_time=0.3)
        self.play(*[FadeIn(m) for m in front], FadeIn(parts["cap"]), FadeIn(parts["tag"]), run_time=0.6)
        self.wait(1.6)
