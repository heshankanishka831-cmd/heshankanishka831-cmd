"""Build the animated GitHub profile dashboard SVGs and README.

Generates:
  hero-wide.svg / hero.svg    dark terminal window with monochrome ASCII art on the left,
                              About + live Timeline contribution wave (from timeline-readme.vercel.app)
                              embedded in a side panel on the right, and a typing prompt bar
  stats-wide.svg / stats.svg  three ember-themed activity cards: Contributions (pixel grid),
                              Languages (byte-weighted ring), and Streak (pixel flame + bars)
  icons/*.svg                 minimal animated dark link buttons
  README.md                   responsive <picture> embeds, clickable Timeline link, icons & projects

Standard library only. Set GITHUB_TOKEN to raise the GitHub API rate limit.
Run: python tools/build.py
"""

import datetime as dt
import html
import json
import math
import os
import re
import time
import urllib.request
from pathlib import Path

USER = "heshankanishka831-cmd"
ROOT = Path(__file__).resolve().parent.parent

# Dark terminal + Timeline ember palette
OUTER_BG = "#0b0d10"
PANEL_BG = "#06080b"
WAVE_BG = "#02070a"
BORDER = "#242931"
BORDER_SUBTLE = "#1a1f26"
TEXT = "#d0d7de"
WHITE = "#f0f3f6"
MUTED = "#8b949e"
DIM = "#5c6570"

# Ember shades matching timeline-readme.vercel.app
EMBER = "#ff6a3d"
EMBER_LIGHT = "#ff9a58"
EMBER_PEACH = "#ffd0ae"
EMBER_MID = "#b84423"
EMBER_DARK = "#592214"
EMBER_CELL = "#15191f"

LANG_COLORS = [EMBER, EMBER_LIGHT, "#e5b887", "#6e7681", "#3b424d"]

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
CH = 0.602  # approximate monospace glyph advance per px of font size

IDENTITY = {
    "name": "Heshan Menikge",
    "about": [
        "Full-stack dev from Kandy, Sri Lanka.",
        "BSc (Hons) Information Technology, SLIIT.",
        "Building web, backend & mobile apps.",
    ],
    "art_label": "Full-stack · Kandy, LK",
    "caption_right": "yes, that's me surfing on my contributions",
    "prompt": 'heshan.now()  # "shipping Imanya Fancy Goods & Year 3"',
}

LINKS = [
    ("web", "https://my-project-01-three.vercel.app", "Portfolio"),
    ("linkedin", "https://www.linkedin.com/in/heshan-menikge-9310a4319", "LinkedIn"),
    ("mail", "mailto:heshankanishka831@gmail.com", "Email"),
    ("github", f"https://github.com/{USER}", "GitHub"),
]

PROJECTS = [
    (
        "Imanya Fancy Goods",
        "Import & wholesale platform — storefront + full back office",
        "TypeScript · Go · PostgreSQL · React",
        "https://github.com/heshankanishka831-cmd/Imanya-fancy-goods",
        "https://imanya-fancy-goods.vercel.app",
    ),
    (
        "Tool Rental & Inventory",
        "Multi-role MERN system with transfers & staff chatbot",
        "React · Express · MongoDB · Node.js",
        "https://github.com/heshankanishka831-cmd/My-project-05",
        None,
    ),
    (
        "Passport Issuing System",
        "Java web app with payments, PDF invoices & helpdesk",
        "Java · Servlets · JSP · MySQL",
        "https://github.com/heshankanishka831-cmd/My-project-04",
        None,
    ),
    (
        "Vehicle Service Manager",
        "Service booking & workshop management web platform",
        "PHP · Laravel · Tailwind · Vite",
        "https://github.com/heshankanishka831-cmd/My-project-06",
        None,
    ),
    (
        "Developer Portfolio",
        "Responsive portfolio with projects, QR code & CV PDF",
        "HTML5 · CSS3 · Vercel",
        "https://github.com/heshankanishka831-cmd/My-project-01",
        "https://my-project-01-three.vercel.app",
    ),
    (
        "Campus Food API",
        "RESTful backend service for campus food ordering",
        "Express 5 · Mongoose · MongoDB",
        "https://github.com/heshankanishka831-cmd/IT24102195-WMT-Lab09",
        None,
    ),
    (
        "Spring Boot CRUD App",
        "Spring Boot 3 REST CRUD web service starter",
        "Java 17 · Spring Boot 3 · Maven",
        "https://github.com/heshankanishka831-cmd/My-project-02",
        None,
    ),
    (
        "Interactive Quiz App",
        "Lightweight browser quiz with instant scoring",
        "JavaScript · HTML · CSS",
        "https://github.com/heshankanishka831-cmd/-My-project-03",
        "https://my-project-03-eta.vercel.app",
    ),
]


