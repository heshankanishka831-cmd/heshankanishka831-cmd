import html
import json
import math
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = "heshankanishka831-cmd"
DISPLAY_NAME = "Heshan Menikge"
FULL_NAME = "Heshan Kanishka Menikge"
TAGLINE = "typescript · java · go · react"
ABOUT_LINES = [
    "Full-stack dev from Kandy, Sri Lanka.",
    "BSc (Hons) Information Technology, SLIIT.",
    "Building web, backend &amp; mobile apps.",
]
NOW_PROMPT = "heshan.now()"
NOW_COMMENT = "shipping Imanya Fancy Goods &amp; Year 3"

PORTFOLIO_URL = "https://my-project-01-three.vercel.app"
LINKEDIN_URL = "https://www.linkedin.com/in/heshan-menikge-9310a4319"
EMAIL_URL = "mailto:heshankanishka831@gmail.com"
GITHUB_URL = f"https://github.com/{USERNAME}"

# Fallback curated metadata for Heshan's scanned repositories
REPO_META = {
    "Imanya-fancy-goods": {
        "title": "Imanya Fancy Goods",
        "desc": "Import & wholesale platform — storefront + full back office",
        "stack": "TypeScript · Go · PostgreSQL · React",
        "live": "https://imanya-fancy-goods.vercel.app",
    },
    "My-project-05": {
        "title": "Tool Rental & Inventory",
        "desc": "Multi-role MERN system with transfers & staff chatbot",
        "stack": "React · Express · MongoDB · Node.js",
        "live": None,
    },
    "My-project-04": {
        "title": "Passport Issuing System",
        "desc": "Java web app with payments, PDF invoices & helpdesk",
        "stack": "Java · Servlets · JSP · MySQL",
        "live": None,
    },
    "My-project-06": {
        "title": "Vehicle Service Manager",
        "desc": "Service booking & workshop management web platform",
        "stack": "PHP · Laravel · Tailwind · Vite",
        "live": None,
    },
    "My-project-01": {
        "title": "Developer Portfolio",
        "desc": "Responsive portfolio with projects, QR code & CV PDF",
        "stack": "HTML5 · CSS3 · Vercel",
        "live": "https://my-project-01-three.vercel.app",
    },
    "IT24102195-WMT-Lab09": {
        "title": "Campus Food API",
        "desc": "RESTful backend service for campus food ordering",
        "stack": "Express 5 · Mongoose · MongoDB",
        "live": None,
    },
    "My-project-02": {
        "title": "Spring Boot CRUD App",
        "desc": "Spring Boot 3 REST CRUD web service starter",
        "stack": "Java 17 · Spring Boot 3 · Maven",
        "live": None,
    },
    "-My-project-03": {
        "title": "Interactive Quiz App",
        "desc": "Lightweight browser quiz with instant scoring",
        "stack": "JavaScript · HTML · CSS",
        "live": "https://my-project-03-eta.vercel.app",
    },
}

LANG_COLORS = [
    "#6ee7c8",  # mint-cyan (top language)
    "#38bdf8",  # sky blue
    "#818cf8",  # indigo/purple
    "#64748b",  # muted slate blue
    "#475569",  # deeper slate
    "#334155",  # other
]

BASE_HEADERS = {
    "User-Agent": f"profile-readme-generator/{USERNAME}",
}


def http_get(url: str) -> str:
    headers = dict(BASE_HEADERS)
    if "api.github.com" in url:
        headers["Accept"] = "application/vnd.github+json"
        if os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_repos_and_languages():
    repos_raw = json.loads(
        http_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=pushed")
    )
    repos = [r for r in repos_raw if not r.get("fork") and r["name"].lower() != USERNAME.lower()]
    lang_totals = {}
    for r in repos:
        try:
            langs = json.loads(http_get(r["languages_url"]))
            for lang, b in langs.items():
                lang_totals[lang] = lang_totals.get(lang, 0) + b
        except Exception:
            if r.get("language"):
                lang_totals[r["language"]] = lang_totals.get(r["language"], 0) + 1
    return repos, lang_totals


def fetch_contributions():
    page = http_get(f"https://github.com/users/{USERNAME}/contributions")
    tips = dict(
        re.findall(r'for="contribution-day-component-([^"]+)"[^>]*>([^<]+)</tool-tip>', page)
    )
    tds = re.findall(
        r'<td[^>]*?id="contribution-day-component-([^"\s]+)"[^>]*?data-date="(\d{4}-\d{2}-\d{2})"[^>]*>',
        page,
    )
    if not tds:
        tds = [
            (b, a)
            for a, b in re.findall(
                r'<td[^>]*?data-date="(\d{4}-\d{2}-\d{2})"[^>]*?id="contribution-day-component-([^"\s]+)"[^>]*>',
                page,
            )
        ]

    days = []
    for cid, dt in tds:
        tip = html.unescape(tips.get(cid, "")).strip()
        m = re.match(r"^(\d+)\s+contribution", tip)
        cnt = int(m.group(1)) if m else 0
        days.append((dt, cnt))

    days.sort(key=lambda x: x[0])
    # Keep last 365 days ending at latest date
    if len(days) > 365:
        days = days[-365:]

    total = sum(c for _, c in days)
    active_days = sum(1 for _, c in days if c > 0)
    best_day_date, best_day_count = max(days, key=lambda x: x[1]) if days else ("", 0)

    # Current streak (allow today to be 0 if yesterday had commits)
    cur_streak = 0
    for i, (_, c) in enumerate(reversed(days)):
        if c > 0:
            cur_streak += 1
        elif i == 0:
            continue
        else:
            break

    longest_streak = 0
    run = 0
    for _, c in days:
        if c > 0:
            run += 1
            if run > longest_streak:
                longest_streak = run
        else:
            run = 0

    # Group into 52 weekly buckets (7 days each, aligned to end)
    weekly = []
    padded = list(days)
    while len(padded) < 364:
        first_dt = datetime.strptime(padded[0][0], "%Y-%m-%d").date() - timedelta(days=1)
        padded.insert(0, (first_dt.isoformat(), 0))
    last_364 = padded[-364:]
    for w in range(52):
        chunk = last_364[w * 7 : (w + 1) * 7]
        weekly.append(sum(c for _, c in chunk))

    peak_week = max(weekly) if weekly else 0
    return {
        "days": days,
        "weekly": weekly,
        "total": total,
        "active_days": active_days,
        "best_day": best_day_count,
        "best_day_date": best_day_date,
        "current_streak": cur_streak,
        "longest_streak": longest_streak,
        "peak_week": peak_week,
    }


