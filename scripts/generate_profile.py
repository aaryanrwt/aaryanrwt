#!/usr/bin/env python3
"""
Generate Aaryan Rawat's Bento GitHub profile SVGs.
- Moving 3D WebGL ShaderGradient (from https://github.com/ruucm/shadergradient)
  powers the large GitHub contribution showcase card and 6-month daily heatmap.
- Crisp static matching Mint-Cyan vector accents style the hero badges, buttons
  and progress bars for razor-sharp typography and visual cohesion.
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


def static_defs(extra_defs: str = "") -> str:
    return f"""  <defs>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.15" fill="#1e1e26"/>
    </pattern>
{STATIC_GRAD_DEF}
{extra_defs}  </defs>"""


def animated_style(sg: dict, include_board: bool = False) -> str:
    card_strip_h = sg["card"]["strip_h"]
    frames = sg["frames"]
    board_css = ""
    if include_board:
        board_strip_h = sg["board"]["strip_h"]
        board_css = (
            f"\n    @keyframes sgBoard {{ from {{ transform: translateY(0); }} to {{ transform: translateY(-{board_strip_h}px); }} }}"
            f"\n    .sg-board {{ animation: sgBoard 3.2s steps({frames}) infinite; }}"
        )
    return (
        FONT_CSS
        + f"    @keyframes sgCard {{ from {{ transform: translateY(0); }} to {{ transform: translateY(-{card_strip_h}px); }} }}\n"
        + f"    .sg-card {{ animation: sgCard 3.0s steps({frames}) infinite; }}{board_css}\n  "
    )


def animated_defs(sg: dict, extra_defs: str = "", include_board: bool = False) -> str:
    cw, csh = sg["card"]["w"], sg["card"]["strip_h"]
    cb64 = sg["card"]["webp_b64"]
    board_def = ""
    if include_board:
        bw, bsh = sg["board"]["w"], sg["board"]["strip_h"]
        bb64 = sg["board"]["webp_b64"]
        board_def = (
            f'\n    <image id="sgBoardImg" width="{bw}" height="{bsh}" '
            f'preserveAspectRatio="none" href="data:image/webp;base64,{bb64}"/>'
        )
    return f"""  <defs>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.15" fill="#1e1e26"/>
    </pattern>
{STATIC_GRAD_DEF}
    <image id="sgCardImg" width="{cw}" height="{csh}" preserveAspectRatio="none" href="data:image/webp;base64,{cb64}"/>{board_def}
{extra_defs}  </defs>"""


def sg_card_fill(sg: dict, clip_id: str, x: float, y: float, w: float, h: float) -> str:
    cw, ch = sg["card"]["w"], sg["card"]["h"]
    sx = w / cw
    sy = h / ch
    return (
        f'  <g clip-path="url(#{clip_id})">\n'
        f'    <g transform="translate({x:.2f},{y:.2f}) scale({sx:.6f},{sy:.6f})">\n'
        f'      <use href="#sgCardImg" class="sg-card"/>\n'
        f'    </g>\n'
        f'  </g>'
    )


def card_backdrop(w: int, h: int, rx: int = 22) -> str:
    glow_w = max(120, w - 160)
    gx = (w - glow_w) // 2
    return (
        f'  <rect width="{w}" height="{h}" rx="{rx}" fill="#0e0e12"/>\n'
        f'  <rect width="{w}" height="{h}" rx="{rx}" fill="url(#dots)"/>\n'
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{rx - 0.5}" fill="none" stroke="#26262f"/>\n'
        f'  <rect x="{gx}" y="0.5" width="{glow_w}" height="1.5" rx="1" fill="url(#staticAccent)" opacity="0.72"/>'
    )


def http_get(url: str, token: str | None = None) -> str:
    headers = {
        "User-Agent": "aaryanrwt-profile-generator/1.0",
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
            "User-Agent": "aaryanrwt-profile-generator/1.0",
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
    own_repos = [r for r in repos_json if not r.get("fork")]
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos_json)

    top_repo_name = "athena"
    top_repo_stars = 30
    if own_repos:
        best_repo = max(own_repos, key=lambda r: int(r.get("stargazers_count", 0)))
        top_repo_name = best_repo["name"]
        top_repo_stars = int(best_repo.get("stargazers_count", 0))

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
    best_month_label = bm_dt.strftime("%B %Y")

    best_day_str, best_day_cnt = max(days, key=lambda x: x[1]) if days else ("2026-08-18", 0)
    bd_dt = dt.date.fromisoformat(best_day_str)
    best_day_label = f"{bd_dt.day} {bd_dt.strftime('%b %Y')}"

    today_dt = dt.date.fromisoformat(days[-1][0]) if days else dt.date.today()
    updated_label = f"{today_dt.day} {today_dt.strftime('%b %Y')}"

    return {
        "followers": followers,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "top_repo_name": top_repo_name,
        "top_repo_stars": top_repo_stars,
        "total_year": total_year,
        "best_month_cnt": best_month_cnt,
        "best_month_label": best_month_label,
        "best_day_cnt": best_day_cnt,
        "best_day_label": best_day_label,
        "days": days,
        "today_dt": today_dt,
        "updated_label": updated_label,
    }


def render_hero(data: dict) -> str:
    repos_cnt = data["public_repos"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" height="300" role="img" aria-label="Hi, I'm Aaryan. I work for my girlfriend.">
  <style>{FONT_CSS}</style>
{static_defs()}
{card_backdrop(1200, 300)}

  <!-- Geometric AR Heraldic Monogram Shield -->
  <g transform="translate(52, 56)">
    <path d="M16 12 H116 V108 C116 142 92 164 66 178 C40 164 16 142 16 108 Z" fill="#131319" stroke="#f1f1ec" stroke-width="7" stroke-linejoin="round"/>
    <rect x="30" y="25" width="72" height="7.5" rx="3.5" fill="url(#staticAccent)"/>
    <path fill-rule="evenodd" d="M31 134 L45 44 H61 L65 134 H54 L53 105 H44 L41 134 Z M45.5 93 H52.5 L50 58 Z" fill="#f1f1ec"/>
    <path fill-rule="evenodd" d="M71 44 H91 C100 44 105 49 105 59 V76 C105 85 100 90 93 92 L105 134 H93 L82 94 H81 V134 H71 Z M81 55 V82 H89 C92 82 94 80 94 75 V60 C94 56 92 55 89 55 Z" fill="#f1f1ec"/>
  </g>

  <!-- Top-right tilted crisp static accent sticker -->
  <g transform="translate(1062, 62) rotate(-3.5)">
    <rect x="-86" y="-22" width="172" height="44" rx="11" fill="url(#staticAccent)"/>
    <text x="0" y="6" class="m" font-size="16" font-weight="800" fill="#071015" text-anchor="middle">@aaryanrwt</text>
  </g>

  <!-- Headline with crisp static vector accent pill -->
  <text x="206" y="118" class="s" font-size="66" font-weight="800" letter-spacing="-2.2" fill="#f1f1ec">Hi, I'm</text>
  <rect x="434" y="58" width="252" height="78" rx="14" fill="url(#staticAccent)"/>
  <text x="560" y="118" class="s" font-size="64" font-weight="800" letter-spacing="-2.2" fill="#071015" text-anchor="middle">Aaryan</text>

  <!-- Punchy bio -->
  <text x="208" y="177" class="s" font-size="24" font-weight="500" fill="#c7c9d3">I work for my girlfriend.</text>

  <!-- Role & stack pills -->
  <g>
    <rect x="208" y="214" width="186" height="36" rx="18" fill="#15151b" stroke="url(#staticAccent)" stroke-width="1.5"/>
    <text x="301" y="237" class="m" font-size="13.5" font-weight="600" fill="#f1f1ec" text-anchor="middle">AI &amp; ML engineer</text>

    <rect x="408" y="214" width="204" height="36" rx="18" fill="#15151b" stroke="#2c2c36"/>
    <text x="510" y="237" class="m" font-size="13.5" fill="#d4d4dc" text-anchor="middle">Python · Rust · Go</text>

    <rect x="626" y="214" width="178" height="36" rx="18" fill="#15151b" stroke="#2c2c36"/>
    <text x="715" y="237" class="m" font-size="13.5" fill="#9d9da8" text-anchor="middle">{repos_cnt} public repos</text>
  </g>
</svg>
"""


