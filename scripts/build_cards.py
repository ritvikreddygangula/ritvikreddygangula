#!/usr/bin/env python3
"""Generates the SVG cards used in the profile README.

Every card is written twice, once per theme:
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
        bg="#0d1117", panel="#161b22", border="#30363d", text="#e6edf3",
        muted="#8b949e", faint="#3d444d", accent="#ff9b54", accent2="#79c0ff",
        ok="#7ee787", chip="#1c2128",
    ),
    "light": dict(
        bg="#ffffff", panel="#f6f8fa", border="#d0d7de", text="#1f2328",
        muted="#59636e", faint="#d8dee4", accent="#c2410c", accent2="#0969da",
        ok="#1a7f37", chip="#ffffff",
    ),
}

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'JetBrains Mono', 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
CHAR_W = 0.6  # monospace glyph width as a fraction of font size

# ---------------------------------------------------------------- content ---
NAME = "Ritvik Reddy Gangula"
ROLE = "software engineer · distributed systems + agentic AI"
FACTS = [
    ("school", "arizona state · computer science '27"),
    ("record", "4.0 gpa · dean's list ×6"),
    ("cert", "aws certified cloud practitioner"),
    ("last", "swe intern @ gcm grosvenor"),
    ("now", "building forge + deltaledger-mcp"),
]
TAGLINE = "building systems that survive failure, and agents that show their work."

TOOLBOX = [
    ("languages", ["python", "go", "c#", "java", "typescript", "javascript", "sql"]),
    ("backend", [".net", "grpc", "kafka", "express", "react", "socket.io", "tailwind"]),
    ("cloud", ["aws", "azure", "docker", "terraform", "k3s", "datadog", "cypress"]),
    ("data", ["postgresql", "mysql", "mongodb", "dynamodb", "firebase"]),
    ("agentic ai", ["langgraph", "langchain", "crewai", "mcp", "rag", "llm evals"]),
]

LINKS = [
    ("linkedin", "in/gritvik"),
    ("web", "ritvikreddy.dev"),
    ("mail", "ritvikreddygangula@gmail.com"),
]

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
def svg(w, h, body, t, extra_css=""):
    css = f"""
    text {{ font-family: {MONO}; }}
    .sans {{ font-family: {SANS}; }}
    .t {{ fill: {t['text']}; }}
    .m {{ fill: {t['muted']}; }}
    .a {{ fill: {t['accent']}; }}
    .a2 {{ fill: {t['accent2']}; }}
    .ok {{ fill: {t['ok']}; }}
    .rise {{ animation: rise .6s ease-out backwards; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(6px); }} }}
    .blink {{ animation: blink 1.1s steps(1) infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
    {extra_css}
    """
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" fill="none" role="img">\n'
        f"<style>{css}</style>\n{body}\n</svg>\n"
    )


def frame(w, h, t, title=None):
    out = (
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" '
        f'fill="{t["panel"]}" stroke="{t["border"]}"/>'
    )
    if title is not None:
        out += (
            f'<circle cx="22" cy="20" r="5.5" fill="#ff5f57"/>'
            f'<circle cx="40" cy="20" r="5.5" fill="#febc2e"/>'
            f'<circle cx="58" cy="20" r="5.5" fill="#28c840"/>'
            f'<text x="{w/2}" y="24.5" font-size="12" text-anchor="middle" class="m">{escape(title)}</text>'
            f'<line x1="0" y1="40" x2="{w}" y2="40" stroke="{t["border"]}"/>'
        )
    return out


def text(x, y, s, size=14, cls="t", weight=None, delay=None, anchor=None, extra=""):
    attrs = f'x="{x}" y="{y}" font-size="{size}" class="{cls}{" rise" if delay is not None else ""}"'
    if weight:
        attrs += f' font-weight="{weight}"'
    if anchor:
        attrs += f' text-anchor="{anchor}"'
    if delay is not None:
        attrs += f' style="animation-delay:{delay}s"'
    return f"<text {attrs} {extra}>{escape(s)}</text>"


def width_of(s, size):
    return len(s) * size * CHAR_W


def chip(x, y, label, t, size=12, delay=None):
    w = width_of(label, size) + 20
    style = f' class="rise" style="animation-delay:{delay}s"' if delay is not None else ""
    return (
        f'<g{style}><rect x="{x}" y="{y}" width="{w:.1f}" height="24" rx="12" '
        f'fill="{t["chip"]}" stroke="{t["border"]}"/>'
        f'<text x="{x + w/2:.1f}" y="{y + 16.2}" font-size="{size}" text-anchor="middle" class="t">{escape(label)}</text></g>'
    ), w


# ------------------------------------------------------------------ cards ---
def hero(t):
    W, H = 840, 376
    b = [frame(W, H, t, "ritvik@github: ~")]

    # monogram
    px, gap = 13, 3
    ox, oy = 40, 112
    for r, row in enumerate(MONOGRAM):
        for c, ch in enumerate(row):
            if ch == "1":
                d = 0.15 + (c * 0.04) + (r * 0.02)
                fill = t["accent"] if c < 6 else t["text"]
                b.append(
                    f'<rect x="{ox + c*(px+gap)}" y="{oy + r*(px+gap)}" width="{px}" height="{px}" '
                    f'rx="2.5" fill="{fill}" class="rise" style="animation-delay:{d:.2f}s"/>'
                )
    b.append(text(ox, oy + 7 * (px + gap) + 26, "ritvikreddygangula", 11, "m"))

    # identity
    x = 290
    b.append(text(x, 82, "$", 14, "a") + text(x + 16, 82, "whoami", 14, "m"))
    b.append(text(x, 116, NAME, 26, "t sans", weight=700, delay=0.2))
    b.append(text(x, 141, ROLE, 13.5, "m", delay=0.3))
    b.append(f'<line x1="{x}" y1="160" x2="{W-40}" y2="160" stroke="{t["border"]}" stroke-dasharray="3 4"/>')
    for i, (k, v) in enumerate(FACTS):
        y = 188 + i * 24
        d = 0.45 + i * 0.12
        b.append(text(x, y, k, 13.5, "a2", delay=d))
        b.append(text(x + 80, y, v, 13.5, "t", delay=d))

    # tagline
    ty = H - 34
    b.append(f'<line x1="0" y1="{ty-30}" x2="{W}" y2="{ty-30}" stroke="{t["border"]}"/>')
    b.append(text(40, ty, "›", 15, "a", weight=700) + text(60, ty, TAGLINE, 14, "t", delay=1.1))
    cx = 60 + width_of(TAGLINE, 14) + 6
    b.append(f'<rect x="{cx:.1f}" y="{ty-13}" width="9" height="17" fill="{t["accent"]}" class="blink"/>')
    return svg(W, H, "\n".join(b), t)


def divider(t, num, label, note):
    W, H = 840, 52
    b = [
        text(0, 32, num, 13, "a", weight=700),
        text(28, 32, "/", 13, "m"),
        text(44, 32, label, 17, "t sans", weight=700),
    ]
    lx = 44 + len(label) * 10 + 18
    nx = W - width_of(note, 12)
    b.append(f'<line x1="{lx}" y1="27" x2="{nx - 16:.0f}" y2="27" stroke="{t["border"]}"/>')
    b.append(text(W, 31, note, 12, "m", anchor="end"))
    return svg(W, H, "\n".join(b), t)


def experience(t):
    W, H = 840, 268
    b = [frame(W, H, t)]
    b.append(text(32, 48, "GCM Grosvenor", 21, "t sans", weight=700))
    b.append(text(32 + 13 * 12.2 + 14, 48, "software engineering intern", 13.5, "m"))
    b.append(text(W - 32, 48, "● shipped", 12, "ok", anchor="end"))
    b.append(text(32, 76, "an LLM-powered insights feature that reads client reports so analysts don't have to.", 13, "m"))

    tiles = [
        ("560 hrs", "team effort saved / quarter"),
        ("500+", "portfolios synthesized"),
        ("1.5s", "median retrieval time"),
    ]
    tw = (W - 64 - 2 * 16) / 3
    for i, (big, small) in enumerate(tiles):
        x = 32 + i * (tw + 16)
        d = 0.2 + i * 0.15
        b.append(
            f'<g class="rise" style="animation-delay:{d}s">'
            f'<rect x="{x:.1f}" y="98" width="{tw:.1f}" height="98" rx="10" fill="{t["bg"]}" stroke="{t["border"]}"/>'
            f'<text x="{x+20:.1f}" y="148" font-size="34" font-weight="700" class="a sans">{escape(big)}</text>'
            f'<text x="{x+20:.1f}" y="176" font-size="12.5" class="m">{escape(small)}</text></g>'
        )
    x = 32
    for i, c in enumerate(["azure openai", "gpt-4o", "azure ai search", "rag", "c# / .net"]):
        s, w = chip(x, 216, c, t, delay=0.7 + i * 0.06)
        b.append(s)
        x += w + 8
    return svg(W, H, "\n".join(b), t)


def project_forge(t):
    W, H = 410, 330
    css = f"""
    .hb {{ stroke-dasharray: 4 6; animation: flow 1.2s linear infinite; }}
    @keyframes flow {{ to {{ stroke-dashoffset: -20; }} }}
    .ring {{ transform-origin: 205px 134px; animation: pulse 1.2s ease-out infinite; }}
    @keyframes pulse {{ from {{ opacity: .8; transform: scale(1); }} to {{ opacity: 0; transform: scale(2.1); }} }}
    """
    b = [frame(W, H, t)]
    b.append(text(24, 40, "forge", 20, "t sans", weight=700))
    b.append(text(W - 24, 40, "go", 12, "a2", anchor="end"))
    b.append(text(24, 62, "distributed job orchestrator", 12.5, "m"))

    import math
    cx, cy = 205, 134
    nodes = [(cx, cy), (cx - 92, cy - 34), (cx + 92, cy - 34), (cx - 92, cy + 34), (cx + 92, cy + 34)]
    lx, ly = nodes[0]
    for (nx, ny) in nodes[1:]:
        b.append(f'<line x1="{lx:.1f}" y1="{ly:.1f}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="{t["accent"]}" stroke-width="1.5" class="hb"/>')
    for (nx, ny) in nodes[1:]:
        b.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="11" fill="{t["bg"]}" stroke="{t["muted"]}" stroke-width="1.5"/>')
        b.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="3" fill="{t["muted"]}"/>')
    b.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="11" fill="none" stroke="{t["accent"]}" class="ring"/>')
    b.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="13" fill="{t["accent"]}"/>')
    b.append(f'<text x="{lx:.1f}" y="{ly+4.5:.1f}" font-size="12" font-weight="700" text-anchor="middle" fill="{t["bg"]}">L</text>')
    b.append(text(cx, 204, "raft leader election · kafka event log", 11, "m", anchor="middle"))

    stats = [("15/15", "jobs recovered"), ("<500ms", "leader failover"), ("0", "data lost")]
    for i, (big, small) in enumerate(stats):
        x = 24 + i * 124
        b.append(text(x, 254, big, 20, "t sans", weight=700, delay=0.3 + i * 0.12))
        b.append(text(x, 274, small, 11, "m", delay=0.3 + i * 0.12))
    b.append(text(24, 308, "chaos-tested across 5 induced failures", 11, "a"))
    return svg(W, H, "\n".join(b), t, css)


def project_deltaledger(t):
    W, H = 410, 330
    css = f"""
    .pkt {{ offset-path: path('M 58 142 L 352 142'); animation: travel 2.6s ease-in-out infinite; }}
    @keyframes travel {{ from {{ offset-distance: 0%; }} to {{ offset-distance: 100%; }} }}
    """
    b = [frame(W, H, t)]
    b.append(text(24, 40, "deltaledger-mcp", 20, "t sans", weight=700))
    b.append(text(W - 24, 40, "python", 12, "a2", anchor="end"))
    b.append(text(24, 62, "RAG over SEC filings, served over MCP", 12.5, "m"))

    y = 142
    b.append(f'<line x1="58" y1="{y}" x2="352" y2="{y}" stroke="{t["border"]}" stroke-width="1.5"/>')

    def box(x, w, label, sub=None, hl=False, yy=y, h=34):
        stroke = t["accent"] if hl else t["border"]
        s = f'<rect x="{x}" y="{yy-h/2}" width="{w}" height="{h}" rx="7" fill="{t["bg"]}" stroke="{stroke}"/>'
        s += f'<text x="{x+w/2}" y="{yy+4}" font-size="11" text-anchor="middle" class="t">{escape(label)}</text>'
        if sub:
            s += f'<text x="{x+w/2}" y="{yy+h/2+15}" font-size="10" text-anchor="middle" class="m">{escape(sub)}</text>'
        return s

    b.append(f'<circle r="4" fill="{t["accent"]}" class="pkt"/>')
    b.append(box(24, 66, "edgar", "10-K / 10-Q"))
    b.append(box(108, 54, "rag", "retrieve"))
    # agent trio
    b.append(f'<rect x="180" y="{y-56}" width="104" height="112" rx="9" fill="{t["panel"]}" stroke="{t["accent"]}" stroke-dasharray="3 3"/>')
    b.append(f'<text x="232" y="{y-63}" font-size="10" text-anchor="middle" class="a">langgraph</text>')
    for i, a in enumerate(["aligner", "classifier", "verifier"]):
        b.append(box(190, 84, a, yy=y - 32 + i * 32, h=24, hl=(a == "verifier")))
    b.append(box(302, 84, "mcp", "+ rest api"))

    stats = [("3", "langgraph agents"), ("CI", "golden eval gate"), ("λ", "lambda + sfn")]
    for i, (big, small) in enumerate(stats):
        x = 24 + i * 124
        b.append(text(x, 254, big, 20, "t sans", weight=700, delay=0.3 + i * 0.12))
        b.append(text(x, 274, small, 11, "m", delay=0.3 + i * 0.12))
    b.append(text(24, 308, "every answer is checked before it ships", 11, "a"))
    return svg(W, H, "\n".join(b), t, css)


def toolbox(t):
    W = 840
    row_h = 40
    H = 36 + row_h * len(TOOLBOX) + 12
    b = [frame(W, H, t)]
    for r, (label, items) in enumerate(TOOLBOX):
        y = 30 + r * row_h
        b.append(text(32, y + 16.5, label, 12.5, "a2"))
        x = 150
        for i, it in enumerate(items):
            s, w = chip(x, y, it, t, delay=0.1 + r * 0.08 + i * 0.03)
            b.append(s)
            x += w + 8
    return svg(W, H, "\n".join(b), t)


def link_pill(t, key, val):
    size = 13
    w = int(width_of(f"{key}: {val}", size) + 40)
    H = 36
    b = [
        f'<rect x=".5" y=".5" width="{w-1}" height="{H-1}" rx="18" fill="{t["panel"]}" stroke="{t["border"]}"/>',
        f'<circle cx="18" cy="18" r="4" fill="{t["accent"]}"/>',
        f'<text x="30" y="22.5" font-size="{size}"><tspan class="a2">{escape(key)}:</tspan><tspan class="t"> {escape(val)}</tspan></text>',
    ]
    return svg(w, H, "\n".join(b), t)


def footer(t):
    W, H = 840, 64
    line = "thanks for scrolling this far. if any of this sounds fun, say hi."
    b = [
        text(0, 36, "$", 14, "a"),
        text(18, 36, "exit", 14, "m"),
        text(70, 36, "# " + line, 13, "m"),
    ]
    cx = 70 + width_of("# " + line, 13) + 6
    b.append(f'<rect x="{cx:.1f}" y="24" width="8" height="15" fill="{t["accent"]}" class="blink"/>')
    return svg(W, H, "\n".join(b), t)


# ------------------------------------------------------------------- main ---
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, t in THEMES.items():
        cards = {
            "hero": hero(t),
            "div-experience": divider(t, "01", "experience", "where i've shipped"),
            "div-building": divider(t, "02", "building", "what i'm working on right now"),
            "div-toolbox": divider(t, "03", "toolbox", "what i reach for"),
            "div-contact": divider(t, "04", "contact", "come say hi"),
            "experience": experience(t),
            "project-forge": project_forge(t),
            "project-deltaledger": project_deltaledger(t),
            "toolbox": toolbox(t),
            "footer": footer(t),
        }
        for key, val in LINKS:
            cards[f"link-{key}"] = link_pill(t, key, val)
        for card, content in cards.items():
            (OUT / f"{card}-{name}.svg").write_text(content, encoding="utf-8")
    print(f"wrote {len(list(OUT.glob('*.svg')))} files to {OUT}")


if __name__ == "__main__":
    main()
