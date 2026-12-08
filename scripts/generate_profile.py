#!/usr/bin/env python3
"""
Generate Aaryan Rawat's unique GitHub profile SVGs:
- Split-Hero Telemetry Console with a custom minimalist blinking geometric cat
  emblem (nodding to his cat PFP with zero text) and live 3D ShaderGradient window
- Minimal dark contact chips
- Full-width flagship spotlight card for `athena`
- 6-month daily numbered contribution heatmap powered by 3D ShaderGradient
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

USERNAME = "aaryanrwt"
ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "img"
ASSETS_JSON = Path(__file__).resolve().parent / "shadergradient_assets.json"

FONT_CSS = """
    .s { font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }
    .m { font-family: 'JetBrains Mono', 'Cascadia Mono', 'SFMono-Regular', ui-monospace, Menlo, Consolas, monospace; }
"""

STATIC_GRAD_DEF = """    <linearGradient id="staticAccent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#48F7C6"/>
      <stop offset="55%" stop-color="#33E2F8"/>
      <stop offset="100%" stop-color="#65A6FF"/>
    </linearGradient>"""


def load_sg_assets() -> dict:
    return json.loads(ASSETS_JSON.read_text(encoding="utf-8"))


def animated_style(sg: dict, include_card: bool = True, include_board: bool = False, include_cat: bool = False) -> str:
    frames = sg["frames"]
    css = FONT_CSS
    if include_card:
        card_strip_h = sg["card"]["strip_h"]
        css += (
            f"    @keyframes sgCard {{ from {{ transform: translateY(0); }} to {{ transform: translateY(-{card_strip_h}px); }} }}\n"
            f"    .sg-card {{ animation: sgCard 3.0s steps({frames}) infinite; }}\n"
        )
    if include_board:
        board_strip_h = sg["board"]["strip_h"]
        css += (
            f"    @keyframes sgBoard {{ from {{ transform: translateY(0); }} to {{ transform: translateY(-{board_strip_h}px); }} }}\n"
            f"    .sg-board {{ animation: sgBoard 3.2s steps({frames}) infinite; }}\n"
        )
    if include_cat:
        css += (
            "    @keyframes catBlink {\n"
            "      0%, 44%, 48%, 92%, 96%, 100% { transform: scaleY(1); }\n"
            "      46%, 94% { transform: scaleY(0.08); }\n"
            "    }\n"
            "    @keyframes tailSway {\n"
            "      0%, 100% { transform: rotate(0deg); }\n"
            "      50% { transform: rotate(5deg); }\n"
            "    }\n"
            "    @keyframes earTwitch {\n"
            "      0%, 86%, 92%, 100% { transform: rotate(0deg); }\n"
            "      89% { transform: rotate(-4deg); }\n"
            "    }\n"
            "    .cat-eyes { transform-box: fill-box; transform-origin: center; animation: catBlink 5.2s ease-in-out infinite; }\n"
            "    .cat-tail { transform-box: fill-box; transform-origin: 15% 85%; animation: tailSway 3.6s ease-in-out infinite; }\n"
            "    .cat-ear-r { transform-box: fill-box; transform-origin: bottom left; animation: earTwitch 6.4s ease-in-out infinite; }\n"
        )
    return css + "  "


def http_get(url: str, token: str | None = None) -> str:
    headers = {
        "User-Agent": "aaryanrwt-profile-generator/2.1",
        "Accept": "application/vnd.github+json, text/html",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_graphql_contributions(username: str, token: str) -> tuple[int, list[tuple[str, int]]] | None:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "aaryanrwt-profile-generator/2.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        days: list[tuple[str, int]] = []
        for wk in cal["weeks"]:
            for d in wk["contributionDays"]:
                days.append((d["date"], int(d["contributionCount"])))
        days.sort()
        return int(cal["totalContributions"]), days
    except Exception as exc:
        print(f"GraphQL fallback notice: {exc}")
        return None


def fetch_public_contributions(username: str) -> tuple[int, list[tuple[str, int]]]:
    raw = http_get(f"https://github.com/users/{username}/contributions")
    day_matches = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"', raw)
    tips = dict(re.findall(r'for="([^"]+)"[^>]*>([^<]+)</tool-tip>', raw))
    days: list[tuple[str, int]] = []
    for d_str, cid in day_matches:
        tip = tips.get(cid, "")
        m = re.search(r"([\d,]+)\s+contribution", tip)
        cnt = int(m.group(1).replace(",", "")) if m else 0
        days.append((d_str, cnt))
    days.sort()
    h2 = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", raw, re.I)
    total = int(h2.group(1).replace(",", "")) if h2 else sum(c for _, c in days)
    return total, days


def fetch_github_data() -> dict:
    token = os.environ.get("METRICS_TOKEN") or os.environ.get("GITHUB_TOKEN") or None
    user_json = json.loads(http_get(f"https://api.github.com/users/{USERNAME}", token))
    repos_json = json.loads(http_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated", token))

    followers = int(user_json.get("followers", 0))
    public_repos = int(user_json.get("public_repos", len(repos_json)))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos_json)
    repo_stars_map = {r["name"].lower(): int(r.get("stargazers_count", 0)) for r in repos_json}

    gql = fetch_graphql_contributions(USERNAME, token) if token else None
    if gql:
        total_year, days = gql
    else:
        total_year, days = fetch_public_contributions(USERNAME)

    by_month: dict[str, int] = defaultdict(int)
    for d_str, cnt in days:
        by_month[d_str[:7]] += cnt

    best_month_ym, best_month_cnt = max(by_month.items(), key=lambda kv: kv[1]) if by_month else ("2026-11", 0)
    bm_dt = dt.date.fromisoformat(f"{best_month_ym}-01")
    best_month_short = bm_dt.strftime("%b %Y")

    best_day_str, best_day_cnt = max(days, key=lambda x: x[1]) if days else ("2026-08-18", 0)
    bd_dt = dt.date.fromisoformat(best_day_str)
    best_day_short = f"{bd_dt.day} {bd_dt.strftime('%b')}"

    today_dt = dt.date.fromisoformat(days[-1][0]) if days else dt.date.today()
    updated_label = f"{today_dt.day} {today_dt.strftime('%b %Y')}"

    return {
        "followers": followers,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "athena_stars": repo_stars_map.get("athena", 30),
        "total_year": total_year,
        "best_month_cnt": best_month_cnt,
        "best_month_short": best_month_short,
        "best_day_cnt": best_day_cnt,
        "best_day_short": best_day_short,
        "days": days,
        "today_dt": today_dt,
        "updated_label": updated_label,
    }


def render_split_hero(data: dict, sg: dict) -> str:
    """
    Signature Split-Stage Hero + Custom Animated Cyber-Cat Emblem (matching cat PFP
    with zero text) + Live Moving 3D ShaderGradient Telemetry Console.
    """
    cw, ch, csh = sg["card"]["w"], sg["card"]["h"], sg["card"]["strip_h"]
    cb64 = sg["card"]["webp_b64"]
    win_x, win_y, win_w, win_h = 744, 42, 408, 136
    sx = win_w / cw
    sy = win_h / ch

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 324" width="1200" height="324" role="img" aria-label="Aaryan Rawat — I work for my girlfriend">
  <style>{animated_style(sg, include_card=True, include_board=False, include_cat=True)}</style>
  <defs>
    <pattern id="archGrid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#161821" stroke-width="1"/>
    </pattern>
{STATIC_GRAD_DEF}
    <radialGradient id="catGlow" cx="50%" cy="48%" r="54%">
      <stop offset="0%" stop-color="#33E2F8" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#0d0e13" stop-opacity="0"/>
    </radialGradient>
    <image id="sgCardImg" width="{cw}" height="{csh}" preserveAspectRatio="none" href="data:image/webp;base64,{cb64}"/>
    <clipPath id="cpLiveWin">
      <rect x="{win_x}" y="{win_y}" width="{win_w}" height="{win_h}" rx="12"/>
    </clipPath>
  </defs>

  <!-- Architectural Obsidian Split Canvas -->
  <rect width="1200" height="324" rx="22" fill="#0d0e13"/>
  <rect width="1200" height="324" rx="22" fill="url(#archGrid)"/>
  <rect x="0.5" y="0.5" width="1199" height="323" rx="21.5" fill="none" stroke="#252733"/>

  <!-- Custom Minimalist Blinking Geometric Cat Emblem (Visual nod to cat PFP, zero text) -->
  <g transform="translate(48, 48)">
    <rect width="120" height="120" rx="28" fill="#12141d" stroke="#262a38" stroke-width="1.2"/>
    <rect x="24" y="0.5" width="72" height="1.5" rx="0.75" fill="url(#staticAccent)" opacity="0.8"/>
    <circle cx="60" cy="62" r="52" fill="url(#catGlow)"/>

    <!-- Gently swaying curled cat tail -->
    <path class="cat-tail" d="M 86 96 C 103 95, 108 81, 101 72 C 97 67, 91 71, 94 77" fill="none" stroke="url(#staticAccent)" stroke-width="3.2" stroke-linecap="round"/>

    <!-- Pointed feline ears (right ear subtly twitches) -->
    <path d="M 28 54 L 24 24 L 48 38 Z" fill="#191c28" stroke="#dfe4f2" stroke-width="2" stroke-linejoin="round"/>
    <path d="M 30 48 L 28 30 L 43 39 Z" fill="#48F7C6" fill-opacity="0.22"/>

    <g class="cat-ear-r">
      <path d="M 92 54 L 96 24 L 72 38 Z" fill="#191c28" stroke="#dfe4f2" stroke-width="2" stroke-linejoin="round"/>
      <path d="M 90 48 L 92 30 L 77 39 Z" fill="#33E2F8" fill-opacity="0.22"/>
    </g>

    <!-- Round chubby-cheeked kitten head silhouette -->
    <path d="M 25 63 C 25 42, 40 34, 60 34 C 80 34, 95 42, 95 63 C 95 83, 81 95, 60 95 C 39 95, 25 83, 25 63 Z" fill="#181b26" stroke="#e4e8f4" stroke-width="2"/>

    <!-- Subtle tabby forehead stripes (matching grey tabby kitten PFP) -->
    <path d="M 54 39 L 55 46 M 60 38 L 60 47 M 66 39 L 65 46" stroke="#5b6278" stroke-width="1.8" stroke-linecap="round"/>

    <!-- Blinking Mint-Cyan Glowing Cat Eyes (native SMIL ry animation works inside <img>) -->
    <g>
      <ellipse cx="45" cy="62" rx="7.2" ry="6.2" fill="url(#staticAccent)">
        <animate attributeName="ry" values="6.2;6.2;0.5;6.2;6.2" keyTimes="0;0.88;0.92;0.96;1" dur="4.5s" repeatCount="indefinite"/>
      </ellipse>
      <ellipse cx="45" cy="62" rx="2.1" ry="4.6" fill="#071015">
        <animate attributeName="ry" values="4.6;4.6;0.3;4.6;4.6" keyTimes="0;0.88;0.92;0.96;1" dur="4.5s" repeatCount="indefinite"/>
      </ellipse>
      <circle cx="42.5" cy="59.8" r="1.3" fill="#ffffff" opacity="0.9">
        <animate attributeName="opacity" values="0.9;0.9;0;0.9;0.9" keyTimes="0;0.88;0.92;0.96;1" dur="4.5s" repeatCount="indefinite"/>
      </circle>

      <ellipse cx="75" cy="62" rx="7.2" ry="6.2" fill="url(#staticAccent)">
        <animate attributeName="ry" values="6.2;6.2;0.5;6.2;6.2" keyTimes="0;0.88;0.92;0.96;1" dur="4.5s" repeatCount="indefinite"/>
      </ellipse>
      <ellipse cx="75" cy="62" rx="2.1" ry="4.6" fill="#071015">
        <animate attributeName="ry" values="4.6;4.6;0.3;4.6;4.6" keyTimes="0;0.88;0.92;0.96;1" dur="4.5s" repeatCount="indefinite"/>
      </ellipse>
      <circle cx="72.5" cy="59.8" r="1.3" fill="#ffffff" opacity="0.9">
        <animate attributeName="opacity" values="0.9;0.9;0;0.9;0.9" keyTimes="0;0.88;0.92;0.96;1" dur="4.5s" repeatCount="indefinite"/>
      </circle>
    </g>

    <!-- Minimal nose & mouth curve -->
    <path d="M 57.5 72 L 62.5 72 L 60 75.2 Z" fill="#48F7C6"/>
    <path d="M 60 75.2 C 57 78.5, 53 78.2, 51.5 76.2 M 60 75.2 C 63 78.5, 67 78.2, 68.5 76.2" fill="none" stroke="#9aa1b5" stroke-width="1.6" stroke-linecap="round"/>

    <!-- Fine geometric whiskers -->
    <path d="M 15 64 L 29 66 M 14 71 L 29 71 M 105 64 L 91 66 M 106 71 L 91 71" stroke="#687089" stroke-width="1.4" stroke-linecap="round"/>
  </g>

  <!-- Clean Name (no eyebrow above, no period after name) -->
  <text x="192" y="106" class="s" font-size="60" font-weight="800" letter-spacing="-2.1" fill="#f4f6fa">Aaryan Rawat</text>

  <!-- Signature Deadpan Line -->
  <rect x="194" y="132" width="3.5" height="30" rx="1.75" fill="url(#staticAccent)"/>
  <text x="211" y="155" class="s" font-size="24" font-weight="600" letter-spacing="-0.3" fill="#e2e5ef">I work for my girlfriend</text>

  <!-- Architectural Metadata Spec Strip -->
  <line x1="48" y1="226" x2="692" y2="226" stroke="#222430"/>

  <text x="48" y="253" class="m" font-size="11" font-weight="600" letter-spacing="1.1" fill="#6d7282">CORE LANGUAGES</text>
  <text x="48" y="277" class="m" font-size="14" font-weight="700" fill="#e4e7f0">Python · Rust · Go</text>

  <line x1="262" y1="240" x2="262" y2="284" stroke="#222430"/>
  <text x="282" y="253" class="m" font-size="11" font-weight="600" letter-spacing="1.1" fill="#6d7282">SPECIALIZATION</text>
  <text x="282" y="277" class="m" font-size="14" font-weight="700" fill="#e4e7f0">AI Agents &amp; ML Infra</text>

  <line x1="512" y1="240" x2="512" y2="284" stroke="#222430"/>
  <text x="532" y="253" class="m" font-size="11" font-weight="600" letter-spacing="1.1" fill="#6d7282">OPEN SOURCE</text>
  <text x="532" y="277" class="m" font-size="14" font-weight="700" fill="#48F7C6">{data['public_repos']} Public Repos</text>

  <!-- Vertical Split Divider -->
  <line x1="716" y1="30" x2="716" y2="294" stroke="#1f212c"/>

  <!-- Right Integrated Telemetry Console -->
  <rect x="732" y="30" width="432" height="264" rx="16" fill="#12131a" stroke="#252836"/>

  <!-- Live Moving 3D ShaderGradient Telemetry Window -->
  <g clip-path="url(#cpLiveWin)">
    <g transform="translate({win_x},{win_y}) scale({sx:.6f},{sy:.6f})">
      <use href="#sgCardImg" class="sg-card"/>
    </g>
  </g>
  <text x="1134" y="64" class="m" font-size="11" font-weight="700" letter-spacing="0.8" fill="#0d2830" text-anchor="end">SYNCED · {html.escape(data['updated_label'].upper())}</text>
  <text x="766" y="126" class="s" font-size="58" font-weight="800" letter-spacing="-2.2" fill="#071015">{data['total_year']:,}</text>
  <text x="768" y="154" class="m" font-size="13.5" font-weight="700" fill="#0d262e">contributions in the last year</text>

  <!-- Compact 3-Column Telemetry Readout -->
  <rect x="744" y="190" width="128" height="92" rx="11" fill="#0d0e14" stroke="#222430"/>
  <text x="760" y="228" class="s" font-size="28" font-weight="800" letter-spacing="-1" fill="#f4f6fa">{data['best_month_cnt']:,}</text>
  <text x="760" y="250" class="m" font-size="11.5" fill="#858a99">peak month</text>
  <text x="760" y="268" class="m" font-size="11.5" font-weight="600" fill="#c5c9d6">{html.escape(data['best_month_short'])}</text>

  <rect x="884" y="190" width="128" height="92" rx="11" fill="#0d0e14" stroke="#222430"/>
  <text x="900" y="228" class="s" font-size="28" font-weight="800" letter-spacing="-1" fill="#f4f6fa">{data['best_day_cnt']:,}</text>
  <text x="900" y="250" class="m" font-size="11.5" fill="#858a99">day record</text>
  <text x="900" y="268" class="m" font-size="11.5" font-weight="600" fill="#c5c9d6">{html.escape(data['best_day_short'])}</text>

  <rect x="1024" y="190" width="128" height="92" rx="11" fill="#0d0e14" stroke="#222430"/>
  <text x="1040" y="228" class="s" font-size="28" font-weight="800" letter-spacing="-1" fill="url(#staticAccent)">{data['total_stars']} ★</text>
  <text x="1040" y="250" class="m" font-size="11.5" fill="#858a99">earned stars</text>
  <text x="1040" y="268" class="m" font-size="11.5" font-weight="600" fill="#c5c9d6">{data['followers']} followers</text>
</svg>
"""


