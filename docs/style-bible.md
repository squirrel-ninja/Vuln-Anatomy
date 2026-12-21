# Style bible (DRAFT: art direction not chosen yet)

Read this before any creative, script or animation work. Status: **draft, awaiting the user's pick of
art direction**. Sections marked *(direction)* are filled in once the user chooses.

Candidate boards: `animation/style_boards.py` (same beat, three looks, 16:9 and 9:16).
Render: `manim -s -qh animation/style_boards.py BoardBlueprint` (add `-r 1080,1920` for 9:16).

## Art direction *(direction)*
Candidates:
- **A. Forensic Blueprint:** navy engineering drawing, line work only, numbered callouts, "the gap" leader
  lines. Serious, documentary. Best fit: deep technical episodes, threat models.
- **B. Night Shift:** warm dark, chunky rounded panels, pill labels, a running cast. Character comedy.
  Best fit: Shorts, absurd root causes, recurring gags.
- **C. Paper Trail:** paper and ink, serif headlines, highlighter, evidence stamps. Investigative editorial.
  Best fit: timelines, "who knew what when", compliance angle.

## Fixed rules (any direction)
### Type
- Fonts: Inter (body), Inter Display (titles), JetBrains Mono (code, IDs, labels), IBM Plex Serif (direction C
  only). All SIL OFL: free for commercial video. Files live in `animation/assets/fonts/` (Inter and JetBrains
  Mono still to be vendored there for CI renders).
- Code is always monospace, never an image of a screenshot, never a font smaller than 18 px at 1080p.
- Real identifiers only from the brief or our lab (`data-hx-get`, `GHSA-...`). Shorten paths with `...`,
  never invent code.

### Colour meaning
- **Attacker path = orange, defender = blue/teal.** A colour-blind safe pair; meaning is also carried by
  labels and arrows, never by colour alone.
- One accent colour per frame for "the thing to look at". Everything else muted.

### Policy visuals (classifier-safe, see CLAUDE.md)
- No hoodies, skulls, glitch "hacker" effects, Matrix rain or padlock clichés. No real company logos.
- On-screen hosts only `*.test`, `127.0.0.1` or lab container names. Every episode frame carries the tag line:
  `<ID> · fixed in <version> · lab only`.
- The Root cause, Detection and Fix chapters each get a chapter label on screen.

### Running cast (direction B uses it fully; A and C may use it only in Shorts)
- **Grub**, the attacker gremlin: mischievous, never menacing; the payload is always a sticky note.
- **Shift**, the on-call analyst: tired, sharp, coffee; delivers the detection line.
- **Pat**, the patch: always running, often late; arrives in the Fix chapter.
Names are placeholders until the user approves them. Characters never cover text or code.

### Motion
- One idea per beat. Hold every key frame at least 2 s so it can be read.
- Transitions 0.4–0.8 s. The attack path draws itself in the attacker colour; the fix "cuts" it.
- Code appears line by line in sync with the narration; the line being discussed is highlighted.
- No camera shake, no flashing (photosensitivity), no stock footage, no reused footage between episodes.

### 16:9 vs 9:16
- 16:9: full flow on one screen (three panels).
- 9:16 Shorts: **one panel per screen**, bigger type, one character at most. The stacked board in the
  candidates is only a palette and type check.
- Shorts safe zone: keep text clear of the bottom and right edges, where the YouTube player puts its
  buttons and caption. The exact margins are to be measured on a private test upload before the first Short.
  The current boards put the caption too low for Shorts.

### Captions
- The uploaded caption file is our checked transcript. Burned-in captions only in Shorts, max two lines.

## Per-bug-class motifs (draft, for the user to approve)
| Bug class | Motif |
|---|---|
| Path traversal | `../` footprints walking out of the building through a side door |
| XSS / stored injection | a sticky note slipped into a stack of papers that someone else reads aloud |
| CI/CD supply chain | a box from outside loaded onto the factory conveyor belt |
| Resource exhaustion | a funnel that a single huge parcel jams |
| Auth bypass | a door whose lock is only painted on |
| Deserialisation | a flat-pack box that assembles itself into something else |

## Open decisions for the user
1. Art direction: A, B, C, or a mix (for example C for main videos, B for Shorts).
2. Cast: keep, rename or drop Grub / Shift / Pat.
3. Motifs table: approve or change.