def lerp_hex(c1, c2, t):
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    return f"#{int(r1+(r2-r1)*t):02x}{int(g1+(g2-g1)*t):02x}{int(b1+(b2-b1)*t):02x}"


def build_ascii_surface_svg(origin_x, origin_y, cols=62, rows=26, char_w=5.5, char_h=7.8, font_size=9.0):
    """
    Generate a 3D rippling ASCII surface plot (with z-buffer occlusion and
    indigo -> cyan -> mint gradient coloring) matching the hero terminal aesthetic.
    """
    chars = " .:-=+*#%X"
    grid = [[" " for _ in range(cols)] for _ in range(rows)]
    zcol = [[None for _ in range(cols)] for _ in range(rows)]
    depth = [[-1e9 for _ in range(cols)] for _ in range(rows)]

    # Render a dense parametric surface patch with multi-crest wave interference
    steps = 135
    for i in range(steps):
        u = (i / (steps - 1)) * 2.0 - 1.0
        for j in range(steps):
            v = (j / (steps - 1)) * 2.0 - 1.0
            r2 = u * u * 0.92 + v * v * 1.08
            if r2 > 1.04:
                continue
            r = math.sqrt(r2)
            # Twin-peak rippling organic surface
            z = (
                0.56 * math.sin(u * 3.8 + 0.4) * math.cos(v * 2.6 - 0.3)
                + 0.48 * math.cos(r * 4.8 - 0.6) * math.exp(-r2 * 0.95)
                + 0.30 * math.exp(-((u + 0.34) ** 2 + (v + 0.28) ** 2) * 3.4)
                - 0.22 * math.exp(-((u - 0.38) ** 2 + (v - 0.16) ** 2) * 3.2)
            )
            angle_y = -0.38
            angle_x = 0.72
            x1 = u * math.cos(angle_y) - v * math.sin(angle_y)
            y1 = u * math.sin(angle_y) + v * math.cos(angle_y)

            sy = y1 * math.cos(angle_x) - z * math.sin(angle_x)
            sz = y1 * math.sin(angle_x) + z * math.cos(angle_x)

            cx = int(round((x1 * 0.46 + 0.50) * (cols - 1)))
            cy = int(round((sy * 0.44 + 0.52) * (rows - 1)))
            if 0 <= cx < cols and 0 <= cy < rows:
                if sz > depth[cy][cx]:
                    depth[cy][cx] = sz
                    norm_z = max(0.0, min(1.0, (z + 0.68) / 1.48))
                    idx = int(norm_z * (len(chars) - 1))
                    # Add crisp isometric contour striping
                    ridge = 1 if abs((z * 4.2) % 1.0 - 0.5) > 0.35 else 0
                    idx = min(len(chars) - 1, max(1, idx + ridge))
                    grid[cy][cx] = chars[idx]

                    # Color ramp: left-upper violet/indigo ridge -> cyan/teal mid -> mint crest
                    wave_tint = max(0.0, min(1.0, 0.58 - u * 0.38 - v * 0.30))
                    if norm_z > 0.74:
                        color = lerp_hex("#4ad8c4", "#8ef7de", (norm_z - 0.74) / 0.26)
                    elif wave_tint > 0.64 and z > 0.05:
                        color = lerp_hex("#527ed1", "#8c72f7", (wave_tint - 0.64) / 0.36)
                    elif norm_z > 0.44:
                        color = lerp_hex("#2d8ba3", "#58cdb9", (norm_z - 0.44) / 0.30)
                    else:
                        color = lerp_hex("#1c4158", "#2f7a92", norm_z / 0.44)
                    zcol[cy][cx] = color

    lines = []
    for r in range(rows):
        if all(c == " " for c in grid[r]):
            continue
        spans = []
        cur_color = None
        buf = []
        for c_idx in range(cols):
            ch = grid[r][c_idx]
            col = zcol[r][c_idx] or "#24495e"
            if ch == " ":
                col = cur_color or "#24495e"
            if col != cur_color and buf:
                text_seg = html.escape("".join(buf))
                spans.append(f'<tspan fill="{cur_color}">{text_seg}</tspan>')
                buf = []
            cur_color = col
            buf.append(ch)
        if buf:
            text_seg = html.escape("".join(buf))
            spans.append(f'<tspan fill="{cur_color}">{text_seg}</tspan>')
        y_px = origin_y + r * char_h
        lines.append(
            f'  <text x="{origin_x:.1f}" y="{y_px:.1f}" xml:space="preserve" '
            f'font-family="\'SFMono-Regular\', Consolas, \'Liberation Mono\', Menlo, monospace" '
            f'font-size="{font_size}" letter-spacing="0.15">{"".join(spans)}</text>'
        )
    return "\n".join(lines)