def get(url, api=False, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": f"profile-builder/{USER}"})
    token = os.environ.get("GITHUB_TOKEN")
    if api and token:
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


# ---------------------------------------------------------------- data

def contributions():
    """Daily counts for the last year, from the public contribution calendar."""
    page = get(f"https://github.com/users/{USER}/contributions")
    pairs = re.findall(
        r'<td[^>]*?data-date="(\d{4}-\d\d-\d\d)"[^>]*?id="([^"]+)"[^>]*>',
        page,
    )
    if not pairs:
        pairs = [
            (d, i)
            for i, d in re.findall(
                r'<td[^>]*?id="([^"]+)"[^>]*?data-date="(\d{4}-\d\d-\d\d)"[^>]*>',
                page,
            )
        ]
    dates = dict(pairs)
    counts = {}
    for target, label in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        tip = html.unescape(label).strip()
        m = re.match(r"(\d+)\s+contribution", tip)
        counts[target] = int(m.group(1)) if m else 0
    return sorted((d, counts.get(i, 0)) for d, i in dates.items())


def repos_and_languages():
    data = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100", api=True))
    repo_list = [r for r in data if not r.get("fork") and r["name"].lower() != USER.lower()]
    lang_totals = {}
    for r in repo_list:
        try:
            langs = json.loads(get(r["languages_url"], api=True))
            for lang, byte_count in langs.items():
                name = lang.replace("Jupyter Notebook", "Jupyter")
                lang_totals[name] = lang_totals.get(name, 0) + byte_count
        except Exception:
            if r.get("language"):
                name = r["language"].replace("Jupyter Notebook", "Jupyter")
                lang_totals[name] = lang_totals.get(name, 0) + 1
    if not lang_totals:
        for r in repo_list:
            if r.get("language"):
                name = r["language"].replace("Jupyter Notebook", "Jupyter")
                lang_totals[name] = lang_totals.get(name, 0) + 1
    return repo_list, lang_totals


def fetch_timeline_wave(width, height, days):
    """Fetch the self-contained animated wave SVG from timeline-readme.vercel.app.

    Inlining it inside a nested <svg> keeps the live animation working on GitHub
    (where external image references inside SVGs are blocked by camo) while
    confining the wave cleanly to the right-side Timeline panel.
    """
    url = f"https://timeline-readme.vercel.app/api/timeline?user={USER}&width={width}&height={height}"
    try:
        raw = get(url, timeout=30).strip()
        if raw.startswith("<svg") and raw.endswith("</svg>") and "data:image/png;base64," in raw:
            # Replace opening <svg ...> attributes so it positions cleanly inside parent SVG
            inner = re.sub(r"^<svg\b[^>]*>", "", raw, count=1)
            inner = inner[:-6]  # strip trailing </svg>
            # Ensure XML-safe ampersands in title/text if any
            return inner
    except Exception as exc:
        print(f"warn: timeline-readme fetch failed ({exc}), using fallback ember wave")
    return fallback_wave(width, height, days)


def fallback_wave(width, height, days):
    """Fallback static ember pixel wave if timeline-readme.vercel.app is unreachable."""
    tail = days[-364:]
    weeks = [sum(v for _, v in tail[i : i + 7]) for i in range(0, 364, 7)]
    top = max(weeks) or 1
    cols = len(weeks)
    cell = 4
    step_x = width / cols
    rows = height // cell
    parts = [f'<rect width="{width}" height="{height}" fill="{WAVE_BG}"/>']
    for i, wv in enumerate(weeks):
        h_rows = max(1, int(round(math.sqrt(wv / top) * (rows - 4))))
        x = i * step_x + (step_x - cell) / 2
        for r in range(h_rows):
            y = height - (r + 1) * cell - 2
            ratio = r / max(h_rows - 1, 1)
            col = EMBER_PEACH if ratio > 0.9 else EMBER_LIGHT if ratio > 0.65 else EMBER if ratio > 0.35 else EMBER_MID
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell-1}" height="{cell-1}" fill="{col}"/>')
    return "".join(parts)


def current_streak(values):
    vals = list(values)
    if vals and vals[-1] == 0:
        vals = vals[:-1]
    n = 0
    for v in reversed(vals):
        if not v:
            break
        n += 1
    return n


def longest_streak(values):
    best = run = 0
    for v in values:
        run = run + 1 if v else 0
        best = max(best, run)
    return best


# ---------------------------------------------------------------- svg helpers

def text(x, y, s, fill=TEXT, size=13, weight=None, anchor=None, extra=""):
    a = f' font-weight="{weight}"' if weight else ""
    a += f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}"{a}{extra}>{s}</text>'


def rise(inner, begin, dy=8, dur=0.55):
    return (
        f'<g opacity="0" transform="translate(0 {dy})">{inner}'
        f'<animate attributeName="opacity" to="1" begin="{begin:.2f}s" dur="{dur}s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" to="0 0" begin="{begin:.2f}s" '
        f'dur="{dur}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.2 1"/></g>'
    )


def typed_line(x, y, s, size, begin, cps=30):
    n = len(s)
    dur = n / cps
    w = n * size * CH
    kt = ";".join(f"{k/n:.4f}" for k in range(n + 1))
    vals = ";".join(f"{k*size*CH:.1f}" for k in range(n)) + f";{w+2:.1f}"
    return (
        f'<clipPath id="tp"><rect x="{x}" y="{y-size}" width="0" height="{size*1.5}">'
        f'<animate attributeName="width" begin="{begin:.2f}s" dur="{dur:.2f}s" calcMode="discrete" keyTimes="{kt}" values="{vals}" fill="freeze"/>'
        f'</rect></clipPath>'
        f'<text x="{x}" y="{y}" fill="{TEXT}" font-size="{size}" xml:space="preserve" clip-path="url(#tp)">{html.escape(s)}</text>'
        f'<rect x="{x}" y="{y-size+2}" width="{size*CH*0.9:.1f}" height="{size}" fill="{EMBER}" opacity="0">'
        f'<animate attributeName="x" begin="{begin:.2f}s" dur="{dur:.2f}s" calcMode="discrete" keyTimes="{kt}" '
        f'values="{";".join(f"{x + k*size*CH:.1f}" for k in range(n + 1))}" fill="freeze"/>'
        f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" begin="{begin:.2f}s" repeatCount="indefinite"/></rect>'
    )


