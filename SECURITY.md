# Security and purpose

This repository is educational. It covers publicly disclosed vulnerabilities in open-source software so
that developers, defenders and security testers can understand, detect and fix them.

- Labs are deliberately vulnerable. Run them only on your own machine. Services bind to `127.0.0.1` and
  sit on internal Docker networks. Never expose them to a network or deploy them in the cloud.
- Exploits in this repo target only the containers in their own lab.
- Only test systems you own or are explicitly authorised to test.

## Reporting a problem
If a pack contains an error, or a lab could be misused beyond its local scope, open a private security
advisory on this repository (Security → Report a vulnerability).

## New vulnerabilities
If our own research finds a new vulnerability, we report it privately to the project and publish nothing
until it's fixed (coordinated disclosure).
