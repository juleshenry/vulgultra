#!/usr/bin/env python3
"""Upload vulgultra-paper.pdf to its Zenodo draft. Never publishes.

The draft (record 25422260, DOI 10.5281/zenodo.25422260) was made on
zenodo.org. This puts the PDF that build.sh made into it, replacing an older
copy. Publishing stays a click on https://zenodo.org/uploads/25422260, and
a published record cannot be taken back.

Token: a Zenodo personal access token with the deposit:write scope only (no
deposit:actions, so it cannot publish), from $ZENODO_TOKEN or the macOS
keychain item "zenodo-token". To store it without it touching shell history:
    security add-generic-password -a "$USER" -s zenodo-token -w

    ./zenodo_upload.py --check   # show the draft and its files, change nothing
    ./zenodo_upload.py           # upload the PDF, replacing an older copy
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RECORD = "25422260"
DRAFT = f"https://zenodo.org/api/records/{RECORD}/draft"
HERE = Path(__file__).resolve().parent
PDF = HERE / "vulgultra-paper.pdf"
SOURCES = [HERE / "vulgultra-paper.tex", HERE / "refs.bib"]


def token():
    if os.environ.get("ZENODO_TOKEN"):
        return os.environ["ZENODO_TOKEN"]
    try:
        return subprocess.run(
            ["security", "find-generic-password", "-s", "zenodo-token", "-w"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("No token: set ZENODO_TOKEN or add the keychain item "
                 "(see the top of this file).")


def call(method, url, tok, body=None, ctype="application/json"):
    if body is not None and ctype == "application/json":
        body = json.dumps(body).encode()
    req = urllib.request.Request(url, data=body, method=method, headers={
        "Authorization": f"Bearer {tok}",
        "Content-Type": ctype,
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:500]
        sys.exit(f"{method} {url} -> {err.code}: {detail}")
    return json.loads(raw) if raw else None


def show(tok):
    """Print the draft's title, creators, DOI and files; return the file keys."""
    draft = call("GET", DRAFT, tok)
    meta = draft.get("metadata", {})
    names = [c.get("person_or_org", {}).get("name", "?")
             for c in meta.get("creators", [])]
    files = call("GET", f"{DRAFT}/files", tok).get("entries", [])
    print("title:   ", meta.get("title") or "(none yet)")
    print("creators:", ", ".join(names) or "(none yet)")
    print("doi:     ", draft.get("pids", {}).get("doi", {}).get("identifier")
          or "(none reserved)")
    print("files:   ", ", ".join(f"{f['key']} ({f.get('size')} B)" for f in files)
          or "(none)")
    print("draft:    https://zenodo.org/uploads/" + RECORD)
    return [f["key"] for f in files]


def upload(tok, existing):
    key = PDF.name
    if key in existing:
        call("DELETE", f"{DRAFT}/files/{key}", tok)
    call("POST", f"{DRAFT}/files", tok, [{"key": key}])
    call("PUT", f"{DRAFT}/files/{key}/content", tok, PDF.read_bytes(),
         "application/octet-stream")
    call("POST", f"{DRAFT}/files/{key}/commit", tok)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true",
                    help="show the draft and its files, change nothing")
    args = ap.parse_args()

    tok = token()
    existing = show(tok)
    if args.check:
        return

    newest_source = max(p.stat().st_mtime for p in SOURCES)
    if not PDF.exists() or PDF.stat().st_mtime < newest_source:
        sys.exit("The PDF is missing or older than its sources: run ./build.sh first.")
    todos = SOURCES[0].read_text().count("\\todo{")
    if todos:
        print(f"note: the paper still has {todos} \\todo markers. "
              "This only changes the private draft.")

    upload(tok, existing)
    print(f"uploaded {PDF.name}. Review and publish at "
          f"https://zenodo.org/uploads/{RECORD}")


if __name__ == "__main__":
    main()
