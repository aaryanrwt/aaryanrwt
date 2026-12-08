#!/usr/bin/env python3
"""
Generate Aaryan Rawat's cohesive Bento GitHub profile SVGs:
- Split-Hero Telemetry Console (`Aaryan Rawat` + `I work for my girlfriend` + live
  3D ShaderGradient contribution readout)
- Minimal dark contact chips
- Full-width flagship spotlight card for `athena`
- 6-month daily numbered contribution heatmap powered by 3D ShaderGradient
- Unified 36-tool Mint-Cyan-Platinum architectural Stack & Tooling Bento matrix (`stack.svg`)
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
SCRIPT_DIR = Path(__file__).resolve().parent
ASSETS_JSON = SCRIPT_DIR / "shadergradient_assets.json"
STACK_ICONS_JSON = SCRIPT_DIR / "stack_icons.json"
LIQUID_GLASS_JSON = SCRIPT_DIR / "liquid_glass_map.json"

FONT_CSS = """
    .s { font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }
    .m { font-family: 'JetBrains Mono', 'Cascadia Mono', 'SFMono-Regular', ui-monospace, Menlo, Consolas, monospace; }
"""

STATIC_GRAD_DEF = """    <linearGradient id="staticAccent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#48F7C6"/>
      <stop offset="55%" stop-color="#33E2F8"/>
      <stop offset="100%" stop-color="#65A6FF"/>
    </linearGradient>"""

STACK_LABEL_OVERRIDE = {
    "NVIDIA CUDA": "CUDA",
    "Scikit-learn": "Scikit",
    "Hugging Face": "HF",
    "TensorFlow": "TF",
}


def load_sg_assets() -> dict:
    return json.loads(ASSETS_JSON.read_text(encoding="utf-8"))


def load_stack_icons() -> list[dict]:
    return json.loads(STACK_ICONS_JSON.read_text(encoding="utf-8"))


def load_lg_map() -> str:
    return json.loads(LIQUID_GLASS_JSON.read_text(encoding="utf-8"))["png_b64"]


def animated_style(sg: dict, include_card: bool = True, include_board: bool = False) -> str:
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
    return css + "  "


def http_get(url: str, token: str | None = None) -> str:
    headers = {
        "User-Agent": "aaryanrwt-profile-generator/2.2",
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
            "User-Agent": "aaryanrwt-profile-generator/2.2",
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
    Clean Architectural Split-Stage Hero (`Aaryan Rawat`, `I work for my girlfriend`,
    3-column spec strip) + right-side live 3D ShaderGradient Telemetry Console.
    """
    cw, ch, csh = sg["card"]["w"], sg["card"]["h"], sg["card"]["strip_h"]
    cb64 = sg["card"]["webp_b64"]
    win_x, win_y, win_w, win_h = 744, 42, 408, 136
    sx = win_w / cw
    sy = win_h / ch

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 324" width="1200" height="324" role="img" aria-label="Aaryan Rawat — I work for my girlfriend">
  <style>{animated_style(sg, include_card=True, include_board=False)}</style>
  <defs>
    <pattern id="archGrid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#161821" stroke-width="1"/>
    </pattern>
{STATIC_GRAD_DEF}
    <image id="sgCardImg" width="{cw}" height="{csh}" preserveAspectRatio="none" href="data:image/webp;base64,{cb64}"/>
    <clipPath id="cpLiveWin">
      <rect x="{win_x}" y="{win_y}" width="{win_w}" height="{win_h}" rx="12"/>
    </clipPath>
  </defs>

  <!-- Architectural Obsidian Split Canvas -->
  <rect width="1200" height="324" rx="22" fill="#0d0e13"/>
  <rect width="1200" height="324" rx="22" fill="url(#archGrid)"/>
  <rect x="0.5" y="0.5" width="1199" height="323" rx="21.5" fill="none" stroke="#252733"/>
  <rect x="48" y="0.5" width="360" height="1.5" rx="0.75" fill="url(#staticAccent)" opacity="0.78"/>

  <!-- Left Editorial Identity Stage (Clean Typography, Zero Cat, Zero Autograph) -->
  <text x="48" y="122" class="s" font-size="68" font-weight="800" letter-spacing="-2.4" fill="#f4f6fa">Aaryan Rawat</text>

  <!-- Signature Deadpan Line -->
  <rect x="50" y="152" width="3.5" height="30" rx="1.75" fill="url(#staticAccent)"/>
  <text x="67" y="176" class="s" font-size="25" font-weight="600" letter-spacing="-0.3" fill="#e2e5ef">I work for my girlfriend</text>

  <!-- Architectural Metadata Spec Strip -->
  <line x1="48" y1="226" x2="692" y2="226" stroke="#222430"/>

  <text x="48" y="255" class="m" font-size="11" font-weight="600" letter-spacing="1.1" fill="#6d7282">CORE LANGUAGES</text>
  <text x="48" y="279" class="m" font-size="14" font-weight="700" fill="#e4e7f0">Python · Rust · Go</text>

  <line x1="262" y1="242" x2="262" y2="286" stroke="#222430"/>
  <text x="282" y="255" class="m" font-size="11" font-weight="600" letter-spacing="1.1" fill="#6d7282">SPECIALIZATION</text>
  <text x="282" y="279" class="m" font-size="14" font-weight="700" fill="#e4e7f0">AI Agents &amp; ML Infra</text>

  <line x1="512" y1="242" x2="512" y2="286" stroke="#222430"/>
  <text x="532" y="255" class="m" font-size="11" font-weight="600" letter-spacing="1.1" fill="#6d7282">OPEN SOURCE</text>
  <text x="532" y="279" class="m" font-size="14" font-weight="700" fill="#48F7C6">{data['public_repos']} Public Repos</text>

  <!-- Vertical Split Divider -->
  <line x1="716" y1="30" x2="716" y2="294" stroke="#1f212c"/>

  <!-- Right Integrated Telemetry Console -->
  <rect x="732" y="30" width="432" height="264" rx="16" fill="#12131a" stroke="#252836"/>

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