def render_button(width: int, primary: bool, label_bold: str, label_muted: str = "") -> str:
    if primary:
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 46" width="{width}" height="46" role="img" aria-label="{html.escape(label_bold)}">
  <style>{FONT_CSS}</style>
  <defs>
{STATIC_GRAD_DEF}
  </defs>
  <rect x="1" y="1" width="{width - 2}" height="44" rx="12" fill="url(#staticAccent)"/>
  <text x="{width / 2:.1f}" y="29" class="m" font-size="16" font-weight="800" fill="#071015" text-anchor="middle">{html.escape(label_bold)}</text>
</svg>
"""
    bg = f'  <rect x="1" y="1" width="{width - 2}" height="44" rx="12" fill="#15151b" stroke="#2c2c36"/>'
    if label_muted:
        txt = (
            f'  <text x="{width / 2:.1f}" y="29" class="m" font-size="16" font-weight="700" fill="#f1f1ec" text-anchor="middle">'
            f'{html.escape(label_bold)}<tspan font-weight="400" fill="#9d9da8" font-size="13.5" dx="10">{html.escape(label_muted)}</tspan></text>'
        )
    else:
        txt = f'  <text x="{width / 2:.1f}" y="29" class="m" font-size="16" font-weight="700" fill="#f1f1ec" text-anchor="middle">{html.escape(label_bold)}</text>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 46" width="{width}" height="46" role="img" aria-label="{html.escape(label_bold)}">
  <style>{FONT_CSS}</style>
{bg}
{txt}
</svg>
"""