def smooth_area_paths(values, x0, y0, width, height):
    """Build smooth cubic-bezier area chart path & line path using sqrt scale."""
    n = len(values)
    if n == 0:
        return "", ""
    scaled = [math.sqrt(max(0, v)) for v in values]
    smooth = []
    for i in range(n):
        w_sum = 0.0
        v_sum = 0.0
        for k, wt in [(-2, 0.08), (-1, 0.22), (0, 0.40), (1, 0.22), (2, 0.08)]:
            idx = max(0, min(n - 1, i + k))
            v_sum += scaled[idx] * wt
            w_sum += wt
        smooth.append(v_sum / w_sum)
    max_sm = max(smooth) if max(smooth) > 0 else 1.0

    pts = []
    for i, val in enumerate(smooth):
        px = x0 + (i / max(1, n - 1)) * width
        py = y0 + height - (val / max_sm) * (height - 16) - 3
        pts.append((px, py))

    line_d = f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = max(y0 + 4, min(y0 + height, p1[1] + (p2[1] - p0[1]) / 6.0))
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = max(y0 + 4, min(y0 + height, p2[1] - (p3[1] - p1[1]) / 6.0))
        line_d += f" C {c1x:.2f} {c1y:.2f}, {c2x:.2f} {c2y:.2f}, {p2[0]:.2f} {p2[1]:.2f}"

    area_d = line_d + f" L {pts[-1][0]:.2f} {y0 + height:.2f} L {pts[0][0]:.2f} {y0 + height:.2f} Z"
    return line_d, area_d