def liquid_glass_defs(
    uid: str,
    px: float,
    py: float,
    pw: float,
    ph: float,
    rx: float,
    lg_b64: str,
    primary: bool = True,
) -> str:
    """SVG defs implementing rdev/liquid-glass-react SDF optical rim dispersion, dome sheen & caustics."""
    s_r, s_g, s_b = (16, 12, 8) if primary else (11, 8, 5)
    rim_a = "0.82" if primary else "0.52"
    rim_mid = "0.15" if primary else "0.09"
    rim_b = "#33E2F8" if primary else "#a5b4fc"
    rim_b_op = "0.55" if primary else "0.26"
    c1 = "#48F7C6" if primary else "#64748b"
    c2 = "#33E2F8" if primary else "#65A6FF"
    return f"""    <clipPath id="{uid}_clip">
      <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="{rx}"/>
    </clipPath>
    <filter id="{uid}_sdf" x="{px}" y="{py}" width="{pw}" height="{ph}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">
      <feImage href="data:image/png;base64,{lg_b64}" x="{px}" y="{py}" width="{pw}" height="{ph}" preserveAspectRatio="none" result="DMAP"/>
      <feGaussianBlur in="SourceGraphic" stdDeviation="3.2" result="SOFT"/>
      <feDisplacementMap in="SOFT" in2="DMAP" scale="{s_r}" xChannelSelector="R" yChannelSelector="B" result="DR"/>
      <feColorMatrix in="DR" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="CR"/>
      <feDisplacementMap in="SOFT" in2="DMAP" scale="{s_g}" xChannelSelector="R" yChannelSelector="B" result="DG"/>
      <feColorMatrix in="DG" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="CG"/>
      <feDisplacementMap in="SOFT" in2="DMAP" scale="{s_b}" xChannelSelector="R" yChannelSelector="B" result="DB"/>
      <feColorMatrix in="DB" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="CB"/>
      <feBlend in="CR" in2="CG" mode="screen" result="RG"/>
      <feBlend in="RG" in2="CB" mode="screen" result="RGB"/>
      <feGaussianBlur in="RGB" stdDeviation="2.5"/>
    </filter>
    <filter id="{uid}_blur" x="-30%" y="-40%" width="160%" height="180%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <linearGradient id="{uid}_core" x1="15%" y1="0%" x2="85%" y2="100%">
      <stop offset="0%" stop-color="#171d29" stop-opacity="0.90"/>
      <stop offset="50%" stop-color="#0d1119" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#121824" stop-opacity="0.90"/>
    </linearGradient>
    <linearGradient id="{uid}_dome" x1="50%" y1="0%" x2="50%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="{"0.24" if primary else "0.16"}"/>
      <stop offset="32%" stop-color="#e6f7ff" stop-opacity="{"0.08" if primary else "0.05"}"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="{uid}_rim1" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="{rim_a}"/>
      <stop offset="22%" stop-color="#e0f7ff" stop-opacity="0.28"/>
      <stop offset="50%" stop-color="#94a3b8" stop-opacity="{rim_mid}"/>
      <stop offset="78%" stop-color="{rim_b}" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="{rim_b}" stop-opacity="{rim_b_op}"/>
    </linearGradient>
    <linearGradient id="{uid}_rim2" x1="100%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.22"/>
      <stop offset="45%" stop-color="#48F7C6" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="{c1}" stop-opacity="{"0.36" if primary else "0.14"}"/>
    </linearGradient>
    <linearGradient id="{uid}_opt" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c1}" stop-opacity="{"0.55" if primary else "0.24"}"/>
      <stop offset="38%" stop-color="#ffffff" stop-opacity="0.16"/>
      <stop offset="68%" stop-color="{c2}" stop-opacity="{"0.45" if primary else "0.20"}"/>
      <stop offset="100%" stop-color="#65A6FF" stop-opacity="{"0.55" if primary else "0.24"}"/>
    </linearGradient>
    <linearGradient id="{uid}_caustic" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{c1}" stop-opacity="0"/>
      <stop offset="25%" stop-color="{c1}" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="{c2}" stop-opacity="0.85"/>
      <stop offset="80%" stop-color="#65A6FF" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#65A6FF" stop-opacity="0"/>
    </linearGradient>"""


