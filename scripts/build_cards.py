#!/usr/bin/env python3
"""Generates the SVG cards used in the profile README.

The profile is one "now building" card, styled like a music player: the projects are
the tracks and the player cycles through them. On its right stands a little pixel samurai
whose mood follows your commits, and who says so.

Moods, measured only against your own last year, never against anyone else:
    resting     no commits for four days or more     eyes shut, z's, slow breathing
    meditating  no commits for two or three days     eyes shut, hovers in place
    curious     a light day                          head tilt, a question mark
    focused     an ordinary day (at least median)    patrols back and forth
    thrilled    one of your biggest days (top 10%)   leaps, draws, slashes; petals fall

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
        hair="#3d4555", band="#ff5f57", skin="#ffd8b4", blush="#ff9fb0", eye="#11161d",
        robe="#5b6ee8", robe2="#4255c4", collar="#f5f7fa", obi="#f2b134", hakama="#8b949e",
        tabi="#e6edf3", hilt="#a0303a", sheath="#6b4a3a", blade="#e6edf3", petal="#ffa8c5",
        bubble="#1b222c",
    ),
    "light": dict(
        panel="#ffffff", border="#d0d7de", text="#1f2328", muted="#59636e",
        faint="#e6eaef", accent="#c2410c", accent2="#0969da", live="#1a7f37",
        art1="#fb923c", art2="#9a3412", pixel="#fff7ed", glow="#fb923c",
        hair="#2b2f36", band="#d1242f", skin="#f6c89f", blush="#ff8fab", eye="#1f2328",
        robe="#3e54d3", robe2="#2c3fa8", collar="#ffffff", obi="#e09b1a", hakama="#6e7781",
        tabi="#d0d7de", hilt="#8c1d25", sheath="#5a3a2a", blade="#8c959f", petal="#f472a6",
        bubble="#f6f8fa",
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

# What the samurai says. {n} is the count, {day} is "today" or "yesterday", {quiet} is days since the last commit.
# The line is picked by the date, so it changes from day to day.
SAYS = {
    "resting": ["{quiet} days off. blade sheathed.", "zzz... wake me for a push.", "{quiet} quiet days. even ronin nap."],
    "meditating": ["{quiet} days still. breathing.", "no commits yet. patience.", "a calm mind ships cleaner."],
    "curious": ["{n} {day}. what are we forging?", "{n} commit{s} {day}. hmm, go on.", "{n} {day}. show me the code."],
    "focused": ["{n} {day}. steady blade.", "{n} commits {day}. on patrol.", "{n} {day}. clean cuts only."],
    "thrilled": ["{n} {day}! the dojo trembles.", "{n} commits {day}. legendary.", "{n} {day}! not one wasted cut."],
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

# The samurai, 16 x 17. k topknot, K hair, R headband (r its tails), S skin, I robe, i shade,
# W collar, O obi, H hakama, F tabi socks. Eyes are drawn on top, per mood.
SAMURAI = [
    "......kkk.......",
    "....KKKKKKKK....",
    "...KKKKKKKKKK...",
    "...RRRRRRRRRRr..",
    "...KSSSSSSSSKrr.",
    "...SSSSSSSSSS..r",
    "...SSSSSSSSSS...",
    "....SSSSSSSS....",
    "...IIWWWWWWII...",
    "..IIIIWWWWIIII..",
    "..iIIIIWWIIIIi..",
    ".SiIIIIIIIIIIiS.",
    "...OOOOOOOOOO...",
    "...HHHHHHHHHH...",
    "...HHHHHHHHHH...",
    "...HHHH..HHHH...",
    "...FFF....FFF...",
]
# Walking: legs apart, then together.
STEP_A = {15: "..HHHH....HHHH..", 16: "..FFF......FFF.."}
STEP_B = {15: "....HHHHHHHH....", 16: "....FFF..FFF...."}
EYES = [(5, 5), (10, 5)]  # column, row
BLUSH = [(4, 6), (11, 6)]
# The sheathed katana at his hip: hilt out front, scabbard tip behind.
SHEATHED = {(13, 12): "G", (14, 12): "T", (15, 11): "T", (2, 13): "C", (1, 14): "C", (0, 15): "C"}


# ------------------------------------------------------------------- data ---
def from_api(user, token):
    """The last year of contribution counts, from GitHub's GraphQL API."""
    query = ("query($login:String!){user(login:$login){contributionsCollection{contributionCalendar"
             "{weeks{contributionDays{date contributionCount}}}}}}")
    body = json.dumps({"query": query, "variables": {"login": user}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": "bearer " + token, "User-Agent": "profile-samurai"})
    weeks = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"][
        "contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def sample(mood):
    """Made-up numbers that land on the given mood, for trying it out locally."""
    today = dt.date.today()
    days = {str(today - dt.timedelta(days=i)): (i * 7) % 5 for i in range(1, 365)}
    days[str(today)] = {"resting": 0, "meditating": 0, "curious": 1, "focused": 3, "thrilled": 14}[mood]
    quiet = {"resting": 5, "meditating": 2}.get(mood, 0)
    for i in range(quiet):
        days[str(today - dt.timedelta(days=i))] = 0
    return days


def read(days):
    """Works out the mood, the line the samurai says, and the numbers under it."""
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
        mood = "resting"
    elif quiet >= 2:
        mood = "meditating"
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


# ---------------------------------------------------------------- samurai ---
PET_CSS = """
.pet { transform-box: fill-box; transform-origin: center bottom; animation: breathe 3s ease-in-out infinite; }
@keyframes breathe { 50% { transform: scaleY(1.03); } }
.resting .pet { animation: nod 5s ease-in-out infinite; }
@keyframes nod { 0%, 100% { transform: rotate(0); } 50% { transform: rotate(4deg) scaleY(.98); } }
.meditating .pet { animation: hover 4s ease-in-out infinite; }
@keyframes hover { 50% { transform: translateY(-10px); } }
.meditating .shadow { transform-box: fill-box; transform-origin: center; animation: shrink 4s ease-in-out infinite; }
@keyframes shrink { 50% { transform: scaleX(.6); opacity: .5; } }
.curious .pet { animation: tilt 3.2s ease-in-out infinite; }
@keyframes tilt { 0%, 100% { transform: rotate(0); } 40%, 60% { transform: rotate(-8deg); } }
.focused .pet { animation: patrol 9s linear infinite; }
@keyframes patrol {
  0% { transform: translateX(-46px) scaleX(1); } 46% { transform: translateX(46px) scaleX(1); }
  50% { transform: translateX(46px) scaleX(-1); } 96% { transform: translateX(-46px) scaleX(-1); }
  100% { transform: translateX(-46px) scaleX(1); } }
.focused .shadow { animation: patrol-shadow 9s linear infinite; }
@keyframes patrol-shadow { 0%, 100% { transform: translateX(-46px); } 46%, 50% { transform: translateX(46px); } 96% { transform: translateX(-46px); } }
.fa { animation: fa .5s steps(1) infinite; } .fb { animation: fb .5s steps(1) infinite; }
@keyframes fa { 50% { opacity: 0; } } @keyframes fb { 0% { opacity: 0; } 50% { opacity: 1; } }
.thrilled .pet { animation: leap 1.6s cubic-bezier(.3, 0, .4, 1) infinite; }
@keyframes leap { 0%, 100% { transform: translateY(0) scale(1.06, .94); } 12% { transform: none; } 40% { transform: translateY(-14px); } 70% { transform: none; } }
.sword { transform-box: fill-box; transform-origin: 50% 92%; animation: slash 1.6s cubic-bezier(.6, 0, .2, 1) infinite; }
@keyframes slash { 0%, 30% { transform: rotate(15deg); } 48%, 70% { transform: rotate(110deg); } 100% { transform: rotate(15deg); } }
.arc { animation: arc 1.6s ease-out infinite; opacity: 0; }
@keyframes arc { 0%, 36% { opacity: 0; } 46% { opacity: .9; } 70%, 100% { opacity: 0; } }
.petal { animation: fall var(--d) linear infinite; opacity: 0; }
@keyframes fall { 0% { opacity: 0; transform: translate(0, 0) rotate(0); } 10% { opacity: .95; }
  85% { opacity: .9; } 100% { opacity: 0; transform: translate(var(--dx), 150px) rotate(300deg); } }
.z { animation: z 3s ease-in infinite; opacity: 0; }
@keyframes z { 0% { opacity: 0; transform: translate(0, 0); } 30% { opacity: 1; } 100% { opacity: 0; transform: translate(10px, -22px); } }
.q { animation: q 3.2s ease-in-out infinite; }
@keyframes q { 0%, 30%, 70%, 100% { opacity: 0; } 40%, 60% { opacity: 1; } }
.blink { transform-box: fill-box; transform-origin: center; animation: blink 4s infinite; }
@keyframes blink { 0%, 46%, 50%, 100% { transform: scaleY(1); } 48% { transform: scaleY(.1); } }
.say { transform-box: fill-box; transform-origin: bottom; animation: say .5s cubic-bezier(.3, 1.6, .5, 1) 1s backwards; }
@keyframes say { from { opacity: 0; transform: scale(.6); } }
"""


def pixels(rows, fills, ox, oy, px):
    """Pixel rows as rects, one rect per run of the same colour."""
    out = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            ch = row[c]
            start = c
            while c < len(row) and row[c] == ch:
                c += 1
            if ch in fills:
                out.append(f'<rect x="{ox + start*px:.0f}" y="{oy + r*px:.0f}" width="{(c-start)*px}" height="{px}" fill="{fills[ch]}"/>')
    return "".join(out)


def samurai(t, state, cx, top):
    """The samurai, his bubble and his numbers, centred on cx."""
    mood = state["mood"]
    px = 5
    gw, gh = len(SAMURAI[0]) * px, len(SAMURAI) * px
    ox, oy = cx - gw / 2, top + 62
    fills = {"k": t["hair"], "K": t["hair"], "R": t["band"], "r": t["band"], "S": t["skin"],
             "I": t["robe"], "i": t["robe2"], "W": t["collar"], "O": t["obi"], "H": t["hakama"],
             "F": t["tabi"], "G": t["obi"], "T": t["hilt"], "C": t["sheath"]}

    def frame(step):
        rows = [step.get(r, row) for r, row in enumerate(SAMURAI)]
        return pixels(rows, fills, ox, oy, px)

    body = frame({}) if mood != "focused" else (
        f'<g class="fa">{frame(STEP_A)}</g><g class="fb">{frame(STEP_B)}</g>')

    sword = ""
    if mood != "thrilled":
        grid = [["."] * 16 for _ in range(17)]
        for (c, r), ch in SHEATHED.items():
            grid[r][c] = ch
        sword = pixels(["".join(row) for row in grid], fills, ox, oy, px)
    else:
        hx, hy = ox + 14.5 * px, oy + 11.5 * px  # his right hand
        sword = (f'<path d="M {hx+18} {hy-56} A 58 58 0 0 1 {hx+52} {hy+2}" stroke="{t["blade"]}" stroke-width="3" '
                 f'stroke-linecap="round" class="arc"/>'
                 f'<g class="sword"><rect x="{hx-1.5:.1f}" y="{hy-50:.1f}" width="3" height="42" fill="{t["blade"]}"/>'
                 f'<rect x="{hx-5:.1f}" y="{hy-8:.1f}" width="10" height="3" fill="{t["obi"]}"/>'
                 f'<rect x="{hx-2:.1f}" y="{hy-5:.1f}" width="4" height="9" fill="{t["hilt"]}"/></g>')

    eye_c = t["eye"]
    if mood in ("resting", "meditating"):
        eyes = "".join(f'<rect x="{ox + c*px - 1:.0f}" y="{oy + r*px + 2:.0f}" width="{px + 2}" height="2" fill="{eye_c}"/>'
                       for c, r in EYES)
    elif mood == "thrilled":
        eyes = "".join(f'<path d="M {ox + c*px - 1:.0f} {oy + r*px + 4:.0f} l 3.5 -3.5 l 3.5 3.5" stroke="{eye_c}" '
                       f'stroke-width="2" fill="none" stroke-linecap="square"/>' for c, r in EYES)
    elif mood == "focused":
        eyes = "".join(f'<rect x="{ox + c*px:.0f}" y="{oy + r*px:.0f}" width="{px}" height="{px}" fill="{eye_c}"/>'
                       f'<rect x="{ox + c*px - 1:.0f}" y="{oy + r*px - 3:.0f}" width="{px + 2}" height="2" fill="{eye_c}"/>'
                       for c, r in EYES)
    else:
        eyes = '<g class="blink">' + "".join(
            f'<rect x="{ox + c*px:.0f}" y="{oy + r*px:.0f}" width="{px}" height="{px}" fill="{eye_c}"/>' for c, r in EYES) + "</g>"
    eyes += "".join(f'<rect x="{ox + c*px:.0f}" y="{oy + r*px + 1:.0f}" width="{px}" height="3" fill="{t["blush"]}" opacity=".8"/>'
                    for c, r in BLUSH)

    extra = ""
    if mood == "resting":
        extra = "".join(
            f'<text x="{ox + gw - 6 + i*8:.0f}" y="{oy + 4 - i*7:.0f}" font-size="{11 + i*3}" font-weight="700" '
            f'class="m z" style="animation-delay:{i}s">z</text>' for i in range(3))
    elif mood == "curious":
        extra = f'<text x="{ox + gw + 2:.0f}" y="{oy + 8:.0f}" font-size="18" font-weight="700" class="a2 q">?</text>'

    # cherry petals: a couple drifting by on any day, a flurry on a big one
    drift = [(-70, 0, 9, 40), (30, 4.5, 9, 30)] if mood != "thrilled" else [
        (-80, 0, 2.6, 50), (-40, .5, 3.0, 30), (0, 1.1, 2.4, 44), (40, .3, 2.8, 36), (-60, 1.6, 2.5, 60), (20, 2.0, 3.1, 40)]
    petals = "".join(
        f'<rect x="{cx + x:.0f}" y="{top + 40}" width="5" height="4" rx="2" fill="{t["petal"]}" class="petal" '
        f'style="--d:{d}s;--dx:{dx}px;animation-delay:{delay}s"/>' for x, delay, d, dx in drift)

    ground = oy + gh
    floor = (f'<ellipse cx="{cx}" cy="{ground + 1}" rx="30" ry="3" fill="{t["border"]}" class="shadow"/>'
             f'<line x1="{cx - 78}" y1="{ground + 1}" x2="{cx + 78}" y2="{ground + 1}" stroke="{t["border"]}" stroke-dasharray="2 4"/>')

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

    numbers = text(cx, ground + 24, f"{state['today']} today · {state['week']} this week", 10.5, "m", anchor="middle")
    clip = f'<clipPath id="dojo"><rect x="{cx - 98}" y="{top}" width="196" height="{ground - top + 2}"/></clipPath>'
    return clip, (f'<g class="{mood}"><g clip-path="url(#dojo)">{petals}</g>{floor}{bubble}'
                  f'<g class="pet"><g shape-rendering="crispEdges">{sword if mood != "thrilled" else ""}{body}{eyes}</g>'
                  f'{sword if mood == "thrilled" else ""}</g>{extra}{numbers}</g>')


# ------------------------------------------------------------------- card ---
def now_card(t, state):
    W, H = 830, 330
    n = len(TRACKS)
    cycle = TRACK_SECONDS * n
    share = 100 / n
    x0, x1 = 236, 586          # the track column
    dx = (x1 + 30 + W - 32) / 2  # the samurai's column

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
    {PET_CSS}
    """
    dojo, pet_svg = samurai(t, state, dx, 50)
    defs = (
        f'<linearGradient id="art" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{t["art1"]}"/><stop offset="1" stop-color="{t["art2"]}"/></linearGradient>'
        f'<radialGradient id="glow" cx="0.18" cy="0.35" r="0.55">'
        f'<stop offset="0" stop-color="{t["glow"]}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="artclip"><rect x="32" y="56" width="176" height="176" rx="14"/></clipPath>' + dojo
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

    # the samurai's corner, set off by a dashed line
    b.append(f'<line x1="{x1 + 16}" y1="58" x2="{x1 + 16}" y2="240" stroke="{t["border"]}" stroke-dasharray="3 4"/>')
    b.append(pet_svg)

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
    print(f"samurai is {state['mood']}: \"{state['line']}\" ({state['today']} today, {state['week']} this week)")


if __name__ == "__main__":
    main()