def render_stats(data: dict, sg: dict) -> str:
    clips = '    <clipPath id="cpStat1"><rect x="48" y="108" width="352" height="168" rx="16"/></clipPath>\n'
    stat1_sg = sg_card_fill(sg, "cpStat1", 48, 108, 352, 168)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 316" width="1200" height="316" role="img" aria-label="On GitHub: {data['total_year']:,} contributions in the last year.">
  <style>{animated_style(sg)}</style>
{animated_defs(sg, clips)}
{card_backdrop(1200, 316)}

  <text x="48" y="72" class="s" font-size="34" font-weight="800" letter-spacing="-1" fill="#f1f1ec">On GitHub</text>
  <text x="1152" y="70" class="m" font-size="14" fill="#7f7f8a" text-anchor="end">redrawn every night · {html.escape(data['updated_label'])}</text>

  <!-- Tile 1: Moving 3D ShaderGradient Showcase Card -->
  <g>
{stat1_sg}
    <text x="72" y="182" class="s" font-size="64" font-weight="800" letter-spacing="-2.2" fill="#071015">{data['total_year']:,}</text>
    <text x="72" y="220" class="m" font-size="14" font-weight="700" fill="#0f252c">contributions in</text>
    <text x="72" y="242" class="m" font-size="14" font-weight="700" fill="#0f252c">the last year</text>
  </g>

  <!-- Tile 2: Best Month -->
  <g>
    <rect x="424" y="108" width="352" height="168" rx="16" fill="#15151b" stroke="#26262f"/>
    <text x="448" y="182" class="s" font-size="64" font-weight="800" letter-spacing="-2.2" fill="#f1f1ec">{data['best_month_cnt']:,}</text>
    <text x="448" y="220" class="m" font-size="14" fill="#9d9da8">my most productive month</text>
    <text x="448" y="242" class="m" font-size="14" fill="#d4d4dc">{html.escape(data['best_month_label'])}</text>
  </g>

  <!-- Tile 3: Single-Day Record -->
  <g>
    <rect x="800" y="108" width="352" height="168" rx="16" fill="#15151b" stroke="#26262f"/>
    <text x="824" y="182" class="s" font-size="64" font-weight="800" letter-spacing="-2.2" fill="#f1f1ec">{data['best_day_cnt']:,}</text>
    <text x="824" y="220" class="m" font-size="14" fill="#9d9da8">my record for a single day</text>
    <text x="824" y="242" class="m" font-size="14" fill="#d4d4dc">{html.escape(data['best_day_label'])}</text>
  </g>
