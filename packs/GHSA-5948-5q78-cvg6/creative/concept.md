# Concept: "Nobody clicked Preview" (episode 1, pilot)

Status: built from the user's choices on 2026-12-21 (house style: Forensic Blueprint x Night Shift per scene;
cast as unnamed roles; motif table approved, XSS motif A). The hook, layout and beat order below are Claude's
proposal for Checkpoint B review.

## The one idea
Two decisions that were each reasonable on their own combined into one bug [C3][C4][C5][C6]. The organiser did
nothing wrong: in our lab they only opened the proposal [C25][C26].

## Choices (recorded in fingerprint.yaml)
| Axis | Choice | Why this bug |
|---|---|---|
| Hook | cold open | The striking fact is what the organiser *didn't* do: no Preview click, no download [C26] |
| Opening | story | A stack of talk proposals read aloud on the night shift; the sticky note is the payload |
| Motif | `sticky-note-in-stack` (XSS motif A) | The attacker's note sits inside a proposal that gets read out to the page |
| Switch | the organiser's laptop | The proposal on screen opens out into the blueprint |
| Tech layout | `flow-chain` | Two chains (sanitiser + htmx, upload + CSP) meet at one node: script runs |
| Cast | attacker, analyst, patch | All three have a job here; later episodes should drop at least one |
| Beats | hook, intro, context, attacker-move, root-cause, lab, detection, fix, limits, recap, take, outro | Lab proof comes before detection, because the rule watches what the lab shows; intro and ending added on the user's request (2026-12-21) |

## Not doing
- No "hacker" imagery, no real event or company names: the event is the lab's `LabCon` [C25].
- No claim about when 2026.2.0 shipped: the brief marks that as an open question.
