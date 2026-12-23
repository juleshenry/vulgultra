#!/usr/bin/env python3
"""Serve docs/ on localhost as HTML pages.

    python3 scripts/serve_docs.py              # http://127.0.0.1:8000/
    python3 scripts/serve_docs.py docs 8010    # another folder or port

HTML is the one form a page has here. A file that is HTML on disk is served as
it is. A Markdown file is served as the page of the same name: eval/smoothing.md
is eval/smoothing.html, in folder listings and in links between pages too. It
is rendered when asked for, so the page is never older than its source and no
second copy is written. The address of a .md file leads to its page; add ?raw
to a page's address to read the Markdown behind it.

A heading written "## Title {#id}" gets that id. Text is sent as UTF-8, so IPA
shows correctly. On the sound pages (those scripts/sound_norms.py writes)
every sound named in IPA is a button that plays the sound: see
scripts/ipa_sounds.py. Where such a page lists smoothing rules, they are also
drawn at its top, each changed sound in a coloured blob with an arrow to the
sound it becomes: see scripts/sound_map.py.

page() turns Markdown text into a whole page; a script that has Markdown in
hand and wants an HTML file on disk calls it.

Needs markdown-it-py, which is not in requirements.txt because nothing in the
pipeline uses it: `pip install markdown-it-py`.
"""

from __future__ import annotations

import functools
import html
import http.server
import io
import os
import re
import sys
import urllib.parse
from pathlib import Path

try:
    from markdown_it import MarkdownIt
except ImportError:
    sys.exit("serve_docs.py needs markdown-it-py: pip install markdown-it-py")

import ipa_sounds
import sound_map

ROOT = Path(__file__).resolve().parents[1]
MD = MarkdownIt("commonmark").enable(["table", "strikethrough"])
PLAIN_TEXT = (".md", ".tex", ".toml", ".json", ".jsonl", ".tsv", ".py")
HEADING_ID = re.compile(r"\s*\{#([\w.:-]+)\}\s*$")      # "## Title {#id}": the id is given, not derived
HIDDEN = ("__pycache__",)

STYLE = """
:root { color-scheme: light dark; --line: #d0d4da; --soft: #f3f4f6; --link: #0b57d0; }
@media (prefers-color-scheme: dark) { :root { --line: #3a3f47; --soft: #22262c; --link: #8ab4f8; } }
body { font: 16px/1.55 system-ui, sans-serif; max-width: 62rem; margin: 0 auto; padding: 0 1.25rem 4rem; }
nav { position: sticky; top: 0; background: Canvas; border-bottom: 1px solid var(--line);
      padding: .6rem 0; margin-bottom: 1rem; font-size: .9rem; display: flex; gap: 1rem; z-index: 2; }
nav .crumbs { flex: 1; }
a { color: var(--link); text-decoration: none; } a:hover { text-decoration: underline; }
h1, h2, h3, h4, h5, h6 { line-height: 1.25; margin-top: 2rem; scroll-margin-top: 3.5rem; }
h2 { border-bottom: 1px solid var(--line); padding-bottom: .25rem; }
p > a[id]:empty { scroll-margin-top: 3.5rem; }
.tw { overflow-x: auto; margin: 1rem 0; }
table { border-collapse: collapse; font-size: .92rem; }
th, td { border: 1px solid var(--line); padding: .3rem .6rem; vertical-align: top; }
th { background: var(--soft); position: sticky; top: 0; }
tr:nth-child(even) td { background: color-mix(in srgb, var(--soft) 55%, transparent); }
code { background: var(--soft); padding: .1em .3em; border-radius: 3px; font-size: .9em; }
pre { background: var(--soft); padding: .8rem 1rem; overflow-x: auto; border-radius: 6px; }
pre code { background: none; padding: 0; }
blockquote { border-left: 3px solid var(--line); margin-left: 0; padding-left: 1rem; }
img { max-width: 100%; }
.listing { list-style: none; padding: 0; columns: 18rem; }
.listing li { padding: .12rem 0; break-inside: avoid; }
.listing .folder { font-weight: 600; }
"""


