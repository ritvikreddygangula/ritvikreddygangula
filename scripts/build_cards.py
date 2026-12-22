#!/usr/bin/env python3
"""Generates the SVG cards used in the profile README.

The profile is one "now building" card, styled like a music player: the projects are
the tracks and the player cycles through them. On its right floats a pixel rubber duck
(the rubber-duck-debugging kind) whose mood follows your commits, and who says so.

Moods, measured only against your own last year, never against anyone else:
    sleeping   no commits for four days or more     eyes shut, z's, slow bob
    floating   no commits for two or three days     drifts back and forth
    curious    a light day                          head tilt, a question mark
    focused    an ordinary day (at least median)    squints, paddles along
    thrilled   one of your biggest days (top 10%)   hops and splashes

Every SVG is written twice, once per theme:
    assets/cards/<name>-dark.svg
    assets/cards/<name>-light.svg

    python3 scripts/build_cards.py                  inside the GitHub Action (reads GITHUB_TOKEN)
    python3 scripts/build_cards.py --mood thrilled  anywhere else: try a mood with sample numbers
"""
import argparse
import datetime as dt
import json
import os
import statistics
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets" / "cards"

# ----------------------------------------------------------------- themes ---
THEMES = {
    "dark": dict(
        panel="#11161d", border="#2a313b", text="#e6edf3", muted="#8b949e",
        faint="#262d36", accent="#ff9b54", accent2="#79c0ff", live="#7ee787",
        art1="#ffb27a", art2="#c2410c", pixel="#fff7ed", glow="#ff9b54",
        duck="#ffd166", duck2="#e0a93b", beak="#ff9b54", eye="#11161d",
        bubble="#1b222c", water="#79c0ff",
    ),
    "light": dict(
        panel="#ffffff", border="#d0d7de", text="#1f2328", muted="#59636e",
        faint="#e6eaef", accent="#c2410c", accent2="#0969da", live="#1a7f37",
        art1="#fb923c", art2="#9a3412", pixel="#fff7ed", glow="#fb923c",
        duck="#ffcf4d", duck2="#d99a1e", beak="#ea6a1f", eye="#1f2328",
        bubble="#f6f8fa", water="#0969da",
    ),
}

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'JetBrains Mono', 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
CHAR_W = 0.6  # monospace glyph width as a fraction of font size

# ---------------------------------------------------------------- content ---
USER = "ritvikreddygangula"
ROLE = "side projects, on repeat"
ARTIST = "by ritvik reddy gangula"

# The "tracks". Each plays for TRACK_SECONDS, then the next one starts.
TRACKS = [
    dict(
        title="stencil",
        lang="typescript",
        desc="turns any website into a tool. no AI per run.",
        stats=[("250/250", "right answers"), ("~2s", "per run"), ("0", "tokens")],
    ),
    dict(
        title="veto",
        lang="python",
        desc="a firewall for AI agents' tool calls.",
        stats=[("14µs", "per check"), ("488/488", "judged right"), ("1.5k/s", "p99 4.4ms")],
    ),
]
TRACK_SECONDS = 7

FOOTER = [
    ("now", "swe intern @ clipboard health", "yc w17 · prev. gcm grosvenor"),
    ("studying", "cs @ arizona state '27", "4.0 gpa · dean's list ×6 · aws cert"),
    ("stack", "go · python · c# / .net", "aws · azure · kafka · langgraph · mcp"),
]

LINKS = ["linkedin", "portfolio", "email", "stencil", "veto demo"]

# What the duck says. {n} is the count, {day} is "today" or "yesterday", {quiet} is days since the last commit.
# The line is picked by the date, so it changes from day to day.
SAYS = {
    "sleeping": ["zzz... {quiet} days off. good.", "napping till your next push.", "{quiet} quiet days. rest up."],
    "floating": ["{quiet} quiet days. just floating.", "no commits yet. i'll wait here.", "bath's warm whenever you are."],
    "curious": ["{n} {day}. what's cooking?", "{n} commit{s} {day}. tell me more.", "{n} {day}. go on, i'm listening."],
    "focused": ["{n} {day}. steady work.", "{n} commits {day}. in the zone.", "{n} {day}. talk me through it."],
    "thrilled": ["{n} {day}?! quack quack!", "{n} commits {day}. big day!", "{n} {day}! making waves."],
}

# Pixel monogram for the cover art, 6 x 7 per letter
MONOGRAM = [
    "111110 011111",
    "110011 110000",
    "110011 110000",
    "111110 110111",
    "110110 110011",
    "110011 110011",
    "110011 011111",
]

