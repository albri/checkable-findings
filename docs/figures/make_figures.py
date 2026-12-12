"""Draw the README's figures in a hand-drawn style.

Run from the repo root:

    uv run --with fonttools --with brotli python docs/figures/make_figures.py \
        --font path/to/Virgil.woff2

The lettering is Virgil, Excalidraw's hand-drawn font by Ellinor Rapp
(github.com/excalidraw/virgil, SIL Open Font License 1.1). Each letter is drawn
as an outline, so the SVGs contain no font. Lines are wobbled the way rough.js
does it, with fixed seeds, so a rerun gives identical files.

card.svg is not in the README: it is the picture a link to the repository
shows. GitHub takes that as a PNG, uploaded under Settings, Social preview, so
after a change make the PNG again from the SVG and upload it:

    resvg docs/figures/card.svg docs/figures/card.png
"""

from __future__ import annotations

import argparse
import math
import random
import re
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent

INK = "#1e1e1e"
GREY = "#6c757d"
RED = "#e03131"
BLUE = "#1971c2"
GREEN = "#2f9e44"
ORANGE = "#e8590c"
PAPER = "#fffdf7"
YELLOW_FILL = "#fff3bf"
BLUE_FILL = "#d0ebff"
RED_FILL = "#ffe3e3"
GREEN_FILL = "#d3f9d8"
GREY_FILL = "#f4f4f2"
HIGHLIGHT = "#a5d8ff"

ARROW = "→"  # not in Virgil, so drawn as a stroke


def num(v: float) -> str:
    s = f"{v:.1f}".removesuffix(".0")
    return "0" if s == "-0" else s


class Font:
    def __init__(self, path: Path) -> None:
        self.tt = TTFont(path)
        self.upm = self.tt["head"].unitsPerEm
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self.glyphs = self.tt.getGlyphSet()
        self._paths: dict[str, str] = {}

    def advance(self, ch: str) -> float:
        if ch == ARROW:
            return 0.95 * self.upm
        if ord(ch) not in self.cmap:
            raise ValueError(f"the font has no glyph for {ch!r}")
        return self.hmtx[self.cmap[ord(ch)]][0]

    def width(self, text: str, size: float) -> float:
        return sum(self.advance(ch) for ch in text) * size / self.upm

    def path(self, name: str) -> str:
        if name not in self._paths:
            pen = SVGPathPen(self.glyphs)
            self.glyphs[name].draw(pen)
            self._paths[name] = pen.getCommands()
        return self._paths[name]