def slugify(text: str, seen: dict[str, int]) -> str:
    """GitHub-style heading id, so #anchor links between pages land."""
    slug = re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return f"{slug}-{count}" if count else slug


def crumbs(url_path: str) -> str:
    """The way down to a page, each folder a link."""
    parts = [part for part in url_path.split("/") if part]
    out = ['<a href="/">docs</a>']
    for i, part in enumerate(parts):
        href = "/" + "/".join(urllib.parse.quote(p) for p in parts[: i + 1])
        last = i == len(parts) - 1 and not url_path.endswith("/")
        out.append(html.escape(part) if last else f'<a href="{href}/">{html.escape(part)}</a>')
    return " / ".join(out)


def relative_url(target: Path, page_path: str) -> str:
    return urllib.parse.quote(os.path.relpath(target, os.path.dirname(page_path)).replace(os.sep, "/"))


def has_page(markdown_file: str) -> bool:
    """A Markdown file is a page unless a real HTML file already has the name."""
    return os.path.isfile(markdown_file) and not os.path.exists(markdown_file[:-3] + ".html")


def link_to_page(href: str, page_path: str) -> str:
    """A link to a Markdown file leads to its page."""
    parts = urllib.parse.urlsplit(href)
    if parts.scheme or parts.netloc or not parts.path.endswith(".md"):
        return href
    target = os.path.join(os.path.dirname(page_path), urllib.parse.unquote(parts.path))
    if not has_page(target):
        return href
    return urllib.parse.urlunsplit(parts._replace(path=parts.path[:-3] + ".html"))


def frame(title: str, nav: str, body: str, style: str = STYLE, script: str = "") -> str:
    return (
        f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html.escape(title)}</title>\n<style>{style}</style>\n</head>\n<body>\n"
        f"<nav>{nav}</nav>\n{body}{script}\n</body>\n</html>\n"
    )


def page(source: str, path: str, nav: str) -> str:
    """Markdown text as a whole HTML page. `path` is where the page is on disk: its links are read from there."""
    tokens = MD.parse(source)
    seen, title = {}, None
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            kids = tokens[i + 1].children or []
            plain = "".join(kid.content for kid in kids if kid.type in ("text", "code_inline"))
            named = HEADING_ID.search(plain)
            texts = [kid for kid in kids if kid.type == "text"]
            if named and texts and HEADING_ID.search(texts[-1].content):
                texts[-1].content = HEADING_ID.sub("", texts[-1].content)
                plain = HEADING_ID.sub("", plain)
                token.attrSet("id", named.group(1))
            else:
                token.attrSet("id", slugify(plain, seen))
            title = title or plain
        elif token.type == "inline":
            for kid in token.children or []:
                if kid.type == "link_open" and kid.attrGet("href"):
                    kid.attrSet("href", link_to_page(kid.attrGet("href"), path))

    sounds, changes, kept = None, [], set()
    if ipa_sounds.MARK in source[:300]:
        sounds = ipa_sounds.Annotator(ipa_sounds.CLIP_DIR, relative_url(ipa_sounds.CLIP_DIR, path))
        changes = sound_map.read(tokens)          # the rules, before their sounds are made buttons
        kept = sound_map.kept(tokens, changes)
        sounds.annotate(tokens)

    body = MD.renderer.render(tokens, MD.options, {})
    body = body.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
    style, script = STYLE, ""
    if sounds and sounds.seen:
        drawn = sound_map.figure(changes, sounds, kept)           # the rules as a picture; "" where a page lists none
        body = body.replace("</h1>", "</h1>" + sounds.note() + drawn, 1) + sounds.key()
        style += ipa_sounds.STYLE
        script = f'<script data-clips="{html.escape(sounds.clip_url, quote=True)}">{ipa_sounds.SCRIPT}</script>'
        if drawn:
            style += sound_map.STYLE
            script += f"<script>{sound_map.SCRIPT}</script>"
    return frame(title or os.path.basename(path), nav, body, style, script)


