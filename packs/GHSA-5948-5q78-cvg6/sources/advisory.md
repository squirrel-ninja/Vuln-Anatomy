# pretalx: Stored Cross-Site Scripting in Organiser Backend

## Summary

Several stored cross-site scripting (XSS) issues let one pretalx user execute JavaScript in the browser of another user viewing the organiser backend. They fall into two classes by who can attack:

### Class A: submitter to organiser

A proposal submitter (an unprivileged, self-registered speaker) was able to store HTML in a proposal that executes JavaScript in the browser of an organiser or reviewer who later viewed that proposal. The application's `script-src 'self'` Content Security Policy was bypassed because submitters can also upload files (via the CfP *Resources* field) that ended up served from the same origin with an executable content type. Together these allowed full script execution in an authenticated organiser session. There were three issues found in this category:

- **I: DOMPurify bypass** The organiser-side Markdown preview sanitised proposal content client-side with DOMPurify in its default configuration, which keeps `data-*` attributes. htmx is loaded in the organiser backend, so a stored `data-hx-get` / `data-hx-trigger` gadget survived sanitisation and htmx fetched attacker-chosen URLs and swapped their body into the DOM as HTML.
- **II: CSP bypass via uploaded files.** In affected versions, the "Resources" field accepted uploads of any type, including files that are served from the pretalx origin with a JavaScript content type. With `script-src 'self'`, such a file executes when referenced as a `<script src>`, turning any HTML injection into arbitrary JavaScript execution.

### Class B: organiser to organiser

The vulnerabilities in this category require the attacker to already hold organiser / team access to the event (with at least the event-settings permission), so they matter most on multi-tenant hosts and for teams with mixed privilege levels.

- **III: Unsanitised CfP field help text.** A custom help text configured for a CfP field in the CfP editor was rendered without sanitisation, so stored HTML ran in the browser of other organisers viewing the editor.
- **IV: Unescaped organiser email address.** The event's organiser email address was interpolated into a `mailto:` link in the CfP settings help text without escaping, so HTML in that address ran in the browser of organisers viewing the CfP settings page.

## Patches and affected versions

These vulnerabilities are patched in v2026.2.0, versions before v2026.2.0 are considered vulnerable.

The severity was assessed following case *I* (the largest and most severe vulnerability of this bundle).

## Credit

Reported by Aikido Security (aikido.dev).