class Sketch:
    def __init__(
        self,
        font: Font,
        w: int,
        h: int,
        seed: int,
        title: str,
        desc: str,
        corner: int = 12,
    ) -> None:
        self.f = font
        self.w, self.h = w, h
        self.corner = corner
        self.rng = random.Random(seed)
        self.title, self.desc = title, desc
        self.body: list[str] = []
        self.defs: list[str] = []
        self.used: dict[str, str] = {}

    # -- pen strokes -------------------------------------------------------

    def j(self, o: float) -> float:
        return self.rng.uniform(-o, o)

    def _pts(self, pts: list[tuple[float, float]]) -> str:
        return " ".join(f"{num(x)} {num(y)}" for x, y in pts)

    def _line_d(self, x1, y1, x2, y2, rough=1.0, passes=2) -> str:
        """A line drawn twice, slightly bowed, as rough.js does."""
        length = math.hypot(x2 - x1, y2 - y1)
        if length < 200:
            gain = 1.0
        elif length > 500:
            gain = 0.4
        else:
            gain = 1.0 - 0.6 * (length - 200) / 300
        off = 2.0 * rough
        if off * off * 100 > length * length:
            off = length / 10
        bow_x = 2.0 * rough * (y2 - y1) / 200
        bow_y = 2.0 * rough * (x1 - x2) / 200
        out = []
        for i in range(passes):
            o = (off if i == 0 else off / 2) * gain
            dv = 0.2 + self.rng.random() * 0.2
            mx, my = bow_x + self.j(o), bow_y + self.j(o)
            p0 = (x1 + self.j(o), y1 + self.j(o))
            c1 = (
                x1 + (x2 - x1) * dv + mx + self.j(o),
                y1 + (y2 - y1) * dv + my + self.j(o),
            )
            c2 = (
                x1 + 2 * (x2 - x1) * dv + mx + self.j(o),
                y1 + 2 * (y2 - y1) * dv + my + self.j(o),
            )
            p3 = (x2 + self.j(o), y2 + self.j(o))
            out.append(f"M{self._pts([p0])}C{self._pts([c1, c2, p3])}")
        return "".join(out)

    def _quad_d(self, x1, y1, cx, cy, x2, y2, rough=1.0) -> str:
        out = []
        for i in range(2):
            o = rough * (1.5 if i == 0 else 0.8)
            p0 = (x1 + self.j(o), y1 + self.j(o))
            p3 = (x2 + self.j(o), y2 + self.j(o))
            q = (cx + self.j(2 * o), cy + self.j(2 * o))
            c1 = (p0[0] + 2 / 3 * (q[0] - p0[0]), p0[1] + 2 / 3 * (q[1] - p0[1]))
            c2 = (p3[0] + 2 / 3 * (q[0] - p3[0]), p3[1] + 2 / 3 * (q[1] - p3[1]))
            out.append(f"M{self._pts([p0])}C{self._pts([c1, c2, p3])}")
        return "".join(out)

    def _ellipse_d(self, cx, cy, w, h, rough=1.0, passes=2) -> str:
        rx, ry = w / 2, h / 2
        steps = max(8, round(math.pi * (rx + ry) / 28))
        wobble = min(1.6, min(rx, ry) / 10) * rough
        out = []
        for i in range(passes):
            o = wobble * (1.0 if i == 0 else 0.5)
            start = self.rng.uniform(0, 2 * math.pi)
            sweep = 2 * math.pi * (1 + self.rng.uniform(0.04, 0.12))
            angles = [start + k * sweep / steps for k in range(-1, steps + 2)]
            pts = [
                (
                    cx + (rx + self.j(o)) * math.cos(a),
                    cy + (ry + self.j(o)) * math.sin(a),
                )
                for a in angles
            ]
            d = f"M{self._pts([pts[1]])}"
            for k in range(1, len(pts) - 2):
                p0, p1, p2, p3 = pts[k - 1], pts[k], pts[k + 1], pts[k + 2]
                c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
                c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
                d += f"C{self._pts([c1, c2, p2])}"
            out.append(d)
        return "".join(out)

    def _stroke(self, d: str, color: str, sw: float, dash: str | None = None) -> None:
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.body.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{num(sw)}" '
            f'stroke-linecap="round" stroke-linejoin="round"{extra}/>'
        )

    # -- shapes --------------------------------------------------------------

    def rect(
        self, x, y, w, h, stroke=INK, fill=None, sw=1.8, dash=None, rough=1.0
    ) -> None:
        if fill:
            o = 2.0
            corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
            pts = [(cx + self.j(o), cy + self.j(o)) for cx, cy in corners]
            self.body.append(f'<path d="M{self._pts(pts)}Z" fill="{fill}"/>')
        if stroke:
            sides = [
                (x, y, x + w, y),
                (x + w, y, x + w, y + h),
                (x + w, y + h, x, y + h),
                (x, y + h, x, y),
            ]
            self._stroke(
                "".join(self._line_d(*s, rough=rough) for s in sides), stroke, sw, dash
            )

    def ellipse(self, cx, cy, w, h, stroke=INK, fill=None, sw=1.8, rough=1.0) -> None:
        if fill:
            d = self._ellipse_d(cx, cy, w, h, rough=0.5, passes=1)
            self.body.append(f'<path d="{d}Z" fill="{fill}"/>')
        if stroke:
            self._stroke(self._ellipse_d(cx, cy, w, h, rough), stroke, sw)

    def line(self, x1, y1, x2, y2, stroke=INK, sw=1.8, dash=None, rough=1.0) -> None:
        self._stroke(self._line_d(x1, y1, x2, y2, rough), stroke, sw, dash)

    def arrow(
        self, x1, y1, x2, y2, stroke=INK, sw=1.8, dash=None, bend=0.0, head=13.0
    ) -> None:
        if bend:
            length = math.hypot(x2 - x1, y2 - y1)
            nx, ny = -(y2 - y1) / length, (x2 - x1) / length
            cx, cy = (x1 + x2) / 2 + nx * bend, (y1 + y2) / 2 + ny * bend
            self._stroke(self._quad_d(x1, y1, cx, cy, x2, y2), stroke, sw, dash)
            angle = math.atan2(y2 - cy, x2 - cx)
        else:
            self.line(x1, y1, x2, y2, stroke, sw, dash)
            angle = math.atan2(y2 - y1, x2 - x1)
        d = ""
        for side in (-1, 1):
            a = angle + math.pi + side * 0.47
            d += self._line_d(
                x2, y2, x2 + head * math.cos(a), y2 + head * math.sin(a), rough=0.4
            )
        self._stroke(d, stroke, sw)

    def hachure(self, x, y, w, h, color, gap=6.0, sw=1.3) -> None:
        """Diagonal pen strokes filling a box, clipped to it."""
        cid = f"clip{len(self.defs)}"
        self.defs.append(
            f'<clipPath id="{cid}"><rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}"/></clipPath>'
        )
        d = ""
        t = -h
        while t < w:
            d += self._line_d(
                x + t - 2, y + h + 3, x + t + h + 3, y - 3, rough=0.5, passes=1
            )
            t += gap
        self.body.append(f'<g clip-path="url(#{cid})">')
        self._stroke(d, color, sw)
        self.body.append("</g>")

    def dot(self, x, y, r, color=INK, opacity=1.0) -> None:
        fade = f' fill-opacity="{opacity:g}"' if opacity < 1 else ""
        self.body.append(
            f'<circle cx="{num(x + self.j(0.8))}" cy="{num(y + self.j(0.8))}" '
            f'r="{num(r + self.j(0.4))}" fill="{color}"{fade}/>'
        )

    def marker(self, x, y, w, size, color) -> None:
        """A highlighter stroke behind a word. y is the word's baseline."""
        top, bottom = y - size * 0.82, y + size * 0.25
        pad, o = size * 0.18, size * 0.06
        pts = [
            (x - pad + self.j(o), top + self.j(o)),
            (x + w + pad + self.j(o), top - size * 0.05 + self.j(o)),
            (x + w + pad * 0.7 + self.j(o), bottom + self.j(o)),
            (x - pad * 0.6 + self.j(o), bottom + size * 0.04 + self.j(o)),
        ]
        self.body.append(f'<path d="M{self._pts(pts)}Z" fill="{color}"/>')

    def begin(self, rotate: float, cx: float, cy: float) -> None:
        self.body.append(f'<g transform="rotate({num(rotate)} {num(cx)} {num(cy)})">')

    def end(self) -> None:
        self.body.append("</g>")

    # -- lettering -------------------------------------------------------------

    def _glyph_id(self, ch: str) -> str:
        name = self.f.cmap[ord(ch)]
        if name not in self.used:
            self.used[name] = f"g{len(self.used)}"
        return self.used[name]

    def _inline_arrow(self, x, y, size, color) -> None:
        ym = y - size * 0.3
        x1, x2 = x + size * 0.12, x + size * 0.83
        head = size * 0.28
        d = self._line_d(x1, ym, x2, ym, rough=0.3)
        for side in (-1, 1):
            d += self._line_d(
                x2,
                ym,
                x2 - head * math.cos(0.5),
                ym + side * head * math.sin(0.5),
                rough=0.2,
                passes=1,
            )
        self._stroke(d, color, size * 0.075)

    def width(self, parts: list[tuple[str, str]], size: float) -> float:
        return sum(self.f.width(t, size) for t, _ in parts)

    def spans(
        self, x, y, parts: list[tuple[str, str]], size=19.0, anchor="start"
    ) -> float:
        """One line of lettering made of (text, colour) parts. y is the baseline."""
        k = size / self.f.upm
        total = self.width(parts, size)
        if anchor == "middle":
            x -= total / 2
        elif anchor == "end":
            x -= total
        for text, color in parts:
            fx = 0.0
            uses = []
            for ch in text:
                if ch == ARROW:
                    self._inline_arrow(x + fx * k, y, size, color)
                elif ch != " ":
                    uses.append(
                        f'<use xlink:href="#{self._glyph_id(ch)}" x="{num(fx)}"/>'
                    )
                fx += self.f.advance(ch)
            if uses:
                self.body.append(
                    f'<g fill="{color}" transform="translate({num(x)} {num(y)}) scale({k:.4f} {-k:.4f})">'
                    + "".join(uses)
                    + "</g>"
                )
            x += fx * k
        return total

    def wrap(self, text: str, width: float, size: float) -> list[str]:
        lines: list[str] = []
        current = ""
        for word in text.split():
            trial = f"{current} {word}" if current else word
            if current and self.f.width(trial, size) > width:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)
        return lines

    def para(
        self,
        x,
        y,
        text,
        width,
        size=19.0,
        color=INK,
        anchor="start",
        lh=1.3,
        max_lines=None,
        marks: tuple[str, ...] = (),
    ) -> float:
        """Wrapped lettering. y is the first baseline; returns the last one.

        Words in `marks` get a highlighter stroke behind them.
        """
        lines = self.wrap(text, width, size)
        if max_lines and len(lines) > max_lines:
            raise ValueError(
                f"{text!r} needs {len(lines)} lines, more than {max_lines}"
            )
        if marks and anchor != "start":
            raise ValueError("highlighted words need left-aligned lettering")
        for i, line in enumerate(lines):
            ly = y + i * size * lh
            for word in marks:
                for m in re.finditer(rf"\b{re.escape(word)}\b", line):
                    wx = x + self.f.width(line[: m.start()], size)
                    self.marker(wx, ly, self.f.width(word, size), size, HIGHLIGHT)
            self.spans(x, ly, [(line, color)], size, anchor)
        return y + (len(lines) - 1) * size * lh

    # -- output ----------------------------------------------------------------

    def svg(self) -> str:
        glyphs = [
            f'<path id="{gid}" d="{self.f.path(name)}"/>'
            for name, gid in self.used.items()
        ]
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
            'role="img" aria-labelledby="title desc">\n'
            f'<title id="title">{escape(self.title)}</title>\n'
            f'<desc id="desc">{escape(self.desc)}</desc>\n'
            "<!-- Drawn by docs/figures/make_figures.py. Lettering: Virgil by Ellinor Rapp "
            "(Excalidraw), SIL OFL 1.1, as outlines. -->\n"
            "<defs>" + "".join(glyphs + self.defs) + "</defs>\n"
            f'<rect width="{self.w}" height="{self.h}" rx="{self.corner}" fill="{PAPER}"/>\n'
            + "\n".join(self.body)
            + "\n</svg>\n"
        )