# ---------------------------------------------------------------- left 3D ASCII wave

WAVE_RAMP = " .,:-=+*#%@"
WAVE_PEAK = 1.65
WAVE_LOOP = 28


def _wave_surface(x, y, t):
    return (
        0.92 * math.sin(0.82 * x + t)
        + 0.72 * math.cos(0.68 * y - t)
        + 0.42 * math.sin(0.55 * (x + y) + 1.8 * t)
    ) * 1.65 * math.exp(-(x * x + y * y) / 56)


def _wave_project(t, n, yaw=0.60, pitch=0.62, span=6.8):
    cy, sy_ = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    lx, ly, lz = -0.45, 0.35, 0.82
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ll, ly / ll, lz / ll
    dist, eps = 21.0, 1e-3
    for i in range(n):
        x = -span + 2 * span * i / (n - 1)
        for j in range(n):
            y = -span + 2 * span * j / (n - 1)
            if x * x + y * y > span * span:
                continue
            z = _wave_surface(x, y, t)
            fx = (_wave_surface(x + eps, y, t) - _wave_surface(x - eps, y, t)) / (2 * eps)
            fy = (_wave_surface(x, y + eps, t) - _wave_surface(x, y - eps, t)) / (2 * eps)
            x1 = x * cy - y * sy_
            y1 = x * sy_ + y * cy
            dep = y1 * cp - z * sp + dist
            nl = math.sqrt(fx * fx + fy * fy + 1)
            lum = (-fx * lx - fy * ly + lz) / nl
            lum = max(0.0, min(1.0, lum * 0.82 + (z + 3) * 0.05))
            yield x1 / dep, (z * cp + y1 * sp) / dep, dep, z, lum


def _wave_fit(cols, rows, aspect):
    xs, ys = [], []
    for i in range(0, WAVE_LOOP, 2):
        for sx, sy, *_ in _wave_project(i * 2 * math.pi / WAVE_LOOP, 44):
            xs.append(sx)
            ys.append(sy)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    scale = min((cols - 2) / (x1 - x0), (rows - 1) / ((y1 - y0) * aspect))
    ou = (cols - (x1 - x0) * scale) / 2 - x0 * scale
    ov = (rows - (y1 - y0) * scale * aspect) / 2 + y1 * scale * aspect
    return scale, ou, ov, aspect


def _wave_render(t, cols, rows, fitted):
    scale, ou, ov, aspect = fitted
    depth = [[1e9] * cols for _ in range(rows)]
    out = [[" "] * cols for _ in range(rows)]
    hgt = [[0.0] * cols for _ in range(rows)]
    for sx, sy, dep, z, lum in _wave_project(t, 160):
        u = int(ou + sx * scale)
        v = int(ov - sy * scale * aspect)
        if 0 <= u < cols and 0 <= v < rows and dep < depth[v][u]:
            depth[v][u] = dep
            out[v][u] = WAVE_RAMP[1 + int(lum * (len(WAVE_RAMP) - 2))]
            hgt[v][u] = z
    return out, hgt


def ascii_surface(cx, top_y, cols=54, rows=19, fs=9.2, begin=0.2):
    """Crisp, centered 3D rippling ASCII surface in monochrome silver with ember peaks."""
    cw, lh = fs * CH, fs * 1.06
    width = cols * cw
    x0 = cx - width / 2
    fitted = _wave_fit(cols, rows, CH / 1.06)
    chars, hgt = _wave_render(0.85, cols, rows, fitted)
    filled = [r for r in range(rows) if "".join(chars[r]).strip()]
    first, last = filled[0], filled[-1]
    mid_y = top_y + rows * lh / 2

    def row_text(line, ry):
        body = line.strip()
        if not body:
            return ""
        lead = len(line) - len(line.lstrip())
        return (
            f'<text x="{x0 + lead * cw:.1f}" y="{ry:.1f}" '
            f'textLength="{len(body) * cw:.1f}" '
            f'xml:space="preserve">{html.escape(body)}</text>'
        )

    steps = 16
    wave_dur = 4.6
    out = []
    for r in filled:
        ry = top_y + (r + 1) * lh
        lo = "".join(" " if hgt[r][k] > WAVE_PEAK else c for k, c in enumerate(chars[r]))
        hi = "".join(c if hgt[r][k] > WAVE_PEAK else " " for k, c in enumerate(chars[r]))
        d = (r - first) / max(last - first, 1)
        opacity = 1.0 - d * 0.42
        phase = r * 0.44
        amp = 2.0 + 1.4 * math.sin(r * 0.22)
        vals = ";".join(f"0 {amp * math.sin(2 * math.pi * k / steps + phase):.2f}" for k in range(steps + 1))
        start = begin + abs(ry - mid_y) / (rows * lh) * 0.7
        out.append(
            f'<g opacity="0" transform="translate(0 {mid_y - ry:.1f})">'
            f'<animate attributeName="opacity" to="{opacity:.2f}" begin="{start:.2f}s" dur="0.45s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" to="0 0" begin="{start:.2f}s" '
            f'dur="0.95s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.16 1 0.3 1"/>'
            f'<g><animateTransform attributeName="transform" type="translate" values="{vals}" '
            f'dur="{wave_dur}s" begin="{begin + 1.2:.2f}s" repeatCount="indefinite"/>'
            f'<g fill="url(#asciiFlow)">{row_text(lo, ry)}</g>'
            f'<g fill="{EMBER_LIGHT}">{row_text(hi, ry)}</g></g></g>'
        )

    defs = (
        f'<linearGradient id="asciiFlow" x1="{x0:.0f}" y1="0" x2="{x0 + width:.0f}" y2="0" '
        f'gradientUnits="userSpaceOnUse" spreadMethod="repeat">'
        f'<stop offset="0" stop-color="#5c6570"/>'
        f'<stop offset="0.28" stop-color="#a8b3be"/>'
        f'<stop offset="0.5" stop-color="#f0f3f6"/>'
        f'<stop offset="0.72" stop-color="#a8b3be"/>'
        f'<stop offset="1" stop-color="#5c6570"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" from="0 0" '
        f'to="{width:.0f} 0" dur="6.5s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
        f'</linearGradient>'
    )
    return defs, f'<g font-size="{fs}" font-family="{MONO}">{"".join(out)}</g>'


