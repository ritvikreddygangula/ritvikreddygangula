#!/usr/bin/env python3
"""Generates the SVG cards used in the profile README.

The profile is Mochi (scripts/mochi) above one "now building" card, styled like a music player:
the projects are the tracks, and the player cycles through them.
Every SVG is written twice, once per theme:
    assets/cards/<name>-dark.svg
    assets/cards/<name>-light.svg

Edit the CONTENT section below, then run:
    python3 scripts/build_cards.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets" / "cards"

# ----------------------------------------------------------------- themes ---
THEMES = {
    "dark": dict(
        panel="#11161d", border="#2a313b", text="#e6edf3", muted="#8b949e",
        faint="#262d36", accent="#ff9b54", accent2="#79c0ff", live="#7ee787",
        art1="#ffb27a", art2="#c2410c", pixel="#fff7ed", glow="#ff9b54",
    ),
    "light": dict(
        panel="#ffffff", border="#d0d7de", text="#1f2328", muted="#59636e",
        faint="#e6eaef", accent="#c2410c", accent2="#0969da", live="#1a7f37",
        art1="#fb923c", art2="#9a3412", pixel="#fff7ed", glow="#fb923c",
    ),
}

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'JetBrains Mono', 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
CHAR_W = 0.6  # monospace glyph width as a fraction of font size

# ---------------------------------------------------------------- content ---
NAME = "Ritvik Reddy Gangula"
ROLE = "side projects, on repeat"
ARTIST = "by ritvik reddy gangula"

# The "tracks". Each plays for TRACK_SECONDS, then the next one starts.
TRACKS = [
    dict(
        title="stencil",
        lang="typescript",
        desc="turns any website into a tool. cut once by your agent, then no AI.",
        stats=[("250/250", "right answers"), ("~2s", "per run"), ("0", "tokens per run")],
    ),
    dict(
        title="veto",
        lang="python",
        desc="a firewall for AI agents' tool calls. rules in CEL, no LLM in the loop.",
        stats=[("14µs", "per check"), ("488/488", "calls judged right"), ("1.5k/s", "at p99 4.4ms")],
    ),
]
TRACK_SECONDS = 7

FOOTER = [
    ("previously", "swe intern @ gcm grosvenor", "560 hrs saved / qtr · 500+ portfolios"),
    ("studying", "cs @ arizona state '27", "4.0 gpa · dean's list ×6 · aws cert"),
    ("stack", "go · python · c# / .net", "aws · azure · kafka · langgraph · mcp"),
]

LINKS = ["linkedin", "portfolio", "email", "stencil", "veto demo"]

# Pixel monogram, 6 x 7 per letter
MONOGRAM = [
    "111110 011111",
    "110011 110000",
    "110011 110000",
    "111110 110111",
    "110110 110011",
    "110011 110011",
    "110011 011111",
]


# ---------------------------------------------------------------- helpers ---
def svg(w, h, body, t, extra_css="", defs=""):
    css = f"""
    text {{ font-family: {MONO}; }}
    .sans {{ font-family: {SANS}; }}
    .t {{ fill: {t['text']}; }}
    .m {{ fill: {t['muted']}; }}
    .a {{ fill: {t['accent']}; }}
    .a2 {{ fill: {t['accent2']}; }}
    .cap {{ letter-spacing: .14em; }}
    {extra_css}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
    """
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" fill="none" role="img">\n'
        f"<defs>{defs}</defs>\n<style>{css}</style>\n{body}\n</svg>\n"
    )


def text(x, y, s, size=14, cls="t", weight=None, anchor=None):
    attrs = f'x="{x}" y="{y}" font-size="{size}" class="{cls}"'
    if weight:
        attrs += f' font-weight="{weight}"'
    if anchor:
        attrs += f' text-anchor="{anchor}"'
    return f"<text {attrs}>{escape(s)}</text>"


def width_of(s, size):
    return len(s) * size * CHAR_W


# ------------------------------------------------------------------- card ---
def now_card(t):
    W, H = 830, 324
    n = len(TRACKS)
    cycle = TRACK_SECONDS * n
    share = 100 / n

    # Each track is visible for its slice of the cycle, with a short crossfade.
    css = f"""
    .track {{ animation: swap {cycle}s infinite; opacity: 0; }}
    .track.first {{ opacity: 1; }}
    @keyframes swap {{
      0% {{ opacity: 0; transform: translateY(4px); }}
      2%, {share - 3:.2f}% {{ opacity: 1; transform: none; }}
      {share - 1:.2f}%, 100% {{ opacity: 0; transform: translateY(-4px); }}
    }}
    .fill {{ transform-box: fill-box; transform-origin: left; animation: fill {TRACK_SECONDS}s linear infinite; }}
    @keyframes fill {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
    .head {{ animation: head {TRACK_SECONDS}s linear infinite; }}
    @keyframes head {{ from {{ transform: translateX(0); }} to {{ transform: translateX({W - 32 - 236}px); }} }}
    .bar {{ transform-box: fill-box; transform-origin: bottom; animation: eq 1s ease-in-out infinite alternate; }}
    @keyframes eq {{ from {{ transform: scaleY(.25); }} to {{ transform: scaleY(1); }} }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 1.6s ease-out infinite; }}
    @keyframes pulse {{ from {{ transform: scale(1); opacity: .7; }} to {{ transform: scale(3); opacity: 0; }} }}
    """
    defs = (
        f'<linearGradient id="art" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{t["art1"]}"/><stop offset="1" stop-color="{t["art2"]}"/></linearGradient>'
        f'<radialGradient id="glow" cx="0.18" cy="0.35" r="0.55">'
        f'<stop offset="0" stop-color="{t["glow"]}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="artclip"><rect x="32" y="56" width="176" height="176" rx="14"/></clipPath>'
    )

    b = [
        f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}"/>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="url(#glow)"/>',
    ]

    # header: live dot + label on the left, role on the right
    b.append(f'<circle cx="38" cy="31" r="4" fill="{t["live"]}" class="pulse"/>')
    b.append(f'<circle cx="38" cy="31" r="4" fill="{t["live"]}"/>')
    b.append(text(52, 35, "NOW BUILDING", 11, "m cap", weight=700))
    b.append(text(W - 32, 35, ROLE, 11.5, "m", anchor="end"))

    # album art: gradient tile, pixel monogram, equalizer
    b.append(f'<rect x="32" y="56" width="176" height="176" rx="14" fill="url(#art)"/>')
    px, gap = 9, 2
    cols = len(MONOGRAM[0])
    mw = cols * (px + gap) - gap
    ox, oy = 32 + (176 - mw) / 2, 82
    for r, row in enumerate(MONOGRAM):
        for c, ch in enumerate(row):
            if ch == "1":
                op = "1" if c < 6 else ".72"
                b.append(
                    f'<rect x="{ox + c*(px+gap):.1f}" y="{oy + r*(px+gap)}" width="{px}" height="{px}" '
                    f'rx="1.5" fill="{t["pixel"]}" opacity="{op}"/>'
                )
    eq = '<g clip-path="url(#artclip)">'
    heights = [22, 34, 16, 28, 38, 20, 30, 14, 26, 36, 18, 24]
    for i, hgt in enumerate(heights):
        x = 46 + i * 12.6
        dur = 0.55 + (i * 0.37) % 0.6
        eq += (
            f'<rect x="{x:.1f}" y="{218 - hgt}" width="7" height="{hgt}" rx="2" fill="{t["pixel"]}" '
            f'opacity=".55" class="bar" style="animation-duration:{dur:.2f}s;animation-delay:-{i*0.13:.2f}s"/>'
        )
    b.append(eq + "</g>")

    # tracks
    x0, x1 = 236, W - 32
    for i, tr in enumerate(TRACKS):
        cls = "track first" if i == 0 else "track"
        g = [f'<g class="{cls}" style="animation-delay:{i * TRACK_SECONDS}s">']
        g.append(text(x0, 92, tr["title"], 32, "t sans", weight=800))
        lx = x0 + len(tr["title"]) * 17.5 + 14
        lw = width_of(tr["lang"], 11) + 16
        g.append(
            f'<rect x="{lx}" y="72" width="{lw:.1f}" height="22" rx="11" fill="none" stroke="{t["border"]}"/>'
            f'<text x="{lx + lw/2:.1f}" y="87" font-size="11" text-anchor="middle" class="a2">{escape(tr["lang"])}</text>'
        )
        g.append(text(x1, 87, f"{i+1:02d} / {n:02d}", 11, "m", anchor="end"))
        g.append(text(x0, 146, tr["desc"], 12.5, "m"))
        sx = x0
        for big, small in tr["stats"]:
            g.append(text(sx, 176, big, 15, "a sans", weight=700))
            bw = len(big) * 10 + 10
            g.append(text(sx + bw, 176, small, 11.5, "m"))
            sx += bw + width_of(small, 11.5) + 26
        g.append("</g>")
        b.append("".join(g))

    # the artist line stays put while tracks change
    b.append(text(x0, 120, ARTIST, 13, "m"))

    # progress bar
    y = 200
    b.append(f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="4" rx="2" fill="{t["faint"]}"/>')
    b.append(f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="4" rx="2" fill="{t["accent"]}" class="fill"/>')
    b.append(f'<circle cx="{x0}" cy="{y+2}" r="6" fill="{t["text"]}" class="head"/>')

    # transport controls, centred under the bar
    cx, cy = (x0 + x1) / 2, 226
    m = t["muted"]
    b.append(
        f'<path d="M {cx-46} {cy-6} v 12 M {cx-34} {cy-6} l -10 6 l 10 6 z" stroke="{m}" stroke-width="1.6" fill="{m}" stroke-linejoin="round"/>'
        f'<circle cx="{cx}" cy="{cy}" r="13" fill="{t["text"]}"/>'
        f'<rect x="{cx-4.5}" y="{cy-5.5}" width="3" height="11" rx="1" fill="{t["panel"]}"/>'
        f'<rect x="{cx+1.5}" y="{cy-5.5}" width="3" height="11" rx="1" fill="{t["panel"]}"/>'
        f'<path d="M {cx+46} {cy-6} v 12 M {cx+34} {cy-6} l 10 6 l -10 6 z" stroke="{m}" stroke-width="1.6" fill="{m}" stroke-linejoin="round"/>'
    )
    b.append(text(x0, cy + 4, "shipping", 11, "m"))
    b.append(text(x1, cy + 4, "on repeat", 11, "m", anchor="end"))

    # footer: what's behind the music
    b.append(f'<line x1="32" y1="254" x2="{W-32}" y2="254" stroke="{t["border"]}"/>')
    colw = (W - 64) / 3
    for i, (label, line1, line2) in enumerate(FOOTER):
        fx = 32 + i * colw
        b.append(text(fx, 274, label.upper(), 9.5, "a2 cap", weight=700))
        b.append(text(fx, 291, line1, 12, "t"))
        b.append(text(fx, 306, line2, 10.5, "m"))
    return svg(W, H, "\n".join(b), t, css, defs)


def link_pill(t, label):
    size = 11.5
    w = int(width_of(label, size) + 42)
    H = 28
    b = [
        f'<rect x=".5" y=".5" width="{w-1}" height="{H-1}" rx="14" fill="{t["panel"]}" stroke="{t["border"]}"/>',
        f'<text x="14" y="18.2" font-size="{size}" class="t">{escape(label)}</text>',
        f'<path d="M {w-22} {18} l 6 -6 M {w-20.5} {12} h 4.5 v 4.5" stroke="{t["accent"]}" stroke-width="1.5" stroke-linecap="round"/>',
    ]
    return svg(w, H, "\n".join(b), t)


# ------------------------------------------------------------------- main ---
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    for name, t in THEMES.items():
        cards = {"now": now_card(t)}
        for label in LINKS:
            cards["link-" + label.replace(" ", "-")] = link_pill(t, label)
        for card, content in cards.items():
            (OUT / f"{card}-{name}.svg").write_text(content, encoding="utf-8")
    print(f"wrote {len(list(OUT.glob('*.svg')))} files to {OUT}")


if __name__ == "__main__":
    main()