def generate_hero_wide(contrib):
    w, h = 900, 408
    ascii_svg = build_ascii_surface_svg(origin_x=64, origin_y=120, cols=62, rows=26, char_w=5.5, char_h=7.6, font_size=9.1)
    line_d, area_d = smooth_area_paths(contrib["weekly"], x0=472, y0=197, width=368, height=96)
    total_str = f"{contrib['total']:,}"
    raw_prompt_plain = f"> {NOW_PROMPT} # {html.unescape(NOW_COMMENT)}"
    cursor_x = 38 + len(raw_prompt_plain) * 6.88 + 6
    now_str = f'&gt; {NOW_PROMPT} <tspan fill="#5c6672"># {NOW_COMMENT}</tspan>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{DISPLAY_NAME}: GitHub profile terminal overview">
  <defs>
    <style>
      .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
      .cursor {{ animation: blink 1.15s steps(2, start) infinite; }}
      @keyframes blink {{ 0%, 55% {{ opacity: 1; }} 56%, 100% {{ opacity: 0.12; }} }}
    </style>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4de8c2" stop-opacity="0.46"/>
      <stop offset="65%" stop-color="#2da694" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#0b181b" stop-opacity="0.0"/>
    </linearGradient>
    <linearGradient id="bgGlow" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#060c12"/>
      <stop offset="100%" stop-color="#04070b"/>
    </linearGradient>
    <filter id="glowLine" x="-5%" y="-20%" width="110%" height="140%">
      <feGaussianBlur stdDeviation="2.0" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <!-- Outer Terminal Window -->
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="#0b0f14" stroke="#222a35" stroke-width="1.2"/>

  <!-- Title bar -->
  <circle cx="24" cy="22" r="5.5" fill="#ff5f57"/>
  <circle cx="42" cy="22" r="5.5" fill="#febc2e"/>
  <circle cx="60" cy="22" r="5.5" fill="#28c840"/>
  <text x="{w/2}" y="26" text-anchor="middle" class="mono" font-size="11.5" fill="#6e7985">~/{USERNAME}</text>
  <line x1="1" y1="40" x2="{w-1}" y2="40" stroke="#1b222c" stroke-width="1"/>

  <!-- Main inner panel -->
  <rect x="20" y="56" width="{w-40}" height="284" rx="9" fill="url(#bgGlow)" stroke="#1b222c" stroke-width="1"/>

  <!-- Vertical divider -->
  <line x1="450" y1="78" x2="450" y2="320" stroke="#1a222c" stroke-width="1"/>

  <!-- Left column: Name + ASCII Surface + Stack -->
  <text x="235" y="96" text-anchor="middle" class="mono" font-size="16" font-weight="700" fill="#f0f6fc" letter-spacing="0.4">{DISPLAY_NAME}</text>
{ascii_svg}
  <text x="235" y="324" text-anchor="middle" class="mono" font-size="10.5" fill="#687686" letter-spacing="0.6">{TAGLINE}</text>

  <!-- Right column: About -->
  <text x="472" y="92" class="mono" font-size="12" font-weight="700" fill="#f0f6fc">About</text>
  <text x="472" y="114" class="mono" font-size="11.8" fill="#a8b3bf">{ABOUT_LINES[0]}</text>
  <text x="472" y="133" class="mono" font-size="11.8" fill="#a8b3bf">{ABOUT_LINES[1]}</text>
  <text x="472" y="152" class="mono" font-size="11.8" fill="#a8b3bf">{ABOUT_LINES[2]}</text>

  <!-- Right column: Contributions curve -->
  <text x="472" y="182" class="mono" font-size="12" font-weight="700" fill="#f0f6fc">Contributions</text>
  <text x="840" y="182" text-anchor="end" class="mono" font-size="11.5" fill="#7f8c99">{total_str} this year</text>

  <rect x="466" y="191" width="380" height="106" rx="7" fill="#060a0f" stroke="#1a222c" stroke-width="1"/>
  <!-- Dotted horizontal guides -->
  <line x1="472" y1="218" x2="840" y2="218" stroke="#182029" stroke-width="1" stroke-dasharray="2 4"/>
  <line x1="472" y1="244" x2="840" y2="244" stroke="#182029" stroke-width="1" stroke-dasharray="2 4"/>
  <line x1="472" y1="270" x2="840" y2="270" stroke="#182029" stroke-width="1" stroke-dasharray="2 4"/>

  <path d="{area_d}" fill="url(#areaGrad)"/>
  <path d="{line_d}" fill="none" stroke="#5be6c8" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" filter="url(#glowLine)"/>

  <text x="472" y="324" class="mono" font-size="10.2" fill="#5c6773">52 weeks · square-root scale</text>
  <text x="840" y="324" text-anchor="end" class="mono" font-size="10.2" fill="#5c6773">updated every 6h</text>

  <!-- Prompt bar -->
  <rect x="20" y="352" width="{w-40}" height="38" rx="8" fill="#060a0f" stroke="#1b222c" stroke-width="1"/>
  <text x="38" y="375" class="mono" font-size="12.5" fill="#e6edf3">{now_str}</text>
  <rect class="cursor" x="{cursor_x:.1f}" y="363" width="8.5" height="16" rx="1" fill="#2de8ba"/>
</svg>
'''


def generate_hero_mobile(contrib):
    w, h = 460, 560
    ascii_svg = build_ascii_surface_svg(origin_x=52, origin_y=110, cols=62, rows=26, char_w=5.7, char_h=7.2, font_size=8.6)
    line_d, area_d = smooth_area_paths(contrib["weekly"], x0=42, y0=386, width=376, height=84)
    total_str = f"{contrib['total']:,}"
    m_prompt_plain = f"> {NOW_PROMPT} # Kandy, SL"
    m_cursor_x = 32 + len(m_prompt_plain) * 6.95 + 5

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{DISPLAY_NAME}: GitHub profile terminal overview">
  <defs>
    <style>
      .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
      .cursor {{ animation: blink 1.15s steps(2, start) infinite; }}
      @keyframes blink {{ 0%, 55% {{ opacity: 1; }} 56%, 100% {{ opacity: 0.12; }} }}
    </style>
    <linearGradient id="areaGradM" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4de8c2" stop-opacity="0.46"/>
      <stop offset="100%" stop-color="#0b181b" stop-opacity="0.0"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="#0b0f14" stroke="#222a35" stroke-width="1.2"/>
  <circle cx="22" cy="21" r="5" fill="#ff5f57"/>
  <circle cx="38" cy="21" r="5" fill="#febc2e"/>
  <circle cx="54" cy="21" r="5" fill="#28c840"/>
  <text x="{w/2}" y="25" text-anchor="middle" class="mono" font-size="11" fill="#6e7985">~/{USERNAME}</text>
  <line x1="1" y1="38" x2="{w-1}" y2="38" stroke="#1b222c" stroke-width="1"/>

  <rect x="16" y="52" width="{w-32}" height="446" rx="9" fill="#05090e" stroke="#1b222c" stroke-width="1"/>
  <text x="{w/2}" y="86" text-anchor="middle" class="mono" font-size="16" font-weight="700" fill="#f0f6fc">{DISPLAY_NAME}</text>
{ascii_svg}
  <text x="{w/2}" y="302" text-anchor="middle" class="mono" font-size="10.5" fill="#687686">{TAGLINE}</text>

  <line x1="34" y1="316" x2="{w-34}" y2="316" stroke="#1a222c" stroke-width="1"/>
  <text x="36" y="338" class="mono" font-size="11.5" font-weight="700" fill="#f0f6fc">About</text>
  <text x="36" y="356" class="mono" font-size="10.8" fill="#a8b3bf">{ABOUT_LINES[0]} {ABOUT_LINES[1]}</text>

  <text x="36" y="378" class="mono" font-size="11.5" font-weight="700" fill="#f0f6fc">Contributions</text>
  <text x="{w-36}" y="378" text-anchor="end" class="mono" font-size="10.8" fill="#7f8c99">{total_str} this year</text>
  <rect x="36" y="384" width="388" height="88" rx="6" fill="#060a0f" stroke="#1a222c" stroke-width="1"/>
  <path d="{area_d}" fill="url(#areaGradM)"/>
  <path d="{line_d}" fill="none" stroke="#5be6c8" stroke-width="2" stroke-linejoin="round"/>
  <text x="36" y="488" class="mono" font-size="9.5" fill="#5c6773">52 weeks · sqrt scale</text>
  <text x="{w-36}" y="488" text-anchor="end" class="mono" font-size="9.5" fill="#5c6773">updated every 6h</text>

  <rect x="16" y="508" width="{w-32}" height="36" rx="8" fill="#060a0f" stroke="#1b222c" stroke-width="1"/>
  <text x="32" y="530" class="mono" font-size="11.5" fill="#e6edf3">&gt; {NOW_PROMPT} <tspan fill="#5c6672"># Kandy, SL</tspan></text>
  <rect class="cursor" x="{m_cursor_x:.1f}" y="519" width="8" height="15" rx="1" fill="#2de8ba"/>
</svg>
'''


def compute_top_languages(lang_totals):
    total = sum(lang_totals.values()) or 1
    items = sorted(lang_totals.items(), key=lambda x: -x[1])
    raw_entries = []
    for i, (name, b) in enumerate(items[:4]):
        raw_entries.append((name, b / total * 100.0, LANG_COLORS[i]))
    other_bytes = sum(v for _, v in items[4:])
    if other_bytes > 0:
        raw_entries.append(("other", other_bytes / total * 100.0, LANG_COLORS[4]))

    # Largest-remainder method so rounded integer percentages always sum to 100
    floors = [int(p) for _, p, _ in raw_entries]
    remainder = 100 - sum(floors)
    order = sorted(range(len(raw_entries)), key=lambda idx: -(raw_entries[idx][1] - floors[idx]))
    for idx in order[:remainder]:
        floors[idx] += 1

    return [(raw_entries[i][0], raw_entries[i][1], floors[i], raw_entries[i][2]) for i in range(len(raw_entries))]


def donut_segments_svg(langs, cx, cy, r=48, stroke_w=11):
    circ = 2 * math.pi * r
    offset = 0.0
    gap = 2.0
    parts = []
    # Background ring
    parts.append(
        f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#161f29" stroke-width="{stroke_w}"/>'
    )
    for name, pct, _, color in langs:
        seg = max(0.0, (pct / 100.0) * circ - gap)
        parts.append(
            f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" '
            f'stroke-width="{stroke_w}" stroke-dasharray="{seg:.2f} {circ - seg:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += (pct / 100.0) * circ
    return "\n".join(parts)


def weekly_bars_svg(weekly, x0, y_bottom, total_w, max_h):
    n = len(weekly)
    peak = max(weekly) if weekly and max(weekly) > 0 else 1
    step = total_w / max(1, n)
    bar_w = max(2.0, step - 1.8)
    parts = []
    for i, v in enumerate(weekly):
        bx = x0 + i * step
        bh = 2.5 if v == 0 else max(4.0, (v / peak) * max_h)
        by = y_bottom - bh
        is_peak = v == peak and peak > 0
        if is_peak:
            fill = "#63f0cf"
        elif v == 0:
            fill = "#19222d"
        else:
            intensity = v / peak
            fill = lerp_hex("#224956", "#42b5a8", intensity)
        parts.append(f'  <rect x="{bx:.2f}" y="{by:.2f}" width="{bar_w:.2f}" height="{bh:.2f}" rx="1" fill="{fill}"/>')
    return "\n".join(parts)


def heatmap_svg(days, x0, y0, weeks=16, cell=11.5, gap=3.8):
    total_cells = weeks * 7
    recent = days[-total_cells:]
    if len(recent) < total_cells:
        recent = [("", 0)] * (total_cells - len(recent)) + recent
    max_c = max((c for _, c in recent), default=1) or 1
    parts = []
    for col in range(weeks):
        for row in range(7):
            idx = col * 7 + row
            _, cnt = recent[idx]
            rx = x0 + col * (cell + gap)
            ry = y0 + row * (cell + gap)
            if cnt == 0:
                fill = "#16202a"
            else:
                # Sqrt-scaled intensity for nicer visual distribution
                t = math.sqrt(cnt / max_c)
                if t > 0.72:
                    fill = "#6cf0d0"
                elif t > 0.45:
                    fill = "#42bfa9"
                elif t > 0.22:
                    fill = "#2d8a80"
                else:
                    fill = "#20595a"
            parts.append(f'  <rect x="{rx:.1f}" y="{ry:.1f}" width="{cell}" height="{cell}" rx="2.4" fill="{fill}"/>')
    return "\n".join(parts)


def generate_stats_wide(contrib, repos, lang_totals):
    w, h = 900, 276
    card_w = 276
    card_h = 240
    cy = 18
    c1_x, c2_x, c3_x = 18, 312, 606

    langs = compute_top_languages(lang_totals)
    top_name, _, top_pct_int, _ = langs[0] if langs else ("Code", 0, 0, "#6ee7c8")
    bars = weekly_bars_svg(contrib["weekly"], x0=c1_x + 20, y_bottom=cy + 196, total_w=card_w - 40, max_h=80)
    donut = donut_segments_svg(langs, cx=c2_x + 76, cy=cy + 122, r=46, stroke_w=10.5)
    hmap = heatmap_svg(contrib["days"], x0=c3_x + 19, y0=cy + 104, weeks=16, cell=11.0, gap=3.9)

    legend_parts = []
    for i, (name, _, pct_int, color) in enumerate(langs):
        ly = cy + 88 + i * 21
        short = name if len(name) <= 10 else name[:9] + "…"
        legend_parts.append(
            f'  <rect x="{c2_x + 148}" y="{ly - 8}" width="7.5" height="7.5" rx="1.8" fill="{color}"/>'
        )
        legend_parts.append(
            f'  <text x="{c2_x + 162}" y="{ly}" class="mono" font-size="11" fill="#d0d7de" font-weight="{"700" if i==0 else "400"}">{html.escape(short)}</text>'
        )
        legend_parts.append(
            f'  <text x="{c2_x + card_w - 20}" y="{ly}" text-anchor="end" class="mono" font-size="11" fill="{"#f0f6fc" if i==0 else "#8b949e"}" font-weight="{"700" if i==0 else "400"}">{pct_int}%</text>'
        )
    legend_svg = "\n".join(legend_parts)

    total_str = f"{contrib['total']:,}"
    repo_count = len(repos)
    day_word = "day" if contrib["current_streak"] == 1 else "days"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub statistics cards: contributions, languages, and streak">
  <defs>
    <style>
      .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
    </style>
  </defs>

  <!-- Outer container -->
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="#06090e" stroke="#1e2631" stroke-width="1.2"/>

  <!-- Card 01: CONTRIBUTIONS -->
  <rect x="{c1_x}" y="{cy}" width="{card_w}" height="{card_h}" rx="9" fill="#0b0f14" stroke="#1f2733" stroke-width="1"/>
  <text x="{c1_x + 20}" y="{cy + 26}" class="mono" font-size="9.5" fill="#707b87" letter-spacing="1.4">CONTRIBUTIONS</text>
  <text x="{c1_x + card_w - 20}" y="{cy + 26}" text-anchor="end" class="mono" font-size="9.5" fill="#4f5966">01</text>
  <text x="{c1_x + 20}" y="{cy + 76}" class="mono" font-size="38" font-weight="700" fill="#f0f6fc" letter-spacing="-1">{total_str}</text>
  <text x="{c1_x + 20}" y="{cy + 98}" class="mono" font-size="10.2" fill="#6f7b87">last 365 days · {contrib['active_days']} active</text>
{bars}
  <text x="{c1_x + 20}" y="{cy + 221}" class="mono" font-size="9.5" fill="#525d69">52 weeks</text>
  <text x="{c1_x + card_w - 20}" y="{cy + 221}" text-anchor="end" class="mono" font-size="9.5" fill="#52e0bf">peak {contrib['peak_week']}/wk</text>

  <!-- Card 02: LANGUAGES -->
  <rect x="{c2_x}" y="{cy}" width="{card_w}" height="{card_h}" rx="9" fill="#0b0f14" stroke="#1f2733" stroke-width="1"/>
  <text x="{c2_x + 20}" y="{cy + 26}" class="mono" font-size="9.5" fill="#707b87" letter-spacing="1.4">LANGUAGES</text>
  <text x="{c2_x + card_w - 20}" y="{cy + 26}" text-anchor="end" class="mono" font-size="9.5" fill="#4f5966">02</text>
{donut}
  <text x="{c2_x + 76}" y="{cy + 123}" text-anchor="middle" class="mono" font-size="17" font-weight="700" fill="#f0f6fc">{top_pct_int}%</text>
  <text x="{c2_x + 76}" y="{cy + 139}" text-anchor="middle" class="mono" font-size="9.5" fill="#7d8895">{html.escape(top_name.lower())}</text>
{legend_svg}
  <text x="{c2_x + 20}" y="{cy + 221}" class="mono" font-size="9.5" fill="#525d69">{repo_count} public repos</text>

  <!-- Card 03: STREAK -->
  <rect x="{c3_x}" y="{cy}" width="{card_w}" height="{card_h}" rx="9" fill="#0b0f14" stroke="#1f2733" stroke-width="1"/>
  <text x="{c3_x + 20}" y="{cy + 26}" class="mono" font-size="9.5" fill="#707b87" letter-spacing="1.4">STREAK</text>
  <text x="{c3_x + card_w - 20}" y="{cy + 26}" text-anchor="end" class="mono" font-size="9.5" fill="#4f5966">03</text>
  <text x="{c3_x + 20}" y="{cy + 76}" class="mono" font-size="38" font-weight="700" fill="#f0f6fc">{contrib['current_streak']}<tspan font-size="12" font-weight="400" fill="#7d8895" dx="8">{day_word}</tspan></text>
  <text x="{c3_x + 20}" y="{cy + 95}" class="mono" font-size="9.8" fill="#6f7b87">current · longest {contrib['longest_streak']}d · best day {contrib['best_day']}</text>
{hmap}
  <text x="{c3_x + 20}" y="{cy + 221}" class="mono" font-size="9.5" fill="#525d69">16 weeks</text>
  <text x="{c3_x + card_w - 20}" y="{cy + 221}" text-anchor="end" class="mono" font-size="9.5" fill="#525d69">less <tspan fill="#2d8a80">■</tspan> more</text>
</svg>
'''


def generate_stats_mobile(contrib, repos, lang_totals):
    w, h = 460, 692
    card_w = 428
    card_h = 212
    cx = 16
    langs = compute_top_languages(lang_totals)
    top_name, _, top_pct_int, _ = langs[0] if langs else ("Code", 0, 0, "#6ee7c8")
    bars = weekly_bars_svg(contrib["weekly"], x0=cx + 22, y_bottom=186, total_w=card_w - 44, max_h=62)
    donut = donut_segments_svg(langs, cx=cx + 104, cy=360, r=46, stroke_w=10.5)

    cell_m = 13.5
    gap_m = 4.2
    hmap_w = 16 * cell_m + 15 * gap_m
    hmap = heatmap_svg(contrib["days"], x0=(w - hmap_w) / 2, y0=548, weeks=16, cell=cell_m, gap=gap_m)
    day_word = "day" if contrib["current_streak"] == 1 else "days"

    legend_parts = []
    for i, (name, _, pct_int, color) in enumerate(langs):
        ly = 330 + i * 20
        legend_parts.append(f'  <rect x="206" y="{ly - 8}" width="8" height="8" rx="2" fill="{color}"/>')
        legend_parts.append(f'  <text x="222" y="{ly}" class="mono" font-size="11.5" fill="#d0d7de">{html.escape(name)}</text>')
        legend_parts.append(f'  <text x="418" y="{ly}" text-anchor="end" class="mono" font-size="11.5" fill="#f0f6fc">{pct_int}%</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub statistics cards">
  <defs>
    <style>
      .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
    </style>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="#06090e" stroke="#1e2631" stroke-width="1.2"/>

  <!-- Card 01 -->
  <rect x="{cx}" y="16" width="{card_w}" height="{card_h}" rx="9" fill="#0b0f14" stroke="#1f2733" stroke-width="1"/>
  <text x="{cx+20}" y="42" class="mono" font-size="10" fill="#707b87" letter-spacing="1.4">CONTRIBUTIONS</text>
  <text x="{cx+card_w-20}" y="42" text-anchor="end" class="mono" font-size="10" fill="#4f5966">01</text>
  <text x="{cx+20}" y="86" class="mono" font-size="36" font-weight="700" fill="#f0f6fc">{contrib['total']:,}</text>
  <text x="{cx+20}" y="106" class="mono" font-size="10.5" fill="#6f7b87">last 365 days · {contrib['active_days']} active</text>
{bars}
  <text x="{cx+20}" y="210" class="mono" font-size="10" fill="#525d69">52 weeks</text>
  <text x="{cx+card_w-20}" y="210" text-anchor="end" class="mono" font-size="10" fill="#52e0bf">peak {contrib['peak_week']}/wk</text>

  <!-- Card 02 -->
  <rect x="{cx}" y="242" width="{card_w}" height="{card_h}" rx="9" fill="#0b0f14" stroke="#1f2733" stroke-width="1"/>
  <text x="{cx+20}" y="268" class="mono" font-size="10" fill="#707b87" letter-spacing="1.4">LANGUAGES</text>
  <text x="{cx+card_w-20}" y="268" text-anchor="end" class="mono" font-size="10" fill="#4f5966">02</text>
{donut}
  <text x="{cx+104}" y="361" text-anchor="middle" class="mono" font-size="17" font-weight="700" fill="#f0f6fc">{top_pct_int}%</text>
  <text x="{cx+104}" y="377" text-anchor="middle" class="mono" font-size="9.5" fill="#7d8895">{html.escape(top_name.lower())}</text>
{chr(10).join(legend_parts)}
  <text x="{cx+20}" y="436" class="mono" font-size="10" fill="#525d69">{len(repos)} public repos</text>

  <!-- Card 03 -->
  <rect x="{cx}" y="468" width="{card_w}" height="208" rx="9" fill="#0b0f14" stroke="#1f2733" stroke-width="1"/>
  <text x="{cx+20}" y="494" class="mono" font-size="10" fill="#707b87" letter-spacing="1.4">STREAK</text>
  <text x="{cx+card_w-20}" y="494" text-anchor="end" class="mono" font-size="10" fill="#4f5966">03</text>
  <text x="{cx+20}" y="532" class="mono" font-size="30" font-weight="700" fill="#f0f6fc">{contrib['current_streak']}<tspan font-size="12" font-weight="400" fill="#7d8895" dx="8">{day_word}</tspan></text>
  <text x="{cx+card_w-20}" y="530" text-anchor="end" class="mono" font-size="10" fill="#6f7b87">longest {contrib['longest_streak']}d · best {contrib['best_day']}</text>
{hmap}
</svg>
'''


def generate_icons(icons_dir):
    os.makedirs(icons_dir, exist_ok=True)
    frame = (
        '<rect x="1" y="1" width="42" height="42" rx="9" fill="#0b0f14" '
        'stroke="#2a3340" stroke-width="1.2"/>'
    )
    icons = {
        "web.svg": f'''<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44" role="img" aria-label="Portfolio">
  {frame}
  <g fill="none" stroke="#c9d1d9" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="22" cy="22" r="8.5"/>
    <path d="M13.5 22h17"/>
    <ellipse cx="22" cy="22" rx="3.8" ry="8.5"/>
  </g>
</svg>
''',
        "linkedin.svg": f'''<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44" role="img" aria-label="LinkedIn">
  {frame}
  <text x="22" y="27.5" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="#c9d1d9">in</text>
</svg>
''',
        "mail.svg": f'''<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44" role="img" aria-label="Email">
  {frame}
  <g fill="none" stroke="#c9d1d9" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
    <rect x="13" y="15.5" width="18" height="13" rx="2"/>
    <path d="M14 16.8l8 6 8-6"/>
  </g>
</svg>
''',
        "github.svg": f'''<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44" role="img" aria-label="GitHub">
  {frame}
  <path fill="#c9d1d9" d="M22 13.5a8.5 8.5 0 0 0-2.69 16.56c.42.08.58-.18.58-.4v-1.42c-2.36.51-2.86-1.14-2.86-1.14-.39-.98-.94-1.24-.94-1.24-.77-.52.06-.51.06-.51.85.06 1.3.87 1.3.87.75 1.3 1.98.92 2.46.7.08-.55.3-.92.54-1.14-1.88-.21-3.86-.94-3.86-4.18 0-.92.33-1.68.87-2.27-.09-.21-.38-1.07.08-2.24 0 0 .71-.23 2.34.87a8.1 8.1 0 0 1 4.26 0c1.62-1.1 2.33-.87 2.33-.87.46 1.17.17 2.03.09 2.24.54.59.87 1.35.87 2.27 0 3.25-1.99 3.96-3.88 4.17.31.26.58.78.58 1.57v2.33c0 .22.15.49.58.4A8.5 8.5 0 0 0 22 13.5z"/>
</svg>
''',
    }
    for fname, content in icons.items():
        with open(os.path.join(icons_dir, fname), "w", encoding="utf-8") as f:
            f.write(content)


def generate_projects_md(repos, updated_label, version_tag):
    priority = [
        "Imanya-fancy-goods",
        "My-project-05",
        "My-project-04",
        "My-project-06",
        "My-project-01",
        "IT24102195-WMT-Lab09",
        "My-project-02",
        "-My-project-03",
    ]
    by_name = {r["name"]: r for r in repos}
    ordered = [by_name[n] for n in priority if n in by_name]
    for r in repos:
        if r["name"] not in priority:
            ordered.append(r)

    rows = []
    for r in ordered[:8]:
        name = r["name"]
        meta = REPO_META.get(name, {})
        title = meta.get("title", name)
        desc = meta.get("desc") or (r.get("description") or "Project repository")
        stack = meta.get("stack") or (r.get("language") or "—")
        live = meta.get("live") or r.get("homepage")
        links = f"[Code]({r['html_url']})"
        if live:
            links += f" · [Live]({live})"
        rows.append(f"| **{title}** | {desc} | `{stack}` | {links} |")

    table = "\n".join(rows)
    return f"""<picture>
  <source media="(max-width: 700px)" srcset="hero.svg?v={version_tag}" />
  <img src="hero-wide.svg?v={version_tag}" width="100%" alt="{DISPLAY_NAME}: Full-stack developer from Kandy, Sri Lanka, BSc (Hons) Information Technology at SLIIT. Rippling ASCII surface plot beside weekly GitHub contributions." />
</picture>

<a href="https://github.com/{USERNAME}?tab=repositories">
<picture>
  <source media="(max-width: 700px)" srcset="stats.svg?v={version_tag}" />
  <img src="stats-wide.svg?v={version_tag}" width="100%" alt="Contributions in the last year, top languages across public repositories, and current streak" />
</picture>
</a>

<p align="center">
  <a href="{PORTFOLIO_URL}"><img src="icons/web.svg" width="44" alt="Portfolio" /></a>
  <a href="{LINKEDIN_URL}"><img src="icons/linkedin.svg" width="44" alt="LinkedIn" /></a>
  <a href="{EMAIL_URL}"><img src="icons/mail.svg" width="44" alt="Email" /></a>
  <a href="{GITHUB_URL}"><img src="icons/github.svg" width="44" alt="GitHub" /></a>
</p>

<br />

<details>
<summary><b>&#x25B8; Selected Projects ({len(ordered)} public repos)</b></summary>

<br />

| Project | Description | Stack | Links |
| :--- | :--- | :--- | :--- |
{table}

</details>

<p align="right"><sub>Last refreshed: {updated_label}</sub></p>
"""


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    now_utc = datetime.now(timezone.utc)
    updated_label = now_utc.strftime("%b %d, %Y · %H:%M UTC")
    version_tag = int(now_utc.timestamp())

    print(f"Fetching GitHub data for {USERNAME}...")
    repos, lang_totals = fetch_repos_and_languages()
    contrib = fetch_contributions()

    print(
        f"Repos: {len(repos)} | Contributions: {contrib['total']} "
        f"| Active: {contrib['active_days']} | Peak wk: {contrib['peak_week']} "
        f"| Streak: {contrib['current_streak']}d (longest {contrib['longest_streak']}d, best day {contrib['best_day']})"
    )

    with open(os.path.join(root, "hero-wide.svg"), "w", encoding="utf-8") as f:
        f.write(generate_hero_wide(contrib))
    with open(os.path.join(root, "hero.svg"), "w", encoding="utf-8") as f:
        f.write(generate_hero_mobile(contrib))
    with open(os.path.join(root, "stats-wide.svg"), "w", encoding="utf-8") as f:
        f.write(generate_stats_wide(contrib, repos, lang_totals))
    with open(os.path.join(root, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(generate_stats_mobile(contrib, repos, lang_totals))
    generate_icons(os.path.join(root, "icons"))
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write(generate_projects_md(repos, updated_label, version_tag))

    print(f"All SVGs, icons, and README.md generated successfully ({updated_label})!")


if __name__ == "__main__":
    main()
