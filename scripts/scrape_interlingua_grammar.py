#!/usr/bin/env python3
"""Copy the Interlingua grammar of interlingua.com into one HTML file to edit.

The site (https://www.interlingua.com/grammatica/) keeps each clause on a page
of its own, two and three levels below the index. This script reads every one
and writes them, in the site's order, into a single file with all of them
listed and linked at the top.

    python3 scripts/scrape_interlingua_grammar.py fetch    # the pages, as HTML
    python3 scripts/scrape_interlingua_grammar.py build    # the one HTML file

`fetch` keeps each page under data/interlingua_grammar/pages/ (which .gitignore
already ignores) and the order of the pages in tree.json beside them. It waits
10 seconds between pages, as the site's robots.txt asks, and does not fetch a
page it already has (--refetch does). `build` reads only what is on disk. It
will not write over docs/grammar/interlingua_clauses.html once that file
exists, because the file is there to be edited by hand: pass --out for a fresh
copy elsewhere, or --overwrite. With --out ending in .md it writes Markdown.

The pages and the HTML file are a copy of the site's text, so both stay out of
git, as downloads do.

`fetch` uses the standard library only; `build` to HTML needs markdown-it-py
(it goes through scripts/serve_docs.py, so the page looks like the others).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.interlingua.com"
START = "/grammatica/"
INDEX = "/grammatica/indice/"          # the alphabetical index: its numbers are clause numbers
STORE = ROOT / "data" / "interlingua_grammar"
OUT = ROOT / "docs" / "grammar" / "interlingua_clauses.html"
USER_AGENT = "grammar-reader/0.1 (personal study copy)"
DELAY = 10          # seconds between requests: Crawl-delay in the site's robots.txt


# ---- fetch

def page_file(path: str) -> Path:
    name = urllib.parse.unquote(path).strip("/").replace("/", "__") or "index"
    return STORE / "pages" / f"{name}.html"


def get(path: str) -> str:
    request = urllib.request.Request(BASE + urllib.parse.quote(path), headers={"User-Agent": USER_AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                return reply.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503) or attempt == 3:
                raise
            time.sleep(60 * (attempt + 1))
    raise AssertionError("unreachable")


TITLE = re.compile(r'(?is)<h1 class="post-title"[^>]*>(.*?)</h1>')
CHILDREN = re.compile(r'(?is)<div class="libro-navigation">\s*<ul>(.*?)</ul>')
LINK = re.compile(r'(?is)<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>')


def text_of(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def navigation(page: str) -> tuple[str, list[tuple[str, str]]]:
    """A page's title and the pages listed under it: the first list of div.libro-navigation.

    Only that list: the links after it are previous / up / next, and the site's
    footer has lists of its own.
    """
    title = TITLE.search(page)
    listed = CHILDREN.search(page)
    children = [(href, text_of(label)) for href, label in LINK.findall(listed.group(1))] if listed else []
    return (text_of(title.group(1)) if title else ""), children


def fetch(refetch: bool) -> int:
    """Walk the book from its first page, parents before children, in the site's order."""
    (STORE / "pages").mkdir(parents=True, exist_ok=True)
    tree, seen, fetched = [], set(), 0

    def visit(path: str, depth: int, label: str) -> None:
        nonlocal fetched
        if path in seen:
            return
        seen.add(path)
        target = page_file(path)
        if refetch or not target.is_file() or not target.stat().st_size:
            if fetched:
                time.sleep(DELAY)
            try:
                target.write_text(get(path), encoding="utf-8")
            except (urllib.error.URLError, TimeoutError) as error:
                print(f"FAILED {path}: {error}", flush=True)
                tree.append({"path": path, "depth": depth, "title": label, "failed": str(error)})
                return
            fetched += 1
        title, children = navigation(target.read_text(encoding="utf-8"))
        title = title or label
        tree.append({"path": path, "depth": depth, "title": title})
        print(f"{'  ' * depth}{title}  ({path})", flush=True)
        (STORE / "tree.json").write_text(json.dumps(tree, ensure_ascii=False, indent=1), encoding="utf-8")
        for href, text in children:
            child = urllib.parse.urlsplit(urllib.parse.urljoin(BASE + path, href))
            if child.netloc == urllib.parse.urlsplit(BASE).netloc and child.path.startswith(START):
                visit(child.path, depth + 1, text)

    visit(START, 0, "Grammatica de Interlingua")
    failed = [entry["path"] for entry in tree if entry.get("failed")]
    print(f"{len(tree)} pages, {fetched} fetched now, {len(failed)} failed")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=("fetch", "build"))
    parser.add_argument("--refetch", action="store_true", help="fetch: download pages that are already on disk")
    parser.add_argument("--out", type=Path, default=OUT, help="build: the file to write (.html, or .md for Markdown)")
    parser.add_argument("--overwrite", action="store_true", help="build: replace the file if it exists")
    args = parser.parse_args()
    if args.command == "fetch":
        return fetch(args.refetch)
    return build(args.out, args.overwrite)


