#!/usr/bin/env python3
"""Generate the profile banner (assets/header.svg).

All text is converted to vector outlines, so the banner renders the same on
every OS and browser and needs no web font and no third-party image service.

Needs Python 3 and fontTools (pip install fonttools), plus two font files.
The banner uses JetBrains Mono ExtraBold (title) and Medium (tagline), OFL-1.1,
e.g. from `npm i @fontsource/jetbrains-mono` (files/*-latin-800-normal.woff
and files/*-latin-500-normal.woff).

usage: make_header.py <title-font> <tagline-font> <out.svg> [--size 64] [--tracking 0.1]
To change the wording, edit TITLE and TAGLINE below and run it again.
"""
import argparse
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

W, H = 1280, 280
TITLE = "LIGHT ZIRCONITE"
TAGLINE = ["NATIVE LINUX APPS", "DEV TOOLS", "SELF-HOSTED INFRA"]


def num(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


class Face:
    def __init__(self, path):
        self.font = TTFont(path)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.cap = self.font["OS/2"].sCapHeight

    def measure(self, text, size, tracking):
        s = size / self.upm
        w = sum(self.glyphs[self.cmap[ord(c)]].width * s for c in text)
        return w + tracking * size * (len(text) - 1)

    def outline(self, text, size, x, baseline, tracking):
        """Return the SVG path data for `text` starting at x on `baseline`."""
        s = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=num)
        for c in text:
            g = self.glyphs[self.cmap[ord(c)]]
            g.draw(TransformPen(pen, (s, 0, 0, -s, x, baseline)))
            x += g.width * s + tracking * size
        return pen.getCommands()

    def cap_height(self, size):
        return self.cap * size / self.upm


def build(title_font, tag_font, title_size, title_tracking):
    title_face, tag_face = Face(title_font), Face(tag_font)

    # --- title + square cursor, centred as one block -----------------------
    cap = title_face.cap_height(title_size)
    title_w = title_face.measure(TITLE, title_size, title_tracking)
    gap = title_size * 0.30
    block_w = title_w + gap + cap
    title_x = (W - block_w) / 2
    row_gap = 37  # space between the title and the tagline
    tag_size, tag_tracking = 15, 0.24
    tag_cap = tag_face.cap_height(tag_size)
    title_base = (H - (cap + row_gap + tag_cap)) / 2 + cap  # centre both rows
    title_d = title_face.outline(TITLE, title_size, title_x, title_base, title_tracking)
    cur_x, cur_y = title_x + title_w + gap, title_base - cap

    # --- tagline, parts separated by small squares --------------------------
    sep, sep_gap = 5, 22
    widths = [tag_face.measure(t, tag_size, tag_tracking) for t in TAGLINE]
    tag_w = sum(widths) + (len(TAGLINE) - 1) * (2 * sep_gap + sep)
    x = (W - tag_w) / 2
    tag_base = title_base + row_gap + tag_cap
    tag_paths, squares = [], []
    for i, (t, w) in enumerate(zip(TAGLINE, widths)):
        tag_paths.append(tag_face.outline(t, tag_size, x, tag_base, tag_tracking))
        x += w
        if i < len(TAGLINE) - 1:
            sx, sy = x + sep_gap, tag_base - tag_cap / 2 - sep / 2
            squares.append(f'<rect x="{num(sx)}" y="{num(sy)}" width="{sep}" height="{sep}"/>')
            x += 2 * sep_gap + sep

    # --- corner brackets ----------------------------------------------------
    m, l = 24, 16
    corners = (
        f"M{m} {m + l}V{m}H{m + l}"
        f"M{W - m - l} {m}H{W - m}V{m + l}"
        f"M{W - m} {H - m - l}V{H - m}H{W - m - l}"
        f"M{m + l} {H - m}H{m}V{H - m - l}"
    )

    label = "Light Zirconite: native Linux apps, dev tools, self-hosted infra"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">
  <title>{label}</title>
  <style>
    .cursor {{ animation: blink 1.2s step-end infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ .cursor {{ animation: none; }} }}
  </style>
  <defs>
    <pattern id="dots" width="32" height="32" patternUnits="userSpaceOnUse">
      <rect x="15" y="11" width="2" height="2" fill="#fff"/>
    </pattern>
    <linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0" stop-color="#fff" stop-opacity=".9"/>
      <stop offset=".34" stop-color="#fff" stop-opacity="0"/>
      <stop offset=".66" stop-color="#fff" stop-opacity="0"/>
      <stop offset="1" stop-color="#fff" stop-opacity=".9"/>
    </linearGradient>
    <mask id="sides">
      <rect width="{W}" height="{H}" fill="url(#fade)"/>
    </mask>
  </defs>
  <rect width="{W}" height="{H}" fill="#000"/>
  <rect width="{W}" height="{H}" fill="url(#dots)" opacity=".5" mask="url(#sides)"/>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" fill="none" stroke="#fff" stroke-opacity=".16"/>
  <path d="{corners}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.5"/>
  <path fill="#fff" d="{title_d}"/>
  <rect class="cursor" x="{num(cur_x)}" y="{num(cur_y)}" width="{num(cap)}" height="{num(cap)}" fill="#fff"/>
  <g fill="#fff" fill-opacity=".62">
    <path d="{''.join(tag_paths)}"/>
    {''.join(squares)}
  </g>
</svg>
"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("title_font")
    ap.add_argument("tag_font")
    ap.add_argument("out")
    ap.add_argument("--size", type=float, default=64)
    ap.add_argument("--tracking", type=float, default=0.10)
    a = ap.parse_args()
    svg = build(a.title_font, a.tag_font, a.size, a.tracking)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(svg)
    print(a.out, len(svg), "bytes")
