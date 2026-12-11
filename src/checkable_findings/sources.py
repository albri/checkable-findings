"""Layer 0: fetch a source's files, confirm their fingerprints, and keep a plain-text copy for quote checks.

Files go to .cache/sources/<source>/, which git ignores: the repo holds pointers
and fingerprints, never the sources themselves.

A fingerprint is normally the sha256 of the file as downloaded. Some web pages
(PubMed Central's, for one) carry a fresh session token on every download, so
their bytes never match twice while the article doesn't change. For those the
source file says `fingerprint: text`, and the sha256 is of the text made from
the page instead.

Fetching follows the host's robots.txt, read first with our User-Agent. A
robots.txt that is missing (404 or 410) sets no rules. One that can't be read
(401, 403, another error, no answer) counts as a no. A credential the publisher
issued for scripts, recorded on the file entry, overrides robots.txt. The key is
taken from the environment, never from the repository. An Internet Archive
capture is fetched like any other URL, pinned to its timestamp.

PDFs are turned into text with pdftotext (from poppler), which must be on the
PATH. Ligatures (fi, fl, ff) are written out, so a quote typed from the page
matches.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

USER_AGENT = "checkable-findings/0.1 (+https://github.com/albri/checkable-findings)"
BLOCKS = {"p", "title", "label", "caption", "list-item", "disp-quote", "tr", "td", "th", "article-title", "abstract"}


def cache_dir(root: Path, paper: str) -> Path:
    return Path(root) / ".cache" / "sources" / paper


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st"}


def to_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return pdf_to_text(path)
    return html_to_text(path) if path.suffix in (".html", ".htm") else jats_to_text(path)


def pdf_to_text(path: Path) -> str:
    """A PDF's text in reading order, through pdftotext, with ligatures written out."""
    if shutil.which("pdftotext") is None:
        raise RuntimeError("pdftotext isn't installed; it comes with poppler (brew install poppler)")
    done = subprocess.run(["pdftotext", "-enc", "UTF-8", "-nopgbrk", str(path), "-"],
                          capture_output=True, check=True, timeout=120)
    text = done.stdout.decode("utf-8", "replace")
    for ligature, letters in LIGATURES.items():
        text = text.replace(ligature, letters)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip() + "\n"


def fingerprint(path: Path, item: dict) -> str:
    """The sha256 the source file records: of the bytes, or (fingerprint: text) of the text made from them."""
    if item.get("fingerprint") == "text":
        return hashlib.sha256(to_text(path).encode("utf-8")).hexdigest()
    return sha256(path)


def robots_allows(url: str, opener=urllib.request.urlopen) -> tuple[bool, str]:
    """(may we fetch url, why), from the host's robots.txt read with our User-Agent."""
    parts = urllib.parse.urlsplit(url)
    robots = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        with opener(urllib.request.Request(robots, headers={"User-Agent": USER_AGENT}), timeout=30) as response:
            lines = response.read().decode("utf-8", "replace").splitlines()
    except urllib.error.HTTPError as error:
        if error.code in (404, 410):
            return True, f"{robots} doesn't exist ({error.code}), so it sets no rules"
        return False, f"{robots} answered {error.code}; an unreadable robots.txt counts as a no"
    except (urllib.error.URLError, OSError) as error:
        return False, f"{robots} couldn't be read ({error}); an unreadable robots.txt counts as a no"
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(lines)
    if parser.can_fetch(USER_AGENT, url):
        return True, f"{robots} allows it"
    return False, f"{robots} disallows it"


def _request(item: dict) -> tuple[urllib.request.Request | None, str]:
    """The request for a file entry, or (None, why not): robots.txt, unless a publisher credential overrides it."""
    headers = {"User-Agent": USER_AGENT}
    credential = item.get("credential")
    if credential:
        if credential.get("header") and credential.get("env"):
            key = os.environ.get(credential["env"])
            if not key:
                return None, f"needs {credential['what']} from {credential['issued_by']} in ${credential['env']}"
            headers[credential["header"]] = key
        return urllib.request.Request(item["url"], headers=headers), (
            f"robots.txt not consulted: {credential['what']} issued by {credential['issued_by']}")
    return urllib.request.Request(item["url"], headers=headers), ""


def fetch(root: Path, source: dict, log=print, opener=urllib.request.urlopen) -> list[str]:
    """Download each file the source lists, unless a copy with the right fingerprint is already there."""
    folder = cache_dir(root, source["id"])
    folder.mkdir(parents=True, exist_ok=True)
    problems = []
    for item in source["files"]:
        target = folder / item["name"]
        if target.exists() and fingerprint(target, item) == item["sha256"]:
            log(f"  {item['name']}: already here, fingerprint matches")
            continue
        request, note = _request(item)
        if request is None:
            problems.append(f"{item['name']}: not fetched: {note}")
            continue
        if not item.get("credential"):
            allowed, why = robots_allows(item["url"], opener)
            if not allowed:
                problems.append(f"{item['name']}: not fetched: {why}. Fetch it by hand (and record "
                                "retrieved_by: person), or record a credential the publisher issued for scripts.")
                continue
        elif note:
            log(f"  {item['name']}: {note}")
        with opener(request, timeout=60) as response:  # URLs come from our own source files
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