</svg>
"""


def render_mini_card(
    eyebrow: str,
    cta_text: str,
    big_num: int,
    unit_text: str,
    goal: int,
    footer_text: str,
) -> str:
    w, h = 588, 230
    track_w = 492
    ratio = min(1.0, max(0.04, big_num / max(1, goal)))
    fill_w = round(track_w * ratio, 1)
    num_str = f"{big_num:,}"
    unit_dx = 48 + len(num_str) * 38 + 14

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{html.escape(eyebrow)}: {num_str} {html.escape(unit_text)}">
  <style>{FONT_CSS}</style>
{static_defs()}
{card_backdrop(w, h)}

  <text x="48" y="58" class="m" font-size="13.5" font-weight="600" letter-spacing="0.6" fill="#9d9da8">{html.escape(eyebrow)}</text>

  <rect x="426" y="34" width="114" height="34" rx="10" fill="url(#staticAccent)"/>
  <text x="483" y="56" class="m" font-size="13.5" font-weight="800" fill="#071015" text-anchor="middle">{html.escape(cta_text)}</text>

  <text x="48" y="130" class="s" font-size="62" font-weight="800" letter-spacing="-2" fill="#f1f1ec">{num_str}</text>
  <text x="{unit_dx}" y="130" class="m" font-size="18" fill="#9d9da8">{html.escape(unit_text)}</text>

  <rect x="48" y="158" width="{track_w}" height="8" rx="4" fill="#1c1c24"/>
  <rect x="48" y="158" width="{fill_w}" height="8" rx="4" fill="url(#staticAccent)"/>

  <text x="48" y="192" class="m" font-size="13" fill="#7f7f8a">{html.escape(footer_text)}</text>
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

    mask_def = (
        '    <mask id="heatMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1200" height="490">\n'
        + "\n".join(mask_rects)
        + "\n    </mask>\n"
        + '    <mask id="legMask" maskUnits="userSpaceOnUse" x="990" y="435" width="130" height="30">\n'
        + "\n".join(leg_mask)
        + "\n    </mask>\n"
    )

    bw, bh = sg["board"]["w"], sg["board"]["h"]
    bsx = 1110.0 / bw
    bsy = 290.0 / bh

    cw, ch = sg["card"]["w"], sg["card"]["h"]
    lsx = 110.0 / cw
    lsy = 24.0 / ch

    months_block = "\n".join(month_labels)
    base_block = "\n".join(base_rects)
    texts_block = "\n".join(count_texts)
    leg_base_block = "\n".join(leg_base)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 490" width="1200" height="490" role="img" aria-label="{six_month_total:,} contributions in the last 6 months shown per day.">
  <style>{animated_style(sg, include_board=True)}</style>
{animated_defs(sg, mask_def, include_board=True)}
{card_backdrop(1200, 490)}

  <text x="48" y="70" class="s" font-size="31" font-weight="800" letter-spacing="-0.8" fill="#f1f1ec"><tspan fill="url(#staticAccent)">{six_month_total:,}</tspan><tspan font-size="26" font-weight="700" dx="10">contributions in the last 6 months</tspan></text>

{months_block}
{base_block}

  <!-- Unified 3D WebGL ShaderGradient wave flowing seamlessly across all active day cells -->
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

    follower_goal = 100 if data["followers"] < 100 else ((data["followers"] // 100) + 1) * 100
    f_pct = round(100 * data["followers"] / follower_goal)
    star_goal = 100 if data["total_stars"] < 100 else ((data["total_stars"] // 100) + 1) * 100
    s_pct = round(100 * data["total_stars"] / star_goal)

    files: dict[str, str] = {
        "hero.svg": render_hero(data),
        "btn-github.svg": render_button(174, True, "@aaryanrwt"),
        "btn-athena.svg": render_button(
            204, False, data["top_repo_name"], f"{data['top_repo_stars']} ★"
        ),
        "btn-x.svg": render_button(184, False, "X", "@aaryanrwt"),
        "btn-email.svg": render_button(190, False, "Email", "say hi →"),
        "stats.svg": render_stats(data, sg),
        "card-followers.svg": render_mini_card(
            eyebrow="GITHUB · @AARYANRWT",
            cta_text="Follow →",
            big_num=data["followers"],
            unit_text="followers",
            goal=follower_goal,
            footer_text=f"{f_pct}% of {follower_goal} followers milestone",
        ),
        "card-stars.svg": render_mini_card(
            eyebrow=f"OPEN SOURCE · {data['public_repos']} REPOS",
            cta_text="Explore →",
            big_num=data["total_stars"],
            unit_text="stars earned",
            goal=star_goal,
            footer_text=f"{s_pct}% of {star_goal} stars · flagship: {data['top_repo_name']} ({data['top_repo_stars']} ★)",
        ),
        "heatmap.svg": render_heatmap(data, sg),
    }

    for name, content in files.items():
        out = IMG_DIR / name
        out.write_text(content, encoding="utf-8")
        print(f"Wrote {out.relative_to(ROOT)} ({len(content):,} bytes)")


if __name__ == "__main__":
    main()
