#!/usr/bin/env python3
"""Builds every image and the README of this profile.

Standard library only. Run it from anywhere:

    python scripts/build_profile.py

It reads public pages of the GitHub account below (contribution calendar,
LeetCode repo, TensorTonic repo), keeps a copy in data/cache.json, and falls
back to that copy when a page cannot be reached.
"""
import datetime
import html
import json
import math
import os
import random
import re
import textwrap
import urllib.request

# ----------------------------------------------------------------- settings
USER = "amanbansal-cllg"
NAME = "Aman Bansal"
SOLAR_REPO = "G120_MP003_Rooftop-Solar-Energy-Lucknow-"
LEET_REPO = "LEETCODE"
TONIC_REPO = "TensorTonic-Solutions"

# Buttons shown on the profile. Empty ones are left out.
LINKS = {
    "linkedin": "https://www.linkedin.com/in/aman-bansal-95a454320/",
    "leetcode": "https://leetcode.com/u/aman_bansal05/",
    "email": "amanbansal121001@gmail.com",
    "tensortonic": "https://www.tensortonic.com/profile/amanbansal121001",
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
CACHE = os.path.join(ROOT, "data", "cache.json")

# ------------------------------------------------------------------ palette
BG, SURF, LINE = "#0D1117", "#131A24", "#263041"
TEXT, MUTED = "#E6EDF3", "#8B949E"
AMBER, SUN, ORANGE = "#F59E0B", "#FBBF24", "#FB923C"
TEAL, DTEAL = "#2DD4BF", "#0F766E"
SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Cascadia Code','SFMono-Regular',Consolas,'Liberation Mono',monospace"


# ------------------------------------------------------------------ helpers
def esc(s):
    return html.escape(str(s), quote=True)


def svg(w, h, body, defs="", label=""):
    d = "<defs>%s</defs>" % defs if defs else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d" role="img" aria-label="%s">%s%s</svg>\n'
            % (w, h, w, h, esc(label), d, body))


def text(x, y, s, size=18, fill=TEXT, weight=400, font=SANS, anchor="start", extra=""):
    return ('<text x="%s" y="%s" font-family="%s" font-size="%s" font-weight="%s" '
            'fill="%s" text-anchor="%s" %s>%s</text>'
            % (x, y, font, size, weight, fill, anchor, extra, esc(s)))


def mono(x, y, s, size=16, fill=MUTED, weight=500, anchor="start", extra=""):
    return text(x, y, s, size, fill, weight, MONO, anchor, extra)


def card(w, h, fill=BG):
    return ('<rect x="1" y="1" width="%d" height="%d" rx="18" fill="%s" stroke="#30363D" '
            'stroke-width="1.5"/>' % (w - 2, h - 2, fill))


def rays(cx, cy, r1, r2, n, stroke=SUN, width=3, opacity=0.8, spin=60):
    out = ['<g stroke="%s" stroke-width="%s" stroke-linecap="round" opacity="%s">' % (stroke, width, opacity)]
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r2 if i % 2 == 0 else r1 + (r2 - r1) * 0.55
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                   % (cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + rr * math.cos(a), cy + rr * math.sin(a)))
    if spin:
        out.append('<animateTransform attributeName="transform" type="rotate" from="0 %s %s" to="360 %s %s" '
                   'dur="%ss" repeatCount="indefinite"/>' % (cx, cy, cx, cy, spin))
    out.append("</g>")
    return "".join(out)


def smooth(pts):
    """Smooth path through points (Catmull-Rom turned into Bezier curves)."""
    d = "M%.1f,%.1f" % pts[0]
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        d += " C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (
            p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
            p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
    return d


def chip(x, y, label, color=TEAL, size=15, pad=14, h=32):
    w = int(len(label) * size * 0.61) + pad * 2
    s = ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" fill-opacity="0.10" stroke="%s" '
         'stroke-opacity="0.55"/>' % (x, y, w, h, h / 2, color, color))
    s += mono(x + w / 2, y + h / 2 + size * 0.35, label, size, color, 600, "middle")
    return s, w


WRITTEN = set()


def write(name, content):
    WRITTEN.add(name)
    os.makedirs(ASSETS, exist_ok=True)
    with open(os.path.join(ASSETS, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# --------------------------------------------------------------------- data
def fetch(url, headers=None):
    req = urllib.request.Request(url, headers=dict({"User-Agent": "profile-readme-builder"}, **(headers or {})))
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def get_contributions():
    page = fetch("https://github.com/users/%s/contributions" % USER)
    counts = {}
    for cid, tip in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"\s*(\d+)", tip)
        counts[cid] = int(m.group(1)) if m else 0
    days = []
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        date = re.search(r'data-date="([^"]+)"', tag)
        level = re.search(r'data-level="(\d)"', tag)
        cid = re.search(r'\sid="([^"]+)"', tag)
        if date and level:
            days.append({"date": date.group(1), "level": int(level.group(1)),
                         "count": counts.get(cid.group(1), 0) if cid else 0})
    if not days:
        raise ValueError("no contribution days found")
    days.sort(key=lambda d: d["date"])
    return days


def get_leetcode():
    raw = "https://raw.githubusercontent.com/%s/%s/main/" % (USER, LEET_REPO)
    stats = json.loads(fetch(raw + "stats.json"))["leetcode"]
    topics, current = {}, None
    for line in fetch(raw + "README.md").splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            topics[current] = 0
        elif current and line.startswith("| ["):
            topics[current] += 1
    top = sorted(topics.items(), key=lambda kv: (-kv[1], kv[0]))
    return {"easy": stats.get("easy", 0), "medium": stats.get("medium", 0),
            "hard": stats.get("hard", 0), "topics": top[:4]}


def get_tensortonic():
    raw = "https://raw.githubusercontent.com/%s/%s/main/README.md" % (USER, TONIC_REPO)
    body = fetch(raw).split("<!-- tensortonic:start -->")[-1]
    slugs = re.findall(r"tensortonic\.com/problems/([a-z0-9-]+)", body)
    seen = []
    for s in slugs:
        if s not in seen:
            seen.append(s)
    if not seen:
        raise ValueError("no TensorTonic problems found")
    return {"problems": seen}


def get_projects():
    """Public repos that count as projects, newest push first."""
    headers = {}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    repos = json.loads(fetch("https://api.github.com/users/%s/repos?per_page=100" % USER, headers))
    out = []
    for r in repos:
        name = r["name"]
        if name in (USER, LEET_REPO, TONIC_REPO) or r.get("archived"):
            continue            # the profile itself and the two practice logs have their own sections
        if name not in PROJECTS and r.get("fork"):
            continue            # a fork only counts once it has a card written for it below
        out.append({"name": name, "pushed": r["pushed_at"], "created": r["created_at"],
                    "description": r.get("description") or "", "language": r.get("language") or "",
                    "stars": r.get("stargazers_count", 0), "topics": r.get("topics") or []})
    if not out:
        raise ValueError("no project repos found")
    out.sort(key=lambda r: r["pushed"], reverse=True)
    return out


def load_data():
    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            cache = json.load(f)
    for key, fn in (("contributions", get_contributions), ("leetcode", get_leetcode),
                    ("tensortonic", get_tensortonic), ("projects", get_projects)):
        try:
            cache[key] = fn()
        except Exception as e:  # keep the last good copy
            print("! could not refresh %s (%s); using the saved copy" % (key, e))
            if key not in cache:
                raise
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cache, f, indent=1)
        f.write("\n")
    return cache


