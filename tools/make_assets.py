#!/usr/bin/env python3
"""Generate every image used by the profile README (assets/*.svg).

Each image is a self-contained SVG:
  - text is converted to outlines, so it looks the same on every OS and needs
    no web font;
  - animations are plain CSS inside the file;
  - nothing is loaded from a third-party service.
Every image also holds a compact layout (bigger text, fewer details) that a
CSS media query swaps in when the image is displayed small, e.g. on a phone.

To change the profile: edit the CONTENT section below, then run
    python3 tools/make_assets.py
It rewrites assets/*.svg and the tile grid of README.md (the part between the
"tiles:start" and "tiles:end" comments). The rest of the README is yours.
Requires Python 3 and fontTools (Arch: python-fonttools, pip: fonttools).
Fonts are in tools/fonts (JetBrains Mono and Inter, SIL Open Font License).
"""
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# ----------------------------------------------------------------- CONTENT --
TITLE = "LIGHT ZIRCONITE"
# Lines typed one after the other under the title.
TYPED = ["native linux apps", "dev tools", "self-hosted infra"]

GITHUB_USER = "LightZirconite"

# (repository, displayed name, one-line description, tags). Two tiles per row.
# A description must fit on one line (about 58 characters).
PROJECTS = [
    ("Kiln", "Kiln", "Run Roblox and Roblox Studio on Linux.", ["C++", "Flatpak"]),
    ("instaCache", "instaCache", "Native Instagram client for Linux in a 517 KB binary.", ["Rust", "GTK", "WebKit"]),
    ("Cadence", "Cadence", "Tracks and forecasts your Claude quota on Linux.", ["Rust", "Qt 6", "QML"]),
    ("claude-account-switch", "claude-account-switch", "Switch Claude Code and Codex accounts from a TUI.", ["TypeScript", "TUI"]),
    ("stoatboard", "Stoatboard", "Server directory for Stoat, the Discord alternative.", ["Web"]),
    ("Initra", "Initra", "Workstation bootstrapper for Windows and Linux.", ["Go"]),
]

STACK = ["Rust", "C++", "TypeScript", "Go", "Qt", "GTK", "Linux", "Docker", "Nginx", "Cloudflare", "Bash", "Git"]

ON_REPEAT = "WERENOI"
PLAYLIST_URL = "https://open.spotify.com/playlist/0dNG7TUPbxQijbrjTOys1m"
SIGNATURE = "C'EST CARRÉ."

# ------------------------------------------------------------------ LAYOUT --
ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "assets"
README = ROOT.parent / "README.md"
FULL, HALF, GUTTER = 1280, 640, 16  # widths in drawing units, gap between tiles
PHONE_FULL, PHONE_HALF = 600, 300   # below this displayed width (px): compact layout


def n(v):
    """Short number formatting for SVG attributes."""
    return ("%.2f" % v).rstrip("0").rstrip(".")


class Face:
    """One font file, used to measure text and turn it into SVG outlines."""

    def __init__(self, name):
        self.font = TTFont(ROOT / "fonts" / name)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.cap_units = self.font["OS/2"].sCapHeight

    def glyph(self, ch):
        return self.glyphs[self.cmap[ord(ch)]]

    def advance(self, ch, size):
        return self.glyph(ch).width * size / self.upm

    def width(self, text, size, tracking=0.0):
        return sum(self.advance(c, size) for c in text) + tracking * size * max(len(text) - 1, 0)

    def cap(self, size):
        """Height of a capital letter at this size."""
        return self.cap_units * size / self.upm

    def outline(self, text, size, x, baseline, tracking=0.0):
        """SVG path data for `text`, starting at x on `baseline`."""
        s = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=lambda v: n(round(v, 1)))  # 0.1 unit is plenty
        for c in text:
            g = self.glyph(c)
            g.draw(TransformPen(pen, (s, 0, 0, -s, x, baseline)))
            x += g.width * s + tracking * size
        return pen.getCommands()

    def unit_outline(self, ch):
        """Outline of one glyph in font units, reused through <use>."""
        pen = SVGPathPen(self.glyphs, ntos=n)
        self.glyph(ch).draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        return pen.getCommands()


MONO = Face("jetbrains-mono-latin-500-normal.woff")
MONO_BOLD = Face("jetbrains-mono-latin-800-normal.woff")
SANS = Face("inter-latin-500-normal.woff")


def text(face, s, size, x, baseline, opacity=1.0, tracking=0.0):
    op = "" if opacity == 1 else f' fill-opacity="{n(opacity)}"'
    return f'<path fill="#fff"{op} d="{face.outline(s, size, x, baseline, tracking)}"/>'