# ---- build: HTML to Markdown

VOID = {"br", "hr", "img", "meta", "link", "input", "col", "wbr"}
BLOCKS = {"div", "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "table", "blockquote", "pre", "hr",
          "dl", "dt", "dd", "section", "article", "center"}
ITALIC, BOLD, UNDER = "i", "b", "u"
# How the site's own classes of <em> are shown. Anything not listed is italic.
EM_STYLE = {"capitals": "", "smallcapitals": "", "normalbold": BOLD, "examploemphasis": BOLD}
UPRIGHT = {"examplonormal", "normalfont", "normal8", "symbol8", "typewriter"}    # these undo the italics around them
EMSP = "\u2003"         # the site indents an example with an em space


class Node:
    def __init__(self, tag: str, attrs: dict | None = None):
        self.tag, self.attrs, self.children = tag, attrs or {}, []

    @property
    def cls(self) -> str:
        return (self.attrs.get("class") or "").lower()


class Tree(HTMLParser):
    """A forgiving tree: the pages close tags they never opened and leave others open."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        if tag in BLOCKS and tag != "li":                 # a block ends the paragraph it starts in
            self._close("p")
        node = Node(tag, dict(attrs))
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        self._close(tag)

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def _close(self, tag):
        for depth in range(len(self.stack) - 1, 0, -1):
            if self.stack[depth].tag == tag:
                del self.stack[depth:]
                return
            if self.stack[depth].tag in ("td", "th", "table") and tag not in ("td", "th", "tr", "table"):
                return                                    # do not close across a table cell


def article(page: str) -> str:
    """The text of a page: what stands between the title and the list of sub-pages."""
    mark = 'itemprop="articleBody">'
    start = page.find(mark, page.find(mark) + 1)
    end = page.find('<div class="libro-navigation">')
    if start < 0 or end < 0:
        return ""
    body = page[start + len(mark):end]
    # <CLASS="Examplo"> stands where <P CLASS="Examplo"> was meant; after a <br> it is noise.
    body = re.sub(r'(?i)(</p>\s*)<class="([^"]*)">', r'\1<p class="\2">', body)
    return re.sub(r'(?i)<class="[^"]*">', "", body)


def escape(text: str) -> str:
    text = re.sub(r"([\\*_`])", r"\\\1", text).replace("<", "&lt;")
    return re.sub(r"&(?=#?\w+;)", "&amp;", text)


def start_of_line(line: str) -> str:
    """Stop a line of running text from reading as a heading, a quote or a list."""
    return re.sub(r"^(#{1,6}\s|>|[-+]\s|={3,}\s*$|-{3,}\s*$)", lambda m: "\\" + m.group(0), line)


class Markdown:
    """One page's tree as Markdown blocks."""

    def __init__(self, link):
        self.link = link                  # href -> the address to write
        self.clauses: list[str] = []      # the § numbers met, in order

    # -- inline

    def runs(self, node, style: frozenset = frozenset(), href: str = "") -> list[tuple]:
        """Flat pieces of text: (style, href, text). A line break is ("br", "", "")."""
        out = []
        for child in node.children:
            if isinstance(child, str):
                out.append((style, href, child))
            elif child.tag == "br":
                out.append(("br", "", ""))
            elif child.tag == "img":
                source = self.link(child.attrs.get("src") or "")
                out.append(("raw", "", f"![{child.attrs.get('alt') or ''}]({source})"))
            elif child.tag in ("sup", "sub"):
                inner = "".join(text for kind, _, text in self.runs(child) if kind not in ("br", "raw"))
                if inner.strip():
                    out.append(("raw", "", f"<{child.tag}>{html.escape(inner.strip())}</{child.tag}>"))
            elif child.tag == "em" and child.cls in UPRIGHT:
                out += self.runs(child, frozenset(), href)
            elif child.tag in ("em", "i", "cite", "var"):
                kind = EM_STYLE.get(child.cls, ITALIC) if child.tag == "em" else ITALIC
                out += self.runs(child, style | {kind} if kind else style, href)
            elif child.tag in ("strong", "b"):
                out += self.runs(child, style | {BOLD}, href)
            elif child.tag == "u":
                out += self.runs(child, style | {UNDER}, href)
            elif child.tag == "a" and child.attrs.get("href"):
                out += self.runs(child, style, self.link(child.attrs["href"]))
            elif child.tag in ("script", "style"):
                continue
            else:                                          # span, nobr, font, u, a name=…: only their text
                out += self.runs(child, style, href)
        return out

    def lines(self, node) -> list[tuple[bool, str]]:
        """The lines of a paragraph (the site breaks them with <br>): (is an example, markdown).

        A line is an example when the site indents it, or when all its words are in italics.
        """
        pieces, current = [], []
        for run in self.runs(node):
            if run[0] == "br":
                pieces.append(current)
                current = []
            else:
                current.append(run)
        pieces.append(current)
        out = []
        for piece in pieces:
            plain = "".join(text for _, _, text in piece)
            words = [style for style, _, text in piece if style != "raw" and re.search(r"\w", text)]
            example = plain.lstrip(" \t\r\n\xa0").startswith(EMSP) or (
                bool(words) and all(ITALIC in style for style in words))
            text = self.span(piece)
            if text:
                out.append((example, text))
        return out

    def span(self, runs) -> str:
        merged = []
        for style, href, text in runs:
            text = re.sub(r"[ \t\r\n\xa0\u2003\u2002\u2009]+", " ", text) if style != "raw" else text
            if merged and merged[-1][0] == style and merged[-1][1] == href and style != "raw":
                merged[-1][2] += text
            else:
                merged.append([style, href, text])
        out = ""
        for n, (style, href, text) in enumerate(merged):
            if style == "raw":
                out += text
                continue
            core = text.strip()
            lead = " " if text[:1] == " " else ""
            trail = " " if text[-1:] == " " and core else ""
            if not core:
                out += lead
                continue
            body = f"<u>{escape(core)}</u>" if UNDER in style else escape(core)
            marks = ("*" if ITALIC in style else "") + ("**" if BOLD in style else "")
            if marks and re.search(r"\w", core):
                before = (out + lead)[-1:]
                after = (merged[n + 1][2][:1] if n + 1 < len(merged) and not trail else " ")
                clash = (before == "*" or (not core[0].isalnum() and before.isalnum())
                         or (not core[-1].isalnum() and after.isalnum()) or after == "*") and UNDER not in style
                if clash:                                  # asterisks would not read as emphasis here
                    tags = [tag for tag, on in (("em", ITALIC in style), ("strong", BOLD in style)) if on]
                    body = "".join(f"<{t}>" for t in tags) + body + "".join(f"</{t}>" for t in reversed(tags))
                else:
                    body = marks + body + marks[::-1]
            if href:
                body = f"[{body}]({href})"
            out += lead + body + trail
        return re.sub(r" {2,}", " ", out).strip()

    # -- blocks

    def blocks(self, node) -> list[str]:
        out, loose = [], Node("p", {"class": "loose"})     # text the site left outside any paragraph

        def flush():
            if loose.children:
                out.extend(self.paragraph(loose))
                loose.children = []

        for child in node.children:
            if isinstance(child, str) or child.tag not in BLOCKS and child.tag not in ("tbody", "thead", "tr"):
                loose.children.append(child)
                continue
            flush()
            out.extend(self.block(child))
        flush()
        return out

    def block(self, node) -> list[str]:
        tag = node.tag
        if tag == "p":
            return self.paragraph(node)
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            return self.heading(node)
        if tag in ("ul", "ol"):
            return self.listing(node)
        if tag == "table":
            return self.table(node)
        if tag == "hr":
            return ["---"]
        if tag == "blockquote":
            return ["\n".join("> " + line for block in self.blocks(node) for line in (block + "\n").split("\n"))
                    .rstrip("> \n")]
        if tag == "pre":
            return ["```\n" + "".join(t for _, _, t in self.runs(node)).strip("\n") + "\n```"]
        return self.blocks(node)                           # div and the like: only what is inside

    def heading(self, node) -> list[str]:
        text = self.span([run for run in self.runs(node) if run[0] != "br"])
        number = re.fullmatch(r"\\?§\s*(\d+[a-z]?)", text)
        if number:
            self.clauses.append(number.group(1))
            return [f'<a id="p{number.group(1)}"></a>**§{number.group(1)}**']
        if not text:
            return []
        plain = re.sub(r"^\*+|\*+$", "", text)
        return [f"*{plain}*" if node.tag == "h6" else f"**{plain}**"]

    def paragraph(self, node) -> list[str]:
        lines = self.lines(node)
        if not lines:
            return []
        if "exampl" in node.cls or "exempl" in node.cls or self._loose_examples(node):
            return ["\n".join(f"- {text}" for _, text in lines)]
        if node.tag == "td":                                # a table cell: lines, not a list
            return ["<br>".join(text for _, text in lines)]
        head = []
        while lines and not lines[0][0]:
            head.append(start_of_line(lines.pop(0)[1]))
        first = " \\\n".join(head)
        numbered = re.match(r"\d+[.)] ", first)
        if "hanging" in node.cls and first and not numbered:
            first = "- " + first
        indent = " " * (len(numbered.group(0)) if numbered else 2 if first.startswith("- ") else 0)
        if first and indent:
            first = first.replace("\n", "\n" + indent)
        examples = "\n".join(f"{indent}- {text}" for _, text in lines)
        if first and examples:
            return [first + ("\n" if indent else "\n\n") + examples]
        return [first or examples]

    def listing(self, node) -> list[str]:
        items = []
        for n, item in enumerate(child for child in node.children if isinstance(child, Node) and child.tag == "li"):
            mark = f"{n + 1}. " if node.tag == "ol" else "- "
            body = "\n\n".join(self.blocks(item)) or ""
            items.append(mark + body.replace("\n", "\n" + " " * len(mark)))
        return ["\n".join(items)] if items else []

    def table(self, node) -> list[str]:
        rows, below = [], {}
        cells = self._cells(node)
        if len(cells) == 1:                                 # one cell is a box round a list, not a table
            return self.blocks(cells[0])

        def walk(parent):
            for child in parent.children:
                if not isinstance(child, Node):
                    continue
                if child.tag == "tr":
                    cells = []
                    for cell in child.children:
                        if isinstance(cell, Node) and cell.tag in ("td", "th"):
                            while below.get(len(cells), 0):          # under a cell that spans rows
                                below[len(cells)] -= 1
                                cells.append("")
                            text = "<br>".join(text for _, text in self.lines(cell)) if not self._has_block(cell) \
                                else "<br>".join(b.replace("\n", "<br>") for b in self.blocks(cell))
                            wide, tall = self._span(cell, "colspan"), self._span(cell, "rowspan")
                            for column in range(len(cells), len(cells) + wide):
                                below[column] = tall - 1
                            cells.append(text.replace("|", "\\|"))
                            cells += [""] * (wide - 1)
                    rows.append((cells, all(c.tag == "th" for c in child.children if isinstance(c, Node))))
                else:
                    walk(child)

        walk(node)
        rows = [(cells, head) for cells, head in rows if any(cells)]
        if not rows:
            return []
        width = max(len(cells) for cells, _ in rows)
        grid = [cells + [""] * (width - len(cells)) for cells, _ in rows]
        if not rows[0][1]:
            grid.insert(0, [""] * width)                   # Markdown wants a header row; the site has none
        out = ["| " + " | ".join(grid[0]) + " |", "|" + "---|" * width]
        out += ["| " + " | ".join(cells) + " |" for cells in grid[1:]]
        return ["\n".join(out)]

    def _loose_examples(self, node) -> bool:
        """Italic lines standing between paragraphs are examples, though the site gives them no class."""
        if node.cls != "loose":
            return False
        first = next((run for run in self.runs(node) if run[0] not in ("br", "raw") and run[2].strip()), None)
        return bool(first) and ITALIC in first[0]

    def _cells(self, node) -> list:
        found = []
        for child in node.children:
            if isinstance(child, Node):
                found += [child] if child.tag in ("td", "th") else self._cells(child)
        return found

    @staticmethod
    def _span(cell, name: str) -> int:
        value = cell.attrs.get(name) or "1"
        return int(value) if value.isdigit() and int(value) > 0 else 1

    @staticmethod
    def _has_block(node) -> bool:
        return any(isinstance(child, Node) and child.tag in BLOCKS for child in node.children)