# ------------------------------------------------------------------- header
def header():
    W, H = 1200, 350
    rnd = random.Random(7)
    sx, sy = 940, 232
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#060A12"/>'
        '<stop offset="0.6" stop-color="#0D1117"/><stop offset="1" stop-color="#2B1A0E"/></linearGradient>'
        '<radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="%d" cy="%d" r="380">'
        '<stop offset="0" stop-color="#F59E0B" stop-opacity="0.55"/><stop offset="0.35" stop-color="#FB923C" stop-opacity="0.18"/>'
        '<stop offset="1" stop-color="#0D1117" stop-opacity="0"/>'
        '<animate attributeName="r" values="360;400;360" dur="7s" repeatCount="indefinite"/></radialGradient>'
        '<radialGradient id="sun" cx="0.4" cy="0.35" r="0.75"><stop offset="0" stop-color="#FEF3C7"/>'
        '<stop offset="0.55" stop-color="#FBBF24"/><stop offset="1" stop-color="#F59E0B"/></radialGradient>'
        '<linearGradient id="nm" gradientUnits="userSpaceOnUse" x1="60" y1="0" x2="640" y2="0" spreadMethod="reflect">'
        '<stop offset="0" stop-color="#FBBF24"/><stop offset="0.5" stop-color="#FB923C"/><stop offset="1" stop-color="#2DD4BF"/>'
        '<animate attributeName="x1" values="60;-520;60" dur="10s" repeatCount="indefinite"/>'
        '<animate attributeName="x2" values="640;60;640" dur="10s" repeatCount="indefinite"/></linearGradient>'
        '<linearGradient id="pan" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#14B8A6"/>'
        '<stop offset="1" stop-color="#134E4A"/></linearGradient>'
        '<clipPath id="c"><rect width="%d" height="%d" rx="18"/></clipPath>' % (sx, sy, W, H))
    b = ['<g clip-path="url(#c)"><rect width="%d" height="%d" fill="url(#sky)"/>' % (W, H),
         '<rect width="%d" height="%d" fill="url(#glow)"/>' % (W, H)]
    # stars
    for _ in range(60):
        x, y = rnd.randint(10, 1190), rnd.randint(8, 190)
        if math.hypot(x - sx, y - sy) < 190:
            continue
        b.append('<circle cx="%d" cy="%d" r="%.1f" fill="%s"><animate attributeName="opacity" values="0.15;0.9;0.15" '
                 'dur="%.1fs" begin="%.1fs" repeatCount="indefinite"/></circle>'
                 % (x, y, rnd.choice([0.9, 1.2, 1.6]), rnd.choice(["#FFFFFF", "#FDE68A", "#99F6E4"]),
                    rnd.uniform(2.5, 6), rnd.uniform(0, 3)))
    # path the sun takes across the sky
    b.append('<path d="M-40,330 Q600,-150 1240,330" fill="none" stroke="%s" stroke-opacity="0.22" stroke-width="1.5" '
             'stroke-dasharray="2 10" stroke-linecap="round"/>' % TEAL)
    # sunrise
    b.append('<g><animateTransform attributeName="transform" type="translate" from="0 80" to="0 0" dur="2.8s" '
             'calcMode="spline" keyTimes="0;1" keySplines="0.2 0.7 0.2 1" fill="freeze"/>')
    b.append(rays(sx, sy, 76, 104, 16, SUN, 3, 0.75, 70))
    b.append('<circle cx="%d" cy="%d" r="60" fill="url(#sun)"/>' % (sx, sy))
    b.append('<circle cx="%d" cy="%d" r="60" fill="none" stroke="#FEF3C7" stroke-opacity="0.5" stroke-width="2">'
             '<animate attributeName="r" values="60;92" dur="3.5s" repeatCount="indefinite"/>'
             '<animate attributeName="stroke-opacity" values="0.5;0" dur="3.5s" repeatCount="indefinite"/></circle></g>' % (sx, sy))

    # back row of buildings
    x = -10
    while x < W:
        w, h = rnd.randint(50, 110), rnd.randint(46, 86)
        b.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#141C2A"/>' % (x, H - h, w, h))
        x += w + rnd.randint(0, 6)
    # a Lucknow-style gateway: dome and two minarets
    mx, base = 1052, H - 96
    b.append('<g fill="#0A0F18"><rect x="%d" y="%d" width="96" height="96"/>' % (mx, base)
             + '<path d="M%d,%d a34,36 0 0 1 68,0 z"/>' % (mx + 14, base)
             + '<rect x="%d" y="%d" width="3" height="16"/>' % (mx + 46.5, base - 50)
             + '<circle cx="%d" cy="%d" r="4"/>' % (mx + 48, base - 52)
             + '<rect x="%d" y="%d" width="12" height="130"/><path d="M%d,%d a8,10 0 0 1 16,0 z"/>'
             % (mx - 22, H - 130, mx - 24, H - 130)
             + '<rect x="%d" y="%d" width="12" height="130"/><path d="M%d,%d a8,10 0 0 1 16,0 z"/>'
             % (mx + 106, H - 130, mx + 104, H - 130)
             + '</g><path d="M%d,%d v-34 a15,18 0 0 1 30,0 v34 z" fill="#F59E0B" fill-opacity="0.35"/>' % (mx + 33, H))
    # front row with roof-top panels, water tanks and lit windows
    x, k = -6, 0
    while x < W:
        w, h = rnd.randint(64, 120), rnd.randint(30, 64)
        top = H - h
        b.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#080C13"/>' % (x, top, w, h))
        for _ in range(rnd.randint(1, 4)):
            wx, wy = x + rnd.randint(6, w - 12), top + rnd.randint(10, max(11, h - 10))
            fl = ('<animate attributeName="opacity" values="0.75;0.15;0.75" dur="%.1fs" begin="%.1fs" repeatCount="indefinite"/>'
                  % (rnd.uniform(3, 7), rnd.uniform(0, 4))) if rnd.random() < 0.35 else ""
            b.append('<rect x="%d" y="%d" width="5" height="6" fill="%s" opacity="0.75">%s</rect>' % (wx, wy, SUN, fl))
        kind = k % 3
        if kind != 2 and w > 70:
            n = 2 if w > 96 else 1
            for j in range(n):
                px = x + 8 + j * 44
                b.append('<polygon points="%d,%d %d,%d %d,%d %d,%d" fill="url(#pan)" stroke="%s" stroke-opacity="0.7" stroke-width="1"/>'
                         % (px, top, px + 9, top - 20, px + 45, top - 20, px + 36, top, TEAL))
                for g in (12, 24):
                    b.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#0D1117" stroke-opacity="0.6"/>'
                             % (px + g, top, px + g + 9, top - 20))
                b.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#0D1117" stroke-opacity="0.6"/>'
                         % (px + 4.5, top - 10, px + 40.5, top - 10))
                b.append('<polygon points="%d,%d %d,%d %d,%d %d,%d" fill="#FFFFFF" opacity="0">'
                         '<animate attributeName="opacity" values="0;0.45;0" dur="5s" begin="%.1fs" repeatCount="indefinite"/></polygon>'
                         % (px, top, px + 9, top - 20, px + 45, top - 20, px + 36, top, (x / W) * 4 + j * 0.3))
        elif kind == 2:
            tx = x + w - 30
            b.append('<rect x="%d" y="%d" width="18" height="13" rx="2" fill="#080C13"/>'
                     '<rect x="%d" y="%d" width="2" height="6" fill="#080C13"/><rect x="%d" y="%d" width="2" height="6" fill="#080C13"/>'
                     % (tx, top - 19, tx + 2, top - 6, tx + 14, top - 6))
        x += w + rnd.randint(0, 4)
        k += 1
    # words
    b.append(mono(64, 82, "DATA SCIENCE STUDENT  /  MLOPS IN PRACTICE", 16, TEAL, 600, extra='letter-spacing="3"'))
    b.append(text(58, 170, NAME, 88, "url(#nm)", 800, extra='letter-spacing="-1.5"'))
    b.append(text(64, 214, "I like the unglamorous half of machine learning:", 23, TEXT, 400))
    b.append(text(64, 246, "clean data, honest metrics and pipelines that stay green.", 23, TEXT, 400))
    b.append('</g><rect x="1" y="1" width="%d" height="%d" rx="18" fill="none" stroke="#30363D" stroke-width="1.5"/>' % (W - 2, H - 2))
    return svg(W, H, "".join(b), defs, "%s: data science student, MLOps in practice. A sun rising over rooftops with solar panels." % NAME)


# ------------------------------------------------------------------- typing
TYPING = [
    "Charted the rise and fall of Indian airlines in Power BI",
    "Built the ML service behind JanCare-AI, an OPD queue manager",
    "Forecast hospital demand with ARIMA, Prophet, XGBoost and LSTMs",
    "Ops lead on a rooftop-solar forecasting pipeline",
    "Rebuilding ML maths from scratch in NumPy",
    "Sharpening DSA in C++ one sliding window at a time",
]