def frame(x0, y0, x1, y1):
    """Black tile with a hairline border."""
    return (
        f'<rect x="{n(x0)}" y="{n(y0)}" width="{n(x1 - x0)}" height="{n(y1 - y0)}" fill="#000"/>'
        f'<rect x="{n(x0 + .75)}" y="{n(y0 + .75)}" width="{n(x1 - x0 - 1.5)}" height="{n(y1 - y0 - 1.5)}" '
        f'fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="1.5"/>'
    )


def arrow(x, y, s, width=1.8, opacity=.7):
    """Small "open link" arrow pointing up-right, top-left corner at (x, y)."""
    return (
        f'<path d="M{n(x)} {n(y + s)}L{n(x + s)} {n(y)}M{n(x + s * .28)} {n(y)}H{n(x + s)}V{n(y + s * .72)}" '
        f'fill="none" stroke="#fff" stroke-opacity="{n(opacity)}" stroke-width="{n(width)}"/>'
    )


def tag_width(label, size):
    return MONO.width(label.upper(), size, .1) + 2 * size * .85


def tags(labels, x, y, size, max_width=None):
    """Row of outlined square tags starting at (x, y). Stops when out of room."""
    h, gap, out, cx = round(size * 2), size * .55, [], x
    for label in labels:
        w = tag_width(label, size)
        if max_width is not None and cx + w - x > max_width:
            break
        out.append(
            f'<rect x="{n(cx + .75)}" y="{n(y + .75)}" width="{n(w - 1.5)}" height="{n(h - 1.5)}" '
            f'fill="none" stroke="#fff" stroke-opacity=".32" stroke-width="1.5"/>'
        )
        baseline = y + h / 2 + MONO.cap(size) / 2
        out.append(text(MONO, label.upper(), size, cx + size * .85, baseline, .85, .1))
        cx += w + gap
    return "".join(out)


def dots(pattern_id, x0, y0, x1, y1, mask_id):
    return (
        f'<rect x="{n(x0)}" y="{n(y0)}" width="{n(x1 - x0)}" height="{n(y1 - y0)}" '
        f'fill="url(#{pattern_id})" mask="url(#{mask_id})"/>'
    )


DOT_PATTERN = (
    '<pattern id="dots" width="32" height="32" patternUnits="userSpaceOnUse">'
    '<rect x="15" y="11" width="2" height="2" fill="#fff"/></pattern>'
)


def responsive(breakpoint):
    return f".m{{display:none}}@media (max-width:{breakpoint}px){{.d{{display:none}}.m{{display:inline}}}}"


def document(w, h, label, css, defs, body):
    label = label.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{label}">\n<title>{label}</title>\n<style>{css}</style>\n'
        f"<defs>{defs}</defs>\n{body}\n</svg>\n"
    )


# -------------------------------------------------------------------- HERO --
SLOT = 4.0           # seconds each typed line stays on screen
KEY_DELAY = 0.06     # seconds between two typed characters
TYPE_START = 0.3     # pause before typing starts


def typed_lines(variant, size, x, baseline):
    """The typed tagline. Returns (svg, css).

    Each character is shown by its own delayed animation; the cursor is moved
    one character at a time by a stepped animation; the whole line fades out
    before the next one starts.
    """
    cycle = SLOT * len(TYPED)
    step = MONO.advance("n", size) + .06 * size
    scale = n(size / MONO.upm)
    cap = MONO.cap(size)
    out, css = [], []
    out.append(f'<g class="prompt">{text(MONO, ">", size, x - 2 * step, baseline, .4)}</g>')
    for i, line in enumerate(TYPED):
        start = i * SLOT
        chars = []
        for k, ch in enumerate(line):
            if ch == " ":
                continue
            delay = start + TYPE_START + (k + 1) * KEY_DELAY
            chars.append(
                f'<use href="#g{ord(ch)}" transform="translate({n(x + k * step)} {n(baseline)}) scale({scale})" '
                f'style="animation-delay:{delay:.2f}s"/>'
            )
        name = f"cur-{variant}{i}"
        a = 100 * TYPE_START / cycle
        b = 100 * (TYPE_START + len(line) * KEY_DELAY) / cycle
        css.append(
            f"@keyframes {name}{{0%{{transform:translateX(0)}}"
            f"{n(a)}%{{transform:translateX(0);animation-timing-function:steps({len(line)},end)}}"
            f"{n(b)}%,100%{{transform:translateX({n(len(line) * step)}px)}}}}"
        )
        cursor = (
            f'<g style="animation:{name} {n(cycle)}s infinite;animation-delay:{n(start)}s">'
            f'<rect class="blink" x="{n(x)}" y="{n(baseline - cap * 1.18)}" width="{n(size * .56)}" '
            f'height="{n(cap * 1.36)}" fill="#fff"/></g>'
        )
        out.append(
            f'<g class="line" fill="#fff" fill-opacity=".86" style="animation-delay:{n(start)}s">'
            f'{"".join(chars)}{cursor}</g>'
        )
    return "".join(out), "".join(css)