def render_contact_chip(width: int, label: str, detail: str, accent_dot: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 38" width="{width}" height="38" role="img" aria-label="{html.escape(label)} {html.escape(detail)}">
  <style>{FONT_CSS}</style>
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="36.5" rx="18.25" fill="#111218" stroke="#262936"/>
  <circle cx="20" cy="19" r="3.5" fill="{accent_dot}"/>
  <text x="33" y="23.5" class="m" font-size="13" font-weight="700" fill="#f0f2f8">{html.escape(label)}<tspan font-weight="400" fill="#8b90a0" dx="8">{html.escape(detail)}</tspan><tspan fill="#48F7C6" dx="8">↗</tspan></text>
</svg>
"""


def render_athena_spotlight(stars: int) -> str:
    """Full-width signature spotlight banner for Aaryan's sole featured repo: athena."""
    w, h = 1200, 148
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="athena: Deterministic Git and AST change intelligence engine and MCP server">
  <style>{FONT_CSS}</style>
  <defs>
{STATIC_GRAD_DEF}
  </defs>
  <rect width="{w}" height="{h}" rx="20" fill="#0e0f14"/>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="19.5" fill="none" stroke="#242733"/>
  <rect x="0.5" y="34" width="3" height="80" rx="1.5" fill="url(#staticAccent)"/>

  <!-- Left Title & Description -->
  <text x="44" y="42" class="m" font-size="11" font-weight="700" letter-spacing="1.4" fill="#48F7C6">FEATURED SYSTEM<tspan fill="#6d7282" dx="10">//  MODEL CONTEXT PROTOCOL</tspan></text>

  <text x="44" y="80" class="m" font-size="17" fill="#7c8294">aaryanrwt / <tspan class="s" font-size="28" font-weight="800" letter-spacing="-0.8" fill="#f4f6fa">athena</tspan></text>

  <text x="44" y="114" class="s" font-size="16" fill="#b6bac8">Deterministic Git &amp; AST change intelligence engine built as a native Model Context Protocol server.</text>

  <!-- Right Architecture Tags & Live Star Pill -->
  <rect x="786" y="56" width="118" height="34" rx="17" fill="#14161f" stroke="#262938"/>
  <circle cx="806" cy="73" r="4.2" fill="#3572A5"/>
  <text x="818" y="77.5" class="m" font-size="12.5" font-weight="600" fill="#d8dce8">Python</text>

  <rect x="916" y="56" width="116" height="34" rx="17" fill="#14161f" stroke="#262938"/>
  <text x="974" y="77.5" class="m" font-size="12.5" font-weight="600" fill="#9ea4b8" text-anchor="middle">AST · MCP</text>

  <rect x="1044" y="56" width="112" height="34" rx="17" fill="#141822" stroke="url(#staticAccent)" stroke-width="1.2"/>
  <text x="1100" y="77.5" class="m" font-size="13" font-weight="700" fill="#f4f6fa" text-anchor="middle"><tspan fill="#48F7C6">★</tspan> {stars}  <tspan fill="#48F7C6">↗</tspan></text>
</svg>
"""


def render_heatmap(data: dict, sg: dict) -> str:
    """Preserved 6-month numbered contribution heatmap with moving 3D ShaderGradient."""
    today: dt.date = data["today_dt"]
    day_map = {dt.date.fromisoformat(d): c for d, c in data["days"]}

    days_since_sun = (today.weekday() + 1) % 7
    current_week_sun = today - dt.timedelta(days=days_since_sun)
    num_cols = 27
    start_sun = current_week_sun - dt.timedelta(weeks=num_cols - 1)

    grid_dates: list[list[dt.date]] = []
    six_month_total = 0
    nonzero_counts: list[int] = []

    for col in range(num_cols):
        wk_sun = start_sun + dt.timedelta(weeks=col)
        col_dates = [wk_sun + dt.timedelta(days=r) for r in range(7)]
        grid_dates.append(col_dates)
        for d in col_dates:
            if d <= today:
                c = day_map.get(d, 0)
                six_month_total += c
                if c > 0:
                    nonzero_counts.append(c)

    if nonzero_counts:
        s_cnt = sorted(nonzero_counts)
        q1 = max(1, s_cnt[int(len(s_cnt) * 0.30)])
        q2 = max(q1 + 1, s_cnt[int(len(s_cnt) * 0.62)])
        q3 = max(q2 + 1, s_cnt[int(len(s_cnt) * 0.85)])
    else:
        q1, q2, q3 = 2, 5, 10

    cell = 36.5
    gap = 4.5
    step = cell + gap
    x0 = 48.75
    y0 = 128.0

    month_labels: list[str] = []
    last_label_x = -999.0
    seen_ym: set[tuple[int, int]] = set()
    for col, col_dates in enumerate(grid_dates):
        valid = [d for d in col_dates if d <= today]
        if not valid:
            continue
        rep = next((d for d in valid if d.day <= 7), valid[0] if col == 0 else None)
        if rep is None:
            continue
        ym = (rep.year, rep.month)
        if ym in seen_ym:
            continue
        seen_ym.add(ym)
        mx = x0 + col * step
        if mx - last_label_x >= 56.0:
            month_labels.append(
                f'  <text x="{mx:.1f}" y="112" class="m" font-size="14" fill="#9d9da8">{rep.strftime("%b")}</text>'
            )
            last_label_x = mx

    base_rects: list[str] = []
    mask_rects: list[str] = []
    count_texts: list[str] = []

    for col, col_dates in enumerate(grid_dates):
        cx = x0 + col * step
        for row, d in enumerate(col_dates):
            if d > today:
                continue
            cy = y0 + row * step
            cnt = day_map.get(d, 0)
            base_rects.append(
                f'  <rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="7" fill="#17171d"/>'
            )
            if cnt > 0:
                if cnt <= q1:
                    op, tcol, fw = "0.26", "#e8f6f5", "600"
                elif cnt <= q2:
                    op, tcol, fw = "0.48", "#ffffff", "700"
                elif cnt <= q3:
                    op, tcol, fw = "0.80", "#071015", "800"
                else:
                    op, tcol, fw = "0.98", "#071015", "800"

                mask_rects.append(
                    f'      <rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="7" fill="#ffffff" fill-opacity="{op}"/>'
                )
                tx = cx + cell / 2.0
                ty = cy + cell / 2.0 + 4.5
                count_texts.append(
                    f'  <text x="{tx:.1f}" y="{ty:.1f}" class="m" font-size="12.5" font-weight="{fw}" fill="{tcol}" text-anchor="middle">{cnt}</text>'
                )

    leg_ops = ["0.0", "0.26", "0.48", "0.80", "0.98"]
    leg_x0 = 1004.0
    leg_base: list[str] = []
    leg_mask: list[str] = []
    for i, op in enumerate(leg_ops):
        lx = leg_x0 + i * 20.0
        leg_base.append(f'  <rect x="{lx:.1f}" y="442" width="15" height="15" rx="3.5" fill="#17171d"/>')
        if float(op) > 0:
            leg_mask.append(
                f'      <rect x="{lx:.1f}" y="442" width="15" height="15" rx="3.5" fill="#ffffff" fill-opacity="{op}"/>'
            )

    cw, ch, csh = sg["card"]["w"], sg["card"]["h"], sg["card"]["strip_h"]
    cb64 = sg["card"]["webp_b64"]
    bw, bh, bsh = sg["board"]["w"], sg["board"]["h"], sg["board"]["strip_h"]
    bb64 = sg["board"]["webp_b64"]

    bsx = 1110.0 / bw
    bsy = 290.0 / bh
    lsx = 110.0 / cw
    lsy = 24.0 / ch

    months_block = "\n".join(month_labels)
    base_block = "\n".join(base_rects)
    texts_block = "\n".join(count_texts)
    leg_base_block = "\n".join(leg_base)
    mask_rects_block = "\n".join(mask_rects)
    leg_mask_block = "\n".join(leg_mask)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 490" width="1200" height="490" role="img" aria-label="{six_month_total:,} contributions in the last 6 months shown per day.">
  <style>{animated_style(sg, include_card=True, include_board=True)}</style>
  <defs>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.15" fill="#1e1e26"/>
    </pattern>
{STATIC_GRAD_DEF}
    <image id="sgCardImg" width="{cw}" height="{csh}" preserveAspectRatio="none" href="data:image/webp;base64,{cb64}"/>
    <image id="sgBoardImg" width="{bw}" height="{bsh}" preserveAspectRatio="none" href="data:image/webp;base64,{bb64}"/>
    <mask id="heatMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1200" height="490">
{mask_rects_block}
    </mask>
    <mask id="legMask" maskUnits="userSpaceOnUse" x="990" y="435" width="130" height="30">
{leg_mask_block}
    </mask>
  </defs>

  <rect width="1200" height="490" rx="22" fill="#0e0e12"/>
  <rect width="1200" height="490" rx="22" fill="url(#dots)"/>
  <rect x="0.5" y="0.5" width="1199" height="489" rx="21.5" fill="none" stroke="#26262f"/>
  <rect x="80" y="0.5" width="1040" height="1.5" rx="1" fill="url(#staticAccent)" opacity="0.72"/>

  <text x="48" y="70" class="s" font-size="31" font-weight="800" letter-spacing="-0.8" fill="#f1f1ec"><tspan fill="url(#staticAccent)">{six_month_total:,}</tspan><tspan font-size="26" font-weight="700" dx="10">contributions in the last 6 months</tspan></text>

{months_block}
{base_block}

  <g mask="url(#heatMask)">
    <g transform="translate(46,125) scale({bsx:.6f},{bsy:.6f})">
      <use href="#sgBoardImg" class="sg-board"/>
    </g>
  </g>

{texts_block}

  <text x="48" y="454" class="m" font-size="13.5" fill="#7f7f8a">contributions per day</text>
  <text x="994" y="454" class="m" font-size="13.5" fill="#7f7f8a" text-anchor="end">less</text>
{leg_base_block}
  <g mask="url(#legMask)">
    <g transform="translate(1000,438) scale({lsx:.6f},{lsy:.6f})">
      <use href="#sgCardImg" class="sg-card"/>
    </g>
  </g>
  <text x="1152" y="454" class="m" font-size="13.5" fill="#7f7f8a" text-anchor="end">more</text>
</svg>
"""


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    sg = load_sg_assets()
    data = fetch_github_data()

    files: dict[str, str] = {
        "hero.svg": render_split_hero(data, sg),
        "chip-github.svg": render_contact_chip(202, "GitHub", "@aaryanrwt", "#48F7C6"),
        "chip-x.svg": render_contact_chip(166, "X", "@aaryanrwt", "#33E2F8"),
        "chip-email.svg": render_contact_chip(268, "Email", "aaryan28rwt@gmail.com", "#65A6FF"),
        "proj-athena.svg": render_athena_spotlight(data["athena_stars"]),
        "heatmap.svg": render_heatmap(data, sg),
    }

    for name, content in files.items():
        out = IMG_DIR / name
        out.write_text(content, encoding="utf-8")
        print(f"Wrote {out.relative_to(ROOT)} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