def typing():
    W, H, size, slot = 1200, 60, 22, 5.0
    n = len(TYPING)
    total = n * slot
    cw = size * 0.6
    b = ['<rect width="%d" height="%d" rx="14" fill="%s"/>' % (W, H, BG)]
    for i, line in enumerate(TYPING):
        full = "> " + line
        tw = len(full) * cw
        x0 = (W - tw) / 2
        s = i * slot
        times = [s, s + 2.0, s + 4.1, s + 4.6]
        kt = ";".join("%.4f" % (t / total) for t in times)
        if i == 0:
            kts, vw, vx = kt + ";1", "0;%.0f;%.0f;0;0" % (tw, tw), "0 0;%.0f 0;%.0f 0;0 0;0 0" % (tw, tw)
        else:
            kts, vw, vx = "0;" + kt + ";1", "0;0;%.0f;%.0f;0;0" % (tw, tw), "0 0;0 0;%.0f 0;%.0f 0;0 0;0 0" % (tw, tw)
        on = "0;%.4f;%.4f;1" % (s / total, (s + 4.6) / total) if i else "0;%.4f;1" % ((s + 4.6) / total)
        onv = "0;1;0;0" if i else "1;0;0"
        b.append('<clipPath id="t%d"><rect x="%.1f" y="0" width="0" height="%d">'
                 '<animate attributeName="width" values="%s" keyTimes="%s" dur="%ss" repeatCount="indefinite"/></rect></clipPath>'
                 % (i, x0, H, vw, kts, total))
        b.append('<g clip-path="url(#t%d)">' % i
                 + text(x0, 38, full, size, TEAL, 600, MONO, extra='textLength="%.1f" lengthAdjust="spacingAndGlyphs"' % tw)
                 + "</g>")
        b.append('<rect x="%.1f" y="16" width="11" height="28" fill="%s" opacity="0">'
                 '<animateTransform attributeName="transform" type="translate" values="%s" keyTimes="%s" dur="%ss" repeatCount="indefinite"/>'
                 '<animate attributeName="opacity" values="%s" keyTimes="%s" calcMode="discrete" dur="%ss" repeatCount="indefinite"/></rect>'
                 % (x0 + 3, AMBER, vx, kts, total, onv, on, total))
    return svg(W, H, "".join(b), label="Typing: " + "; ".join(TYPING))


# ---------------------------------------------------------- section headers
def section(num, title, tag):
    W, H = 1200, 76
    defs = ('<linearGradient id="r" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="%s"/>'
            '<stop offset="0.5" stop-color="%s" stop-opacity="0.5"/><stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>'
            % (AMBER, TEAL, TEAL))
    b = ['<rect width="%d" height="%d" rx="14" fill="%s"/>' % (W, H, BG),
         rays(36, 34, 13, 20, 8, SUN, 2.4, 0.9, 24),
         '<circle cx="36" cy="34" r="8.5" fill="%s"/>' % SUN,
         text(70, 44, title, 30, TEXT, 700),
         mono(1164, 42, "%02d  %s" % (num, tag), 15, MUTED, 500, "end"),
         '<rect x="24" y="64" width="1152" height="2" rx="1" fill="url(#r)"/>',
         '<circle cy="65" r="3.5" fill="%s"><animate attributeName="cx" values="24;1176" dur="6s" repeatCount="indefinite"/>'
         '<animate attributeName="opacity" values="1;0" dur="6s" repeatCount="indefinite"/></circle>' % SUN]
    return svg(W, H, "".join(b), defs, title)


# ----------------------------------------------------------------- notebook
def notebook():
    W, H = 1200, 680
    K, S, F, N = ORANGE, "#86EFAC", "#7DD3FC", TEXT   # keyword, string, function, name

    def code(x, y, parts, size=18):
        t = '<text x="%s" y="%s" font-family="%s" font-size="%s" font-weight="500" xml:space="preserve">' % (x, y, MONO, size)
        for col, s in parts:
            t += '<tspan fill="%s">%s</tspan>' % (col, esc(s))
        return t + "</text>"

    b = [card(W, H)]
    # top bar
    b.append('<path d="M1.75,50 V19 a17,17 0 0 1 17,-17 H1181 a17,17 0 0 1 17,17 V50 z" fill="#111722"/>'
             '<line x1="2" y1="50" x2="1198" y2="50" stroke="#30363D"/>')
    b.append('<rect x="28" y="12" width="232" height="39" rx="8" fill="%s"/><rect x="28" y="12" width="232" height="3" rx="1.5" fill="%s"/>' % (BG, AMBER))
    b.append(mono(48, 38, "about_aman.ipynb", 16, TEXT, 600))
    b.append(mono(1142, 34, "Python 3 (ipykernel)", 15, MUTED, 500, "end"))
    b.append('<circle cx="1162" cy="29" r="7" fill="none" stroke="%s" stroke-width="2"/>'
             '<circle cx="1162" cy="29" r="3.5" fill="%s"><animate attributeName="opacity" values="1;0.15;1" dur="1.6s" repeatCount="indefinite"/></circle>' % (MUTED, AMBER))
    # cell 1
    b.append(mono(34, 104, "In [1]:", 17, TEAL, 600))
    b.append('<rect x="128" y="72" width="1040" height="108" rx="8" fill="%s" stroke="%s"/><rect x="128" y="72" width="4" height="108" rx="2" fill="%s"/>' % (SURF, LINE, TEAL))
    b.append(code(150, 104, [(K, "from"), (N, " life "), (K, "import"), (N, " Student")]))
    b.append(code(150, 133, [(N, "aman = "), (F, "Student"), (N, "("), (S, '"Aman Bansal"'), (N, ", major="), (S, '"CSE"'),
                             (N, ", track="), (S, '"data science"'), (N, ")")]))
    b.append(code(150, 162, [(N, "aman."), (F, "describe"), (N, "()")]))
    # out 1: a little DataFrame
    b.append(mono(34, 230, "Out[1]:", 17, AMBER, 600))
    rows = [
        ("focus", "data analytics, forecasting and MLOps"),
        ("now", "turning real data into dashboards, forecasts and pipelines"),
        ("built", "an aviation dashboard, an ML service, a forecasting study, an MLOps pipeline"),
        ("practising", "ML maths from scratch in NumPy, and DSA in C++"),
        ("believes", "a model is only as good as the checks on its data"),
    ]
    y0, rh = 200, 42
    b.append('<rect x="128" y="%d" width="1040" height="%d" rx="8" fill="none" stroke="%s"/>' % (y0, rh * len(rows), LINE))
    for i, (k, v) in enumerate(rows):
        y = y0 + i * rh
        if i % 2 == 0:
            b.append('<rect x="129" y="%d" width="1038" height="%d" fill="%s" opacity="0.7"/>' % (y + 0.5, rh - 1, SURF))
        b.append(mono(322, y + 27, k, 17, TEAL, 700, "end"))
        b.append(text(350, y + 28, v, 19, TEXT, 400))
    b.append('<line x1="336" y1="%d" x2="336" y2="%d" stroke="%s"/>' % (y0, y0 + rh * len(rows), LINE))
    b.append('<rect x="129" y="%d" width="1038" height="%d" fill="%s" opacity="0">'
             '<animate attributeName="y" values="%s" dur="10s" calcMode="discrete" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="0.09;0.09" dur="10s" repeatCount="indefinite"/></rect>'
             % (y0, rh, SUN, ";".join(str(y0 + i * rh) for i in range(len(rows)))))
    # cell 2
    y2 = 436
    b.append(mono(34, y2 + 29, "In [2]:", 17, TEAL, 600))
    b.append('<rect x="128" y="%d" width="1040" height="46" rx="8" fill="%s" stroke="%s"/><rect x="128" y="%d" width="4" height="46" rx="2" fill="%s"/>' % (y2, SURF, LINE, y2, TEAL))
    b.append(code(150, y2 + 29, [(N, "aman.learning_curve."), (F, "plot"), (N, "()")]))
    b.append(mono(34, y2 + 84, "Out[2]:", 17, AMBER, 600))
    # out 2: the learning curve
    base, left, right = 650, 150, 1160
    b.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1.5"/><line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="1.5"/>'
             % (left, base, right, base, LINE, left, 500, left, base, LINE))
    for gy in (535, 575, 615):
        b.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-dasharray="3 7" opacity="0.6"/>' % (left, gy, right, gy, LINE))
    pts = [(150, 644), (260, 640), (380, 624), (540, 606), (700, 584), (820, 566), (930, 548), (1060, 520)]
    d = smooth(pts)
    b.append('<path d="%s L1060,%d L150,%d Z" fill="%s" opacity="0.07"/>' % (d, base, base, AMBER))
    b.append('<path d="%s" fill="none" stroke="%s" stroke-width="3.5" stroke-linecap="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="0">'
             '<animate attributeName="stroke-dashoffset" values="100;0;0" keyTimes="0;0.55;1" dur="8s" repeatCount="indefinite"/></path>' % (d, AMBER))
    b.append('<path d="M1060,520 Q1110,506 1154,484" fill="none" stroke="%s" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round" opacity="0.8"/>' % TEAL)
    for (px, py, lab) in ((380, 624, "DSA in C++ (Sep)"), (700, 584, "first MLOps pipeline (Nov)"), (930, 548, "ML from scratch (Dec)")):
        b.append('<circle cx="%d" cy="%d" r="6" fill="%s" stroke="%s" stroke-width="3"/>' % (px, py, BG, SUN))
        b.append(mono(px, py - 18, lab, 14, MUTED, 500, "middle"))
    b.append('<circle cx="1060" cy="520" r="7" fill="%s"/><circle cx="1060" cy="520" r="7" fill="none" stroke="%s" stroke-width="2">'
             '<animate attributeName="r" values="7;22" dur="2s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="0.9;0" dur="2s" repeatCount="indefinite"/></circle>' % (TEAL, TEAL))
    b.append(mono(1044, 506, "you are here", 14, TEAL, 700, "end"))
    b.append(mono(162, 516, "things I can build", 13, MUTED))
    b.append(mono(1160, 670, "2026, month by month", 13, MUTED, 500, "end"))
    return svg(W, H, "".join(b), label="A notebook about Aman: focus on data analytics, forecasting and MLOps; built an aviation dashboard, "
               "an ML service, a forecasting study and an MLOps pipeline; practising ML maths in NumPy and DSA in C++. "
               "A learning curve that keeps rising.")