def static_tagline(size, baseline):
    """Tagline shown when animations are off (reduced motion, static renderers)."""
    tracking, sep, gap = .22, size * .34, size * 1.4
    parts = [t.upper() for t in TYPED]
    widths = [MONO.width(p, size, tracking) for p in parts]
    x = (FULL - (sum(widths) + (len(parts) - 1) * (2 * gap + sep))) / 2
    cap, out = MONO.cap(size), []
    for i, (p, w) in enumerate(zip(parts, widths)):
        out.append(text(MONO, p, size, x, baseline, .62, tracking))
        x += w
        if i < len(parts) - 1:
            out.append(
                f'<rect x="{n(x + gap)}" y="{n(baseline - cap / 2 - sep / 2)}" width="{n(sep)}" '
                f'height="{n(sep)}" fill="#fff" fill-opacity=".62"/>'
            )
            x += 2 * gap + sep
    return "".join(out)


def hero_layout(variant, title_size, line_size, row_gap, height):
    """Title + square, with the typed line underneath, centred in the banner."""
    tracking = .10
    cap = MONO_BOLD.cap(title_size)
    title_w = MONO_BOLD.width(TITLE, title_size, tracking)
    gap = title_size * .30
    x = (FULL - (title_w + gap + cap)) / 2
    line_cap = MONO.cap(line_size)
    title_base = (height - (cap + row_gap + line_cap)) / 2 + cap
    line_base = title_base + row_gap + line_cap

    longest = max(len(t) for t in TYPED)
    step = MONO.advance("n", line_size) + .06 * line_size
    line_x = (FULL - (longest + 1) * step) / 2 + step  # room for the "> " prompt
    typed, css = typed_lines(variant, line_size, line_x, line_base)
    body = (
        text(MONO_BOLD, TITLE, title_size, x, title_base, 1, tracking)
        + f'<rect x="{n(x + title_w + gap)}" y="{n(title_base - cap)}" width="{n(cap)}" height="{n(cap)}" fill="#fff"/>'
        + f'<g class="typed">{typed}</g>'
        + f'<g class="static">{static_tagline(line_size * .7, line_base)}</g>'
    )
    return f'<g class="{variant}">{body}</g>', css


def hero():
    w, h, m, c = FULL, 300, 24, 16
    cycle = SLOT * len(TYPED)
    desktop, css_d = hero_layout("d", 64, 21, 42, h)
    phone, css_m = hero_layout("m", 96, 46, 64, h)
    corners = (
        f"M{m} {m + c}V{m}H{m + c}M{w - m - c} {m}H{w - m}V{m + c}"
        f"M{w - m} {h - m - c}V{h - m}H{w - m - c}M{m + c} {h - m}H{m}V{h - m - c}"
    )
    hold = 100 * (SLOT - .75) / cycle   # line fully visible until then
    gone = 100 * (SLOT - .5) / cycle    # faded out, just before the next line
    css = (
        responsive(PHONE_FULL)
        + f".line{{opacity:0;animation:line {n(cycle)}s linear infinite}}"
        + f"@keyframes line{{0%,{n(hold)}%{{opacity:1}}{n(gone)}%,100%{{opacity:0}}}}"
        + f".line use{{opacity:0;animation:char {n(cycle)}s step-end infinite}}"
        + f"@keyframes char{{0%{{opacity:1}}{n(100 * SLOT * .9 / cycle)}%,100%{{opacity:0}}}}"
        + ".blink{animation:blink 1s step-end infinite}@keyframes blink{50%{opacity:0}}"
        # Without animation support the typed line stays hidden and the static tagline shows.
        + ".static{animation:hide 0s forwards}@keyframes hide{to{opacity:0}}"
        + ".prompt{opacity:0;animation:show 0s forwards}@keyframes show{to{opacity:1}}"
        + css_d + css_m
        + "@media (prefers-reduced-motion:reduce){.typed{display:none}.static{animation:none}}"
    )
    glyphs = "".join(
        f'<path id="g{ord(ch)}" d="{MONO.unit_outline(ch)}"/>'
        for ch in sorted(set("".join(TYPED)) - {" "})
    )
    defs = (
        DOT_PATTERN + glyphs
        + '<linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset=".3" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".7" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".5"/>'
        f'</linearGradient><mask id="sides"><rect width="{w}" height="{h}" fill="url(#fade)"/></mask>'
    )
    body = (
        frame(0, 0, w, h) + dots("dots", 0, 0, w, h, "sides")
        + f'<path d="{corners}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.5"/>'
        + desktop + phone
    )
    label = "Light Zirconite: " + ", ".join(TYPED)
    return document(w, h, label, css, defs, body)


