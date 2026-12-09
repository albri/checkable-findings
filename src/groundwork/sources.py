"""Layer 0: fetch a paper's files, confirm their fingerprints, and keep a plain-text copy for quote checks.

Files go to .cache/sources/<paper>/, which git ignores: the repo holds pointers
and fingerprints, never the papers themselves.
"""

from __future__ import annotations

import hashlib
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

USER_AGENT = "groundwork-research/0.1"
BLOCKS = {"p", "title", "label", "caption", "list-item", "disp-quote", "tr", "td", "th", "article-title", "abstract"}


def cache_dir(root: Path, paper: str) -> Path:
    return Path(root) / ".cache" / "sources" / paper


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(root: Path, source: dict, log=print) -> list[str]:
    """Download each file the source lists, unless a copy with the right fingerprint is already there."""
    folder = cache_dir(root, source["id"])
    folder.mkdir(parents=True, exist_ok=True)
    problems = []
    for item in source["files"]:
        target = folder / item["name"]
        if target.exists() and sha256(target) == item["sha256"]:
            log(f"  {item['name']}: already here, fingerprint matches")
            continue
        request = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=60) as response:  # URLs come from our own source files
            target.write_bytes(response.read())
        got = sha256(target)
        if got == item["sha256"]:
            log(f"  {item['name']}: downloaded, fingerprint matches")
        else:
            problems.append(f"{item['name']}: fingerprint is {got}, expected {item['sha256']}; "
                            "the publisher may have changed the file, which makes it a new version")
    text_file = next((f for f in source["files"] if f.get("role") == "text"), None)
    if text_file and (folder / text_file["name"]).exists():
        (folder / "text.txt").write_text(jats_to_text(folder / text_file["name"]), encoding="utf-8")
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