def compress(numbers: list[str]) -> str:
    """§ numbers as links, runs of them shortened: §1–5."""
    out, i = [], 0
    while i < len(numbers):
        j = i
        while (j + 1 < len(numbers) and numbers[j].isdigit() and numbers[j + 1].isdigit()
               and int(numbers[j + 1]) == int(numbers[j]) + 1):
            j += 1
        first, last = numbers[i], numbers[j]
        out.append(f"[§{first}](#p{first})" if i == j else f"[§{first}](#p{first})–[{last}](#p{last})")
        i = j + 1
    return ", ".join(out)


def build(out: Path, overwrite: bool) -> int:
    tree_file = STORE / "tree.json"
    if not tree_file.is_file():
        raise SystemExit("no pages on disk: run `fetch` first")
    if out.exists() and not overwrite:
        raise SystemExit(f"{out} exists and may hold your edits: pass --out for a fresh copy, or --overwrite")
    tree = [entry for entry in json.loads(tree_file.read_text(encoding="utf-8")) if not entry.get("failed")]

    ids: dict[str, str] = {}
    for entry in tree[1:]:
        slug = entry["path"].strip("/").split("/")[-1]
        while slug in ids.values():
            slug += "-2"
        ids[entry["path"]] = slug

    def link(href: str) -> str:
        """An address inside the grammar becomes a link inside this file."""
        target = urllib.parse.urlsplit(urllib.parse.urljoin(BASE + current, href))
        if target.netloc == urllib.parse.urlsplit(BASE).netloc:
            path = target.path if target.path.endswith("/") else target.path + "/"
            if path in ids:
                return "#" + ids[path]
            if path == START:
                return "#contents"
        return urllib.parse.urlunsplit(target)

    sections, known = [], set()
    for entry in tree[1:]:
        current = entry["path"]
        parser = Tree()
        parser.feed(article(page_file(current).read_text(encoding="utf-8")))
        writer = Markdown(link)
        blocks = writer.blocks(parser.root)
        known.update(writer.clauses)
        sections.append((entry, blocks, writer.clauses))

    def refer(block: str) -> str:
        """`§§155, 163` in the text: each number links to its clause."""
        def numbers(match):
            listed = re.sub(r"\d+", lambda n: f"[{n.group(0)}](#p{n.group(0)})" if n.group(0) in known
                            else n.group(0), match.group(2))
            return match.group(1) + listed
        if block.startswith('<a id="p'):
            return block
        return re.sub(r"(§§?\s*)(\d+(?:(?:, ?|[-–])\d+)*)", numbers, block)

    def index(block: str) -> str:
        """In the index every number is a clause number: each links to its clause."""
        return re.sub(r"(?<![\w#\[])\d{1,3}(?![\w\]])",
                      lambda n: f"[{n.group(0)}](#p{n.group(0)})" if n.group(0) in known else n.group(0), block)

    total = sum(len(clauses) for _, _, clauses in sections)
    lines = [
        "# Grammatica de Interlingua: every clause in one file",
        "",
        f"Copied on {time.strftime('%Y-%m-%d')} from <{BASE}{START}> by `scripts/scrape_interlingua_grammar.py`: "
        f"{len(sections)} pages, {total} numbered clauses (§). Everything is in the site's order and wording; "
        "each example is a list item. Every heading has an id that its links use: leave the id when you change a "
        "title. Each clause number has an anchor (`p140` for clause 140); a §-number in the text links to its "
        "clause, and so does every number in the index at the end.",
        "",
        "This file is yours to edit: the script will not write over it. It is a copy of the site's text, "
        "so it is not in git.",
        "",
        "## Contents {#contents}",
        "",
    ]
    for entry, blocks, clauses in sections:
        note = f" {compress(clauses)}" if clauses else ("" if blocks else " *(no text of its own)*")
        lines.append(f"{'  ' * (entry['depth'] - 1)}- [{escape(entry['title'])}](#{ids[entry['path']]}){note}")
    for entry, blocks, _ in sections:
        level = "#" * min(entry["depth"] + 1, 6)
        lines += ["", f"{level} {escape(entry['title'])} {{#{ids[entry['path']]}}}", "",
                  f"[original]({BASE}{entry['path']})"]
        for block in blocks:
            lines += ["", index(block) if entry["path"] == INDEX else refer(block)]
    text = "\n".join(lines) + "\n"
    if out.suffix != ".md":
        import serve_docs                     # Markdown in hand, HTML on disk: the page is the file to edit
        folder = out.parent.name
        nav = (f'<span class="crumbs"><a href="../">docs</a> / <a href="./">{html.escape(folder)}</a> / '
               f"{html.escape(out.name)}</span>")
        text = serve_docs.page(text, str(out), nav)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"{out}: {len(sections)} pages, {total} numbered clauses, {len(text.splitlines())} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