# ----------------------------------------------------------- PROJECT TILES --
def project(index, name, description, labels, side):
    """One project tile. `side` is "L" or "R": the gutter sits between the two."""
    w, h, pad = HALF, 216 + GUTTER, 28
    x0, x1 = (0, w - GUTTER / 2) if side == "L" else (GUTTER / 2, w)
    y1 = h - GUTTER
    inner = x1 - x0 - 2 * pad
    if SANS.width(description, 18.5) > inner:
        raise SystemExit(f"Description too long for one line: {description!r}")

    desktop = (
        text(MONO, f"{index:02d}", 14, x0 + pad, pad + MONO.cap(14), .45, .1)
        + arrow(x1 - pad - 11, pad, 11)
        + text(MONO_BOLD, name, 32, x0 + pad, 100)
        + text(SANS, description, 18.5, x0 + pad, 134, .68)
        + tags(labels, x0 + pad, y1 - pad - 26, 13)
    )
    # Compact layout: big name (shrunk if needed to fit) and big tags only.
    size = min(64, 64 * (inner - 40) / MONO_BOLD.width(name, 64))
    phone = (
        arrow(x1 - pad - 26, pad, 26, 4, .8)
        + text(MONO_BOLD, name, size, x0 + pad, 112)
        + tags(labels, x0 + pad, y1 - pad - 56, 28, inner)
    )
    defs = (
        DOT_PATTERN
        + '<radialGradient id="glow" cx="1" cy="0" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".5"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="corner"><rect x="{n(x0)}" width="{n(x1 - x0)}" height="{n(y1)}" fill="url(#glow)"/></mask>'
    )
    body = (
        frame(x0, 0, x1, y1) + dots("dots", x0, 0, x1, y1, "corner")
        + f'<g class="d">{desktop}</g><g class="m">{phone}</g>'
    )
    return document(w, h, project_alt(name, description, labels), responsive(PHONE_HALF), defs, body)


# ------------------------------------------------------------- STACK STRIP --
def tag_rows(labels, size, max_width):
    """Split tags into rows that fit max_width."""
    rows, row, used, gap = [], [], 0.0, size * .55
    for label in labels:
        w = tag_width(label, size)
        if row and used + gap + w > max_width:
            rows.append(row)
            row, used = [], 0.0
        used += (gap if row else 0) + w
        row.append(label)
    return rows + [row]


def stack():
    w, h, pad = FULL, 152 + GUTTER, 28
    y1 = h - GUTTER
    # Label above one row of tags, the pair centred in the strip.
    label_cap, tag_h, between = MONO.cap(14), 32, 20
    block_top = (y1 - (label_cap + between + tag_h)) / 2
    desktop = (
        text(MONO, "STACK", 14, pad, block_top + label_cap, .45, .24)
        + tags(STACK, pad, block_top + label_cap + between, 16)
    )
    rows = tag_rows(STACK, 30, w - 2 * 20)
    row_h, row_gap = 60, 12
    top = (y1 - (len(rows) * row_h + (len(rows) - 1) * row_gap)) / 2
    phone = "".join(tags(row, 20, top + i * (row_h + row_gap), 30) for i, row in enumerate(rows))
    body = frame(0, 0, w, y1) + f'<g class="d">{desktop}</g><g class="m">{phone}</g>'
    return document(w, h, STACK_ALT, responsive(PHONE_FULL), "", body)


# --------------------------------------------------------- ON REPEAT STRIP --
def equalizer(x, base, bar, gap, heights):
    """Animated bars. Each bar scales from its own bottom edge (the group origin)."""
    out = []
    for i, bar_h in enumerate(heights):
        out.append(
            f'<g transform="translate({n(x + i * (bar + gap))} {n(base)})">'
            f'<rect class="bar" y="{n(-bar_h)}" width="{n(bar)}" height="{n(bar_h)}" fill="#fff" '
            f'style="animation-duration:{n(.7 + .17 * ((i * 3) % 5))}s;animation-delay:-{n(.23 * i)}s"/></g>'
        )
    return "".join(out)


