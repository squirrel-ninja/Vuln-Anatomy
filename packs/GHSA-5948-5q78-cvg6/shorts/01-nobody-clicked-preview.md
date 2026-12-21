# Short 1: Nobody clicked Preview

9:16 · target 45 s · story mode, one tech panel for the "how" (scenes `SH1-*` in `scenes.yaml`)

[SH1-1 · story]
**YOU:** The organiser opened a talk proposal. Didn't click Preview. Didn't download anything.
A script from the speaker still ran in their session [C25][C26]. Here's how, so you can detect it and fix it.

[SH1-2 · story]
The speaker hid a note in the abstract: a `data-hx-get` attribute [C4]. The sanitiser kept it, because it
keeps `data-*` attributes by default [C3].

[SH1-3 · tech]
htmx treats that attribute as an order: fetch this page and put it in [C4]. The page loads a `.js` file the
speaker uploaded as "slides", served from pretalx's own origin, so the CSP lets it run [C5][C6].

[SH1-4 · story]
Fixed in pretalx 2026.2.0 [C11]. Upgrade, and serve `/media/` as attachments with nosniff [C20].
Full episode and the detection rule are on the channel.
