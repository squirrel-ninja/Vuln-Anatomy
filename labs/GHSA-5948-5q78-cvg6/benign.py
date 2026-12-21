"""Benign pretalx traffic for the false-positive check (lab only).

A speaker uploads normal resources (PDF, PNG, TXT, CSV) and writes Markdown with links, images and HTML that
pretalx allows; an organiser logs in, browses the backend and downloads every resource.
"""
import argparse
import re
import struct
import sys
import zlib
from urllib.parse import urlparse

import requests

from exploit import ALLOWED, csrf

PDF = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
       b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")


def png():
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\x30\x90\xc0" * 8 for _ in range(8))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


ABSTRACT = ("Talk about **parsers** and `tokens`.\n\n- [spec](https://example.test/spec)\n"
            "- <em>emphasis</em> and <a href=\"https://example.test\" title=\"t\">a link</a>\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--event", default="labcon")
    ap.add_argument("--code", required=True)
    a = ap.parse_args()
    if urlparse(a.base).hostname not in ALLOWED:
        sys.exit("refusing non-lab target")
    s = requests.Session()
    login = f"{a.base}/{a.event}/login/"
    s.post(login, data={"csrfmiddlewaretoken": csrf(s.get(login).text), "login_email": "speaker@lab.test",
                        "login_password": "lab-speaker-pw"}, headers={"Referer": login})
    edit = f"{a.base}/{a.event}/me/submissions/{a.code}/"
    for name, body, ctype in [("slides.pdf", PDF, "application/pdf"), ("diagram.png", png(), "image/png"),
                              ("notes.txt", b"speaker notes\n", "text/plain"),
                              ("data.csv", b"a,b\n1,2\n", "text/csv")]:
        page = s.get(edit).text
        data = {"csrfmiddlewaretoken": csrf(page), "title": "Benign talk", "abstract": ABSTRACT, "description": "",
                "notes": "", "resource-TOTAL_FORMS": "1", "resource-INITIAL_FORMS": "0",
                "resource-MIN_NUM_FORMS": "0", "resource-MAX_NUM_FORMS": "1000",
                "resource-0-description": name, "resource-0-link": ""}
        r = s.post(edit, data=data, files={"resource-0-resource": (name, body, ctype)}, headers={"Referer": edit})
        print(f"[speaker] upload {name} -> {r.status_code}")
    s.get(f"{a.base}/{a.event}/me/submissions/")
    s.get(f"{a.base}/{a.event}/")

    o = requests.Session()
    ol = f"{a.base}/orga/login/"
    o.post(ol, data={"csrfmiddlewaretoken": csrf(o.get(ol).text), "login_email": "organiser@lab.test",
                     "login_password": "lab-organiser-pw"}, headers={"Referer": ol})
    for path in ["/orga/", f"/orga/event/{a.event}/", f"/orga/event/{a.event}/submissions/",
                 f"/orga/event/{a.event}/submissions/{a.code}/", f"/orga/event/{a.event}/speakers/",
                 f"/orga/event/{a.event}/cfp/text", f"/orga/event/{a.event}/schedule/"]:
        print(f"[organiser] GET {path} -> {o.get(a.base + path).status_code}")
    page = o.get(f"{a.base}/orga/event/{a.event}/submissions/{a.code}/").text
    for m in sorted(set(re.findall(r'(/media/[^"\' >]+\.(?:pdf|png|txt|csv))', page))):
        print(f"[organiser] download {m} -> {o.get(a.base + m).status_code}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