# ----------------------------------------------------------------- projects
# Every project gets the same card: words and three figures on the left, one
# picture on the right, "my part" and the last commit date along the bottom.
# The order on the page is by latest push on GitHub, newest first.
TEAMMATE = "YashBansal26"
GREEN, RED = "#4ADE80", "#F87171"
PX, PY, PW, PH = 640, 40, 512, 286      # the picture panel


def art_solar():
    base = 282
    defs = ('<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s" stop-opacity="0.55"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0.04"/></linearGradient>'
            '<radialGradient id="sg"><stop offset="0" stop-color="#FEF3C7"/><stop offset="1" stop-color="%s"/></radialGradient>'
            '<clipPath id="rev"><rect x="%d" y="%d" width="%d" height="%d">'
            '<animate attributeName="width" values="0;%d;%d" keyTimes="0;0.8;1" dur="9s" repeatCount="indefinite"/></rect></clipPath>'
            % (AMBER, AMBER, AMBER, PX, PY, PW, PH, PW, PW))
    pts = [(660 + i * 472 / 40.0, base - 176 * math.exp(-((i / 40.0 - 0.5) / 0.19) ** 2)) for i in range(41)]
    d = smooth(pts)
    ax, ay = pts[20]                      # where the sun rests if the picture is not animated: noon
    rel = smooth([(x - ax, y - ay) for x, y in pts])
    b = ['<line x1="660" y1="%d" x2="1132" y2="%d" stroke="%s" stroke-width="1.5"/>' % (base, base, LINE)]
    b.append('<g clip-path="url(#rev)"><path d="%s L1132,%d L660,%d Z" fill="url(#area)"/>'
             '<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round"/></g>' % (d, base, base, d, AMBER))
    for lx, lab, anc in ((660, "6 am", "start"), (896, "noon", "middle"), (1132, "6 pm", "end")):
        b.append(mono(lx, base + 24, lab, 13, MUTED, 500, anc))
    b.append(mono(1132, 70, "kWh", 13, AMBER, 600, "end"))
    b.append('<g transform="translate(%.1f %.1f)"><g><animateMotion path="%s" keyPoints="0;1;1" keyTimes="0;0.8;1" calcMode="linear" '
             'dur="9s" repeatCount="indefinite"/>%s<circle r="11" fill="url(#sg)"/></g></g>'
             % (ax, ay, rel, rays(0, 0, 14, 19, 8, SUN, 2.2, 0.9, 10)))
    return defs, "".join(b)


def art_jancare():
    base = 282
    hs = [74, 134, 176, 158, 96, 60, 118, 168, 126]
    labs = ["9a", "10a", "11a", "12p", "1p", "2p", "3p", "4p", "5p"]
    b = []
    x = 1132
    for lab, col in (("packed", RED), ("busy", SUN), ("quiet", GREEN)):
        x -= len(lab) * 7.9
        b.append(mono(x, 96, lab, 13, MUTED))
        b.append('<circle cx="%.0f" cy="92" r="5" fill="%s"/>' % (x - 11, col))
        x -= 34
    for i, h in enumerate(hs):
        x = 660 + i * 54
        col = GREEN if h < 100 else (SUN if h < 145 else RED)
        b.append('<rect x="%d" y="%d" width="40" height="%d" rx="6" fill="%s" fill-opacity="0.85">'
                 '<animate attributeName="height" values="%d;%d;%d" dur="4s" begin="%.1fs" repeatCount="indefinite"/>'
                 '<animate attributeName="y" values="%d;%d;%d" dur="4s" begin="%.1fs" repeatCount="indefinite"/></rect>'
                 % (x, base - h, h, col, h, h - 12, h, i * 0.3, base - h, base - h + 12, base - h, i * 0.3))
        b.append(mono(x + 20, base + 22, labs[i], 13, MUTED, 500, "middle"))
    b.append('<line x1="660" y1="%d" x2="1132" y2="%d" stroke="%s" stroke-width="1.5"/>' % (base, base, LINE))
    k = hs.index(min(hs))
    bx, top = 660 + k * 54 + 20, base - hs[k]
    b.append('<g><rect x="%d" y="%d" width="88" height="22" rx="11" fill="%s" stroke="%s" stroke-opacity="0.7"/>' % (bx - 44, top - 57, BG, GREEN)
             + mono(bx, top - 42, "best slot", 13, GREEN, 700, "middle")
             + '<path d="M%d,%d l-6,0 l6,9 l6,-9 z" fill="%s"/>' % (bx, top - 31, GREEN)
             + '<animateTransform attributeName="transform" type="translate" values="0 0;0 6;0 0" dur="1.6s" repeatCount="indefinite"/></g>')
    return "", "".join(b)


def art_hospital():
    rnd = random.Random(11)
    n, split = 74, 56

    def val(i, noise):
        return 180 - 0.3 * i - 32 * math.sin(2 * math.pi * i / 7.0) + noise

    xs = [660 + i * 472.0 / (n - 1) for i in range(n)]
    actual = [(xs[i], val(i, rnd.uniform(-11, 11))) for i in range(n)]
    fc = [actual[split - 1]] + [(xs[i], val(i, rnd.uniform(-4, 4))) for i in range(split, n)]
    upper = [(px, py - 8 - k * 0.9) for k, (px, py) in enumerate(fc)]
    lower = [(px, py + 8 + k * 0.9) for k, (px, py) in enumerate(fc)]
    b = ['<path d="%s" fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="round"/>' % (smooth(actual[:split]), TEAL)]
    b.append('<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-opacity="0.4" stroke-linejoin="round"/>' % (smooth(actual[split - 1:]), TEAL))
    b.append('<polygon points="%s" fill="%s" opacity="0.14"/>' % (" ".join("%.1f,%.1f" % pt for pt in upper + lower[::-1]), AMBER))
    b.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="0">'
             '<animate attributeName="stroke-dashoffset" values="100;0;0" keyTimes="0;0.5;1" dur="6s" repeatCount="indefinite"/></path>' % (smooth(fc), AMBER))
    sx = xs[split - 1]
    b.append('<line x1="%.0f" y1="88" x2="%.0f" y2="276" stroke="%s" stroke-dasharray="4 6"/>' % (sx, sx, MUTED))
    b.append(mono(sx - 12, 304, "history", 13, TEAL, 600, "end"))
    b.append(mono(sx + 12, 304, "forecast", 13, AMBER, 600))
    return "", "".join(b)


# Share of domestic passengers in %, financial years 2006-07 to 2024-25,
# worked out from data/clean/operations.csv in the Grounded-Wings- repo.
WINGS_SHARE = {
    "IndiGo": [2.6, 8.8, 12.5, 14.5, 17.5, 20.3, 27.3, 29.9, 34.0, 36.9, 40.1, 39.7, 42.8, 48.2, 55.0, 55.4, 56.4, 61.6, 63.0],
    "Air India": [19.7, 16.9, 14.7, 15.1, 14.7, 14.3, 16.7, 17.2, 16.8, 15.0, 13.2, 12.0, 11.0, 10.9, 9.0, 9.7, 8.6, 9.7, 13.6],
    "Jet Airways": [27.7, 22.0, 20.1, 18.2, 18.6, 19.4, 19.7, 18.9, 17.9, 18.7, 15.7, 15.0, 12.3, 0.1],
    "Kingfisher": [9.1, 13.0, 21.7, 23.2, 19.9, 15.7, 2.1],
    "Go First": [3.5, 4.1, 2.9, 5.4, 6.3, 6.2, 7.6, 8.7, 9.4, 8.4, 8.3, 8.8, 9.0, 10.8, 7.4, 9.5, 8.4, 0.6],
}