def tech_strip_centered(cx, y):
    """Centered row of 6 crisp minimal monochrome stack glyphs (TS, React, Term, DB, Git, Hex)."""
    glyphs = [
        # TypeScript
        '<rect x="1.2" y="1.2" width="11.6" height="11.6" rx="2" fill="none" stroke="{c}" stroke-width="1.15"/>'
        '<path d="M3.6 5.2 H7.2 M5.4 5.2 V9.8 M10.6 5.8 C10.6 5.1 9.8 4.9 9.1 5.1 C8.3 5.3 8.2 6.4 9.2 6.8 C10.3 7.2 10.6 8.3 9.7 9.1 C8.9 9.7 8.0 9.4 7.8 8.7" fill="none" stroke="{c}" stroke-width="1.05" stroke-linecap="round" stroke-linejoin="round"/>',
        # React atom
        '<circle cx="7" cy="7" r="1.2" fill="{c}"/>'
        '<ellipse cx="7" cy="7" rx="5.8" ry="2.2" fill="none" stroke="{c}" stroke-width="1.0"/>'
        '<ellipse cx="7" cy="7" rx="5.8" ry="2.2" transform="rotate(60 7 7)" fill="none" stroke="{c}" stroke-width="1.0"/>'
        '<ellipse cx="7" cy="7" rx="5.8" ry="2.2" transform="rotate(-60 7 7)" fill="none" stroke="{c}" stroke-width="1.0"/>',
        # Terminal / Backend
        '<rect x="1.2" y="2" width="11.6" height="10" rx="1.8" fill="none" stroke="{c}" stroke-width="1.15"/>'
        '<path d="M3.8 5.2 L5.9 7 L3.8 8.8 M7.2 8.8 H10.1" fill="none" stroke="{c}" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round"/>',
        # Database layers
        '<ellipse cx="7" cy="3.6" rx="4.6" ry="1.7" fill="none" stroke="{c}" stroke-width="1.05"/>'
        '<path d="M2.4 3.6 V7 C2.4 8 4.5 8.8 7 8.8 C9.5 8.8 11.6 8 11.6 7 V3.6 M2.4 7 V10.4 C2.4 11.4 4.5 12.2 7 12.2 C9.5 12.2 11.6 11.4 11.6 10.4 V7" fill="none" stroke="{c}" stroke-width="1.05"/>',
        # Git branch
        '<circle cx="4.2" cy="3.6" r="1.35" fill="none" stroke="{c}" stroke-width="1.15"/>'
        '<circle cx="4.2" cy="10.4" r="1.35" fill="none" stroke="{c}" stroke-width="1.15"/>'
        '<circle cx="9.8" cy="5.5" r="1.35" fill="none" stroke="{c}" stroke-width="1.15"/>'
        '<path d="M4.2 5.0 V9.0 M9.8 6.9 C9.8 8.7 7.2 9.4 5.5 10.0" fill="none" stroke="{c}" stroke-width="1.15"/>',
        # Go / Cloud hexagon
        '<path d="M7 1.3 L12.0 4.2 V9.8 L7 12.7 L2.0 9.8 V4.2 Z" fill="none" stroke="{c}" stroke-width="1.1"/>'
        '<circle cx="7" cy="7" r="1.7" fill="none" stroke="{c}" stroke-width="1.1"/>',
    ]
    step = 26
    total_w = (len(glyphs) - 1) * step + 14
    x0 = cx - total_w / 2
    out = []
    for i, g in enumerate(glyphs):
        out.append(f'<g transform="translate({x0 + i * step:.1f} {y:.1f})">{g.format(c=MUTED)}</g>')
    return "".join(out)


# ---------------------------------------------------------------- hero terminal

