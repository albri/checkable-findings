"""Layer 0: fetch a source's files, confirm their fingerprints, and keep a plain-text copy for quote checks.

Files go to .cache/sources/<source>/, which git ignores: the repo holds pointers
and fingerprints, never the sources themselves.

A fingerprint is normally the sha256 of the file as downloaded. Some web pages
(PubMed Central's, for one) carry a fresh session token on every download, so
their bytes never match twice while the article doesn't change. For those the
source file says `fingerprint: text`, and the sha256 is of the text made from
the page instead.
"""

from __future__ import annotations

import hashlib
import re
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

USER_AGENT = "groundwork-research/0.1"
BLOCKS = {"p", "title", "label", "caption", "list-item", "disp-quote", "tr", "td", "th", "article-title", "abstract"}


def cache_dir(root: Path, paper: str) -> Path:
    return Path(root) / ".cache" / "sources" / paper


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def to_text(path: Path) -> str:
    return html_to_text(path) if path.suffix in (".html", ".htm") else jats_to_text(path)


def fingerprint(path: Path, item: dict) -> str:
    """The sha256 the source file records: of the bytes, or (fingerprint: text) of the text made from them."""
    if item.get("fingerprint") == "text":
        return hashlib.sha256(to_text(path).encode("utf-8")).hexdigest()
    return sha256(path)


def fetch(root: Path, source: dict, log=print) -> list[str]:
    """Download each file the source lists, unless a copy with the right fingerprint is already there."""
    folder = cache_dir(root, source["id"])
    folder.mkdir(parents=True, exist_ok=True)
    problems = []
    for item in source["files"]:
        target = folder / item["name"]
        if target.exists() and fingerprint(target, item) == item["sha256"]:
            log(f"  {item['name']}: already here, fingerprint matches")
            continue
        request = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=60) as response:  # URLs come from our own source files
            target.write_bytes(response.read())
        got = fingerprint(target, item)
        if got == item["sha256"]:
            log(f"  {item['name']}: downloaded, fingerprint matches")
        else:
            problems.append(f"{item['name']}: fingerprint is {got}, expected {item['sha256']}; "
                            "the publisher may have changed the file, which makes it a new version")
    text_file = next((f for f in source["files"] if f.get("role") == "text"), None)
    if text_file and (folder / text_file["name"]).exists():
        path = folder / text_file["name"]
        (folder / "text.txt").write_text(to_text(path), encoding="utf-8")
        log("  text.txt: written for quote checks")
    return problems


def jats_to_text(path: Path) -> str:
    """Flatten a JATS XML article (the format PubMed Central and PLOS publish) into plain text."""
    root = ET.parse(path).getroot()  # the standard library parser does not fetch external entities
    parts: list[str] = []

    def walk(node: ET.Element) -> None:
        tag = node.tag.split("}")[-1]
        if tag in ("ref-list", "back"):
            return
        if node.text:
            parts.append(node.text)
        for child in node:
            walk(child)
            if child.tail:
                parts.append(child.tail)
        if tag in BLOCKS:
            parts.append("\n")

    for section in ("front", "body"):
        found = root.find(section)
        if found is not None:
            walk(found)
    text = "".join(parts)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip() + "\n"


class _Text(HTMLParser):
    BLOCK = frozenset({"p", "div", "section", "h1", "h2", "h3", "h4", "li", "tr", "td", "th", "caption", "figcaption", "br"})
    SKIP = frozenset({"script", "style", "nav", "header", "footer", "noscript"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skipping = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skipping += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skipping:
            self.skipping -= 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skipping:
            self.parts.append(data)


def html_to_text(path: Path) -> str:
    """Flatten an article web page (for example PubMed Central's) into plain text for quote checks."""
    parser = _Text()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    text = "".join(parser.parts)  # entities are already decoded (convert_charrefs)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip() + "\n"
