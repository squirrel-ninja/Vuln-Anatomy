# Style bible

Read this before any creative, script or animation work.
**Status:** art direction chosen by the user on 2026-12-21: a mix of Forensic Blueprint and Night Shift,
picked per scene. Cast names and the motif table are still drafts awaiting approval.

Reference renders: `docs/style-boards/` · code: `animation/mix.py` (house style), `animation/style_boards.py`
(the three original candidates, kept for reference).

## The house style: one show, two modes
| | Story mode (Night Shift) | Tech mode (Blueprint) |
|---|---|---|
| Purpose | people, intent, consequence, humour | mechanism, proof, precision |
| Background | warm dark `#17151F` | navy `#0A1A2B` + 0.5-unit grid `#12304A` |
| Panels | chunky rounded (r 0.3, 4 px), fill `#24212F`, pill labels | line work only, square corners, numbered callouts, corner ticks |
| Title weight | Inter Display Heavy | Inter Display Medium; labels in JetBrains Mono caps |
| Cast | full colour, can talk | cyan line sketches, pointers only, never talk |

### Shared tokens (identical in both modes, so the cut never feels like another channel)
- Attacker `#FF8A3D` (orange) · Defender `#2EC4B6` (teal) · Highlight `#FFD166` (yellow: sticky note, alerts)
- Blueprint structure lines `#5CC8FF` (cyan) are decoration, not a meaning colour.
- Fonts: Inter, Inter Display, JetBrains Mono (all SIL OFL). IBM Plex Serif is not used in the house style.
- Tag line on every frame: `<ID> · fixed in <version> · lab only`.

### Which mode for which scene
Every scene in `scenes.yaml` declares `mode: story` or `mode: tech`.
| Beat | Mode |
|---|---|
| Cold open / hook | story |
| Context: what the software is, who runs it | story |
| The attacker's move (what they send) | story, cut to tech for the exact payload |
| Root cause, code, data flow, trust boundaries | **tech** |
| Lab proof (our terminal / browser footage) | tech frame around the footage |
| Detection logic (the rule, fields, what it misses) | **tech**; Shift may deliver the one-line takeaway in story mode |
| Fix: the patch arrives | story (Pat arrives), then **tech** for the diff |
| Applicability / limits | tech |
| "My take" (user's own voice) | story |
| Shorts | story by default, one tech panel for the "how" beat |

### Switching rules
- **Story to tech:** the screen opens out. A screen, whiteboard or document in the story scene grows to
  fill the frame and becomes the blueprint (`MixTransition`, about 0.9 s). The screen previews the blueprint
  layout before the switch.
- **Tech to story:** the blueprint folds back into the screen it came from, or a hard cut on a chapter label.
- At most one full switch per chapter, plus story "stings" of up to 4 s inside tech mode (a character
  reaction). Never switch mode in the middle of an explanation.
- In tech mode the cast is sketched (`sketch()`), sits at panel edges and never covers text or code.

## Fixed rules
### Type
- Code is always monospace text, never a screenshot, never smaller than 18 px at 1080p.
- Real identifiers only, from the brief or our lab. Shorten paths with `...`; never invent code.
- Inter and JetBrains Mono must be vendored into `animation/assets/fonts/` before the CI render workflow
  (IBM Plex Serif is already there from the candidate round).

### Colour meaning
- Orange = attacker path, teal = defender. A colour-blind safe pair; meaning is also carried by labels and
  arrows, never by colour alone. One accent per frame for "the thing to look at"; everything else muted.

### Policy visuals (classifier-safe, see CLAUDE.md)
- No hoodies, skulls, glitch "hacker" effects, Matrix rain or padlock clichés. No real company logos.
- On-screen hosts only `*.test`, `127.0.0.1` or lab container names.
- The Root cause, Detection and Fix chapters each get an on-screen chapter label.

### Running cast (names are placeholders until approved)
- **Grub**, the attacker gremlin: mischievous, never menacing; the payload is always a sticky note.
- **Shift**, the on-call analyst: tired, sharp, coffee; delivers the detection line; eyes open wide on alerts.
- **Pat**, the patch: always running, often late; arrives in the Fix chapter.

### Motion
- One idea per beat. Hold every key frame at least 2 s.
- Transitions 0.4–0.8 s (the mode switch about 0.9 s). The attack path draws itself in orange; the fix cuts it.
- Code appears line by line in sync with narration; the line being discussed is highlighted.
- No camera shake, no flashing (photosensitivity), no stock footage, no reused footage between episodes.

### 16:9 vs 9:16
- 16:9: the full flow on one screen (three panels).
- 9:16 Shorts: one panel per screen, bigger type, one character at most.
- Shorts safe zone: keep text clear of the bottom and right edges, where the YouTube player puts its
  buttons. Measure the exact margins on a private test upload before the first Short; the current boards put
  the caption too low.

### Captions
- The uploaded caption file is our checked transcript. Burned-in captions only in Shorts, max two lines.

## Per-bug-class motifs (draft, awaiting approval)
| Bug class | Story-mode motif | Tech-mode motif |
|---|---|---|
| Path traversal | `../` footprints walking out through a side door | path resolution as a floor plan with the wall that is missing |
| XSS / stored injection | a sticky note slipped into a stack that someone else reads aloud | sanitiser as a sieve; the kept attribute is "the gap" |
| CI/CD supply chain | a box from outside loaded onto the factory belt | pipeline as a circuit; the untrusted input wire reaching `exec` |
| Resource exhaustion | one huge parcel jams the funnel | memory as a tank gauge filling up |
| Auth bypass | a door whose lock is only painted on | request flow skipping the check box |
| Deserialisation | a flat-pack box that builds itself into something else | object graph assembling into a gadget chain |

## Open decisions for the user
1. Cast: keep, rename or drop Grub / Shift / Pat.
2. Motifs table: approve or change.