def liquid_glass_body(
    uid: str,
    px: float,
    py: float,
    pw: float,
    ph: float,
    rx: float,
    primary: bool = True,
) -> str:
    """Render layered Apple Liquid Glass surface (SDF optical lens + dome + dual Fresnel rims)."""
    glow_op = "0.22" if primary else "0.10"
    ring_op = "0.85" if primary else "0.48"
    return f"""  <g>
    <rect x="{px}" y="{py + 1.5}" width="{pw}" height="{ph}" rx="{rx}" fill="#000000" opacity="0.50" filter="url(#{uid}_blur)"/>
    <g clip-path="url(#{uid}_clip)">
      <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="{rx}" fill="url(#{uid}_core)"/>
      <g filter="url(#{uid}_sdf)" opacity="{ring_op}">
        <rect x="{px + 1.5:.1f}" y="{py + 1.5:.1f}" width="{pw - 3:.1f}" height="{ph - 3:.1f}" rx="{max(rx - 1.5, 1):.1f}" fill="none" stroke="url(#{uid}_opt)" stroke-width="5.5"/>
        <ellipse cx="{px + pw * 0.14:.1f}" cy="{py + ph * 0.22:.1f}" rx="{pw * 0.16:.1f}" ry="{ph * 0.30:.1f}" fill="#48F7C6" opacity="{"0.28" if primary else "0.12"}"/>
        <ellipse cx="{px + pw * 0.86:.1f}" cy="{py + ph * 0.80:.1f}" rx="{pw * 0.18:.1f}" ry="{ph * 0.30:.1f}" fill="#33E2F8" opacity="{"0.28" if primary else "0.12"}"/>
      </g>
      <ellipse cx="{px + pw * 0.5:.1f}" cy="{py + ph + 1:.1f}" rx="{pw * 0.38:.1f}" ry="{ph * 0.24:.1f}" fill="url(#{uid}_caustic)" opacity="{glow_op}" filter="url(#{uid}_blur)"/>
      <rect x="{px + 2:.1f}" y="{py + 0.8:.1f}" width="{pw - 4:.1f}" height="{ph * 0.48:.1f}" rx="{max(rx - 2, 1):.1f}" fill="url(#{uid}_dome)"/>
    </g>
    <rect x="{px + 0.6:.1f}" y="{py + 0.6:.1f}" width="{pw - 1.2:.1f}" height="{ph - 1.2:.1f}" rx="{max(rx - 0.6, 1):.1f}" fill="none" stroke="url(#{uid}_rim1)" stroke-width="1.2"/>
    <rect x="{px + 1.8:.1f}" y="{py + 1.8:.1f}" width="{pw - 3.6:.1f}" height="{ph - 3.6:.1f}" rx="{max(rx - 1.8, 1):.1f}" fill="none" stroke="url(#{uid}_rim2)" stroke-width="0.75"/>
  </g>"""