def on_repeat():
    w, h, pad = FULL, 132, 36
    mid = h / 2
    name_size = 40
    name_cap = MONO_BOLD.cap(name_size)
    label_cap = MONO.cap(13)
    block = label_cap + 16 + name_cap
    label_base = (h - block) / 2 + label_cap
    name_base = label_base + 16 + name_cap
    text_x = pad + 5 * 8 + 4 * 6 + 28
    sig_w = MONO.width(SIGNATURE, 15, .24)
    sig_cap = MONO.cap(15)
    sig_x = w - pad - 12 - 34 - sig_w
    desktop = (
        equalizer(pad, mid + 24, 8, 6, [26, 48, 34, 44, 20])
        + text(MONO, "ON REPEAT", 13, text_x, label_base, .5, .24)
        + text(MONO_BOLD, ON_REPEAT, name_size, text_x, name_base, 1, .06)
        + text(MONO, SIGNATURE, 15, sig_x, mid + sig_cap / 2, .62, .24)
        + f'<rect x="{n(sig_x - 22)}" y="{n(mid - 4.5)}" width="9" height="9" fill="#fff" fill-opacity=".62"/>'
        + arrow(w - pad - 12, mid - 6, 12)
    )
    big = 76
    big_cap = MONO_BOLD.cap(big)
    phone = (
        equalizer(pad, mid + 38, 16, 11, [42, 76, 54, 70, 32])
        + text(MONO_BOLD, ON_REPEAT, big, pad + 5 * 16 + 4 * 11 + 44, mid + big_cap / 2, 1, .06)
        + arrow(w - pad - 30, mid - 15, 30, 4.5, .8)
    )
    css = (
        responsive(PHONE_FULL)
        + ".bar{animation:eq 1s ease-in-out infinite alternate}"
        "@keyframes eq{from{transform:scaleY(.22)}to{transform:scaleY(1)}}"
        "@media (prefers-reduced-motion:reduce){.bar{animation:none}}"
    )
    body = frame(0, 0, w, h) + f'<g class="d">{desktop}</g><g class="m">{phone}</g>'
    return document(w, h, ON_REPEAT_ALT, css, "", body)


# ------------------------------------------------------------- README GRID --
def project_alt(name, description, labels):
    return f"{name}: {description} {', '.join(labels)}."


STACK_ALT = "Stack: " + ", ".join(STACK) + "."
ON_REPEAT_ALT = f"On repeat: {ON_REPEAT.title()}, on Spotify. C'est carré."


def readme_grid():
    """HTML for the tiles. Two images of 50% with no space between them sit on
    one row; the gaps are drawn inside the images, so rows stay aligned."""
    def tile(repo, name, description, labels):
        return (
            f'<a href="https://github.com/{GITHUB_USER}/{repo}"><img src="./assets/{repo.lower()}.svg" '
            f'width="50%" align="top" alt="{project_alt(name, description, labels)}" /></a>'
        )

    rows = ["".join(tile(*p) for p in PROJECTS[i:i + 2]) for i in range(0, len(PROJECTS), 2)]
    rows.append(f'<img src="./assets/stack.svg" width="100%" align="top" alt="{STACK_ALT}" />')
    rows.append(
        f'<a href="{PLAYLIST_URL}"><img src="./assets/on-repeat.svg" width="100%" align="top" '
        f'alt="{ON_REPEAT_ALT}" /></a>'
    )
    return "<p>\n" + "\n".join(rows) + "\n</p>"


def update_readme():
    start, end = "<!-- tiles:start (generated by tools/make_assets.py) -->", "<!-- tiles:end -->"
    content = README.read_text(encoding="utf-8")
    if start not in content or end not in content:
        raise SystemExit(f"README.md must contain the lines {start!r} and {end!r}")
    head, rest = content.split(start, 1)
    tail = rest.split(end, 1)[1]
    README.write_text(f"{head}{start}\n{readme_grid()}\n{end}{tail}", encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    files = {"header.svg": hero(), "stack.svg": stack(), "on-repeat.svg": on_repeat()}
    for i, (repo, name, description, labels) in enumerate(PROJECTS):
        files[f"{repo.lower()}.svg"] = project(i + 1, name, description, labels, "LR"[i % 2])
    for stale in OUT.glob("*.svg"):  # e.g. the tile of a project removed from the list
        if stale.name not in files:
            stale.unlink()
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"{name:28s} {len(content.encode()):6d} bytes")
    update_readme()
    print("README.md                    tile grid updated")


if __name__ == "__main__":
    main()