def hero(days, narrow=False):
    total = sum(v for _, v in days)
    if narrow:
        w = 720
        px, py, pw, ph = 20, 56, 680, 538
        wave_w, wave_h = 620, 112
        wave_x, wave_y = px + 30, 438
        prompt_y = 612
        h = 686
        art_defs, art_svg = ascii_surface(w / 2, 74, cols=62, rows=19, fs=9.5, begin=0.2)
    else:
        w = 1060
        px, py, pw, ph = 20, 56, 1020, 306
        wave_w, wave_h = 584, 110
        wave_x, wave_y = 420, 204
        prompt_y = 380
        h = 452
        art_defs, art_svg = ascii_surface(200, 82, cols=56, rows=19, fs=9.1, begin=0.2)

    wave_inner = fetch_timeline_wave(wave_w, wave_h, days)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{MONO}">',
        f"<defs>{art_defs}</defs>",
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{OUTER_BG}" stroke="{BORDER}"/>',
    ]
    # Window chrome (subtle monochrome dots + centered path)
    for i in range(3):
        out.append(f'<circle cx="{26 + i * 22}" cy="24" r="6" fill="#2d333b"/>')
    out.append(text(w / 2, 28.5, f"~/{USER}", DIM, 13, anchor="middle"))

    # Inner fieldset frame
    out.append(f'<rect x="{px+0.5}" y="{py+0.5}" width="{pw-1}" height="{ph-1}" rx="8" fill="{PANEL_BG}" stroke="{BORDER}"/>')
    # Legend label cutting cleanly across top-left border
    legend_text = IDENTITY["name"]
    legend_w = len(legend_text) * 13 * CH + 18
    out.append(f'<rect x="{px + 18}" y="{py - 2}" width="{legend_w:.1f}" height="5" fill="{OUTER_BG}"/>')
    out.append(text(px + 27, py + 4.5, legend_text, MUTED, 13))

    if narrow:
        # Top: Centered rippling 3D ASCII surface + label + icons
        out.append(art_svg)
        out.append(rise(text(w / 2, 290, IDENTITY["art_label"], WHITE, 12.5, 600, anchor="middle"), 0.7))
        out.append(rise(tech_strip_centered(w / 2, 302), 0.85))
        # Divider
        out.append(f'<line x1="{px+24}" y1="334" x2="{px+pw-24}" y2="334" stroke="{BORDER_SUBTLE}"/>')
        # About
        out.append(rise(text(px + 30, 360, "About", WHITE, 14, 700), 0.4))
        for i, line in enumerate(IDENTITY["about"][:2]):
            out.append(rise(text(px + 30, 382 + i * 20, html.escape(line), TEXT, 12.5), 0.52 + i * 0.1))
        # Timeline header
        out.append(
            rise(
                text(wave_x, 426, "Timeline", WHITE, 14, 700)
                + text(wave_x + wave_w, 426, f"{total:,} contributions", MUTED, 12.5, anchor="end"),
                0.7,
            )
        )
        # Side-boxed Timeline wave
        out.append(
            f'<rect x="{wave_x-4}" y="{wave_y-4}" width="{wave_w+8}" height="{wave_h+8}" rx="4" fill="{WAVE_BG}" stroke="{BORDER}"/>'
        )
        out.append(
            f'<svg x="{wave_x}" y="{wave_y}" width="{wave_w}" height="{wave_h}" viewBox="0 0 {wave_w} {wave_h}" overflow="hidden">{wave_inner}</svg>'
        )
        # Captions below Timeline
        out.append(
            rise(
                text(wave_x, wave_y + wave_h + 22, "drawn by Timeline &#8599;", DIM, 11.5)
                + text(wave_x + wave_w, wave_y + wave_h + 22, IDENTITY["caption_right"], DIM, 11.5, anchor="end"),
                1.0,
            )
        )
    else:
        # Left column: Centered rippling 3D ASCII surface + label + icons
        left_cx = 200
        out.append(art_svg)
        out.append(rise(text(left_cx, 304, IDENTITY["art_label"], WHITE, 12, 600, anchor="middle"), 0.7))
        out.append(rise(tech_strip_centered(left_cx, 316), 0.85))
        # Vertical divider
        out.append(f'<line x1="382" y1="{py+26}" x2="382" y2="{py+ph-26}" stroke="{BORDER_SUBTLE}"/>')
        # Right column: About
        rx = wave_x
        out.append(rise(text(rx, 92, "About", WHITE, 15, 700), 0.35))
        for i, line in enumerate(IDENTITY["about"]):
            out.append(rise(text(rx, 115 + i * 19, html.escape(line), TEXT, 12.8), 0.45 + i * 0.1))
        # Subtle divider separating About and Timeline
        out.append(f'<line x1="{rx}" y1="168" x2="{rx + wave_w}" y2="168" stroke="{BORDER_SUBTLE}"/>')
        # Right column: Timeline header
        out.append(
            rise(
                text(rx, 192, "Timeline", WHITE, 15, 700)
                + text(rx + wave_w, 192, f"{total:,} contributions", MUTED, 13, anchor="end"),
                0.7,
            )
        )
        # Right-side Timeline box containing the live timeline-readme.vercel.app SVG
        out.append(
            f'<rect x="{wave_x-4}" y="{wave_y-4}" width="{wave_w+8}" height="{wave_h+8}" rx="4" fill="{WAVE_BG}" stroke="{BORDER}"/>'
        )
        out.append(
            f'<svg x="{wave_x}" y="{wave_y}" width="{wave_w}" height="{wave_h}" viewBox="0 0 {wave_w} {wave_h}" overflow="hidden">{wave_inner}</svg>'
        )
        # Caption row beneath wave
        out.append(
            rise(
                text(rx, wave_y + wave_h + 23, "drawn by Timeline &#8599;", DIM, 11.5)
                + text(rx + wave_w, wave_y + wave_h + 23, IDENTITY["caption_right"], DIM, 11.5, anchor="end"),
                1.0,
            )
        )

    # Prompt bar
    out.append(f'<rect x="{px+0.5}" y="{prompt_y+0.5}" width="{pw-1}" height="42" rx="6" fill="{PANEL_BG}" stroke="{BORDER}"/>')
    out.append(text(px + 20, prompt_y + 26, "&gt;", TEXT, 14, 700))
    out.append(typed_line(px + 44, prompt_y + 26, IDENTITY["prompt"], 13.5, 1.3))

    # Footer shortcut line
    out.append(text(px + 6, prompt_y + 62, "? auto-refreshes every 6h", DIM, 11.5))
    out.append(text(px + pw - 6, prompt_y + 62, f"github.com/{USER}", DIM, 11.5, anchor="end"))
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- link icons

