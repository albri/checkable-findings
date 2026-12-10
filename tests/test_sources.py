"""Turning a downloaded article into the plain text that quotes are checked against."""

from __future__ import annotations

from checkable_findings.sources import html_to_text


def test_an_article_page_becomes_plain_text(tmp_path):
    page = tmp_path / "article.html"
    page.write_text(
        "<html><head><style>p { color: red }</style><script>var x = '<p>no</p>';</script></head><body>"
        "<nav>Journal menu</nav><h1>A test of persistence</h1>"
        "<p>The effect was small (d&nbsp;=&nbsp;0.06) &amp; not significant.</p>"
        "<p>Writing &amp;lt; stays as written.</p><footer>Cookies</footer></body></html>",
        encoding="utf-8",
    )
    text = html_to_text(page)
    assert "A test of persistence\n" in text
    assert "The effect was small (d\u00a0=\u00a00.06) & not significant." in text
    assert "Writing &lt; stays as written." in text  # decoded once, not twice
    for hidden in ("color: red", "var x", "Journal menu", "Cookies", "no"):
        assert hidden not in text.split()
