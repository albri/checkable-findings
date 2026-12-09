"""Read bar heights and error bars off a simple bar chart image, so figure data can be checked against the text.

Usage:
  python -I extract/digitise_bars.py IMAGE --low VALUE ROW --high VALUE ROW

--low and --high calibrate the y axis: two values and the pixel rows they sit
on (for example the 0 and the top tick). Prints one line per bar, left to
right, as JSON. Works for flat-coloured or outlined bars with dark error bars
on a white background, the style most journals use; anything fancier should be
read by hand and the receipt should say so.

Standard library only, so the reading can be rerun anywhere.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib


def read_png(path: str) -> tuple[int, int, list[list[tuple[int, int, int]]]]:
    """Decode an 8-bit RGB or RGBA PNG into rows of (r, g, b)."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, width, height, bpp = 8, b"", 0, 0, 3
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos : pos + 8])
        body = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, colour = struct.unpack(">IIBB", body[:10])
            if depth != 8 or colour not in (2, 6) or body[12] != 0:
                raise ValueError("only 8-bit, non-interlaced RGB or RGBA PNGs are supported")
            bpp = 3 if colour == 2 else 4
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break
    raw, stride = zlib.decompress(idat), width * bpp
    rows, previous, i = [], bytearray(stride), 0
    for _ in range(height):
        kind, line = raw[i], bytearray(raw[i + 1 : i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = previous[x]
            c = previous[x - bpp] if x >= bpp else 0
            if kind == 1:
                line[x] = (line[x] + a) & 255
            elif kind == 2:
                line[x] = (line[x] + b) & 255
            elif kind == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append([tuple(line[x * bpp : x * bpp + 3]) for x in range(width)])
        previous = line
    return width, height, rows


def bars(path: str, low: tuple[float, float], high: tuple[float, float]) -> list[dict]:
    width, _, px = read_png(path)
    (v0, row0), (v1, row1) = low, high
    per_unit = (row0 - row1) / (v1 - v0)
    value = lambda row: v0 + (row0 - row) / per_unit  # noqa: E731
    dark = lambda p: sum(p) < 250  # noqa: E731
    white = lambda p: sum(p) > 700  # noqa: E731
    base = int(round(row0))

    # Bar sides are columns that stay dark for a long way just above the x axis.
    edges = [x for x in range(width) if sum(dark(px[y][x]) for y in range(base - 60, base)) > 55]
    runs: list[tuple[int, int]] = []
    for x in edges:
        if runs and x == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], x)
        else:
            runs.append((x, x))
    found = []
    for left, right in zip(runs, runs[1:]):
        a, b = left[1] + 1, right[0] - 1
        filled = sum(not white(px[y][x]) for x in range(a, b + 1) for y in range(base - 40, base - 5))
        if b - a <= 40 or filled <= 0.03 * (b - a) * 35:
            continue  # a gap between bars, not a bar
        centre = (a + b) // 2
        cols = [x for x in range(a, b + 1) if abs(x - centre) > 8]
        top = next(y for y in range(base) if sum(dark(px[y][x]) for x in cols) > 0.8 * len(cols))
        line = max(range(centre - 4, centre + 5),
                   key=lambda x: sum(dark(px[y][x]) for y in range(top - 30, top + 30)))
        up = top
        while dark(px[up - 1][line]):
            up -= 1
        down = top
        while dark(px[down + 1][line]):
            down += 1
        found.append({
            "left": a, "right": b,
            "mean": round(value(top + 0.5), 3),
            "error_low": round(value(down + 0.5), 3),
            "error_high": round(value(up - 0.5), 3),
            "error_half": round((down - up + 1) / 2 / per_unit, 3),
        })
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image")
    parser.add_argument("--low", nargs=2, type=float, required=True, metavar=("VALUE", "ROW"))
    parser.add_argument("--high", nargs=2, type=float, required=True, metavar=("VALUE", "ROW"))
    args = parser.parse_args()
    for bar in bars(args.image, tuple(args.low), tuple(args.high)):
        print(json.dumps(bar))
    return 0


if __name__ == "__main__":
    sys.exit(main())