# -- the figures ---------------------------------------------------------------


def paper_chain(font: Font) -> Sketch:
    s = Sketch(
        font,
        880,
        410,
        seed=11,
        title="How a finding gets stronger without new evidence",
        desc=(
            "Three made-up papers, read top to bottom. "
            "Paper A: 'these results suggest self-control runs out with use'; "
            "sounds a little sure; underneath, 72 students. "
            "Paper B cites A: 'earlier work shows self-control runs out with use'; "
            "sounds fairly sure; underneath, the same 72. "
            "Paper C cites B: 'because willpower runs out, schedule hard decisions "
            "early in the day'; sounds completely sure; underneath, still the same 72, "
            "drawn faintly. The words suggest, shows and because are highlighted."
        ),
    )
    card_x, card_w, bh, gap, top = 20, 440, 96, 18, 58
    meter_x, meter_w = 490, 160
    ev_x, ev_w = 680, 180
    s.spans(meter_x + meter_w / 2, 38, [("how sure it sounds", GREY)], 18, "middle")
    s.spans(ev_x + ev_w / 2, 38, [("what's underneath", GREY)], 18, "middle")
    rows = [
        (
            "Paper A",
            "",
            "these results suggest self-control runs out with use",
            "suggest",
            3,
            "72 students",
            1.0,
            -0.4,
        ),
        (
            "Paper B",
            "cites A",
            "earlier work shows self-control runs out with use",
            "shows",
            6,
            "the same 72",
            0.6,
            0.5,
        ),
        (
            "Paper C",
            "cites B",
            "because willpower runs out, schedule hard decisions early in the day",
            "because",
            8,
            "still the same 72",
            0.3,
            -0.6,
        ),
    ]
    for i, (name, cites, quote, word, eighths, under, fade, tilt) in enumerate(rows):
        y = top + i * (bh + gap)
        s.begin(tilt, card_x + card_w / 2, y + bh / 2)
        s.rect(card_x, y, card_w, bh, fill=YELLOW_FILL)
        s.spans(
            card_x + 18,
            y + 30,
            [(name, INK)] + ([("    " + cites, GREY)] if cites else []),
            20,
        )
        s.para(
            card_x + 18,
            y + 59,
            f"“{quote}”",
            card_w - 36,
            19,
            max_lines=2,
            marks=(word,),
        )
        s.end()

        my = y + bh / 2 - 13
        s.hachure(meter_x, my, meter_w * eighths / 8, 26, BLUE)
        s.rect(meter_x, my, meter_w, 26, sw=1.6)

        ey = y + 10
        s.rect(ev_x, ey, ev_w, 76, fill=GREY_FILL)
        s.spans(ev_x + ev_w / 2, ey + 26, [(under, INK)], 17, "middle")
        for r in range(4):
            for c in range(18):
                s.dot(ev_x + 22 + c * 8, ey + 40 + r * 8, 2.1, opacity=fade)
    return s


