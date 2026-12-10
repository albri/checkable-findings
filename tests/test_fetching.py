"""Where sources may come from: robots.txt, a publisher's credential for scripts, Wayback captures, who fetched
a file, and papers that have no DOI (decided 10 December 2026)."""

from __future__ import annotations

import hashlib
import io
import urllib.error
from pathlib import Path

from groundwork import sources
from groundwork.corpus import _validators, load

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