ICONS = {
    "web": (
        '<circle cx="10" cy="10" r="7.8" fill="none" stroke="{c}" stroke-width="1.4"/>'
        '<ellipse cx="10" cy="10" rx="3.4" ry="7.8" fill="none" stroke="{c}" stroke-width="1.4"/>'
        '<path d="M2.6 7.5 H17.4 M2.6 12.5 H17.4" stroke="{c}" stroke-width="1.4"/>'
    ),
    "linkedin": (
        '<text x="10" y="15" fill="{c}" font-size="14.5" font-weight="700" text-anchor="middle" '
        'font-family="-apple-system,Helvetica,Arial,sans-serif">in</text>'
    ),
    "mail": (
        '<rect x="2" y="4" width="16" height="12" rx="2" fill="none" stroke="{c}" stroke-width="1.4"/>'
        '<path d="M2.8 5.2 L10 11 L17.2 5.2" fill="none" stroke="{c}" stroke-width="1.4" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "github": (
        '<path transform="translate(2 2)" fill="{c}" d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59'
        'c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 '
        '0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27'
        '-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 '
        '0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82'
        '-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38'
        'A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/>'
    ),
}


def icon_button(kind, delay):
    s = 46
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 {s} {s}">'
        f'<rect x="0.5" y="0.5" width="{s-1}" height="{s-1}" rx="8" fill="{OUTER_BG}" stroke="{BORDER}"/>'
        f'<g opacity="0" transform="translate(13 17)">{ICONS[kind].format(c=TEXT)}'
        f'<animate attributeName="opacity" to="1" begin="{delay:.2f}s" dur="0.45s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" to="13 13" begin="{delay:.2f}s" dur="0.55s" '
        f'fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.2 1"/></g></svg>'
    )


# ---------------------------------------------------------------- ember stat cards

def card_shell(x, y, w, h, title, idx, icon_svg, t0):
    return (
        f'<rect x="{x+0.5}" y="{y+0.5}" width="{w-1}" height="{h-1}" rx="10" fill="{OUTER_BG}" stroke="{BORDER}"/>'
        + rise(
            f'<g transform="translate({x+22:.1f} {y+20:.1f})">{icon_svg}</g>'
            + text(x + 42, y + 31, title, MUTED, 11.5, extra=' letter-spacing="1.6"')
            + text(x + w - 22, y + 31, f"0{idx}", DIM, 11, anchor="end"),
            t0,
            dy=4,
        )
    )


def odometer(x, y, number, size, t0, uid, color=WHITE):
    s = f"{number:,}"
    cw, lh = size * 0.62, size * 1.12
    g = [
        f'<clipPath id="{uid}"><rect x="{x-2}" y="{y-size*0.95:.1f}" width="{len(s)*cw+6:.1f}" height="{size*1.08:.1f}"/></clipPath>',
        f'<g clip-path="url(#{uid})" font-size="{size}" font-weight="700" fill="{color}">',
    ]
    for i, ch in enumerate(s):
        cx = x + i * cw
        if not ch.isdigit():
            g.append(text(cx, y, ch, color, size, 700))
            continue
        d = int(ch)
        stack = list(range(10)) * 2 + list(range(d + 1))
        col = "".join(text(cx, y + k * lh, str(n), color, size, 700) for k, n in enumerate(stack))
        end = -(len(stack) - 1) * lh
        g.append(
            f'<g transform="translate(0 0)">{col}'
            f'<animateTransform attributeName="transform" type="translate" from="0 0" to="0 {end:.1f}" '
            f'begin="{t0 + i*0.08:.2f}s" dur="{1.4 + i*0.12:.2f}s" fill="freeze" calcMode="spline" '
            f'keyTimes="0;1" keySplines="0.15 0.6 0.1 1"/></g>'
        )
    g.append("</g>")
    return "".join(g)


def pixel_flame(x, y, s=3.6):
    """Crisp pixel-art ember flame matching the screenshot aesthetic."""
    art = [
        "   P   ",
        "   EO  ",
        "  EOO  ",
        " EOPEO ",
        "EOPPPOE",
        "EOPPPOE",
        " EOOOE ",
        "  EEE  ",
    ]
    colors = {"E": EMBER, "O": EMBER_LIGHT, "P": EMBER_PEACH}
    parts = []
    for r, row in enumerate(art):
        for c, ch in enumerate(row):
            if ch in colors:
                parts.append(
                    f'<rect x="{x + c*(s+0.7):.1f}" y="{y + r*(s+0.7):.1f}" width="{s}" height="{s}" fill="{colors[ch]}"/>'
                )
    return "".join(parts)


