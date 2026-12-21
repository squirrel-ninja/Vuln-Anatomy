"""Convert web access logs into Sigma 'webserver' taxonomy events (JSONL).

Understands the Django runserver format ([21/Dec/2026 06:14:17] "GET /x HTTP/1.1" 200 3072)
and the nginx/Apache combined format. Output fields: cs-method, cs-uri-stem, cs-uri-query, sc-status.
Usage: python -m pipeline.access2events access.log > events.jsonl
"""
import json
import re
import sys

LINE = re.compile(r'"(?P<method>[A-Z]+) (?P<uri>\S+) HTTP/[\d.]+" (?P<status>\d{3})')


def convert(lines):
    for line in lines:
        m = LINE.search(line)
        if not m:
            continue
        stem, _, query = m.group("uri").partition("?")
        yield {"cs-method": m.group("method"), "cs-uri-stem": stem, "cs-uri-query": query,
               "sc-status": m.group("status")}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8", errors="replace") as fh:
        for ev in convert(fh):
            print(json.dumps(ev))
