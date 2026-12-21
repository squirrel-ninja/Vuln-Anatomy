# Style bible

Read this before any creative, script or animation work.
**Status:** art direction chosen by the user on 2026-12-21: a mix of Forensic Blueprint and Night Shift,
picked per scene. Cast launches as unnamed roles (user decision, 2026-12-21). Motif table approved by the user
on 2026-12-21.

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
| Detection logic (the rule, fields, what it misses) | **tech**; the analyst may deliver the one-line takeaway in story mode |
| Fix: the patch arrives | story (the patch arrives), then **tech** for the diff |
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
- Inter, Inter Display and JetBrains Mono are vendored in `animation/assets/fonts/` (SIL OFL, licences
  alongside) and registered by `animation/render.py`, so every machine renders the same type.

### Colour meaning
- Orange = attacker path, teal = defender. A colour-blind safe pair; meaning is also carried by labels and
  arrows, never by colour alone. One accent per frame for "the thing to look at"; everything else muted.

### Policy visuals (classifier-safe, see CLAUDE.md)
- No hoodies, skulls, glitch "hacker" effects, Matrix rain or padlock clichés. No real company logos.
- On-screen hosts only `*.test`, `127.0.0.1` or lab container names.
- The Root cause, Detection and Fix chapters each get an on-screen chapter label.

### Running cast: roles, unnamed at launch
- **The attacker** (gremlin): mischievous, never menacing; the payload is always a sticky note.
- **The analyst**: tired, sharp, coffee; delivers the detection line; eyes open wide on alerts.
- **The patch**: always running, often late; arrives in the Fix chapter.
- Narration says "the attacker", "the analyst", "the patch". No name labels on screen.
- Names come later, if ever: after 5–10 episodes, name only the character viewers already talk about in
  comments, ideally with the audience. Check any name for clashes with existing characters or brands first.
- The cast is a tool, not a mascot: it appears only when the story needs it. Some episodes have none.

### Motion
- One idea per beat. Hold every key frame at least 2 s.
- Transitions 0.4–0.8 s (the mode switch about 0.9 s). The attack path draws itself in orange; the fix cuts it.
- Code appears line by line in sync with narration; the line being discussed is highlighted.
- No camera shake, no flashing (photosensitivity), no stock footage, no reused footage between episodes.

### 16:9 vs 9:16
- 16:9: the whole flow on one screen. **The layout follows the bug's shape** (a chain, a floor plan, a timeline,
  a gauge, a circuit, an object graph, a diff), never a fixed panel count. The three-panel board in the
  reference renders is one layout among many, not the template.
- 9:16 Shorts: one panel per screen, bigger type, one character at most.
- Shorts safe zone: keep text clear of the bottom and right edges, where the YouTube player puts its
  buttons. Measure the exact margins on a private test upload before the first Short; the current boards put
  the caption too low.

### Captions
- The uploaded caption file is our checked transcript. Burned-in captions only in Shorts, max two lines.

## Anti-template rules (enforced by `pipeline.novelty`, run inside `pipeline.lint`)
What platforms penalise, and what viewers call "AI slop", is the same thing: videos that are clearly one
template with the nouns swapped. The house style gives the channel a recognisable look; every episode must
still be built from its own bug. These rules make that checkable.

Each scripted episode writes `creative/fingerprint.yaml` (schema: `schemas/fingerprint.schema.json`) with its
episode number and seven creative axes: hook type, opening mode, tech layout, motif, switch source, cast and
beat order. Against the previous episodes (by episode number, not folder name):
| Rule | Window | Level |
|---|---|---|
| Hook type differs from the previous episode, and is not used twice in the last 3 | 3 | error |
| Opening mode is not the same three episodes in a row | 3 | error |
| The story-to-tech switch opens out of a different object than last time (laptop, CI log, whiteboard, phone, printed report, terminal, monitor wall, or a hard cut) | 1 | error |
| Motif not reused within the last 3 episodes | 3 | error |
| At least 3 of the 7 axes differ from the previous episode | 1 | error |
| Same tech layout as last time | 1 | warning: fine only if the bug's shape needs it |
| Same cast in every recent episode | 3 | warning: leave the characters out once |
| Root cause, Detection and Fix beats present; the rest and their order vary | n/a | error (schema) |

Also checked:
- **Titles:** the title's skeleton (product names, IDs and numbers removed) must not match any of the last 5
  titles by more than 75%, and must not start with the same three words as the previous one. No
  "CVE-X explained in 60 seconds" every week.
- **Keyframes:** perceptual hashes of `render/keyframes/*.png`. An opening keyframe that is a near-copy of a
  recent episode's opening fails (no reused intro), so does a closing keyframe that copies a recent ending (no
  reused outro), and so does more than 30% of keyframes being near-copies.
  The threshold was calibrated on our own renders: the same template with different text is caught, and a
  different layout in the same house style is not. Provisional: recalibrate after 5 episodes.
- **Scenes:** the first scene must cite a claim from this episode's brief (the opening is built from this
  bug's facts), and no scene may use an asset from another pack (no reused footage).
- **Scripts:** no near-duplicate of any past script (more than 55% similar fails), filler phrase list,
  claim citations.

Not automatable, so these rules are kept by the people:
- Every main video has a proper start and end, built from its own bug (user decision, 2026-12-21): after the
  cold open, an **intro** (who is affected, what is at stake, the route through the episode), and at the end a
  **recap** (root cause, detect, fix in three lines) and an **outro** (where the pack is, one question to take
  away). No fixed intro bumper, no fixed outro or "subscribe" animation: the words and layout are this bug's.
- Every main video has original footage from our own lab and the user's own voice (at least the hook and
  "my take").
- Cadence stays moderate (2–3 videos a week), as in the plan.
- At Checkpoint B the user sees the new contact sheet **next to the previous episode's**, and rejects it if
  the two could be swapped.

## Per-bug-class motifs (approved by the user, 2026-12-21)
Three story-mode variants per class so repeats rotate (the motif rule blocks reuse within 3 episodes).
Tech-mode layouts follow the bug and are listed once.
| Bug class | Story motif A | Story motif B | Story motif C | Tech-mode layout |
|---|---|---|---|---|
| Path traversal | `../` footprints out through a side door | a lift with a basement button that isn't on the panel | a parcel re-addressed in pencil | floor plan with the missing wall |
| XSS / stored injection | a sticky note slipped into a stack someone reads aloud | a forged stage cue card | a note hidden in the minutes of a meeting | sanitiser as a sieve; the kept attribute is "the gap" |
| CI/CD supply chain | a box from outside loaded onto the factory belt | a guest who brings their own key to the server room | a recipe card that adds "and run this" | pipeline as a circuit; the untrusted wire reaching `exec` |
| Resource exhaustion | one huge parcel jams the funnel | a buffet plate that never stops being filled | a balloon inflating in a small room | memory as a tank gauge filling up |
| Auth bypass | a lock that is only painted on | a back door with "staff only" written on it, open | a badge that says whatever you want it to | request flow skipping the check box |
| Deserialisation | a flat-pack box that builds itself into something else | a "harmless" toy that unfolds into a crowbar | a sealed envelope that rewrites its own address | object graph assembling into a gadget chain |

## Open decisions for the user
None right now.