def record_kinds(font: Font) -> Sketch:
    s = Sketch(
        font,
        880,
        520,
        seed=23,
        title="The four kinds of record",
        desc=(
            "A SOURCE (a paper, dataset, trial registration or retraction notice) holds FINDINGS and CONCLUSIONS. "
            "A FINDING is what was measured, on whom, how big, how precise, plus the exact words it came from. "
            "A CONCLUSION is what the authors say it means, and about who. Arrows are LINK records: "
            "a finding supports a conclusion; a conclusion assumes another paper's conclusion; "
            "a replication's finding contradicts a finding; a source mentions another source (most citations)."
        ),
    )

    def container(x, y, w, h, subtitle):
        s.rect(x, y, w, h, fill=GREY_FILL)
        s.spans(x + 22, y + 34, [("SOURCE", INK)], 21)
        return s.para(x + 22, y + 60, subtitle, w - 44, 17, GREY)

    def card(x, y, w, h, kind, body, stroke, fill):
        s.rect(x, y, w, h, stroke=stroke, fill=fill)
        s.spans(x + 18, y + 32, [(kind, stroke)], 19)
        s.para(x + 18, y + 60, body, w - 36, 18)

    container(20, 30, 380, 440, "a paper, dataset, trial registration or retraction notice")
    card(
        45,
        135,
        330,
        105,
        "CONCLUSION",
        "what the authors say it means, and about who",
        BLUE,
        BLUE_FILL,
    )
    card(
        45,
        315,
        330,
        130,
        "FINDING",
        "what was measured, on whom, how big, how precise, plus the exact words it came from",
        ORANGE,
        YELLOW_FILL,
    )
    s.arrow(210, 311, 210, 245)
    s.spans(225, 286, [("supports", INK)], 17)

    container(540, 30, 320, 190, "another paper")
    card(565, 110, 270, 85, "CONCLUSION", "another paper's conclusion", BLUE, BLUE_FILL)
    s.arrow(378, 185, 561, 155, bend=-8)
    s.spans(470, 154, [("assumes", INK)], 17, "middle")

    s.arrow(403, 62, 536, 62, stroke=GREY, dash="7 6")
    s.spans(470, 50, [("mentions", GREY)], 17, "middle")
    s.spans(470, 87, [("(most citations)", GREY)], 15, "middle")

    container(540, 280, 320, 190, "a replication")
    card(565, 360, 270, 85, "FINDING", "the replication's finding", ORANGE, YELLOW_FILL)
    s.arrow(561, 405, 379, 385, stroke=RED, bend=8)
    s.spans(470, 372, [("contradicts", RED)], 17, "middle")

    s.spans(440, 503, [("every arrow is a LINK record", GREY)], 17, "middle")
    return s