def render(path: str, url_path: str) -> str:
    """One Markdown file as the page the server sends."""
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    nav = f'<span class="crumbs">{crumbs(url_path)}</span><a href="?raw">Markdown source</a>'
    return page(source, path, nav)


def listing(folder: str, url_path: str) -> str:
    """A folder: its folders, then its pages and files. A Markdown file is listed as its page."""
    folders, files = [], []
    for name in sorted(os.listdir(folder), key=str.lower):
        full = os.path.join(folder, name)
        if name.startswith(".") or name in HIDDEN:
            continue
        if os.path.isdir(full):
            folders.append(f'<li class="folder"><a href="{urllib.parse.quote(name)}/">{html.escape(name)}/</a></li>')
            continue
        if name.endswith(".md") and has_page(full):
            name = name[:-3] + ".html"
        elif name.endswith(".md"):
            continue                                       # a real page has the name: it is listed as itself
        files.append(f'<li><a href="{urllib.parse.quote(name)}">{html.escape(name)}</a></li>')
    title = url_path.strip("/") or "docs"
    body = f'<h1>{html.escape(title)}</h1>\n<ul class="listing">\n' + "\n".join(folders + files) + "\n</ul>\n"
    return frame(title, f'<span class="crumbs">{crumbs(url_path)}</span>', body)


def stamp(path: str) -> tuple:
    """What a rendered page depends on: its source, which clips are on disk, and what they are said to hold."""
    clips = ipa_sounds.CLIP_DIR
    listed = clips / "clips.tsv"
    return (os.stat(path).st_mtime_ns, clips.stat().st_mtime_ns if clips.is_dir() else 0,
            listed.stat().st_mtime_ns if listed.is_file() else 0)


class Handler(http.server.SimpleHTTPRequestHandler):
    cache: dict[tuple[str, str], tuple[tuple, bytes]] = {}

    def send_page(self, text: bytes):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(text)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        return io.BytesIO(text)

    def send_head(self):
        parts = urllib.parse.urlsplit(self.path)
        path = self.translate_path(self.path)
        wants_raw = "raw" in urllib.parse.parse_qs(parts.query, keep_blank_values=True)
        if path.endswith(".md") and has_page(path) and not wants_raw:
            self.send_response(302)                       # the address of a source leads to its page
            self.send_header("Location", urllib.parse.urlunsplit(parts._replace(path=parts.path[:-3] + ".html")))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        if path.endswith(".html") and not os.path.exists(path) and os.path.isfile(path[:-5] + ".md"):
            path = path[:-5] + ".md"                      # page.html is page.md, rendered
            if wants_raw:
                self.path = urllib.parse.urlunsplit(parts._replace(path=parts.path[:-5] + ".md"))
                return super().send_head()
            url = urllib.parse.unquote(parts.path)
            now = stamp(path)
            hit = self.cache.get((path, url))
            if not hit or hit[0] != now:
                hit = self.cache[(path, url)] = (now, render(path, url).encode("utf-8"))
            return self.send_page(hit[1])
        return super().send_head()

    def list_directory(self, path):
        url = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        try:
            text = listing(path, url)
        except OSError:
            self.send_error(404, "No permission to list directory")
            return None
        return self.send_page(text.encode("utf-8"))

    def guess_type(self, path):
        kind = super().guess_type(path)
        if str(path).endswith(PLAIN_TEXT):
            kind = "text/plain"
        if kind.startswith("text/"):
            kind += "; charset=utf-8"
        return kind


def main() -> None:
    folder = os.path.realpath(sys.argv[1] if len(sys.argv) > 1 else ROOT / "docs")
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=folder))
    print(f"serving {folder} at http://127.0.0.1:{port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