# The duck, facing left. Y body, y shade, O beak. Eyes are drawn on top, per mood.
DUCK = [
    "....YYYY........",
    "...YYYYYY.......",
    "..YYYYYYYY......",
    "..YYYYYYYY......",
    "OOOYYYYYYY.....Y",
    "OOOYYYYYYY....YY",
    "...YYYYYYYY..YYY",
    "..YYYYYYYYYYYYYY",
    ".YYYYYYyyyyyYYYY",
    ".YYYYYYYyyyyYYYy",
    ".yYYYYYYYYYYYYy.",
    "..yyYYYYYYYYyy..",
    "....yyyyyyyy....",
]
EYE = (4, 3)  # column, row


# ------------------------------------------------------------------- data ---
def from_api(user, token):
    """The last year of contribution counts, from GitHub's GraphQL API."""
    query = ("query($login:String!){user(login:$login){contributionsCollection{contributionCalendar"
             "{weeks{contributionDays{date contributionCount}}}}}}")
    body = json.dumps({"query": query, "variables": {"login": user}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": "bearer " + token, "User-Agent": "profile-duck"})
    weeks = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"][
        "contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def sample(mood):
    """Made-up numbers that land on the given mood, for trying it out locally."""
    today = dt.date.today()
    days = {str(today - dt.timedelta(days=i)): (i * 7) % 5 for i in range(1, 365)}
    days[str(today)] = {"sleeping": 0, "floating": 0, "curious": 1, "focused": 3, "thrilled": 14}[mood]
    quiet = {"sleeping": 5, "floating": 2}.get(mood, 0)
    for i in range(quiet):
        days[str(today - dt.timedelta(days=i))] = 0
    return days


def read(days):
    """Works out the mood, the line the duck says, and the numbers under it."""
    order = sorted(days)
    counts = [days[d] for d in order]
    today, yesterday = counts[-1], counts[-2]
    quiet = 0
    for c in reversed(counts):
        if c:
            break
        quiet += 1
    n, day = (today, "today") if today else (yesterday, "yesterday")
    active = sorted(c for c in counts[:-1] if c) or [1]
    median = statistics.median(active)
    top = active[int(len(active) * 0.9)] if len(active) > 1 else active[0]
    if quiet >= 4:
        mood = "sleeping"
    elif quiet >= 2:
        mood = "floating"
    elif n >= max(top, 5):
        mood = "thrilled"
    elif n >= median:
        mood = "focused"
    else:
        mood = "curious"
    pick = SAYS[mood][dt.date.fromisoformat(order[-1]).toordinal() % len(SAYS[mood])]
    line = pick.format(n=n, day=day, quiet=quiet, s="" if n == 1 else "s")
    week = sum(counts[-7:])
    return dict(mood=mood, line=line, today=today, week=week)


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


def wrap(s, limit):
    """One line if it fits, otherwise two lines split as evenly as the words allow."""
    if len(s) <= limit:
        return [s]
    words = s.split()
    best = min(range(1, len(words)), key=lambda i: max(len(" ".join(words[:i])), len(" ".join(words[i:]))))
    return [" ".join(words[:best]), " ".join(words[best:])]


# ------------------------------------------------------------------- duck ---
DUCK_CSS = """
.bob { animation: bob 2.6s ease-in-out infinite; }
@keyframes bob { 50% { transform: translateY(3px) rotate(-1.5deg); } }
.sleeping .bob { animation-duration: 4.5s; }
.floating .bob { animation: drift 6s ease-in-out infinite; }
@keyframes drift { 0%, 100% { transform: translateX(-10px); } 50% { transform: translateX(10px) translateY(2px); } }
.curious .bob { animation: tilt 3.2s ease-in-out infinite; }
@keyframes tilt { 0%, 100% { transform: rotate(0); } 40%, 60% { transform: rotate(-9deg); } }
.focused .bob { animation-duration: 1.4s; }
.thrilled .bob { animation: hop .9s cubic-bezier(.3, 0, .4, 1) infinite; }
@keyframes hop { 0%, 100% { transform: translateY(0); } 45% { transform: translateY(-16px) rotate(-4deg); } }
.drop { animation: drop .9s ease-out infinite; opacity: 0; }
@keyframes drop { 0% { opacity: 0; transform: translate(0, 0); } 20% { opacity: 1; } 100% { opacity: 0; transform: translate(var(--dx), -14px); } }
.z { animation: z 3s ease-in infinite; opacity: 0; }
@keyframes z { 0% { opacity: 0; transform: translate(0, 0); } 30% { opacity: 1; } 100% { opacity: 0; transform: translate(10px, -22px); } }
.q { animation: q 3.2s ease-in-out infinite; }
@keyframes q { 0%, 30%, 70%, 100% { opacity: 0; } 40%, 60% { opacity: 1; } }
.ripple { animation: ripple 2.4s linear infinite; }
@keyframes ripple { to { transform: translateX(-16px); } }
.blink { transform-box: fill-box; transform-origin: center; animation: blink 4s infinite; }
@keyframes blink { 0%, 46%, 50%, 100% { transform: scaleY(1); } 48% { transform: scaleY(.1); } }
.say { transform-box: fill-box; transform-origin: bottom; animation: say .5s cubic-bezier(.3, 1.6, .5, 1) 1s backwards; }
@keyframes say { from { opacity: 0; transform: scale(.6); } }
"""


def duck(t, state, cx, top):
    """The duck, its bubble and its numbers, centred on cx."""
    mood = state["mood"]
    px = 6
    gw = len(DUCK[0]) * px
    gh = len(DUCK) * px
    ox, oy = cx - gw / 2, top + 64
    fills = {"Y": t["duck"], "y": t["duck2"], "O": t["beak"], "W": "#ffffff"}
    cells = "".join(
        f'<rect x="{ox + c*px:.0f}" y="{oy + r*px:.0f}" width="{px}" height="{px}" fill="{fills[ch]}"/>'
        for r, row in enumerate(DUCK) for c, ch in enumerate(row) if ch in fills
    )
    ex, ey = ox + EYE[0] * px, oy + EYE[1] * px
    if mood == "sleeping":
        eye = f'<rect x="{ex-1:.0f}" y="{ey+3:.0f}" width="{px+2}" height="2" fill="{t["eye"]}"/>'
    elif mood == "thrilled":
        eye = (f'<path d="M {ex-1:.0f} {ey+5:.0f} l 4 -4 l 4 4" stroke="{t["eye"]}" stroke-width="2" '
               f'fill="none" stroke-linecap="square"/>')
    elif mood == "focused":
        eye = f'<rect x="{ex:.0f}" y="{ey+2:.0f}" width="{px}" height="3" fill="{t["eye"]}"/>'
    else:
        eye = (f'<g class="blink"><rect x="{ex:.0f}" y="{ey:.0f}" width="{px}" height="{px}" fill="{t["eye"]}"/>'
               f'<rect x="{ex+1:.0f}" y="{ey+1:.0f}" width="2" height="2" fill="#ffffff"/></g>')

    extra = ""
    if mood == "sleeping":
        extra = "".join(
            f'<text x="{ox + 10*px + i*8:.0f}" y="{oy + 8 - i*7:.0f}" font-size="{11 + i*3}" font-weight="700" '
            f'class="m z" style="animation-delay:{i}s">z</text>' for i in range(3))
    elif mood == "curious":
        extra = f'<text x="{ox + gw - 10:.0f}" y="{oy + 2:.0f}" font-size="18" font-weight="700" class="a2 q">?</text>'
    elif mood == "thrilled":
        extra = "".join(
            f'<rect x="{cx + dx:.0f}" y="{oy + gh - 2:.0f}" width="4" height="4" fill="{t["water"]}" class="drop" '
            f'style="--dx:{dx/2:.0f}px;animation-delay:{d}s"/>'
            for dx, d in [(-40, 0), (-26, .3), (30, .15), (44, .45)])

    # water: two rows of little waves that roll past under him
    wy = oy + gh - 8
    wave = " ".join(f"q 4 -3 8 0" for _ in range(22))
    water = (f'<g opacity=".55"><path d="M {cx-80} {wy} {wave}" stroke="{t["water"]}" stroke-width="1.5" class="ripple"/></g>'
             f'<g opacity=".3"><path d="M {cx-88} {wy+7} {wave}" stroke="{t["water"]}" stroke-width="1.5" class="ripple" '
             f'style="animation-duration:3.4s"/></g>')
    clip = f'<clipPath id="pond"><rect x="{cx-76}" y="{wy-6}" width="152" height="20"/></clipPath>'

    # speech bubble
    lines = wrap(state["line"], 25)
    bw = max(len(l) for l in lines) * 11 * CHAR_W + 22
    bh = 12 + 15 * len(lines)
    bx, by = cx - bw / 2, top
    tail = f'M {cx+6} {by+bh-1} l 8 9 l 2 -9'
    bubble = (f'<g class="say"><rect x="{bx:.1f}" y="{by}" width="{bw:.1f}" height="{bh}" rx="10" fill="{t["bubble"]}" stroke="{t["border"]}"/>'
              f'<path d="{tail}" fill="{t["bubble"]}" stroke="{t["border"]}" stroke-linejoin="round"/>'
              f'<rect x="{cx+5}" y="{by+bh-3}" width="12" height="3" fill="{t["bubble"]}"/>'
              + "".join(f'<text x="{cx}" y="{by + 19 + i*15}" font-size="11" text-anchor="middle" class="t">{escape(l)}</text>'
                        for i, l in enumerate(lines)) + "</g>")

    numbers = text(cx, wy + 32, f"{state['today']} today · {state['week']} this week", 10.5, "m", anchor="middle")
    return clip, (f'<g class="{mood}">{bubble}<g clip-path="url(#pond)">{water}</g>'
                  f'<g class="bob" style="transform-box:fill-box;transform-origin:center bottom"><g shape-rendering="crispEdges">{cells}</g>{eye}</g>{extra}{numbers}</g>')


# ------------------------------------------------------------------- card ---
def now_card(t, state):
    W, H = 830, 330
    n = len(TRACKS)
    cycle = TRACK_SECONDS * n
    share = 100 / n
    x0, x1 = 236, 586          # the track column
    dx = (x1 + 30 + W - 32) / 2  # the duck's column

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
    @keyframes head {{ from {{ transform: translateX(0); }} to {{ transform: translateX({x1 - x0}px); }} }}
    .bar {{ transform-box: fill-box; transform-origin: bottom; animation: eq 1s ease-in-out infinite alternate; }}
    @keyframes eq {{ from {{ transform: scaleY(.25); }} to {{ transform: scaleY(1); }} }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulse 1.6s ease-out infinite; }}
    @keyframes pulse {{ from {{ transform: scale(1); opacity: .7; }} to {{ transform: scale(3); opacity: 0; }} }}
    {DUCK_CSS}
    """
    pond, duck_svg = duck(t, state, dx, 50)
    defs = (
        f'<linearGradient id="art" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{t["art1"]}"/><stop offset="1" stop-color="{t["art2"]}"/></linearGradient>'
        f'<radialGradient id="glow" cx="0.18" cy="0.35" r="0.55">'
        f'<stop offset="0" stop-color="{t["glow"]}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="artclip"><rect x="32" y="56" width="176" height="176" rx="14"/></clipPath>' + pond
    )

    b = [
        f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}"/>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="url(#glow)"/>',
    ]

    # header
    b.append(f'<circle cx="38" cy="31" r="4" fill="{t["live"]}" class="pulse"/>')
    b.append(f'<circle cx="38" cy="31" r="4" fill="{t["live"]}"/>')
    b.append(text(52, 35, "NOW BUILDING", 11, "m cap", weight=700))
    b.append(text(W - 32, 35, ROLE, 11.5, "m", anchor="end"))

    # cover art: gradient tile, pixel monogram, equalizer
    b.append(f'<rect x="32" y="56" width="176" height="176" rx="14" fill="url(#art)"/>')
    px, gap = 9, 2
    mw = len(MONOGRAM[0]) * (px + gap) - gap
    ox, oy = 32 + (176 - mw) / 2, 82
    for r, row in enumerate(MONOGRAM):
        for c, ch in enumerate(row):
            if ch == "1":
                op = "1" if c < 6 else ".72"
                b.append(f'<rect x="{ox + c*(px+gap):.1f}" y="{oy + r*(px+gap)}" width="{px}" height="{px}" '
                         f'rx="1.5" fill="{t["pixel"]}" opacity="{op}"/>')
    eq = '<g clip-path="url(#artclip)">'
    for i, hgt in enumerate([22, 34, 16, 28, 38, 20, 30, 14, 26, 36, 18, 24]):
        dur = 0.55 + (i * 0.37) % 0.6
        eq += (f'<rect x="{46 + i*12.6:.1f}" y="{218 - hgt}" width="7" height="{hgt}" rx="2" fill="{t["pixel"]}" '
               f'opacity=".55" class="bar" style="animation-duration:{dur:.2f}s;animation-delay:-{i*0.13:.2f}s"/>')
    b.append(eq + "</g>")

    # tracks
    for i, tr in enumerate(TRACKS):
        cls = "track first" if i == 0 else "track"
        g = [f'<g class="{cls}" style="animation-delay:{i * TRACK_SECONDS}s">']
        g.append(text(x0, 92, tr["title"], 32, "t sans", weight=800))
        lx = x0 + len(tr["title"]) * 17.5 + 14
        lw = width_of(tr["lang"], 11) + 16
        g.append(f'<rect x="{lx}" y="72" width="{lw:.1f}" height="22" rx="11" fill="none" stroke="{t["border"]}"/>'
                 f'<text x="{lx + lw/2:.1f}" y="87" font-size="11" text-anchor="middle" class="a2">{escape(tr["lang"])}</text>')
        g.append(text(x1, 87, f"{i+1:02d}/{n:02d}", 11, "m", anchor="end"))
        g.append(text(x0, 142, tr["desc"], 12, "m"))
        colw = (x1 - x0) / 3
        for j, (big, small) in enumerate(tr["stats"]):
            g.append(text(x0 + j * colw, 172, big, 17, "a sans", weight=700))
            g.append(text(x0 + j * colw, 188, small, 10.5, "m"))
        g.append("</g>")
        b.append("".join(g))
    b.append(text(x0, 118, ARTIST, 13, "m"))

    # progress bar and controls
    y = 206
    b.append(f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="4" rx="2" fill="{t["faint"]}"/>')
    b.append(f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="4" rx="2" fill="{t["accent"]}" class="fill"/>')
    b.append(f'<circle cx="{x0}" cy="{y+2}" r="6" fill="{t["text"]}" class="head"/>')
    cx, cy = (x0 + x1) / 2, 232
    m = t["muted"]
    b.append(
        f'<path d="M {cx-40} {cy-5} v 10 M {cx-29} {cy-5} l -9 5 l 9 5 z" stroke="{m}" stroke-width="1.5" fill="{m}" stroke-linejoin="round"/>'
        f'<circle cx="{cx}" cy="{cy}" r="12" fill="{t["text"]}"/>'
        f'<rect x="{cx-4}" y="{cy-5}" width="3" height="10" rx="1" fill="{t["panel"]}"/>'
        f'<rect x="{cx+1}" y="{cy-5}" width="3" height="10" rx="1" fill="{t["panel"]}"/>'
        f'<path d="M {cx+40} {cy-5} v 10 M {cx+29} {cy-5} l 9 5 l -9 5 z" stroke="{m}" stroke-width="1.5" fill="{m}" stroke-linejoin="round"/>'
    )
    b.append(text(x0, cy + 4, "shipping", 11, "m"))
    b.append(text(x1, cy + 4, "on repeat", 11, "m", anchor="end"))

    # the duck's corner, set off by a dashed line
    b.append(f'<line x1="{x1 + 16}" y1="58" x2="{x1 + 16}" y2="240" stroke="{t["border"]}" stroke-dasharray="3 4"/>')
    b.append(duck_svg)

    # footer
    b.append(f'<line x1="32" y1="262" x2="{W-32}" y2="262" stroke="{t["border"]}"/>')
    colw = (W - 64) / 3
    for i, (label, line1, line2) in enumerate(FOOTER):
        fx = 32 + i * colw
        b.append(text(fx, 282, label.upper(), 9.5, "a2 cap", weight=700))
        b.append(text(fx, 299, line1, 12, "t"))
        b.append(text(fx, 314, line2, 10.5, "m"))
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
    p = argparse.ArgumentParser(description="Draw the profile cards.")
    p.add_argument("--mood", choices=list(SAYS), help="try out a mood with sample numbers")
    p.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER") or USER)
    a = p.parse_args()
    if a.mood:
        days = sample(a.mood)
    elif os.environ.get("GITHUB_TOKEN"):
        days = from_api(a.user, os.environ["GITHUB_TOKEN"])
    else:
        sys.exit("no GITHUB_TOKEN: run this in the GitHub Action, or try a look with --mood focused")
    if len(days) < 300:
        sys.exit(f"only {len(days)} days of contributions came back; leaving the cards as they are")
    state = read(days)

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    for name, t in THEMES.items():
        cards = {"now": now_card(t, state)}
        for label in LINKS:
            cards["link-" + label.replace(" ", "-")] = link_pill(t, label)
        for card, content in cards.items():
            (OUT / f"{card}-{name}.svg").write_text(content, encoding="utf-8")
    print(f"duck is {state['mood']}: \"{state['line']}\" ({state['today']} today, {state['week']} this week)")


if __name__ == "__main__":
    main()