def scoring_rules(font: Font) -> Sketch:
    s = Sketch(
        font,
        880,
        370,
        seed=37,
        title="How scores combine",
        desc=(
            "Left: a chain is only as strong as its weakest link. Links scored 0.90, 0.12 and 0.80 "
            "give 0.12. Right: two separate chains are harder to break than one. Chain A 0.12, "
            "chain B 0.50. A breaks: 1 - 0.12 = 0.88. B breaks: 1 - 0.50 = 0.50. "
            "Both break: 0.88 x 0.50 = 0.44. So at least one holds: 1 - 0.44 = 0.56."
        ),
    )
    s.line(445, 36, 445, 345, stroke=GREY, sw=1.4, dash="6 7")

    s.para(
        30, 52, "a chain is only as strong as its weakest link", 390, 20, max_lines=2
    )
    y = 200
    for cx, label in [(82, "0.90"), (258, "0.80")]:
        s.ellipse(cx, y, 104, 62, sw=2.6)
        s.spans(cx, y + 7, [(label, INK)], 20, "middle")
    s.ellipse(170, y, 104, 62, stroke=RED, sw=1.3)
    s.spans(170, y + 7, [("0.12", RED)], 20, "middle")
    s.arrow(320, y, 362, y)
    s.ellipse(400, y, 66, 50, stroke=RED, sw=1.8)
    s.spans(400, y + 7, [("0.12", RED)], 20, "middle")

    s.para(
        475,
        52,
        "two separate chains are harder to break than one",
        390,
        20,
        max_lines=2,
    )
    ends = []
    for cy, name, score in [(135, "chain A", "0.12"), (195, "chain B", "0.50")]:
        s.ellipse(492, cy, 30, 18, sw=2)
        s.ellipse(514, cy, 30, 18, sw=2)
        ends.append(538 + s.spans(538, cy + 7, [(name + "  ", INK), (score, INK)], 19))
    start = max(ends) + 14
    s.arrow(start, 135, 748, 156, bend=-6)
    s.arrow(start, 195, 748, 176, bend=6)
    s.ellipse(790, 166, 76, 56, stroke=GREEN, sw=1.8)
    s.spans(790, 173, [("0.56", GREEN)], 20, "middle")
    for row, text in enumerate(
        ["A breaks:  1 − 0.12 = 0.88", "B breaks:  1 − 0.50 = 0.50", "both break:  0.88 × 0.50 = 0.44"]
    ):
        s.spans(475, 258 + row * 28, [(text, INK)], 19)
    s.spans(475, 342, [("at least one holds:  1 − 0.44 = ", INK), ("0.56", GREEN)], 19)
    return s


