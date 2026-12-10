"""Where sources may come from: robots.txt, a publisher's credential for scripts, Wayback captures, who fetched
a file, and papers that have no DOI (decided 10 December 2026)."""

from __future__ import annotations

import hashlib
import io
import urllib.error
from pathlib import Path

from checkable_findings import sources
from checkable_findings.corpus import _validators, load

REPO = Path(__file__).resolve().parents[1]
BODY = b"<html><body><p>The effect was small.</p></body></html>"


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def _opener(robots: str | int | Exception):
    """A stand-in for urlopen: robots.txt answers as given; anything else returns BODY."""
    seen = []

    def opener(request, timeout=0):
        seen.append(request)
        if request.full_url.endswith("/robots.txt"):
            if isinstance(robots, int):
                raise urllib.error.HTTPError(request.full_url, robots, "status", {}, None)
            if isinstance(robots, Exception):
                raise robots
            return _Response(robots.encode())
        return _Response(BODY)
    return opener, seen


def _source(**item) -> dict:
    entry = {"name": "a.html", "url": "https://example.org/papers/a.html", "sha256": hashlib.sha256(BODY).hexdigest()}
    return {"id": "x2020", "files": [entry | item]}


# --- robots.txt ---------------------------------------------------------------------------------


def test_robots_txt_decides():
    assert sources.robots_allows("https://example.org/papers/a.html", _opener("User-agent: *\nAllow: /\n")[0])[0]
    assert not sources.robots_allows("https://example.org/papers/a.html",
                                     _opener("User-agent: *\nDisallow: /papers/\n")[0])[0]
    assert sources.robots_allows("https://example.org/a", _opener(404)[0])[0]  # no robots.txt: no rules
    assert not sources.robots_allows("https://example.org/a", _opener(403)[0])[0]  # unreadable counts as no
    assert not sources.robots_allows("https://example.org/a", _opener(urllib.error.URLError("down"))[0])[0]


def test_fetch_stops_where_robots_txt_says_no(tmp_path):
    opener, seen = _opener("User-agent: *\nDisallow: /\n")
    problems = sources.fetch(tmp_path, _source(), log=lambda *_: None, opener=opener)
    assert "disallows it" in problems[0] and "retrieved_by: person" in problems[0]
    assert [r.full_url for r in seen] == ["https://example.org/robots.txt"]
    assert not (sources.cache_dir(tmp_path, "x2020") / "a.html").exists()


def test_a_publisher_credential_for_scripts_overrides_robots_txt(tmp_path, monkeypatch):
    credential = {"issued_by": "Example Press", "what": "a text-and-data-mining key", "header": "X-Key", "env": "EX_KEY"}
    opener, seen = _opener("User-agent: *\nDisallow: /\n")
    problems = sources.fetch(tmp_path, _source(credential=credential), log=lambda *_: None, opener=opener)
    assert problems == ["a.html: not fetched: needs a text-and-data-mining key from Example Press in $EX_KEY"]
    monkeypatch.setenv("EX_KEY", "secret")
    assert sources.fetch(tmp_path, _source(credential=credential), log=lambda *_: None, opener=opener) == []
    assert seen[-1].full_url == "https://example.org/papers/a.html" and seen[-1].get_header("X-key") == "secret"
    assert all(not r.full_url.endswith("robots.txt") for r in seen)


# --- what a source record may say ------------------------------------------------------------------


def _lurquin_without_doi() -> dict:
    return {k: v for k, v in load(REPO).sources["lurquin2016"].items() if k != "doi"}


def test_a_paper_without_a_doi_records_another_identifier():
    validator = _validators()["source"]
    paper = _lurquin_without_doi()
    assert list(validator.iter_errors(paper))  # no DOI and nothing else: refused
    paper["ids"] = {"working_paper": {"series": "NBER Working Paper", "number": "4509", "doi": "10.3386/w4509"}}
    assert list(validator.iter_errors(paper)) == []
    paper["ids"] = {"jstor": "2118030"}
    assert list(validator.iter_errors(paper)) == []
    paper["ids"] = {}
    assert list(validator.iter_errors(paper))


def test_a_wayback_capture_is_pinned_to_its_timestamp():
    validator = _validators()["source"]
    paper = load(REPO).sources["lurquin2016"]
    original = paper["files"][0]["url"]
    archived = {"original_url": original, "captured": "2021-07-01"}
    pinned = {**paper["files"][0], "url": f"https://web.archive.org/web/20210701000000id_/{original}",
              "archived": archived, "retrieved_by": "agent"}
    assert list(validator.iter_errors({**paper, "files": [pinned]})) == []
    floating = {**pinned, "url": f"https://web.archive.org/web/{original}"}
    assert list(validator.iter_errors({**paper, "files": [floating]}))
    assert list(validator.iter_errors({**paper, "files": [{**pinned, "retrieved_by": "robot"}]}))


# --- PDFs ----------------------------------------------------------------------------------------


def _minimal_pdf(text: str) -> bytes:
    """A one-page PDF that shows `text` in Helvetica, with a correct cross-reference table."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
                b"/Resources << /Font << /F1 5 0 R >> >> >>"),
               b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def test_a_pdf_becomes_text(tmp_path):
    import shutil

    import pytest
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext isn't installed")
    pdf = tmp_path / "original.pdf"
    pdf.write_bytes(_minimal_pdf("The effect was small."))
    assert sources.to_text(pdf) == "The effect was small.\n"


def test_ligatures_in_a_pdf_are_written_out(tmp_path, monkeypatch):
    import subprocess

    class Done:
        stdout = "a signiﬁcant eﬀect,  ﬂagged\n\n\n\nnext".encode()

    monkeypatch.setattr(sources.shutil, "which", lambda _: "/usr/bin/pdftotext")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Done())
    assert sources.pdf_to_text(tmp_path / "x.pdf") == "a significant effect, flagged\n\nnext\n"