def art_wings():
    base, step, k = 274, 472 / 18.0, 2.8

    def line(vals, dx=0.0, dy=0.0):
        return "M" + " L".join("%.1f,%.1f" % (660 + i * step - dx, base - v * k - dy) for i, v in enumerate(vals))

    b = []
    for g in (20, 40, 60):
        y = base - g * k
        b.append('<line x1="660" y1="%.0f" x2="1132" y2="%.0f" stroke="%s" stroke-dasharray="3 7" opacity="0.7"/>' % (y, y, LINE))
        b.append('<rect x="660" y="%.0f" width="30" height="14" rx="3" fill="%s"/>' % (y - 16, SURF) + mono(663, y - 5, "%d%%" % g, 11, MUTED))
    b.append('<line x1="660" y1="%d" x2="1132" y2="%d" stroke="%s" stroke-width="1.5"/>' % (base, base, LINE))
    b.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>' % (line(WINGS_SHARE["Air India"]), TEAL))
    for name in ("Go First", "Jet Airways", "Kingfisher"):
        vals = WINGS_SHARE[name]
        ex, ey = 660 + (len(vals) - 1) * step, base - vals[-1] * k
        b.append('<path d="%s" fill="none" stroke="%s" stroke-width="2" stroke-opacity="0.85" stroke-linejoin="round" stroke-linecap="round"/>' % (line(vals), RED))
        b.append('<path d="M%.1f,%.1f l10,10 m0,-10 l-10,10" stroke="%s" stroke-width="2.5" stroke-linecap="round" fill="none">'
                 '<animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite"/></path>' % (ex - 5, ey - 5, RED))
        b.append(mono(ex, base + 17, name.split()[0] if name != "Go First" else name, 12, RED, 600, "middle"))
    indigo = WINGS_SHARE["IndiGo"]
    ex, ey = 660 + 18 * step, base - indigo[-1] * k
    b.append('<path d="%s" fill="none" stroke="%s" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="0">'
             '<animate attributeName="stroke-dashoffset" values="100;0;0" keyTimes="0;0.6;1" dur="8s" repeatCount="indefinite"/></path>' % (line(indigo), AMBER))
    b.append('<g transform="translate(%.1f %.1f)"><g><animateMotion path="%s" rotate="auto" keyPoints="0;1;1" keyTimes="0;0.6;1" calcMode="linear" dur="8s" repeatCount="indefinite"/>'
             '<path d="M-10,-2 L3,-2 L-4,-10 L-1,-10 L9,-2 Q15,0 9,2 L-1,10 L-4,10 L3,2 L-10,2 L-13,6 L-15,6 L-13,0 L-15,-6 L-13,-6 Z" fill="#FFFFFF"/></g></g>'
             % (ex, ey, line(indigo, ex, ey)))
    b.append(mono(1052, 104, "IndiGo 63%", 14, AMBER, 700, "end"))
    b.append(mono(1132, 226, "Air India", 12, TEAL, 600, "end"))
    b.append(mono(660, base + 36, "2006-07", 12, MUTED))
    b.append(mono(1132, base + 36, "2024-25", 12, MUTED, 500, "end"))
    return "", "".join(b)


def art_generic():
    b = []
    for r in range(4):
        for c in range(8):
            b.append('<rect x="%d" y="%d" width="40" height="40" rx="8" fill="%s" opacity="0.25">'
                     '<animate attributeName="opacity" values="0.15;0.9;0.15" dur="3.2s" begin="%.2fs" repeatCount="indefinite"/></rect>'
                     % (678 + c * 56, 92 + r * 52, TEAL if (r + c) % 3 else AMBER, (r + c) * 0.22))
    return "", "".join(b)


PROJECTS = {
    "Grounded-Wings-": dict(
        slug="wings", title="Grounded Wings", eyebrow="DATA ANALYTICS  /  POWER BI  /  OWN PROJECT",
        desc=("A four-page Power BI dashboard on which Indian airlines grew,",
              "merged or stopped flying between 2006-07 and 2024-25."),
        tiles=(("19", "years of DGCA data"), ("4.6x", "growth in passengers"), ("63%", "IndiGo's share in 2024-25")),
        chips=("Power BI", "DAX", "pandas", "18 measures", "5-table model"),
        art=art_wings, art_title="share of domestic passengers (real data)",
        part="My own project: data collection, pandas cleaning, data model, DAX measures, dashboard.",
        plain="a four-page Power BI dashboard on the rise and fall of Indian airlines, 2006-07 to 2024-25; my own project.",
        badges=(("Source", "GitHub", "F59E0B", "github", "", "Grounded Wings source"),
                ("Dashboard", "4 pages", "2DD4BF", "powerbi", "#dashboard-pages", "Grounded Wings dashboard pages"),
                ("DAX", "18 measures", "FB923C", "databricks", "/blob/main/dax/measures.md", "Grounded Wings DAX measures"))),
    "Hospital-OPD-Time-Series-Analysis": dict(
        slug="hospital", title="Hospital OPD Demand Forecasting", eyebrow="TIME SERIES  /  TEAM PROJECT  /  EDA + MODELS",
        desc=("A year of outpatient visits across six departments, forecast",
              "with classical, ML and deep-learning models on one holdout."),
        tiles=(("365", "days of OPD visits"), ("6", "departments"), ("73", "day holdout for scoring")),
        chips=("ARIMA / SARIMA", "Prophet", "XGBoost", "LSTM / GRU", "TFT"),
        art=art_hospital, art_title="daily OPD visits (illustration)",
        part="Team project with %s. My part: the EDA, the forecasting models and the report." % TEAMMATE,
        plain="hospital outpatient demand forecast with ARIMA, SARIMA, Prophet, XGBoost, LSTM, GRU and TFT; team project with %s, my part was the EDA, the models and the report." % TEAMMATE,
        badges=(("Notebook", "GitHub", "F59E0B", "jupyter", "", "Hospital OPD notebook"),
                ("Built with", TEAMMATE, "2DD4BF", "github", None, "Teammate's profile"))),
    "JanCare-AI": dict(
        slug="jancare", title="JanCare-AI", eyebrow="ML + FULL STACK  /  TEAM PROJECT  /  ML SERVICE",
        desc=("Hospital OPD booking and queues. Patients see how crowded a",
              "slot will be and how long they will wait before they book."),
        tiles=(("35%", "lower forecast error"), ("94%", "triage top-3 accuracy"), ("39%", "better wait estimates")),
        chips=("FastAPI", "scikit-learn", "Hindi + Hinglish triage"),
        art=art_jancare, art_title="tomorrow's OPD, slot by slot (illustration)",
        part="Team project with %s. I built the ML service. Results are on synthetic data." % TEAMMATE,
        plain="hospital OPD booking and queue management with AI; team project with %s, my part was the ML service (crowd forecast, symptom triage, emergency layer, wait time). Results are on synthetic demo data." % TEAMMATE,
        badges=(("Source", "GitHub", "F59E0B", "github", "", "JanCare-AI source"),
                ("ML service", "Code", "2DD4BF", "python", "/tree/main/ml_service", "JanCare-AI ML service code"))),
    SOLAR_REPO: dict(
        slug="solar", title="Rooftop Solar Energy Forecasting", eyebrow="MLOPS  /  TEAM OF 4  /  OPS LEAD",
        desc=("Predicts how many kWh a rooftop panel will make in a day, so a",
              "solar cooperative in Lucknow can run heavy loads in sunshine."),
        tiles=(("1,032", "raw training rows"), ("7", "data-quality checks"), ("MAE", "scored in kWh")),
        chips=("MLflow", "DVC", "GitHub Actions", "Kubernetes"),
        art=art_solar, art_title="a panel's day (illustration)",
        part="Team of 4. I'm the Ops lead: CI, Kubernetes deploy, drift monitoring and retraining.",
        plain="an MLOps pipeline that predicts daily rooftop solar output; team of 4, I am the Ops lead (CI, Kubernetes, drift monitoring, retraining).",
        badges=(("Source", "GitHub", "F59E0B", "github", "", "Rooftop Solar source"),
                ("Read", "Problem statement", "2DD4BF", "readthedocs", "/blob/main/PROBLEM.md", "Problem statement"))),
}


def auto_spec(repo):
    """A card for a repo nobody has described here yet, so new work still shows up."""
    name = repo["name"].strip("-_ ")
    lines = textwrap.wrap(repo["description"] or "No description on GitHub yet.", 60)[:2] + [""]
    created = datetime.date.fromisoformat(repo["created"][:10]).strftime("%b %Y")
    return dict(
        slug="proj-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
        title=re.sub(r"[-_]+", " ", name)[:30], eyebrow="%s  /  NEW ON GITHUB" % (repo["language"] or "PROJECT").upper(),
        desc=(lines[0], lines[1]),
        tiles=((repo["language"] or "n/a", "main language"), (created, "created"), (str(repo["stars"]), "stars")),
        chips=tuple(repo["topics"][:4]), art=art_generic, art_title="new project",
        part="Recently added to my GitHub.", plain=(repo["description"] or "recently added.").rstrip(".") + ".",
        badges=(("Source", "GitHub", "F59E0B", "github", "", "%s source" % name),))