def replication_cascade(font: Font) -> Sketch:
    s = Sketch(
        font,
        880,
        510,
        seed=41,
        title="A failed replication flows down to everything built on it",
        desc=(
            "A big preregistered replication, scored 0.80, contradicts 'self-control is a limited resource', "
            "which drops from 0.60 to 0.12. Built on it: 'restraint cuts later effort' 0.60 to 0.12, "
            "and on that 'schedule hard decisions early' 0.60 to 0.12. Also built on it: "
            "'glucose restores self-control' 0.60 to 0.12, and on that 'fatigue lowers diligence', "
            "which is also built on separate field data scored 0.50, so it only drops from 0.70 to 0.56."
        ),
    )

    def node(
        x,
        y,
        w,
        text,
        before=None,
        after=None,
        after_color=RED,
        fill=RED_FILL,
        stroke=INK,
        score=None,
    ):
        lines = s.wrap(text, w - 36, 19)
        last = y + 31 + (len(lines) - 1) * 24.7
        bottom = last + (31 if before or score else 0) + 18
        s.rect(x, y, w, bottom - y, stroke=stroke, fill=fill)
        s.para(x + 18, y + 31, text, w - 36, 19)
        if before:
            s.spans(
                x + 18,
                last + 31,
                [(before + " ", GREY), (ARROW, INK), (" " + after, after_color)],
                19,
            )
        if score:
            s.spans(x + 18, last + 31, [(score, stroke)], 19)
        return bottom

    node(20, 40, 230, "a big preregistered replication", fill=BLUE_FILL, stroke=BLUE, score="0.80")
    root_bottom = node(
        385, 40, 300, "self-control is a limited resource", "0.60", "0.12"
    )
    s.arrow(254, 84, 381, 84, stroke=RED)
    s.spans(317, 70, [("contradicts", RED)], 17, "middle")

    l2 = 215
    left_bottom = node(110, l2, 270, "restraint cuts later effort", "0.60", "0.12")
    right_bottom = node(450, l2, 270, "glucose restores self-control", "0.60", "0.12")
    field_bottom = node(
        745, l2, 120, "separate field data", fill=GREEN_FILL, stroke=GREEN, score="0.50"
    )
    s.arrow(490, root_bottom + 4, 262, l2 - 5)
    s.arrow(570, root_bottom + 4, 582, l2 - 5)

    l3 = 375
    node(110, l3, 270, "schedule hard decisions early", "0.60", "0.12")
    node(
        450,
        l3,
        270,
        "fatigue lowers diligence",
        "0.70",
        "0.56",
        after_color=ORANGE,
        fill=YELLOW_FILL,
    )
    s.arrow(245, left_bottom + 4, 245, l3 - 5)
    s.arrow(585, right_bottom + 4, 585, l3 - 5)
    s.arrow(800, field_bottom + 4, 690, l3 - 5, stroke=GREEN)

    s.spans(
        860,
        492,
        [("scores: before ", GREY), (ARROW, GREY), (" after", GREY)],
        16,
        "end",
    )
    return s


