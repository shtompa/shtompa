#!/usr/bin/env python3
"""Generate bespoke animated dark glassmorphic SVGs for github.com/shtompa.

Zero external dependencies — uses only Python 3 stdlib and the GitHub API.
Outputs:
  - assets/header.svg
  - assets/about.svg
  - assets/stack.svg
  - assets/stats.svg
  - assets/contrib3d.svg
  - assets/footer.svg
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CACHE_PATH = ROOT / "scripts" / ".profile_cache.json"

USERNAME = sys.argv[1] if len(sys.argv) > 1 else "shtompa"
DISPLAY_NAME = "Akhil Sharma"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""

# Color palette: Obsidian + Cyan / Indigo / Violet / Emerald
BG = "#070b14"
CARD_BG = "#0f172a"
CYAN = "#38bdf8"
INDIGO = "#818cf8"
VIOLET = "#c084fc"
EMERALD = "#34d399"
TEXT = "#f1f5f9"
MUTED = "#94a3b8"


def esc(val: object) -> str:
    return html.escape(str(val), quote=True)


def fetch_github_data(username: str, token: str) -> dict:
    """Fetch real profile stats & 365-day contribution calendar via GitHub API."""
    query = """
    query($login: String!) {
      user(login: $login) {
        name
        followers { totalCount }
        repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
          totalCount
          nodes {
            stargazerCount
            primaryLanguage { name color }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """

    if token:
        try:
            payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
            req = urllib.request.Request(
                "https://api.github.com/graphql",
                data=payload,
                headers={
                    "Authorization": f"bearer {token}",
                    "Content-Type": "application/json",
                    "User-Agent": f"{username}-profile-generator",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if "data" in data and data["data"].get("user"):
                user = data["data"]["user"]
                CACHE_PATH.write_text(json.dumps(user, indent=2), encoding="utf-8")
                return user
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError) as exc:
            print(f"[warn] GraphQL fetch failed ({exc}), trying cache/fallback...", file=sys.stderr)

    if CACHE_PATH.exists():
        print("[info] Using cached profile data.", file=sys.stderr)
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))

    # Minimal public fallback if running completely unauthenticated with no cache
    return {
        "name": DISPLAY_NAME,
        "followers": {"totalCount": 0},
        "repositories": {"totalCount": 2, "nodes": []},
        "contributionsCollection": {
            "totalCommitContributions": 0,
            "totalPullRequestContributions": 0,
            "totalIssueContributions": 0,
            "restrictedContributionsCount": 0,
            "contributionCalendar": {"totalContributions": 0, "weeks": []},
        },
    }


def compute_streaks(weeks: list[dict]) -> tuple[int, int]:
    """Return (current_streak, longest_streak) from contributionCalendar weeks."""
    days = []
    for week in weeks:
        for d in week.get("contributionDays", []):
            days.append((d["date"], d["contributionCount"]))
    days.sort(key=lambda x: x[0])

    longest = 0
    running = 0
    for _, count in days:
        if count > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    current = 0
    # Allow today to be 0 without breaking an active streak from yesterday
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1

    return current, longest


def compute_languages(user: dict) -> list[tuple[str, float, str]]:
    """Return top public languages sorted by percentage."""
    totals: dict[str, int] = {}
    colors: dict[str, str] = {}
    for repo in user.get("repositories", {}).get("nodes", []):
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            size = edge["size"]
            color = edge["node"].get("color") or CYAN
            totals[name] = totals.get(name, 0) + size
            colors[name] = color

    grand = sum(totals.values())
    if grand == 0:
        return [
            ("TypeScript", 42.0, "#3178c6"),
            ("Java", 34.0, "#b07219"),
            ("Kotlin", 14.0, "#a97bff"),
            ("CSS", 10.0, "#563d7c"),
        ]

    ordered = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    return [(name, round(size * 100.0 / grand, 1), colors[name]) for name, size in ordered]


def avatar_data_uri() -> str:
    for fname, mime in [("avatar.png", "image/png"), ("avatar.jpg", "image/jpeg")]:
        path = ASSETS / fname
        if path.exists():
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            return f"data:{mime};base64,{b64}"
    return f"https://avatars.githubusercontent.com/u/32323419?v=4&amp;s=256"


def build_header() -> str:
    av = avatar_data_uri()
    taglines = [
        "Mobile &amp; Full-Stack Software Developer",
        "Android  •  Kotlin  •  Compose Multiplatform",
        "React Native  •  Flutter  •  Next.js",
        "Clean architecture  •  Locked 60 FPS",
        "Always learning. Always building.",
    ]
    dur = 15
    step = 1.0 / len(taglines)
    tagline_els = []
    for i, text in enumerate(taglines):
        t0 = i * step
        t1 = t0 + step * 0.12
        t2 = t0 + step * 0.88
        t3 = (i + 1) * step
        kt = f"0;{t0:.3f};{t1:.3f};{t2:.3f};{min(t3, 1.0):.3f};1"
        tagline_els.append(
            f'<text x="605" y="220" text-anchor="middle" fill="#e2e8f0" font-size="21" font-weight="500" '
            f'font-family="\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif" opacity="0">{text}'
            f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" '
            f'keyTimes="{kt}" values="0;0;1;1;0;0"/></text>'
        )

    pills = [
        ("Software Developer", CYAN, 178),
        ("India", INDIGO, 76),
        ("Open to collaborate", EMERALD, 172),
    ]
    gap = 12
    total_w = sum(w for _, _, w in pills) + gap * (len(pills) - 1)
    px = 605 - total_w / 2
    pill_els = []
    for label, color, w in pills:
        cx = px + w / 2
        pill_els.append(
            f'<rect x="{px:.1f}" y="256" width="{w}" height="32" rx="16" '
            f'fill="{color}" fill-opacity="0.14" stroke="{color}" stroke-opacity="0.78" stroke-width="1.2"/>'
            f'<text x="{cx:.1f}" y="277" text-anchor="middle" fill="{color}" font-size="13" '
            f'font-weight="600" font-family="\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif">{label}</text>'
        )
        px += w + gap

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 330" width="1000" height="330" role="img" aria-label="{DISPLAY_NAME} — Software Developer">
<defs>
  <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{CYAN}"/>
    <stop offset="0.5" stop-color="{INDIGO}"/>
    <stop offset="1" stop-color="{VIOLET}"/>
  </linearGradient>
  <linearGradient id="nameGrad" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#ffffff"/>
    <stop offset="0.55" stop-color="#e0f2fe"/>
    <stop offset="1" stop-color="#ddd6fe"/>
  </linearGradient>
  <linearGradient id="borderGrad" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{CYAN}"/>
    <stop offset="0.5" stop-color="{VIOLET}"/>
    <stop offset="1" stop-color="{EMERALD}"/>
  </linearGradient>
  <filter id="aurora" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="58"/>
  </filter>
  <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="1" fill="#94a3b8" fill-opacity="0.16"/>
  </pattern>
  <clipPath id="rc"><rect width="1000" height="330" rx="24"/></clipPath>
  <clipPath id="avClip"><circle cx="155" cy="165" r="92"/></clipPath>
</defs>
<g clip-path="url(#rc)">
  <rect width="1000" height="330" fill="{BG}"/>
  <g filter="url(#aurora)">
    <circle cx="160" cy="80" r="135" fill="{CYAN}" opacity="0.48">
      <animate attributeName="cx" values="160;320;160" dur="16s" repeatCount="indefinite"/>
    </circle>
    <circle cx="520" cy="320" r="145" fill="{INDIGO}" opacity="0.46">
      <animate attributeName="cy" values="320;235;320" dur="14s" repeatCount="indefinite"/>
    </circle>
    <circle cx="880" cy="65" r="155" fill="{VIOLET}" opacity="0.44">
      <animate attributeName="cx" values="880;710;880" dur="18s" repeatCount="indefinite"/>
    </circle>
    <circle cx="810" cy="300" r="125" fill="{EMERALD}" opacity="0.34">
      <animate attributeName="cx" values="810;915;810" dur="15s" repeatCount="indefinite"/>
    </circle>
  </g>
  <rect width="1000" height="330" fill="url(#grid)"/>
  <rect width="1000" height="330" fill="{BG}" opacity="0.28"/>

  <!-- Avatar + animated rings -->
  <circle cx="155" cy="165" r="100" fill="none" stroke="url(#ring)" stroke-width="4"/>
  <circle cx="155" cy="165" r="110" fill="none" stroke="url(#ring)" stroke-opacity="0.42" stroke-width="2" stroke-dasharray="4 10">
    <animateTransform attributeName="transform" type="rotate" from="0 155 165" to="360 155 165" dur="28s" repeatCount="indefinite"/>
  </circle>
  <circle cx="155" cy="165" r="93" fill="#0f172a"/>
  <image href="{av}" x="63" y="73" width="184" height="184" clip-path="url(#avClip)" preserveAspectRatio="xMidYMid slice"/>

  <!-- Hero typography -->
  <text x="605" y="102" text-anchor="middle" fill="#cbd5e1" fill-opacity="0.82" font-size="14" font-weight="600" letter-spacing="8" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">HI, I&#39;M</text>
  <text x="605" y="172" text-anchor="middle" font-size="68" font-weight="800" fill="url(#nameGrad)" letter-spacing="-1.2" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{DISPLAY_NAME}</text>
  <rect x="475" y="186" width="260" height="4" rx="2" fill="url(#borderGrad)"/>

  {"".join(tagline_els)}
  {"".join(pill_els)}
</g>
<rect x="1.5" y="1.5" width="997" height="327" rx="23" fill="none" stroke="url(#borderGrad)" stroke-opacity="0.72" stroke-width="2"/>
</svg>'''


def build_about() -> str:
    cards = [
        (36, 128, 296, 118, CYAN, "MOBILE ENGINEERING", "Native Android &amp; KMP", "High-performance Java/Kotlin apps,\nCompose Multiplatform &amp; 60 FPS UI."),
        (352, 128, 296, 118, INDIGO, "CROSS-PLATFORM", "React Native &amp; Flutter", "Shipping clean, responsive experiences\nacross mobile ecosystems from one core."),
        (668, 128, 296, 118, EMERALD, "WEB &amp; QUALITY", "Next.js &amp; Testing", "TypeScript, Tailwind CSS v4, Vitest,\nPlaywright &amp; accessibility-first UX."),
    ]
    card_els = []
    for x, y, w, h, color, kicker, title, desc in cards:
        l1, l2 = desc.split("\n")
        card_els.append(f'''
  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#0f172a" fill-opacity="0.88" stroke="{color}" stroke-opacity="0.32" stroke-width="1.2"/>
  <rect x="{x+20}" y="{y}" width="56" height="3" rx="1.5" fill="{color}"/>
  <text x="{x+20}" y="{y+30}" fill="{color}" font-size="11" font-weight="700" letter-spacing="1.6" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{kicker}</text>
  <text x="{x+20}" y="{y+56}" fill="{TEXT}" font-size="19" font-weight="700" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{title}</text>
  <text x="{x+20}" y="{y+81}" fill="{MUTED}" font-size="13" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{l1}</text>
  <text x="{x+20}" y="{y+100}" fill="{MUTED}" font-size="13" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{l2}</text>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 280" width="1000" height="280" role="img" aria-label="About Akhil Sharma">
<defs>
  <linearGradient id="abBorder" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{CYAN}" stop-opacity="0.6"/>
    <stop offset="0.5" stop-color="{INDIGO}" stop-opacity="0.35"/>
    <stop offset="1" stop-color="{VIOLET}" stop-opacity="0.55"/>
  </linearGradient>
  <radialGradient id="abGlow" cx="15%" cy="15%" r="70%">
    <stop offset="0" stop-color="{INDIGO}" stop-opacity="0.18"/>
    <stop offset="1" stop-color="{BG}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="abClip"><rect width="1000" height="280" rx="22"/></clipPath>
</defs>
<g clip-path="url(#abClip)">
  <rect width="1000" height="280" fill="{BG}"/>
  <rect width="1000" height="280" fill="url(#abGlow)"/>
  <text x="38" y="46" fill="{CYAN}" font-size="12" font-weight="700" letter-spacing="2.4" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">ABOUT ME</text>
  <text x="38" y="80" fill="{TEXT}" font-size="25" font-weight="700" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">Building fast, resilient mobile apps &amp; modern web interfaces.</text>
  <text x="38" y="106" fill="{MUTED}" font-size="14.5" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">Software developer from India focused on performance, clean architecture, and thoughtful UI across Android, cross-platform mobile, and React/Next.js.</text>
  {"".join(card_els)}
</g>
<rect x="1" y="1" width="998" height="278" rx="21" fill="none" stroke="url(#abBorder)" stroke-width="1.5"/>
</svg>'''


def build_stack() -> str:
    groups = [
        (
            36, 56, 454, 118, CYAN, "MOBILE DEVELOPMENT",
            [("Android", "#3ddc84"), ("Kotlin", "#a97bff"), ("Java", "#f89820"), ("Compose Multiplatform", "#4285f4"), ("React Native", "#61dafb"), ("Flutter", "#54c5f8")],
        ),
        (
            510, 56, 454, 118, VIOLET, "WEB FRONTEND",
            [("Next.js 16", "#f8fafc"), ("React 19", "#61dafb"), ("TypeScript", "#3178c6"), ("JavaScript", "#f7df1e"), ("Tailwind CSS v4", "#38bdf8"), ("HTML &amp; CSS", "#fb923c")],
        ),
        (
            36, 192, 454, 112, INDIGO, "STATE &amp; ARCHITECTURE",
            [("TanStack Query", "#ff4154"), ("Zustand", "#eab308"), ("React Hook Form", "#ec5990"), ("Zod", "#60a5fa"), ("Clean Architecture", "#34d399")],
        ),
        (
            510, 192, 454, 112, EMERALD, "TESTING &amp; TOOLING",
            [("Vitest", "#a3e635"), ("Playwright", "#45ba4b"), ("MSW v3", "#fb923c"), ("axe-core", "#c084fc"), ("Git &amp; Actions", "#f1f5f9"), ("ESLint", "#818cf8")],
        ),
    ]

    group_els = []
    for gx, gy, gw, gh, accent, title, items in groups:
        group_els.append(
            f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="16" fill="#0f172a" fill-opacity="0.9" stroke="{accent}" stroke-opacity="0.34" stroke-width="1.2"/>'
            f'<circle cx="{gx+22}" cy="{gy+26}" r="4" fill="{accent}"/>'
            f'<text x="{gx+34}" y="{gy+30}" fill="{accent}" font-size="11.5" font-weight="700" letter-spacing="1.6" font-family="\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif">{title}</text>'
        )
        cx = gx + 18
        cy = gy + 48
        max_x = gx + gw - 18
        for label, color in items:
            raw_len = len(label.replace("&amp;", "&"))
            cw = max(68, raw_len * 7.8 + 26)
            if cx + cw > max_x:
                cx = gx + 18
                cy += 34
            group_els.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cw:.1f}" height="26" rx="8" fill="{color}" fill-opacity="0.12" stroke="{color}" stroke-opacity="0.52" stroke-width="1"/>'
                f'<text x="{cx + cw/2:.1f}" y="{cy + 17.5:.1f}" text-anchor="middle" fill="{TEXT}" font-size="12" font-weight="600" font-family="\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif">{label}</text>'
            )
            cx += cw + 8

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 336" width="1000" height="336" role="img" aria-label="Tech Stack">
<defs>
  <linearGradient id="stBorder" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{CYAN}" stop-opacity="0.55"/>
    <stop offset="0.5" stop-color="{VIOLET}" stop-opacity="0.4"/>
    <stop offset="1" stop-color="{EMERALD}" stop-opacity="0.55"/>
  </linearGradient>
  <clipPath id="stClip"><rect width="1000" height="336" rx="22"/></clipPath>
</defs>
<g clip-path="url(#stClip)">
  <rect width="1000" height="336" fill="{BG}"/>
  <text x="38" y="34" fill="{VIOLET}" font-size="12" font-weight="700" letter-spacing="2.4" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">TECH ARSENAL</text>
  <text x="962" y="34" text-anchor="end" fill="{MUTED}" font-size="12" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">Mobile · Web · Quality</text>
  {"".join(group_els)}
</g>
<rect x="1" y="1" width="998" height="334" rx="21" fill="none" stroke="url(#stBorder)" stroke-width="1.5"/>
</svg>'''


def build_stats(user: dict) -> str:
    cc = user.get("contributionsCollection", {})
    cal = cc.get("contributionCalendar", {})
    weeks = cal.get("weeks", [])
    total_contribs = cal.get("totalContributions", 0)
    commits = cc.get("totalCommitContributions", 0)
    prs = cc.get("totalPullRequestContributions", 0)
    public_repos = user.get("repositories", {}).get("totalCount", 0)
    stars = sum(r.get("stargazerCount", 0) for r in user.get("repositories", {}).get("nodes", []))
    followers = user.get("followers", {}).get("totalCount", 0)
    curr_streak, long_streak = compute_streaks(weeks)
    langs = compute_languages(user)

    kpis = [
        ("CONTRIBUTIONS", f"{total_contribs:,}", "Last 365 days", CYAN),
        ("PUBLIC REPOS", f"{public_repos}", f"{stars} stars · {followers} followers", INDIGO),
        ("CURRENT STREAK", f"{curr_streak}d", f"Longest: {long_streak}d", EMERALD),
        ("COMMITS &amp; PRS", f"{commits}", f"{prs} pull requests", VIOLET),
    ]

    kpi_els = []
    kw = 218
    gap = 16
    for i, (label, val, sub, color) in enumerate(kpis):
        x = 40 + i * (kw + gap)
        kpi_els.append(f'''
  <rect x="{x}" y="58" width="{kw}" height="106" rx="14" fill="#0f172a" fill-opacity="0.92" stroke="{color}" stroke-opacity="0.38" stroke-width="1.2"/>
  <text x="{x+18}" y="84" fill="{color}" font-size="11" font-weight="700" letter-spacing="1.4" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{label}</text>
  <text x="{x+18}" y="126" fill="{TEXT}" font-size="36" font-weight="800" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{val}</text>
  <text x="{x+18}" y="149" fill="{MUTED}" font-size="12" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{sub}</text>''')

    # Stacked language progress bar
    bar_x, bar_y, bar_w, bar_h = 40, 212, 920, 14
    seg_els = []
    cur = bar_x
    for i, (name, pct, color) in enumerate(langs):
        sw = max(8.0, bar_w * pct / 100.0) if i < len(langs) - 1 else (bar_x + bar_w - cur)
        seg_els.append(f'<rect x="{cur:.1f}" y="{bar_y}" width="{max(0.0, sw):.1f}" height="{bar_h}" fill="{color}"/>')
        cur += sw

    legend_els = []
    lx = 40
    for name, pct, color in langs:
        legend_els.append(
            f'<circle cx="{lx+5}" cy="248" r="5" fill="{color}"/>'
            f'<text x="{lx+16}" y="252" fill="{TEXT}" font-size="12.5" font-weight="600" font-family="\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif">{esc(name)}</text>'
            f'<text x="{lx+20+len(name)*7.4:.1f}" y="252" fill="{MUTED}" font-size="12" font-family="\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif">{pct:.1f}%</text>'
        )
        lx += 165

    updated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 282" width="1000" height="282" role="img" aria-label="Live GitHub Stats for {USERNAME}">
<defs>
  <linearGradient id="statBorder" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{CYAN}" stop-opacity="0.65"/>
    <stop offset="0.5" stop-color="{INDIGO}" stop-opacity="0.55"/>
    <stop offset="1" stop-color="{EMERALD}" stop-opacity="0.65"/>
  </linearGradient>
  <clipPath id="barClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"/></clipPath>
  <clipPath id="statClip"><rect width="1000" height="282" rx="22"/></clipPath>
</defs>
<g clip-path="url(#statClip)">
  <rect width="1000" height="282" fill="{BG}"/>
  <text x="40" y="36" fill="{CYAN}" font-size="12" font-weight="700" letter-spacing="2.4" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">LIVE GITHUB STATS</text>
  <text x="960" y="36" text-anchor="end" fill="{MUTED}" font-size="11.5" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">@{USERNAME} · updated {updated}</text>
  {"".join(kpi_els)}
  <text x="40" y="198" fill="{MUTED}" font-size="11.5" font-weight="700" letter-spacing="1.6" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">TOP LANGUAGES (PUBLIC REPOS)</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7" fill="#1e293b"/>
  <g clip-path="url(#barClip)">{"".join(seg_els)}</g>
  {"".join(legend_els)}
</g>
<rect x="1" y="1" width="998" height="280" rx="21" fill="none" stroke="url(#statBorder)" stroke-width="1.5"/>
</svg>'''


def shade_hex(hex_color: str, factor: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


def build_contrib3d(user: dict) -> str:
    cal = user.get("contributionsCollection", {}).get("contributionCalendar", {})
    weeks = cal.get("weeks", [])
    total = cal.get("totalContributions", 0)

    # Pad/trim to 52 weeks if empty
    if not weeks:
        weeks = [{"contributionDays": [{"contributionCount": 0, "contributionLevel": "NONE"} for _ in range(7)]} for _ in range(52)]
    weeks = weeks[-52:]

    palette = {
        "NONE": "#1e293b",
        "FIRST_QUARTILE": "#0284c7",
        "SECOND_QUARTILE": "#38bdf8",
        "THIRD_QUARTILE": "#818cf8",
        "FOURTH_QUARTILE": "#34d399",
    }

    max_count = max(
        (d.get("contributionCount", 0) for w in weeks for d in w.get("contributionDays", [])),
        default=1,
    ) or 1

    # Isometric projection parameters
    dx, dy = 8.4, 4.2
    ox, oy = 500 - 22.5 * dx, 148
    bars = []

    for wi, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        for di, day in enumerate(days):
            cnt = day.get("contributionCount", 0)
            lvl = day.get("contributionLevel", "NONE")
            base_color = palette.get(lvl, "#1e293b")
            top_c = shade_hex(base_color, 1.15) if cnt > 0 else "#253145"
            left_c = shade_hex(base_color, 0.78) if cnt > 0 else "#182234"
            right_c = shade_hex(base_color, 0.56) if cnt > 0 else "#111927"

            h = 4.0 if cnt == 0 else min(84.0, 10.0 + (cnt / max_count) ** 0.72 * 74.0)

            cx = ox + (wi - di) * dx + 260
            cy = oy + (wi + di) * dy - 75

            # Diamond top corners
            t0 = (cx, cy - h)
            t1 = (cx + dx * 0.88, cy + dy * 0.88 - h)
            t2 = (cx, cy + dy * 1.76 - h)
            t3 = (cx - dx * 0.88, cy + dy * 0.88 - h)

            b1 = (t1[0], t1[1] + h)
            b2 = (t2[0], t2[1] + h)
            b3 = (t3[0], t3[1] + h)

            bars.append(
                f'<polygon points="{t0[0]:.1f},{t0[1]:.1f} {t1[0]:.1f},{t1[1]:.1f} {t2[0]:.1f},{t2[1]:.1f} {t3[0]:.1f},{t3[1]:.1f}" fill="{top_c}"/>'
                f'<polygon points="{t3[0]:.1f},{t3[1]:.1f} {t2[0]:.1f},{t2[1]:.1f} {b2[0]:.1f},{b2[1]:.1f} {b3[0]:.1f},{b3[1]:.1f}" fill="{left_c}"/>'
                f'<polygon points="{t2[0]:.1f},{t2[1]:.1f} {t1[0]:.1f},{t1[1]:.1f} {b1[0]:.1f},{b1[1]:.1f} {b2[0]:.1f},{b2[1]:.1f}" fill="{right_c}"/>'
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 410" width="1000" height="410" role="img" aria-label="3D Contribution View for {USERNAME}">
<defs>
  <linearGradient id="c3dBorder" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{CYAN}" stop-opacity="0.55"/>
    <stop offset="0.5" stop-color="{INDIGO}" stop-opacity="0.45"/>
    <stop offset="1" stop-color="{EMERALD}" stop-opacity="0.55"/>
  </linearGradient>
  <radialGradient id="c3dGlow" cx="50%" cy="62%" r="48%">
    <stop offset="0" stop-color="{CYAN}" stop-opacity="0.16"/>
    <stop offset="1" stop-color="{BG}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="c3dClip"><rect width="1000" height="410" rx="22"/></clipPath>
</defs>
<g clip-path="url(#c3dClip)">
  <rect width="1000" height="410" fill="{BG}"/>
  <rect width="1000" height="410" fill="url(#c3dGlow)"/>
  <text x="40" y="38" fill="{EMERALD}" font-size="12" font-weight="700" letter-spacing="2.4" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">3D CONTRIBUTION LANDSCAPE</text>
  <text x="960" y="38" text-anchor="end" fill="{MUTED}" font-size="12.5" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif">{total:,} contributions in the last year</text>
  <g>{"".join(bars)}</g>
  <g transform="translate(40,376)" font-family="'Segoe UI','Helvetica Neue',Arial,sans-serif" font-size="11.5" fill="{MUTED}">
    <text x="0" y="10">Less</text>
    <rect x="36" y="0" width="12" height="12" rx="3" fill="#1e293b"/>
    <rect x="52" y="0" width="12" height="12" rx="3" fill="#0284c7"/>
    <rect x="68" y="0" width="12" height="12" rx="3" fill="#38bdf8"/>
    <rect x="84" y="0" width="12" height="12" rx="3" fill="#818cf8"/>
    <rect x="100" y="0" width="12" height="12" rx="3" fill="#34d399"/>
    <text x="120" y="10">More</text>
  </g>
</g>
<rect x="1" y="1" width="998" height="408" rx="21" fill="none" stroke="url(#c3dBorder)" stroke-width="1.5"/>
</svg>'''


def build_footer() -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 18" width="1000" height="18" role="img" aria-hidden="true">
<defs>
  <linearGradient id="ftGrad" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{CYAN}">
      <animate attributeName="stop-color" values="{CYAN};{VIOLET};{EMERALD};{CYAN}" dur="12s" repeatCount="indefinite"/>
    </stop>
    <stop offset="0.5" stop-color="{INDIGO}"/>
    <stop offset="1" stop-color="{EMERALD}">
      <animate attributeName="stop-color" values="{EMERALD};{CYAN};{VIOLET};{EMERALD}" dur="12s" repeatCount="indefinite"/>
    </stop>
  </linearGradient>
</defs>
<rect x="0" y="6" width="1000" height="6" rx="3" fill="url(#ftGrad)" opacity="0.88"/>
</svg>'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    user = fetch_github_data(USERNAME, TOKEN)

    outputs = {
        "header.svg": build_header(),
        "about.svg": build_about(),
        "stack.svg": build_stack(),
        "stats.svg": build_stats(user),
        "contrib3d.svg": build_contrib3d(user),
        "footer.svg": build_footer(),
    }
    for name, svg in outputs.items():
        path = ASSETS / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
