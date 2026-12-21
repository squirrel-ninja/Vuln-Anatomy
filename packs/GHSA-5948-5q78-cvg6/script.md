# pretalx XSS explained: the talk proposal that ran code before anyone clicked Preview

## Cold open
[S01 · story]
**YOU:** An organiser opens one talk proposal. They don't click Preview. They don't download a thing.
In our lab, that was enough: a script from the speaker ran inside the organiser's session [C25][C26].

[S02 · story]
This is GHSA-5948-5q78-cvg6 in pretalx, fixed in version 2026.2.0 [C11]. In the next six minutes you'll
learn how it works, how to detect it in your web logs, and how to fix it. Everything you see runs in a
local lab, against our own containers.

## Intro: why this one matters
[S02B · story]
Three things make this worth six minutes. Who: any pretalx event with an open call for papers, because the
attacker only needs a self-registered speaker account [C2]. What they get: full script execution in an
organiser's logged-in session [C7]. And how bad GitHub thinks it is: rated HIGH [C23], fixed in 2026.2.0 [C11].
We'll go from the attacker's move, to the root cause, to the lab proof, to how you detect it and fix it.

## Context: who reads the proposals
[S03 · story]
pretalx is where a conference collects talks. Speakers send proposals, and organisers and reviewers read
them in the organiser backend [C2]. Anyone who can register as a speaker can send one [C2].
So the people reading are trusted, and the people writing are strangers. That's normal for a call for papers.
It's also exactly the shape of a stored XSS bug: one user stores something, another user's browser runs it [C1].

## The attacker's move
[S04 · story]
The attacker slips a sticky note into the stack. It comes in two parts.
Part one is a line in the proposal's abstract [C4]. Part two is a file in the Resources field, where speakers
attach slides [C5].

[S05 · tech]
Here's the line, exactly as our lab stores it:
a `div` with `data-hx-get` pointing at the uploaded `slides.html`, and `data-hx-trigger` set to `load` [C4].
No `<script>` tag. Nothing that looks like code.

## Root cause
[S06 · tech]
Two decisions, each reasonable on its own [C3][C6].

[S07 · tech]
Decision one: the organiser's Markdown preview cleans the proposal in the browser with DOMPurify, in its
default configuration [C3]. And that default keeps `data-*` attributes [C3]. To a sanitiser, a data
attribute is decoration.

[S08 · tech]
But the organiser backend also loads htmx [C4]. To htmx, `data-hx-get` is an instruction: fetch this URL,
and put the reply into the page as HTML [C4]. So the sanitiser lets the note through, and htmx reads it out.

[S09 · tech]
Decision two: the Content Security Policy says `script-src 'self'`. Only scripts from pretalx's own origin
may run [C6]. Sensible. But before the fix, the Resources field accepted any file type, and served it from
that same origin, with a JavaScript content type [C5]. So the speaker's `slides.js` counts as one of
pretalx's own scripts [C6].

[S10 · tech]
Put the two chains together. htmx fetches `slides.html`, which contains `<script src>` pointing at
`slides.js`. The CSP allows it, because it's same-origin [C6]. Result: full script execution in an
authenticated organiser session [C7]. And in our lab, the preview is rendered when the page loads, so the
organiser never had to click it [C26].

## Lab proof
[S11 · tech · lab footage]
Here's the lab on the vulnerable version, 2026.1.2. The organiser bot opens the proposal, and the page title
changes to our marker: "LAB PROOF: script ran in organiser view" [C25]. Our script does nothing else.

[S12 · tech · lab footage]
Two controls. With the line stored alone and no upload, htmx still swapped a page in, but no script ran [C29].
A normal proposal with PDF, PNG, text and CSV files ran nothing at all [C31].
On 2026.2.0, the `.js` upload is refused with an allow-list error [C27], and the `data-hx-get` element never
reaches the organiser's page [C28].

## Detection
[S13 · story sting]
**The analyst:** "Your upload logs look boring. Your proxy logs don't."

[S14 · tech]
When the script ran, the organiser's browser fetched two files from `/media/`: the uploaded `.html` and
the uploaded `.js` [C30]. That's what our Sigma rule looks for: a successful GET of a proposal resource
under `/media/` that a browser can execute, like `.js`, `.html` or `.svg`.
In CI it fires on the exploit run and stays silent on the normal proposal [C30][C31].
One false positive to expect: a speaker who really did upload HTML slides. Check the file before you close
the alert. The pack also has a hunt query you run on a read-only copy of the database, for stored `hx-`
attributes and resources with script extensions.

## Fix
[S15 · story]
And here comes the patch. Running, slightly late.

[S16 · tech · diff]
The sanitiser fix is one option: DOMPurify is now called with `ALLOW_DATA_ATTR: false` [C14], in the
organiser preview and in the public schedule's Markdown rendering too [C15].
The upload fix: file uploads and proposal attachments are now restricted to a safe set of types [C17], so
user files are never served same-origin as HTML, SVG and similar [C18].

[S17 · tech]
What you should do: upgrade to 2026.2.0 or later [C11]. And harden `/media/` at your reverse proxy anyway:
serve it as attachments with `X-Content-Type-Options: nosniff` [C20], ideally with one fixed,
non-executable content type [C21]. That breaks the script step even if a future bug lets HTML through.
The same release fixes two organiser-to-organiser issues: a CfP field help text that wasn't sanitised [C9],
and an organiser email that wasn't escaped [C10]. Those need organiser access already [C8], and the fix
routes the help text through pretalx's rich text cleaning [C22].

## Limits
[S18 · tech]
What we didn't test: the organiser-to-organiser issues and the public schedule [C15][C8]. Our lab serves
`/media/` with Django's development server, so a hardened proxy in front of an old version would likely
block the script step, but we haven't proven that [C21].
GitHub rates this HIGH, CWE-79 and CWE-434 [C23], with the scoring based on the sanitiser issue [C12][C24].
Credit to Aikido Security, who reported it [C13].

## Recap
[S20 · story]
So, in three lines.
Root cause: a sanitiser kept `data-*` attributes [C3], htmx treats them as instructions [C4], and the CSP
trusted any file on pretalx's own origin, including the speaker's upload [C5][C6].
Detect it: look for the organiser's browser fetching an uploaded `.js` or `.html` from `/media/` [C30].
Fix it: upgrade to 2026.2.0 [C11], and serve `/media/` as attachments with nosniff [C20].

## My take
[S19 · story]
**YOU:** (your words; record after you've watched the lab run. Points you could pick from, all from the brief:)
- Neither decision was wrong on its own [C3][C6]. The bug lives in the gap between two teams' defaults.
- `script-src 'self'` is only as strong as the rule for what users can put on "self" [C5][C6].
- The fixes are dated July 2026 [C16][C19] and the advisory December 2026 [C23]. Why the gap is still an open
  question in our notes, so say that if you mention it.

## Where to go next
[S21 · tech]
Everything in this episode is in the pack for GHSA-5948-5q78-cvg6: the lab that runs both versions on your own
machine, the Sigma rule with Splunk and Elastic versions, and the hunt query for a read-only copy of your
database. The lab only ever talks to its own containers.
If you run pretalx, check your version today [C11]. If you build web apps, the question to take away is this:
when your sanitiser keeps an attribute, who else on the page reads it [C3][C4]?

## Production notes
Episode 1 · target 6 min · scenes in `scenes.yaml`. Lines marked **YOU** are recorded in your own voice;
everything else is narration (also yours, unless you decide otherwise at Checkpoint B).