def card(font: Font) -> Sketch:
    """The share card: the picture a link to the repository shows, 1200 by 630.

    Its parts sit where the cards of my other projects put theirs (the name top
    left, one line under it, one figure on the right, a caption and the address
    along the bottom), so the cards line up where they are shown side by side.
    The figure is a real record from the repo, lurquin2016.f1: its effect size,
    and the quote the checker finds word for word in the paper.
    """
    s = Sketch(
        font,
        1200,
        630,
        seed=23,
        title="Checkable Findings",
        desc=(
            "Checkable Findings. Every number points to the words it came from. "
            "A finding, effect size d = 0.22, with an arrow from its number to "
            "the paper's own words: 't(198) = 1.46, p = .146, d = 0.22'. "
            "A proof of concept, on eight real papers. "
            "github.com/albri/checkable-findings"
        ),
        corner=0,
    )
    left, right, foot = 74, 1128, 566
    s.spans(left, 104, [("Checkable Findings", INK)], 34)
    s.para(
        left,
        226,
        "Every number points to the words it came from.",
        520,
        50,
        lh=1.2,
        max_lines=3,
    )

    # the figure's box runs from 640 to 1128 across and 92 to 476 down
    box_x, box_w = 652, 464
    number = "0.22"
    find_y, find_h = 112, 112
    s.begin(-0.5, box_x + box_w / 2, find_y + find_h / 2)
    s.rect(box_x, find_y, box_w, find_h, fill=YELLOW_FILL)
    s.spans(box_x + 20, find_y + 34, [("a finding", GREY)], 19)
    lead = "effect size: d = "
    base = find_y + 82
    s.marker(
        box_x + 20 + font.width(lead, 30), base, font.width(number, 30), 30, HIGHLIGHT
    )
    s.spans(box_x + 20, base, [(lead + number, INK)], 30)
    s.end()
    from_x = box_x + 20 + font.width(lead, 30) + font.width(number, 30) / 2

    quote_y, quote_h = 336, 120
    quote = "“t(198) = 1.46, p = .146, d = 0.22”"
    found = "d = 0.22"
    base = quote_y + 88
    start = box_x + 20 + font.width(quote[: quote.index(found)], 24)
    s.begin(0.4, box_x + box_w / 2, quote_y + quote_h / 2)
    s.rect(box_x, quote_y, box_w, quote_h, fill=BLUE_FILL)
    s.spans(box_x + 20, quote_y + 34, [("the paper, word for word", GREY)], 19)
    s.marker(start, base, font.width(found, 24), 24, HIGHLIGHT)
    s.spans(box_x + 20, base, [(quote, INK)], 24)
    s.end()
    to_x = start + font.width(found, 24) / 2

    s.arrow(from_x, find_y + find_h + 12, to_x, quote_y - 10, bend=-14)
    s.spans(
        from_x - 26,
        (find_y + find_h + quote_y) / 2 + 8,
        [("its receipt", GREY)],
        19,
        "end",
    )

    s.spans(left, foot, [("A proof of concept, on eight real papers", GREY)], 21)
    s.spans(right, foot, [("github.com/albri/checkable-findings", GREY)], 21, "end")
    return s


FIGURES = {
    "card": card,
    "paper-chain": paper_chain,
    "record-kinds": record_kinds,
    "scoring-rules": scoring_rules,
    "replication-cascade": replication_cascade,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Draw the README's figures.")
    parser.add_argument(
        "--font",
        type=Path,
        required=True,
        help="Virgil.woff2 from github.com/excalidraw/virgil",
    )
    args = parser.parse_args()
    font = Font(args.font)
    for name, draw in FIGURES.items():
        path = OUT / f"{name}.svg"
        path.write_text(draw(font).svg(), encoding="utf-8")
        print(f"wrote {path.name} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