def render_contact_chip(uid: str, pw: int, label: str, detail: str, lg_b64: str) -> str:
    pad_x, pad_y = 6, 4
    w = pw + pad_x * 2
    ph = 38
    h = ph + pad_y * 2
    rx = ph / 2
    cy = pad_y + ph / 2 + 4.5
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{html.escape(label)} {html.escape(detail)}">
  <style>{FONT_CSS}</style>
  <defs>
{liquid_glass_defs(uid, pad_x, pad_y, pw, ph, rx, lg_b64, primary=True)}
  </defs>
{liquid_glass_body(uid, pad_x, pad_y, pw, ph, rx, primary=True)}
  <text x="{w / 2:.1f}" y="{cy:.1f}" class="m" font-size="13" font-weight="700" fill="#f5f8fc" text-anchor="middle">{html.escape(label)}<tspan font-weight="400" fill="#a8b3c7" dx="8">{html.escape(detail)}</tspan><tspan fill="#48F7C6" dx="8">↗</tspan></text>
</svg>
"""


def render_athena_spotlight(stars: int, lg_b64: str) -> str:
    w, h = 1200, 148
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="athena: Deterministic Git and AST change intelligence engine and MCP server">
  <style>{FONT_CSS}</style>
  <defs>
{STATIC_GRAD_DEF}
{liquid_glass_defs("ath_py", 786, 56, 118, 36, 18, lg_b64, primary=False)}
{liquid_glass_defs("ath_mcp", 916, 56, 116, 36, 18, lg_b64, primary=False)}
{liquid_glass_defs("ath_cta", 1044, 56, 114, 36, 18, lg_b64, primary=True)}
  </defs>
  <rect width="{w}" height="{h}" rx="20" fill="#0e0f14"/>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="19.5" fill="none" stroke="#242733"/>
  <rect x="0.5" y="34" width="3" height="80" rx="1.5" fill="url(#staticAccent)"/>

  <text x="44" y="42" class="m" font-size="11" font-weight="700" letter-spacing="1.4" fill="#48F7C6">FEATURED SYSTEM<tspan fill="#6d7282" dx="10">·  MODEL CONTEXT PROTOCOL</tspan></text>
  <text x="44" y="80" class="m" font-size="17" fill="#7c8294">aaryanrwt / <tspan class="s" font-size="28" font-weight="800" letter-spacing="-0.8" fill="#f4f6fa">athena</tspan></text>
  <text x="44" y="114" class="s" font-size="16" fill="#b6bac8">Deterministic Git &amp; AST change intelligence engine built as a native Model Context Protocol server.</text>

{liquid_glass_body("ath_py", 786, 56, 118, 36, 18, primary=False)}
  <circle cx="807" cy="74" r="4" fill="#4f8cc9"/>
  <text x="819" y="78.5" class="m" font-size="12.5" font-weight="600" fill="#e2e8f4">Python</text>

{liquid_glass_body("ath_mcp", 916, 56, 116, 36, 18, primary=False)}
  <text x="974" y="78.5" class="m" font-size="12.5" font-weight="600" fill="#b8c1d4" text-anchor="middle">AST · MCP</text>

{liquid_glass_body("ath_cta", 1044, 56, 114, 36, 18, primary=True)}
  <text x="1101" y="78.5" class="m" font-size="13" font-weight="700" fill="#f5f8fc" text-anchor="middle"><tspan fill="#48F7C6">★</tspan> {stars}  <tspan fill="#48F7C6">↗</tspan></text>
</svg>
"""


def render_heatmap(data: dict, sg: dict) -> str:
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


