# Vulnerability Anatomy

Animated explainers and hands-on **CVE Purple Packs** for real vulnerabilities in open-source software.

Each pack covers one disclosed, patched vulnerability from five angles:

| Lane | For | What you get |
|---|---|---|
| Learn | everyone | Short + 5–8 min animated explainer |
| Break | pentesters, red teams, bug hunters | One-command local lab, exploit walkthrough, report-ready finding text |
| Catch | SOC, detection engineers, IR | Sigma rule **proven against the real exploit in CI**, SIEM conversions, sample logs, retro-hunt query |
| Fix | developers, AppSec | Patch guide, Semgrep rule to find the same bug class in your code |
| Govern | CISOs, GRC, auditors | 1-page brief, risk card, compliance mapping, evidence template |

## Safety
Labs run only on your machine: services bind to `127.0.0.1` on internal Docker networks and target only
their own containers. Every vulnerability covered is publicly disclosed. For learning and defence.
See [SECURITY.md](SECURITY.md).

## Licences
Code: MIT. Detection rules: [Detection Rule License 1.1](https://github.com/SigmaHQ/Detection-Rule-License).
Written and video content: CC BY-NC 4.0.

AI-assisted, human-verified, lab-tested.