def card_contrib(x, y, w, h, days, t0):
    values = [c for _, c in days]
    total = sum(values)
    avg_wk = round(total / 52)
    tail = days[-182:]  # 26 weeks × 7 days pixel matrix
    nz = sorted(c for _, c in tail if c) or [1]
    q1, q2, q3 = (nz[int(len(nz) * f)] for f in (0.25, 0.55, 0.85))
    icon = (
        '<rect x="0" y="1" width="12" height="12" rx="1.5" fill="none" stroke="#8b949e" stroke-width="1.2"/>'
        '<path d="M4 1 V13 M8 1 V13 M0 5 H12 M0 9 H12" stroke="#8b949e" stroke-width="0.9"/>'
    )
    g = [card_shell(x, y, w, h, "CONTRIBUTIONS", 1, icon, t0)]
    g.append(odometer(x + 22, y + 92, total, 44, t0 + 0.2, "od1"))
    g.append(rise(text(x + 24, y + 116, f"{avg_wk} A WEEK &#183; {sum(1 for v in values if v)} ACTIVE DAYS", DIM, 10.5), t0 + 0.55))

    # Pixel matrix grid
    cols, rows = 26, 7
    gap = 2.6
    cw = (w - 44 - (cols - 1) * gap) / cols
    grid_y = y + 136
    for k, (_, c) in enumerate(tail):
        col, row = divmod(k, rows)
        fill = (
            EMBER_CELL if c == 0
            else EMBER_DARK if c < q1
            else EMBER_MID if c < q2
            else EMBER if c < q3
            else EMBER_LIGHT
        )
        b = t0 + 0.35 + col * 0.025 + row * 0.01
        g.append(
            f'<rect x="{x + 22 + col*(cw+gap):.1f}" y="{grid_y + row*(cw+gap):.1f}" width="{cw:.1f}" height="{cw:.1f}" rx="1.2" fill="{fill}" opacity="0">'
            f'<animate attributeName="opacity" to="1" begin="{b:.2f}s" dur="0.25s" fill="freeze"/></rect>'
        )
    g.append(rise(text(x + 22, y + h - 18, "26 WEEKS", DIM, 10) + text(x + w - 22, y + h - 18, f"PEAK {max(sum(v for _, v in days[-364:][i:i+7]) for i in range(0, 364, 7))}/WK", EMBER_LIGHT, 10, anchor="end"), t0 + 1.2))
    return "".join(g)


def card_langs(x, y, w, h, repo_list, lang_totals, t0):
    sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)
    top = sorted_langs[:4]
    other = sum(v for _, v in sorted_langs[4:])
    if other:
        top.append(("other", other))
    total = sum(v for _, v in top) or 1
    icon = (
        '<path d="M4.5 3 L1 7 L4.5 11 M9.5 3 L13 7 L9.5 11" fill="none" stroke="#8b949e" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    g = [card_shell(x, y, w, h, "LANGUAGES", 2, icon, t0)]
    cx, cy, r = x + 84, y + 132, 48
    circ = 2 * math.pi * r
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{EMBER_CELL}" stroke-width="11"/>')
    start = 0.0
    for i, ((name, c), col) in enumerate(zip(top, LANG_COLORS)):
        seg = circ * c / total
        b = t0 + 0.3 + i * 0.2
        g.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="11" '
            f'stroke-dasharray="0 {circ:.1f}" stroke-dashoffset="{-start:.1f}" transform="rotate(-90 {cx} {cy})">'
            f'<animate attributeName="stroke-dasharray" to="{max(seg-2.5,1):.1f} {circ:.1f}" begin="{b:.2f}s" dur="0.45s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.3 0.7 0.3 1"/></circle>'
        )
        start += seg
        ly = y + 86 + i * 24
        g.append(
            rise(
                f'<rect x="{x+156}" y="{ly-8}" width="8" height="8" rx="1.5" fill="{col}"/>'
                + text(x + 172, ly, html.escape(name), WHITE if i == 0 else MUTED, 12, 700 if i == 0 else None)
                + text(x + w - 22, ly, f"{100*c/total:.0f}%", WHITE if i == 0 else MUTED, 12, anchor="end"),
                b,
            )
        )
    if top:
        lead = top[0]
        g.append(
            rise(
                text(cx, cy + 2, f"{100*lead[1]/total:.0f}%", WHITE, 19, 700, "middle")
                + text(cx, cy + 18, html.escape(lead[0].lower()), MUTED, 9.5, anchor="middle"),
                t0 + 1.0,
            )
        )
    g.append(rise(text(x + 22, y + h - 18, f"{len(repo_list)} PUBLIC REPOS", DIM, 10), t0 + 1.2))
    return "".join(g)


def card_streak(x, y, w, h, days, t0):
    values = [c for _, c in days]
    now, best = current_streak(values), longest_streak(values)
    unit = "DAY" if now == 1 else "DAYS"
    icon = (
        '<path d="M6.5 1 C6.5 1 11 4.8 11 8.2 C11 10.9 8.9 13 6.5 13 C4.1 13 2 10.9 2 8.2 C2 6.3 3.4 4.5 4.2 3.8 C4.2 5.4 5.2 6 5.2 6 C5.2 6 6.5 3.6 6.5 1 Z" fill="none" stroke="#8b949e" stroke-width="1.2" stroke-linejoin="round"/>'
    )
    g = [card_shell(x, y, w, h, "STREAK", 3, icon, t0)]
    g.append(odometer(x + 22, y + 92, now, 44, t0 + 0.3, "od3"))
    nx = x + 28 + len(str(now)) * 44 * 0.62
    g.append(rise(text(nx, y + 92, unit, MUTED, 14), t0 + 0.85))
    g.append(rise(pixel_flame(x + w - 58, y + 58, s=3.6), t0 + 0.7))
    g.append(rise(text(x + 24, y + 118, "CURRENT STREAK", DIM, 10.5), t0 + 0.65))
    g.append(rise(text(x + 24, y + 136, f"LONGEST {best}D &#183; BEST DAY {max(values)}", MUTED, 10.5), t0 + 0.75))

    # Horizontal 28-day pixel streak strip echoing the screenshot's bottom bar
    strip = days[-28:]
    gap = 3
    bw = (w - 44 - (len(strip) - 1) * gap) / len(strip)
    by = y + h - 54
    for i, (_, c) in enumerate(strip):
        fill = EMBER_CELL if c == 0 else EMBER_DARK if c < 3 else EMBER_MID if c < 10 else EMBER
        b = t0 + 0.6 + i * 0.025
        g.append(
            f'<rect x="{x + 22 + i*(bw+gap):.1f}" y="{by:.1f}" width="{bw:.1f}" height="14" rx="1.5" fill="{fill}" opacity="0">'
            f'<animate attributeName="opacity" to="1" begin="{b:.2f}s" dur="0.25s" fill="freeze"/></rect>'
        )
    g.append(rise(text(x + 22, y + h - 18, "LAST 28 DAYS", DIM, 10) + text(x + w - 22, y + h - 18, "LESS &#9642; MORE", DIM, 10, anchor="end"), t0 + 1.25))
    return "".join(g)