def render_stack(sg: dict, icons: list[dict]) -> str:
    """
    Unified obsidian dotted Bento Stack & Tooling card (`1200x436`) harmonizing
    all 36 official brand glyphs cleanly with the Mint-Cyan ShaderGradient aesthetic:
    - Free-floating Platinum-Ice silhouettes (zero glossy boxes / traps around icons)
    - Continuous synchronized 3D ShaderGradient wave aura gliding softly across glyphs
    - Crisp architectural section dividers + clean monospace tool labels
    """
    w, h = 1200, 436
    bw, bh, bsh = sg["board"]["w"], sg["board"]["h"], sg["board"]["strip_h"]
    bb64 = sg["board"]["webp_b64"]
    bsx = 1120.0 / bw
    bsy = 340.0 / bh

    tiers = [
        ("01  ·  LANGUAGES & CORE ML", "#48F7C6", icons[0:12], 96),
        ("02  ·  VECTOR, AGENTS & RUNTIME", "#33E2F8", icons[12:24], 208),
        ("03  ·  FRONTIER LLMS & INFRA", "#65A6FF", icons[24:36], 320),
    ]

    tier_headers: list[str] = []
    icon_masks: list[str] = []
    icon_labels: list[str] = []

    col_x0 = 48.0
    col_step = 93.6
    icon_sz = 28

    for t_idx, (title, dot_col, group, y_top) in enumerate(tiers):
        if t_idx > 0:
            tier_headers.append(f'  <line x1="48" y1="{y_top - 22}" x2="1152" y2="{y_top - 22}" stroke="#1b1d28"/>')
        tier_headers.append(f'  <circle cx="52" cy="{y_top - 5}" r="3" fill="{dot_col}"/>')
        tier_headers.append(
            f'  <text x="64" y="{y_top - 1}" class="m" font-size="11" font-weight="700" letter-spacing="1.2" fill="#82889b">{html.escape(title)}</text>'
        )

        for col_i, ic in enumerate(group):
            cx = col_x0 + col_i * col_step + 32.0
            ix = cx - icon_sz / 2.0
            iy = y_top + 16
            vb = html.escape(ic["viewBox"])
            inner = ic["inner"]
            label = STACK_LABEL_OVERRIDE.get(ic["name"], ic["name"])

            # Put white vector shape into unified mask so icons carry both Platinum-Ice clarity
            # and subtle animated 3D ShaderGradient wave shimmer with zero boxy wrappers!
            icon_masks.append(
                f'      <svg x="{ix:.1f}" y="{iy}" width="{icon_sz}" height="{icon_sz}" viewBox="{vb}" fill="#ffffff" preserveAspectRatio="xMidYMid meet">\n'
                f'        {inner}\n'
                f'      </svg>'
            )
            icon_labels.append(
                f'  <text x="{cx:.1f}" y="{iy + 46}" class="m" font-size="11" font-weight="500" fill="#8a91a6" text-anchor="middle">{html.escape(label)}</text>'
            )

    headers_block = "\n".join(tier_headers)
    masks_block = "\n".join(icon_masks)
    labels_block = "\n".join(icon_labels)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Tech stack and AI tooling: 36 languages, ML frameworks, vector engines, frontier models and developer tools">
  <style>{animated_style(sg, include_card=False, include_board=True)}</style>
  <defs>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.15" fill="#1e1e26"/>
    </pattern>
{STATIC_GRAD_DEF}
    <image id="sgBoardImg" width="{bw}" height="{bsh}" preserveAspectRatio="none" href="data:image/webp;base64,{bb64}"/>
    <mask id="stackIconsMask" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">
{masks_block}
    </mask>
  </defs>

  <rect width="{w}" height="{h}" rx="22" fill="#0e0e12"/>
  <rect width="{w}" height="{h}" rx="22" fill="url(#dots)"/>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="21.5" fill="none" stroke="#26262f"/>
  <rect x="80" y="0.5" width="1040" height="1.5" rx="1" fill="url(#staticAccent)" opacity="0.72"/>

  <text x="48" y="56" class="s" font-size="28" font-weight="800" letter-spacing="-0.8" fill="#f1f1ec">Stack &amp; Tooling</text>
  <text x="1152" y="54" class="m" font-size="13" fill="#7f7f8a" text-anchor="end">{len(icons)} core tools</text>

{headers_block}

  <!-- Base crisp Platinum-Ice silhouettes + moving 3D ShaderGradient wave shimmer -->
  <g mask="url(#stackIconsMask)">
    <rect x="30" y="88" width="1140" height="330" fill="#e6edf8"/>
    <g opacity="0.62" transform="translate(40,88) scale({bsx:.6f},{bsy:.6f})">
      <use href="#sgBoardImg" class="sg-board"/>
    </g>
  </g>

{labels_block}
</svg>
"""


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    sg = load_sg_assets()
    icons = load_stack_icons()
    lg_b64 = load_lg_map()
    data = fetch_github_data()

    files: dict[str, str] = {
        "hero.svg": render_split_hero(data, sg),
        "chip-github.svg": render_contact_chip("lg_gh", 192, "GitHub", "@aaryanrwt", lg_b64),
        "chip-x.svg": render_contact_chip("lg_x", 154, "X", "@aaryanrwt", lg_b64),
        "chip-email.svg": render_contact_chip("lg_em", 258, "Email", "aaryan28rwt@gmail.com", lg_b64),
        "proj-athena.svg": render_athena_spotlight(data["athena_stars"], lg_b64),
        "heatmap.svg": render_heatmap(data, sg),
        "stack.svg": render_stack(sg, icons),
    }

    for name, content in files.items():
        out = IMG_DIR / name
        out.write_text(content, encoding="utf-8")
        print(f"Wrote {out.relative_to(ROOT)} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