def nice_date(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return "%d %s" % (d.day, d.strftime("%b %Y"))


def project_card(p, when):
    W, H = 1200, 404
    defs, art = p["art"]()
    b = [card(W, H)]
    b.append(mono(48, 66, p["eyebrow"], 14, TEAL, 600, extra='letter-spacing="2.5"'))
    b.append(text(46, 112, p["title"], 32, TEXT, 800, extra='letter-spacing="-0.5"'))
    b.append(text(48, 148, p["desc"][0], 18, MUTED) + text(48, 173, p["desc"][1], 18, MUTED))
    for i, (num, lab) in enumerate(p["tiles"]):
        x = 48 + i * 188
        b.append('<rect x="%d" y="194" width="176" height="78" rx="12" fill="%s" fill-opacity="0.06" stroke="%s" stroke-opacity="0.35" stroke-width="1.5">'
                 '<animate attributeName="fill-opacity" values="0.06;0.16;0.06;0.06" keyTimes="0;0.1;0.2;1" dur="6s" begin="%ds" repeatCount="indefinite"/></rect>'
                 % (x, AMBER, AMBER, i * 2))
        b.append(text(x + 16, 231, num, 28, AMBER, 800))
        b.append(text(x + 16, 255, lab, 13.5, MUTED))
    x = 48
    for lab in p["chips"]:
        c, w = chip(x, 290, lab, TEAL, 14, 12, 30)
        if x + w > 610:
            break
        b.append(c)
        x += w + 8
    b.append('<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="%s" stroke="%s"/>' % (PX, PY, PW, PH, SURF, LINE))
    b.append(mono(660, 70, p["art_title"], 14, MUTED))
    b.append(art)
    b.append('<rect x="48" y="346" width="1104" height="38" rx="10" fill="%s" fill-opacity="0.08" stroke="%s" stroke-opacity="0.6" stroke-width="1.5"/>' % (TEAL, TEAL))
    b.append(mono(68, 370, p["part"], 14, TEAL, 600))
    b.append(mono(1132, 370, "last commit %s" % when, 14, MUTED, 500, "end"))
    return svg(W, H, "".join(b), defs, "%s. %s %s %s Last commit %s." % (p["title"], p["desc"][0], p["desc"][1], p["part"], when))


# ----------------------------------------------------------- practice cards
def leetcode(lc):
    W, H = 590, 310
    total = lc["easy"] + lc["medium"] + lc["hard"]
    b = [card(W, H)]
    b.append(text(28, 50, "LeetCode", 26, TEXT, 700))
    c, w = chip(W - 28 - 62, 26, "C++", AMBER, 15, 14, 32)
    b.append(c)
    b.append(text(26, 128, str(total), 68, AMBER, 800))
    nx = 26 + len(str(total)) * 40 + 14
    b.append(text(nx, 104, "problems", 18, MUTED) + text(nx, 127, "solved", 18, MUTED))
    # sliding window
    rnd = random.Random(3)
    ax, ay, cs = 306, 84, 32
    for i in range(8):
        b.append('<rect x="%d" y="%d" width="%d" height="%d" rx="5" fill="%s" stroke="%s"/>' % (ax + i * cs, ay, cs - 4, cs - 4, SURF, LINE))
        b.append(mono(ax + i * cs + (cs - 4) / 2, ay + 19, str(rnd.randint(1, 9)), 15, MUTED, 600, "middle"))
    b.append('<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="%s" fill-opacity="0.12" stroke="%s" stroke-width="2">'
             '<animateTransform attributeName="transform" type="translate" values="0 0;%d 0;0 0" dur="6s" calcMode="spline" '
             'keyTimes="0;0.5;1" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/></rect>'
             % (ax - 4, ay - 4, cs * 3 + 4, cs + 4, TEAL, TEAL, cs * 5))
    b.append(mono(ax - 2, ay - 14, "sliding window", 13, TEAL, 600))
    # difficulty bar
    bx, by, bw = 28, 154, W - 56
    b.append('<rect x="%d" y="%d" width="%d" height="12" rx="6" fill="%s"/>' % (bx, by, bw, SURF))
    x = bx
    for key, col in (("easy", TEAL), ("medium", AMBER), ("hard", "#F87171")):
        seg = bw * lc[key] / total if total else 0
        if seg:
            sw = max(seg - 3, 12)
            b.append('<rect x="%.1f" y="%d" width="%.1f" height="12" rx="6" fill="%s"/>' % (min(x, bx + bw - sw), by, sw, col))
        x += seg
    x = bx
    for key, col in (("easy", TEAL), ("medium", AMBER), ("hard", "#F87171")):
        lab = "%s %d" % (key.capitalize(), lc[key])
        b.append('<circle cx="%d" cy="%d" r="5" fill="%s"/>' % (x + 5, by + 34, col) + mono(x + 17, by + 39, lab, 15, TEXT))
        x += 17 + len(lab) * 9.2 + 22
    x = bx
    for name, cnt in lc["topics"]:
        lab = "%s %d" % (name.lower(), cnt)
        if x + len(lab) * 8.6 + 24 > W - 20:
            break
        c, w = chip(x, 214, lab, TEAL, 14, 12, 30)
        b.append(c)
        x += w + 8
    b.append(mono(28, 284, "synced from LeetCode by LeetHub", 13, MUTED))
    return svg(W, H, "".join(b), label="LeetCode in C++: %d problems solved (%d easy, %d medium, %d hard)"
               % (total, lc["easy"], lc["medium"], lc["hard"]))


def tonic_visual(slug, x, y, w, h):
    """A tiny animated picture for one problem."""
    cx, cy = x + w / 2, y + h / 2
    if "cosine" in slug:
        ox, oy = cx - 36, cy + 24
        return ('<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="%s" stroke-width="3" stroke-linecap="round"/>'
                '<g><line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="%s" stroke-width="3" stroke-linecap="round"/>'
                '<animateTransform attributeName="transform" type="rotate" values="-14 %.0f %.0f;-62 %.0f %.0f;-14 %.0f %.0f" dur="5s" '
                'calcMode="spline" keyTimes="0;0.5;1" keySplines="0.4 0 0.6 1;0.4 0 0.6 1" repeatCount="indefinite"/></g>'
                '<circle cx="%.0f" cy="%.0f" r="4" fill="%s"/>'
                % (ox, oy, ox + 78, oy, TEAL, ox, oy, ox + 74, oy, AMBER, ox, oy, ox, oy, ox, oy, ox, oy, TEXT)
                + mono(ox + 22, oy - 8, "θ", 15, MUTED, 600))
    if "dot" in slug:
        out = []
        for i in range(3):
            px = cx - 44 + i * 44
            out.append('<circle cx="%.0f" cy="%.0f" r="9" fill="%s"/><circle cx="%.0f" cy="%.0f" r="9" fill="%s"/>'
                       '<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f" stroke="%s" stroke-width="2.5" opacity="0.2">'
                       '<animate attributeName="opacity" values="0.2;1;0.2;0.2" keyTimes="0;0.15;0.3;1" dur="3s" begin="%.1fs" repeatCount="indefinite"/></line>'
                       % (px, cy - 20, TEAL, px, cy + 20, AMBER, px, cy - 9, px, cy + 9, TEXT, i * 0.6))
        return "".join(out)
    if "transpose" in slug:
        a, bb = [], []
        for r in range(2):
            for c in range(3):
                a.append('<rect x="%.0f" y="%.0f" width="18" height="18" rx="4" fill="%s"/>' % (cx - 34 + c * 24, cy - 22 + r * 24, TEAL if r == 0 else AMBER))
                bb.append('<rect x="%.0f" y="%.0f" width="18" height="18" rx="4" fill="%s"/>' % (cx - 22 + r * 24, cy - 34 + c * 24, TEAL if r == 0 else AMBER))
        return ('<g>%s<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;0.4;0.5;0.9;1" dur="5s" repeatCount="indefinite"/></g>'
                '<g opacity="0">%s<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.4;0.5;0.9;1" dur="5s" repeatCount="indefinite"/></g>'
                % ("".join(a), "".join(bb)))
    out = []
    for r in range(3):
        for c in range(3):
            out.append('<rect x="%.0f" y="%.0f" width="16" height="16" rx="4" fill="%s" opacity="0.5">'
                       '<animate attributeName="opacity" values="0.3;1;0.3" dur="2.4s" begin="%.1fs" repeatCount="indefinite"/></rect>'
                       % (cx - 30 + c * 22, cy - 30 + r * 22, TEAL if (r + c) % 2 else AMBER, (r + c) * 0.25))
    return "".join(out)


def tensortonic(tt):
    W, H = 590, 310
    probs = tt["problems"]
    b = [card(W, H)]
    b.append(text(28, 50, "TensorTonic", 26, TEXT, 700))
    c, w = chip(W - 28 - 82, 26, "NumPy", TEAL, 15, 14, 32)
    b.append(c)
    b.append(text(26, 128, str(len(probs)), 68, TEAL, 800))
    nx = 26 + len(str(len(probs))) * 40 + 14
    b.append(text(nx, 104, "ML building blocks", 18, MUTED) + text(nx, 127, "written from scratch", 18, MUTED))
    show = probs[-3:] if len(probs) > 3 else probs
    tw = (W - 56 - 2 * 12) / 3.0
    for i, slug in enumerate(show):
        x = 28 + i * (tw + 12)
        b.append('<rect x="%.0f" y="150" width="%.0f" height="96" rx="10" fill="%s" stroke="%s"/>' % (x, tw, SURF, LINE))
        b.append(tonic_visual(slug, x, 150, tw, 96))
        lab = slug.replace("-", " ")
        if len(lab) > 19:
            lab = lab[:18] + "."
        b.append(mono(x + tw / 2, 268, lab, 13, TEXT, 500, "middle"))
    extra = len(probs) - len(show)
    b.append(mono(28, 294, ("and %d more, " % extra if extra > 0 else "") + "verified on tensortonic.com", 13, MUTED))
    return svg(W, H, "".join(b), label="TensorTonic: %d ML building blocks written from scratch in NumPy: %s"
               % (len(probs), ", ".join(p.replace("-", " ") for p in probs)))


# ------------------------------------------------------------------ toolbox
ELEMENTS = [
    # symbol, name, group, still learning?
    ("Py", "Python", "lang", 0), ("C+", "C++", "lang", 0), ("Dx", "DAX", "lang", 0), ("Np", "NumPy", "data", 0),
    ("Pd", "pandas", "data", 0), ("Ju", "Jupyter", "data", 0), ("Mp", "Matplotlib", "data", 0),
    ("Bi", "Power BI", "data", 0), ("Sk", "scikit-learn", "ml", 0), ("Xg", "XGBoost", "ml", 0), ("To", "PyTorch", "ml", 0),
    ("St", "statsmodels", "ml", 0), ("Pr", "Prophet", "ml", 0), ("Mf", "MLflow", "ml", 0),
    ("Fa", "FastAPI", "ops", 0), ("Dv", "DVC", "ops", 0), ("Pt", "pytest", "ops", 0), ("Ga", "GitHub Actions", "ops", 0),
    ("Gt", "Git", "ops", 0), ("Dk", "Docker", "ops", 1), ("K8", "Kubernetes", "ops", 1),
]
GROUPS = {"lang": ("languages", SUN), "data": ("data", TEAL), "ml": ("modelling", "#A7F3D0"), "ops": ("shipping it", ORANGE)}


def periodic():
    W, H = 1200, 546
    b = [card(W, H)]
    tw, th, gap, x0, y0 = 140, 132, 18, 56, 36
    for i, (sym, name, grp, learning) in enumerate(ELEMENTS):
        col = GROUPS[grp][1]
        x, y = x0 + (i % 7) * (tw + gap), y0 + (i // 7) * (th + gap)
        dash = ' stroke-dasharray="6 6"' if learning else ""
        b.append('<rect x="%d" y="%d" width="%d" height="%d" rx="14" fill="%s" fill-opacity="0.07" stroke="%s" stroke-width="1.6" stroke-opacity="0.75"%s>'
                 '<animate attributeName="fill-opacity" values="0.07;0.22;0.07;0.07" keyTimes="0;0.08;0.16;1" dur="7s" begin="%.2fs" repeatCount="indefinite"/></rect>'
                 % (x, y, tw, th, col, col, dash, i * 0.35))
        b.append(mono(x + 14, y + 26, str(i + 1), 13, MUTED))
        b.append(text(x + tw / 2, y + 82, sym, 50, col, 800, anchor="middle"))
        b.append(mono(x + tw / 2, y + 113, name, 14, TEXT, 500, "middle"))
    ly = y0 + 3 * (th + gap) + 24
    x = x0
    for key in ("lang", "data", "ml", "ops"):
        lab, col = GROUPS[key]
        b.append('<rect x="%d" y="%d" width="14" height="14" rx="4" fill="%s"/>' % (x, ly - 12, col) + mono(x + 22, ly, lab, 15, TEXT))
        x += 22 + len(lab) * 9.2 + 34
    b.append('<rect x="%d" y="%d" width="14" height="14" rx="4" fill="none" stroke="%s" stroke-width="1.6" stroke-dasharray="3 3"/>' % (x, ly - 12, MUTED)
             + mono(x + 22, ly, "dashed = learning on the job right now", 15, MUTED))
    return svg(W, H, "".join(b), label="Toolbox as a periodic table: " + ", ".join(e[1] for e in ELEMENTS)
               + ". Docker and Kubernetes are the ones being learned now.")


# -------------------------------------------------------- contribution array
def array(days):
    W, H = 1200, 372
    total = sum(d["count"] for d in days)
    active = sum(1 for d in days if d["count"] > 0)
    best = max(d["count"] for d in days)
    longest = run = 0
    for d in days:
        run = run + 1 if d["count"] > 0 else 0
        longest = max(longest, run)
    first = datetime.date.fromisoformat(days[0]["date"])
    start = first - datetime.timedelta(days=(first.weekday() + 1) % 7)
    defs = ('<linearGradient id="sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
            '<stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.13"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
            '<clipPath id="cc"><rect x="74" y="150" width="%d" height="137" rx="3"/></clipPath>'
            % (((datetime.date.fromisoformat(days[-1]["date"]) - start).days // 7 + 1) * 20 - 3))
    b = [card(W, H)]
    stats = [(str(total), "contributions in the last year", AMBER), (str(active), "days with commits", TEAL),
             (str(longest), "longest streak, in days", AMBER), (str(best), "most in a single day", TEAL)]
    for i, (num, lab, col) in enumerate(stats):
        x = 62 + i * 278
        b.append(text(x, 78, num, 50, col, 800))
        b.append(text(x + len(num) * 30 + 12, 62, lab.split(",")[0] if "," in lab else " ".join(lab.split()[:2]), 16, TEXT))
        b.append(text(x + len(num) * 30 + 12, 82, lab.split(",")[1].strip() if "," in lab else " ".join(lab.split()[2:]), 16, MUTED))
    fills = ["#0F1C28", "#6B3F07", "#B4670A", "#F59E0B", "#FDE68A"]
    cs, gx, gy = 20, 74, 150
    g = ['<g transform="translate(34 0) skewX(-8)">']
    last_month = None
    for d in days:
        dt = datetime.date.fromisoformat(d["date"])
        col, row = (dt - start).days // 7, (dt.weekday() + 1) % 7
        x, y = gx + col * cs, gy + row * cs
        if dt.day <= 7 and row == 0 and dt.month != last_month:
            g.append(mono(x, gy - 12, dt.strftime("%b"), 13, MUTED))
            last_month = dt.month
        lv = d["level"]
        g.append('<rect x="%d" y="%d" width="17" height="17" rx="3" fill="%s" stroke="%s" stroke-width="1"/>'
                 % (x, y, fills[lv], "#1C3140" if lv == 0 else fills[lv]))
        if lv >= 3:
            g.append('<rect x="%d" y="%d" width="17" height="17" rx="3" fill="#FFFFFF" opacity="0">'
                     '<animate attributeName="opacity" values="0;0.5;0" dur="2.6s" begin="%.1fs" repeatCount="indefinite"/></rect>' % (x, y, (col % 9) * 0.3))
    g.append('<g clip-path="url(#cc)"><rect x="%d" y="%d" width="200" height="144" fill="url(#sw)">'
             '<animate attributeName="x" values="%d;%d" dur="7s" repeatCount="indefinite"/></rect></g>'
             % (gx - 220, gy - 2, gx - 220, gx + 54 * cs))
    g.append("</g>")
    b.append("".join(g))
    b.append(mono(62, 338, "one panel = one day.  the brighter the panel, the more I committed.", 14, MUTED))
    b.append(mono(1010, 338, "less", 13, MUTED, 500, "end"))
    for i, f in enumerate(fills):
        b.append('<rect x="%d" y="325" width="15" height="15" rx="3" fill="%s" stroke="%s"/>' % (1020 + i * 20, f, "#1C3140" if i == 0 else f))
    b.append(mono(1126, 338, "more", 13, MUTED))
    return svg(W, H, "".join(b), defs, "Contribution calendar drawn as a solar panel array: %d contributions in the last year, "
               "%d days with commits, longest streak %d days, best day %d." % (total, active, longest, best)), total


# ------------------------------------------------------------------- footer
def footer():
    W, H = 1200, 214
    defs = ('<linearGradient id="fs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0D1117"/>'
            '<stop offset="0.757" stop-color="#2B1A0E"/><stop offset="0.758" stop-color="#0A0F18"/><stop offset="1" stop-color="#0D1117"/></linearGradient>'
            '<radialGradient id="fg" gradientUnits="userSpaceOnUse" cx="600" cy="162" r="300"><stop offset="0" stop-color="%s" stop-opacity="0.5"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
            '<clipPath id="fc"><rect width="%d" height="%d" rx="18"/></clipPath><clipPath id="up"><rect width="%d" height="162"/></clipPath>'
            % (AMBER, AMBER, W, H, W))
    b = ['<g clip-path="url(#fc)"><rect width="%d" height="%d" fill="url(#fs)"/>' % (W, H),
         '<g clip-path="url(#up)"><rect width="%d" height="%d" fill="url(#fg)"/>' % (W, H),
         rays(600, 162, 52, 68, 16, SUN, 2.5, 0.6, 90),
         '<circle cx="600" cy="162" r="42" fill="%s"><animate attributeName="cy" values="162;170;162" dur="9s" repeatCount="indefinite"/></circle></g>' % SUN,
         '<line x1="0" y1="162" x2="%d" y2="162" stroke="%s" stroke-opacity="0.6"/>' % (W, AMBER)]
    for i, (hw, yy) in enumerate(((46, 172), (34, 181), (22, 190), (12, 199))):
        b.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="3" stroke-linecap="round" opacity="0.5">'
                 '<animate attributeName="opacity" values="0.15;0.7;0.15" dur="3s" begin="%.1fs" repeatCount="indefinite"/></line>'
                 % (600 - hw, yy, 600 + hw, yy, SUN, i * 0.4))
    b.append(text(600, 44, "Thanks for stopping by", 24, TEXT, 700, anchor="middle"))
    b.append(mono(600, 70, "may your data be clean and your pipelines green", 15, MUTED, 500, "middle"))
    b.append("</g>")
    return svg(W, H, "".join(b), defs, "Thanks for stopping by. May your data be clean and your pipelines green.")


# ------------------------------------------------------------------- readme
def badge(label, message, color, logo, url, alt):
    q = lambda s: s.replace("-", "--").replace("_", "__").replace(" ", "_")
    src = ("https://img.shields.io/badge/%s-%s-%s?style=for-the-badge&logo=%s&logoColor=white&labelColor=0D1117"
           % (q(label), q(message), color, logo))
    return '<a href="%s"><img src="%s" alt="%s" /></a>' % (url, src, alt)


def readme(data, total, projects):
    gh = "https://github.com/%s" % USER
    lc = data["leetcode"]
    solved = lc["easy"] + lc["medium"] + lc["hard"]
    probs = data["tensortonic"]["problems"]
    links = [badge("GitHub", "Follow", "F59E0B", "github", gh, "Follow on GitHub")]
    if LINKS["linkedin"]:
        links.append(badge("LinkedIn", "Connect", "2DD4BF", "linkedin", LINKS["linkedin"], "LinkedIn"))
    if LINKS["leetcode"]:
        links.append(badge("LeetCode", "Profile", "FBBF24", "leetcode", LINKS["leetcode"], "LeetCode profile"))
    if LINKS["tensortonic"]:
        links.append(badge("TensorTonic", "Verified profile", "2DD4BF", "numpy", LINKS["tensortonic"], "TensorTonic profile"))
    if LINKS["email"]:
        links.append(badge("Email", "Say hi", "FB923C", "gmail", "mailto:" + LINKS["email"], "Email"))
    links = "\n".join(links)

    cards, plain = [], []
    for spec, repo, when in projects:
        url = "%s/%s" % (gh, repo["name"])
        alt = "%s. %s %s %s Last commit %s." % (spec["title"], spec["desc"][0], spec["desc"][1], spec["part"], when)
        row = "\n".join(badge(a, b, c, logo, ("https://github.com/" + b) if suffix is None else url + suffix, label)
                        for a, b, c, logo, suffix, label in spec["badges"])
        cards.append('<a href="%s"><img src="assets/%s.svg" width="100%%" alt="%s" /></a>\n\n%s' % (url, spec["slug"], esc(alt), row))
        plain.append("- **[%s](%s)** (last commit %s): %s" % (spec["title"], url, when, spec["plain"]))

    out = """<!-- Built by scripts/build_profile.py. Edit that file, not this one. -->
<div align="center">

<img src="assets/header.svg" width="100%" alt="{name}: data science student, MLOps in practice" />

<img src="assets/typing.svg" width="100%" alt="{typing}" />

{links}

</div>

<img src="assets/sec-about.svg" width="100%" alt="About" />

<div align="center"><img src="assets/notebook.svg" width="100%" alt="A notebook about me. Focus: data analytics, forecasting and MLOps. Built: an aviation dashboard, an ML service, a forecasting study and an MLOps pipeline. Practising: ML maths from scratch in NumPy and DSA in C++." /></div>

<img src="assets/sec-projects.svg" width="100%" alt="Projects, newest commit first" />

<div align="center">

{cards}

<sub>Every project gets the same card. They are sorted by latest commit on GitHub, and the order updates itself every day.</sub>

</div>

<img src="assets/sec-practice.svg" width="100%" alt="Practice log" />

<div align="center">

<a href="{gh}/{leet}"><img src="assets/leetcode.svg" width="49%" alt="LeetCode in C++: {solved} problems solved" /></a>
<a href="{gh}/{tonic}"><img src="assets/tensortonic.svg" width="49%" alt="TensorTonic: {nprob} ML building blocks written from scratch in NumPy" /></a>

<sub>These two cards count for themselves. They refresh every day from the repos.</sub>

</div>

<img src="assets/sec-toolbox.svg" width="100%" alt="Toolbox" />

<div align="center"><img src="assets/periodic.svg" width="100%" alt="Toolbox: {tools}" /></div>

<img src="assets/sec-array.svg" width="100%" alt="Solar array" />

<div align="center"><img src="assets/array.svg" width="100%" alt="My contribution year drawn as a solar panel array: {total} contributions in the last year" /></div>

<details>
<summary><b>Plain-text version</b></summary>
<br/>

- **Who:** {name}, a computer science student on the data science track.
- **Focus:** data analytics, forecasting and MLOps.
- **Practice:** [{solved} LeetCode problems in C++]({gh}/{leet}) and [{nprob} ML building blocks from scratch]({gh}/{tonic}).
- **Tools:** {tools}.

**Projects, newest commit first**

{plain}

</details>

<img src="assets/sec-connect.svg" width="100%" alt="Say hello" />

<div align="center">

{links}

<img src="assets/footer.svg" width="100%" alt="Thanks for stopping by. May your data be clean and your pipelines green." />

</div>
"""
    for key, value in (("name", NAME), ("typing", "; ".join(TYPING)), ("links", links), ("gh", gh),
                       ("cards", "\n\n<br/>\n\n".join(cards)), ("plain", "\n".join(plain)),
                       ("leet", LEET_REPO), ("tonic", TONIC_REPO), ("solved", str(solved)), ("nprob", str(len(probs))),
                       ("total", str(total)), ("tools", ", ".join(e[1] for e in ELEMENTS))):
        out = out.replace("{%s}" % key, value)
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(out)


def main():
    data = load_data()
    write("header.svg", header())
    write("typing.svg", typing())
    for i, (slug, title, tag) in enumerate((
            ("about", "About", "whoami"), ("projects", "Projects", "newest commit first"),
            ("practice", "Practice log", "reps, counted daily"), ("toolbox", "Toolbox", "the elements I work with"),
            ("array", "Solar array", "my year of commits"), ("connect", "Say hello", "inbox is open")), 1):
        write("sec-%s.svg" % slug, section(i, title, tag))
    write("notebook.svg", notebook())
    projects = []
    for repo in data["projects"]:
        spec = PROJECTS.get(repo["name"]) or auto_spec(repo)
        when = nice_date(repo["pushed"])
        write(spec["slug"] + ".svg", project_card(spec, when))
        projects.append((spec, repo, when))
    write("leetcode.svg", leetcode(data["leetcode"]))
    write("tensortonic.svg", tensortonic(data["tensortonic"]))
    write("periodic.svg", periodic())
    arr, total = array(data["contributions"])
    write("array.svg", arr)
    write("footer.svg", footer())
    for old in os.listdir(ASSETS):            # drop pictures no section uses any more
        if old.endswith(".svg") and old not in WRITTEN:
            os.remove(os.path.join(ASSETS, old))
    readme(data, total, projects)
    print("built: %d contributions, %d LeetCode, %d TensorTonic" % (
        total, sum(data["leetcode"][k] for k in ("easy", "medium", "hard")), len(data["tensortonic"]["problems"])))
    print("projects, newest first: " + ", ".join("%s (%s)" % (r["name"], w) for _, r, w in projects))


if __name__ == "__main__":
    main()