def stats(days, repo_list, lang_totals, narrow=False):
    if narrow:
        w, gap = 720, 14
        ch = 248
        h = ch * 3 + gap * 4
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{MONO}">']
        cw = w - 2 * gap
        out.append(card_contrib(gap, gap, cw, ch, days, 0.15))
        out.append(card_langs(gap, gap * 2 + ch, cw, ch, repo_list, lang_totals, 0.35))
        out.append(card_streak(gap, gap * 3 + ch * 2, cw, ch, days, 0.55))
    else:
        w, h, gap = 1060, 248, 16
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{MONO}">']
        cw = (w - gap * 2) / 3
        out.append(card_contrib(0, 0, cw, h, days, 0.15))
        out.append(card_langs(cw + gap, 0, cw, h, repo_list, lang_totals, 0.35))
        out.append(card_streak((cw + gap) * 2, 0, cw, h, days, 0.55))
    out.append("</svg>")
    return "\n".join(out)


def ascii_safe(svg):
    return "".join(c if ord(c) < 128 else f"&#{ord(c)};" for c in svg)


def build_readme(repo_count, ver):
    updated = dt.datetime.now(dt.timezone.utc).strftime("%b %d, %Y · %H:%M UTC")
    icon_lines = "\n".join(
        f'  <a href="{url}"><img src="icons/{kind}.svg?v={ver}" width="46" alt="{label}" /></a>'
        for kind, url, label in LINKS
    )
    rows = []
    for title, desc, stack, code_url, live_url in PROJECTS:
        links = f"[Code]({code_url})"
        if live_url:
            links += f" · [Live]({live_url})"
        rows.append(f"| **{title}** | {desc} | `{stack}` | {links} |")
    table = "\n".join(rows)
    return (
        '<a href="https://timeline-readme.vercel.app">\n'
        "<picture>\n"
        f'  <source media="(max-width: 700px)" srcset="hero.svg?v={ver}" />\n'
        f'  <img src="hero-wide.svg?v={ver}" width="100%" alt="Heshan Menikge: Full-stack developer from Kandy, Sri Lanka, BSc (Hons) Information Technology at SLIIT. Contributions wave drawn by Timeline sits beside About in a dark terminal window." />\n'
        "</picture>\n"
        "</a>\n\n"
        f'<a href="https://github.com/{USER}?tab=repositories">\n'
        "<picture>\n"
        f'  <source media="(max-width: 700px)" srcset="stats.svg?v={ver}" />\n'
        f'  <img src="stats-wide.svg?v={ver}" width="100%" alt="GitHub contributions, top languages, and current streak" />\n'
        "</picture>\n"
        "</a>\n\n"
        '<p align="center">\n'
        f"{icon_lines}\n"
        "</p>\n\n"
        "<br />\n\n"
        "<details>\n"
        f"<summary><b>&#x25B8; Selected Projects ({repo_count} public repos)</b></summary>\n\n"
        "<br />\n\n"
        "| Project | Description | Stack | Links |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"{table}\n\n"
        "</details>\n\n"
        f'<p align="right"><sub>Last refreshed: {updated}</sub></p>\n'
    )


def main():
    days = contributions()[-365:]
    if len(days) < 365:
        raise SystemExit(f"contribution calendar looks wrong ({len(days)} days), not writing")
    rl, lang_totals = repos_and_languages()
    ver = int(time.time())
    (ROOT / "hero-wide.svg").write_text(ascii_safe(hero(days)), encoding="utf-8")
    (ROOT / "hero.svg").write_text(ascii_safe(hero(days, narrow=True)), encoding="utf-8")
    (ROOT / "stats-wide.svg").write_text(ascii_safe(stats(days, rl, lang_totals)), encoding="utf-8")
    (ROOT / "stats.svg").write_text(ascii_safe(stats(days, rl, lang_totals, narrow=True)), encoding="utf-8")
    (ROOT / "icons").mkdir(exist_ok=True)
    for i, (kind, _, _) in enumerate(LINKS):
        (ROOT / "icons" / f"{kind}.svg").write_text(icon_button(kind, 0.25 + i * 0.1), encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme(len(rl), ver), encoding="utf-8")
    print(f"ok: {len(days)} days, {sum(c for _, c in days)} contributions, {len(rl)} repos")


if __name__ == "__main__":
    main()
