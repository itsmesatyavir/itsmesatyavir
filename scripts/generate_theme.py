#!/usr/bin/env python3
"""
Dynamic GitHub Profile Theme Engine for @itsmesatyavir (FORESTARMY)

Automatically adapts SVGs based on:
  - Time of day (Dawn, Morning, Afternoon, Evening, Night)
  - Calendar season (Winter, Spring, Summer, Autumn)
  - Major global & Indian festivals (Christmas/Santa, New Year, Diwali, Holi,
    Halloween, Valentine's, Republic Day, Independence Day)
  - Dark & Light color schemes (via dual dark/light SVG generation)
  - Live hemisphere-aware World Zones (India, Russia/Moscow, Europe, USA, Japan, Australia)
  - Live GitHub API statistics (repos, stars, followers, lifetime contributions, top languages)

Zero external dependencies — uses Python standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "itsmesatyavir"
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
CACHE_FILE = ASSETS_DIR / "stats_cache.json"

FONT_SANS = "'Segoe UI', Ubuntu, -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Accurate festival dates for lunar-calendar festivals (2025-2030)
DIWALI_DATES = {
    2025: (10, 20),
    2026: (11, 8),
    2027: (10, 29),
    2028: (10, 17),
    2029: (11, 5),
    2030: (10, 26),
}

HOLI_DATES = {
    2025: (3, 14),
    2026: (3, 4),
    2027: (3, 22),
    2028: (3, 11),
    2029: (3, 1),
    2030: (3, 20),
}

LANG_COLORS = {
    "Python": "#3776AB",
    "JavaScript": "#F7DF1E",
    "TypeScript": "#3178C6",
    "HTML": "#E34F26",
    "CSS": "#1572B6",
    "Shell": "#4EAA25",
    "C++": "#F34B7D",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "Java": "#B07219",
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def get_season(month: int, hemisphere: str = "north") -> str:
    if hemisphere == "south":
        month = ((month + 5) % 12) + 1
    if month in (12, 1, 2):
        return "winter"
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    return "autumn"


def get_time_period(hour: int) -> str:
    if 5 <= hour < 8:
        return "dawn"
    if 8 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 20:
        return "evening"
    return "night"


def get_greeting(period: str) -> str:
    return {
        "dawn": "Good Early Morning",
        "morning": "Good Morning",
        "afternoon": "Good Afternoon",
        "evening": "Good Evening",
        "night": "Good Night",
    }[period]


def detect_festival(now_ist: dt.datetime) -> dict[str, Any] | None:
    y, m, d = now_ist.year, now_ist.month, now_ist.day
    today = dt.date(y, m, d)

    # Christmas / Santa Week (Dec 20 - Dec 27)
    if m == 12 and 20 <= d <= 27:
        days_to_ny = (dt.date(y + 1, 1, 1) - today).days
        return {
            "id": "christmas",
            "label": "🎄 MERRY CHRISTMAS & HOLIDAYS",
            "short": "Festive Season",
            "sub": f"{days_to_ny} days until {y + 1}",
            "accent": "#FF4D5A",
            "accent2": "#FFD166",
            "accent3": "#00E699",
        }

    # New Year Countdown & Celebration (Dec 28 - Jan 5)
    if (m == 12 and d >= 28) or (m == 1 and d <= 5):
        target_year = y + 1 if m == 12 else y
        if m == 12:
            days_left = (dt.date(y + 1, 1, 1) - today).days
            label = f"NEW YEAR {target_year} COUNTDOWN"
            sub = f"{days_left} {'day' if days_left == 1 else 'days'} to {target_year}"
        else:
            label = f"HAPPY NEW YEAR {target_year}"
            sub = f"Wishing you an amazing {target_year}"
        return {
            "id": "new_year",
            "label": label,
            "short": f"New Year {target_year}",
            "sub": sub,
            "accent": "#FFD166",
            "accent2": "#FF6B6B",
            "accent3": "#00F5D4",
        }

    # Republic Day (Jan 26)
    if m == 1 and d == 26:
        return {
            "id": "india_day",
            "label": "HAPPY REPUBLIC DAY",
            "short": "Republic Day",
            "sub": "Proudly sharing free tech from India",
            "accent": "#FF9933",
            "accent2": "#138808",
            "accent3": "#FFFFFF",
        }

    # Valentine's (Feb 13 - Feb 15)
    if m == 2 and 13 <= d <= 15:
        return {
            "id": "valentine",
            "label": "SPREAD KINDNESS & OPEN TECH",
            "short": "Love & Sharing",
            "sub": "Sharing free tools with love",
            "accent": "#FF5C8A",
            "accent2": "#FF9EBB",
            "accent3": "#00FFAA",
        }

    # Holi (lunar date +/- 1 day)
    if y in HOLI_DATES:
        hm, hd = HOLI_DATES[y]
        if abs((today - dt.date(y, hm, hd)).days) <= 1:
            return {
                "id": "holi",
                "label": "HAPPY HOLI • FESTIVAL OF COLORS",
                "short": "Happy Holi",
                "sub": "Wishing you colorful moments",
                "accent": "#FF3CAC",
                "accent2": "#FFD166",
                "accent3": "#00F5D4",
            }

    # Independence Day (Aug 15)
    if m == 8 and d == 15:
        return {
            "id": "india_day",
            "label": "HAPPY INDEPENDENCE DAY",
            "short": "Independence Day",
            "sub": "Freedom of knowledge & free tools",
            "accent": "#FF9933",
            "accent2": "#138808",
            "accent3": "#FFFFFF",
        }

    # Halloween (Oct 28 - Nov 1)
    if (m == 10 and d >= 28) or (m == 11 and d == 1):
        return {
            "id": "halloween",
            "label": "HAPPY HALLOWEEN • BATMAN MODE",
            "short": "Halloween",
            "sub": "The Dark Knight who helps you",
            "accent": "#FF7A00",
            "accent2": "#A855F7",
            "accent3": "#00FFAA",
        }

    # Diwali (lunar date +/- 2 days)
    if y in DIWALI_DATES:
        dm, dd = DIWALI_DATES[y]
        if abs((today - dt.date(y, dm, dd)).days) <= 2:
            return {
                "id": "diwali",
                "label": "HAPPY DIWALI • FESTIVAL OF LIGHTS",
                "short": "Happy Diwali",
                "sub": "Light, knowledge & free tools for all",
                "accent": "#FFB703",
                "accent2": "#FB8500",
                "accent3": "#FFE699",
            }

    return None


def get_palette(season: str, period: str, festival: dict[str, Any] | None, mode: str) -> dict[str, str]:
    """Return cohesive, high-contrast color palette for dark or light mode."""
    if mode == "dark":
        sky_map = {
            "dawn": ("#15142B", "#2D1E46", "#5E304F"),
            "morning": ("#0A192F", "#123456", "#1A4D6E"),
            "afternoon": ("#091B2A", "#0E3554", "#155263"),
            "evening": ("#141126", "#2E1C47", "#59284A"),
            "night": ("#070B14", "#0D1526", "#122136"),
        }
        season_accents = {
            "winter": ("#00F5D4", "#38BDF8", "#A5F3FC"),
            "spring": ("#00E699", "#F472B6", "#A7F3D0"),
            "summer": ("#FFB703", "#00E5FF", "#FDE68A"),
            "autumn": ("#FB923C", "#F43F5E", "#FCD34D"),
        }
        bg1, bg2, bg3 = sky_map[period]
        a1, a2, a3 = season_accents[season]
        if festival:
            a1 = festival["accent"]
            a2 = festival["accent2"]
            a3 = festival["accent3"]
        return {
            "bg1": bg1,
            "bg2": bg2,
            "bg3": bg3,
            "card_bg": "#0D1321",
            "card_bg2": "#131C31",
            "tile_bg": "#152038",
            "border": "#243452",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "subtle": "#64748B",
            "accent": a1,
            "accent2": a2,
            "accent3": a3,
            "pill_bg": "rgba(15, 23, 42, 0.72)",
            "grid_stroke": "rgba(148, 163, 184, 0.12)",
            "particle": "#E0F2FE" if season == "winter" else a2,
        }
    else:
        sky_map = {
            "dawn": ("#FFF5F0", "#FCE7F3", "#EDE9FE"),
            "morning": ("#EFF6FF", "#E0F2FE", "#ECFEFF"),
            "afternoon": ("#F0F9FF", "#E0F2FE", "#F0FDF4"),
            "evening": ("#FFF7ED", "#FCE7F3", "#EDE9FE"),
            "night": ("#EEF2FF", "#E0E7FF", "#F1F5F9"),
        }
        season_accents = {
            "winter": ("#0284C7", "#0D9488", "#0EA5E9"),
            "spring": ("#059669", "#DB2777", "#10B981"),
            "summer": ("#D97706", "#0284C7", "#F59E0B"),
            "autumn": ("#EA580C", "#DC2626", "#D97706"),
        }
        bg1, bg2, bg3 = sky_map[period]
        a1, a2, a3 = season_accents[season]
        if festival:
            if festival["id"] == "christmas":
                a1, a2, a3 = "#DC2626", "#059669", "#D97706"
            elif festival["id"] == "new_year":
                a1, a2, a3 = "#D97706", "#7C3AED", "#0284C7"
            elif festival["id"] == "diwali":
                a1, a2, a3 = "#D97706", "#EA580C", "#B45309"
            elif festival["id"] == "holi":
                a1, a2, a3 = "#DB2777", "#7C3AED", "#059669"
            elif festival["id"] == "halloween":
                a1, a2, a3 = "#EA580C", "#7C3AED", "#0D9488"
        return {
            "bg1": bg1,
            "bg2": bg2,
            "bg3": bg3,
            "card_bg": "#FFFFFF",
            "card_bg2": "#F8FAFC",
            "tile_bg": "#F1F5F9",
            "border": "#CBD5E1",
            "text": "#0F172A",
            "muted": "#475569",
            "subtle": "#64748B",
            "accent": a1,
            "accent2": a2,
            "accent3": a3,
            "pill_bg": "rgba(255, 255, 255, 0.85)",
            "grid_stroke": "rgba(15, 23, 42, 0.07)",
            "particle": "#0284C7" if season == "winter" else a2,
        }


def fetch_json(url: str, token: str | None = None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "User-Agent": "itsmesatyavir-profile-engine",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_stats(username: str, token: str | None) -> dict[str, Any]:
    """Fetch live stats from GitHub REST + GraphQL APIs with graceful fallback."""
    fallback = {
        "followers": 98,
        "public_repos": 122,
        "total_stars": 94,
        "total_forks": 16,
        "total_contributions": 571,
        "best_streak": 11,
        "member_since": "Feb 2025",
        "languages": [
            {"name": "JavaScript", "count": 42, "pct": 48.8},
            {"name": "Python", "count": 38, "pct": 44.2},
            {"name": "HTML", "count": 5, "pct": 5.8},
            {"name": "Shell", "count": 1, "pct": 1.2},
        ],
    }
    if CACHE_FILE.exists():
        try:
            fallback.update(json.loads(CACHE_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass

    stats = dict(fallback)
    try:
        user = fetch_json(f"https://api.github.com/users/{username}", token)
        stats["followers"] = int(user.get("followers", stats["followers"]))
        stats["public_repos"] = int(user.get("public_repos", stats["public_repos"]))
        created_raw = user.get("created_at", "2025-02-03T00:00:00Z")
        created_dt = dt.datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
        stats["member_since"] = created_dt.strftime("%b %Y")
        start_year = created_dt.year

        # Paginate repos to get exact stars, forks & language counts
        repos: list[dict[str, Any]] = []
        page = 1
        while page <= 5:
            batch = fetch_json(
                f"https://api.github.com/users/{username}/repos?per_page=100&page={page}",
                token,
            )
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1

        if repos:
            stats["total_stars"] = sum(int(r.get("stargazers_count", 0)) for r in repos)
            stats["total_forks"] = sum(int(r.get("forks_count", 0)) for r in repos)
            lang_counts: dict[str, int] = {}
            for r in repos:
                lang = r.get("language")
                if lang:
                    lang_counts[lang] = lang_counts.get(lang, 0) + 1
            total_l = sum(lang_counts.values()) or 1
            sorted_langs = sorted(lang_counts.items(), key=lambda kv: -kv[1])[:4]
            stats["languages"] = [
                {"name": name, "count": cnt, "pct": round(cnt * 100.0 / total_l, 1)}
                for name, cnt in sorted_langs
            ]

        # Lifetime contributions & best streak via GraphQL (when token available)
        if token:
            curr_year = dt.datetime.now(dt.timezone.utc).year
            year_fragments = []
            for yr in range(start_year, curr_year + 1):
                year_fragments.append(
                    f'y{yr}: contributionsCollection(from: "{yr}-01-01T00:00:00Z", '
                    f'to: "{yr}-12-31T23:59:59Z") {{ '
                    f'contributionCalendar {{ totalContributions '
                    f'weeks {{ contributionDays {{ contributionCount date }} }} }} }}'
                )
            query = f'{{ user(login: "{username}") {{ ' + " ".join(year_fragments) + " } }"
            gql = fetch_json("https://api.github.com/graphql", token, {"query": query})
            u_data = (gql.get("data") or {}).get("user") or {}
            total_c = 0
            all_days: list[tuple[str, int]] = []
            for yr in range(start_year, curr_year + 1):
                cal = (u_data.get(f"y{yr}") or {}).get("contributionCalendar") or {}
                total_c += int(cal.get("totalContributions", 0))
                for w in cal.get("weeks") or []:
                    for day in w.get("contributionDays") or []:
                        all_days.append((day["date"], int(day["contributionCount"])))
            if total_c > 0:
                stats["total_contributions"] = total_c
            if all_days:
                all_days.sort(key=lambda x: x[0])
                best, cur = 0, 0
                seen = set()
                for d_str, cnt in all_days:
                    if d_str in seen:
                        continue
                    seen.add(d_str)
                    if cnt > 0:
                        cur += 1
                        if cur > best:
                            best = cur
                    else:
                        cur = 0
                if best > 0:
                    stats["best_streak"] = best
    except Exception as exc:
        print(f"[warn] GitHub API fetch fallback used: {exc}")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def render_celestial(period: str, pal: dict[str, str], mode: str) -> str:
    """Render sun / moon / stars / clouds based on time of day."""
    parts: list[str] = []
    if period == "night":
        # Starfield
        stars = [
            (610, 46, 1.8, "0s"), (655, 78, 1.3, "0.6s"), (705, 38, 2.0, "1.2s"),
            (745, 92, 1.4, "0.3s"), (830, 52, 1.8, "1.5s"), (860, 118, 1.5, "0.9s"),
            (520, 40, 1.2, "1.1s"), (430, 55, 1.4, "0.4s"), (790, 148, 1.2, "1.7s"),
            (565, 90, 1.5, "0.8s"),
        ]
        star_color = "#F8FAFC" if mode == "dark" else "#475569"
        for sx, sy, sr, delay in stars:
            parts.append(
                f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{star_color}" opacity="0.8">'
                f'<animate attributeName="opacity" values="0.25;0.95;0.25" dur="3.2s" begin="{delay}" repeatCount="indefinite"/>'
                f'</circle>'
            )
        # Crescent moon with soft aura
        moon_fill = "#FEF3C7" if mode == "dark" else "#6366F1"
        moon_cut = pal["bg2"]
        parts.append(
            f'<g transform="translate(790, 74)">'
            f'<circle cx="0" cy="0" r="34" fill="{moon_fill}" opacity="0.14"/>'
            f'<circle cx="0" cy="0" r="22" fill="{moon_fill}"/>'
            f'<circle cx="9" cy="-6" r="19" fill="{moon_cut}"/>'
            f'</g>'
        )
    elif period in ("dawn", "evening"):
        sun_color = "#FF9E64" if period == "dawn" else "#FB7185"
        parts.append(
            f'<g transform="translate(795, 86)">'
            f'<circle cx="0" cy="0" r="44" fill="{sun_color}" opacity="0.16">'
            f'<animate attributeName="r" values="40;48;40" dur="5s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<circle cx="0" cy="0" r="24" fill="{sun_color}" opacity="0.92"/>'
            f'</g>'
        )
        # Subtle twilight stars
        star_color = "#FDE68A" if mode == "dark" else "#94A3B8"
        for sx, sy in [(650, 48), (710, 40), (855, 58)]:
            parts.append(
                f'<circle cx="{sx}" cy="{sy}" r="1.5" fill="{star_color}" opacity="0.65">'
                f'<animate attributeName="opacity" values="0.2;0.85;0.2" dur="3.6s" repeatCount="indefinite"/>'
                f'</circle>'
            )
    else:
        # Morning / Afternoon glowing sun
        sun_color = "#FBBF24" if mode == "dark" else "#F59E0B"
        parts.append(
            f'<g transform="translate(795, 76)">'
            f'<circle cx="0" cy="0" r="42" fill="{sun_color}" opacity="0.18">'
            f'<animate attributeName="r" values="38;46;38" dur="4.5s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<circle cx="0" cy="0" r="22" fill="{sun_color}"/>'
            f'</g>'
        )
        # Soft drifting cloud
        cloud_fill = "rgba(255,255,255,0.16)" if mode == "dark" else "rgba(255,255,255,0.88)"
        parts.append(
            f'<g opacity="0.9">'
            f'<path d="M685,104 h56 a12,12 0 0 0 0,-24 a18,18 0 0 0 -34,-5 a14,14 0 0 0 -22,12 a10,10 0 0 0 0,17 z" fill="{cloud_fill}"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0,0;18,0;0,0" dur="12s" repeatCount="indefinite"/>'
            f'</g>'
        )
    return "\n".join(parts)


def render_season_particles(season: str, pal: dict[str, str], mode: str) -> str:
    """Animated seasonal particles: Snow (Winter), Petals (Spring), Sun Motes (Summer), Leaves (Autumn)."""
    parts: list[str] = []
    if season == "winter":
        # Gentle animated snowfall across the banner
        flakes = [
            (65, 2.8, 7.5, 0.0, 12), (140, 2.0, 9.2, 1.4, -10), (225, 3.2, 6.8, 2.1, 15),
            (310, 2.2, 8.4, 0.7, -12), (395, 2.6, 7.9, 3.0, 10), (480, 3.0, 6.5, 1.8, -14),
            (565, 2.1, 9.5, 0.4, 12), (645, 3.1, 7.1, 2.6, -11), (725, 2.3, 8.7, 1.1, 14),
            (810, 2.9, 7.3, 3.5, -13), (865, 2.0, 8.9, 0.9, 9), (185, 1.8, 10.2, 4.1, -8),
            (440, 2.4, 8.0, 4.8, 11), (690, 2.6, 7.6, 3.9, -9),
        ]
        flake_col = "#E0F2FE" if mode == "dark" else "#0284C7"
        for fx, fr, dur, delay, drift in flakes:
            parts.append(
                f'<g opacity="0.78">'
                f'<circle cx="{fx}" cy="-10" r="{fr}" fill="{flake_col}"/>'
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0,0;{drift},170;0,340" dur="{dur}s" begin="-{delay}s" repeatCount="indefinite"/>'
                f'</g>'
            )
    elif season == "spring":
        # Drifting sakura / blossom petals
        petals = [
            (90, 8.5, 0.2, 24), (210, 9.8, 2.1, 30), (350, 7.8, 1.0, 20),
            (490, 9.2, 3.3, 28), (620, 8.1, 0.8, 22), (760, 10.0, 2.7, 26),
            (850, 8.8, 1.5, 18), (280, 9.4, 4.0, 25), (555, 8.3, 4.5, 21),
        ]
        p_col = "#F9A8D4" if mode == "dark" else "#EC4899"
        for px, dur, delay, drift in petals:
            parts.append(
                f'<g opacity="0.75">'
                f'<ellipse cx="{px}" cy="-10" rx="5" ry="2.6" fill="{p_col}" transform="rotate(28 {px} -10)"/>'
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0,0;{drift},165;{drift * 1.6},340" dur="{dur}s" begin="-{delay}s" repeatCount="indefinite"/>'
                f'</g>'
            )
    elif season == "summer":
        # Warm rising solar motes / fireflies
        motes = [
            (95, 2.4, 6.2, 0.4), (210, 2.0, 7.5, 1.8), (340, 2.6, 5.8, 2.6),
            (470, 2.2, 7.0, 0.9), (600, 2.8, 6.4, 3.1), (735, 2.1, 7.8, 1.5),
            (840, 2.5, 6.6, 2.2), (530, 1.9, 8.1, 3.7),
        ]
        m_col = "#FDE68A" if mode == "dark" else "#F59E0B"
        for mx, mr, dur, delay in motes:
            parts.append(
                f'<circle cx="{mx}" cy="330" r="{mr}" fill="{m_col}" opacity="0.7">'
                f'<animate attributeName="cy" values="330;20" dur="{dur}s" begin="-{delay}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0.85;0" dur="{dur}s" begin="-{delay}s" repeatCount="indefinite"/>'
                f'</circle>'
            )
    else:
        # Autumn swaying falling leaves
        leaves = [
            (100, "#FB923C", 8.2, 0.5, 22), (240, "#F43F5E", 9.4, 2.0, -20),
            (380, "#FBBF24", 7.8, 1.2, 24), (520, "#EA580C", 8.9, 3.1, -22),
            (660, "#FB923C", 8.4, 0.9, 20), (790, "#F43F5E", 9.1, 2.5, -18),
            (860, "#FBBF24", 8.0, 4.0, 16), (310, "#EA580C", 9.6, 3.8, 19),
        ]
        for lx, lcol, dur, delay, drift in leaves:
            parts.append(
                f'<g opacity="0.82">'
                f'<path d="M{lx},-12 q6,5 0,12 q-6,-5 0,-12 z" fill="{lcol}"/>'
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0,0;{drift},170;{-drift // 2},340" dur="{dur}s" begin="-{delay}s" repeatCount="indefinite"/>'
                f'</g>'
            )
    return "\n".join(parts)


def render_festival_overlay(festival: dict[str, Any] | None, mode: str) -> str:
    """Render tasteful festive artwork overlays for active festivals."""
    if not festival:
        return ""
    fid = festival["id"]
    parts: list[str] = []

    if fid == "christmas":
        # Twinkling festive fairy-light garland along the top edge
        wire_col = "rgba(255,255,255,0.22)" if mode == "dark" else "rgba(15,23,42,0.18)"
        parts.append(
            f'<path d="M0,16 Q150,36 300,14 T600,14 T900,16" fill="none" stroke="{wire_col}" stroke-width="1.5"/>'
        )
        bulb_colors = ["#FF4D5A", "#FFD166", "#00E699", "#38BDF8"]
        bulb_pts = [
            (45, 22), (110, 27), (175, 26), (240, 20), (305, 14),
            (375, 10), (450, 11), (525, 14), (600, 14), (675, 11),
            (750, 12), (825, 15), (875, 16),
        ]
        for idx, (bx, by) in enumerate(bulb_pts):
            bcol = bulb_colors[idx % len(bulb_colors)]
            delay = f"{(idx % 4) * 0.45:.2f}s"
            parts.append(
                f'<circle cx="{bx}" cy="{by + 4}" r="3.4" fill="{bcol}">'
                f'<animate attributeName="opacity" values="0.35;1;0.35" dur="2.2s" begin="{delay}" repeatCount="indefinite"/>'
                f'</circle>'
            )
        # Sleek Santa Sleigh & Reindeer silhouette gliding in the upper-right sky
        sleigh_col = "#F8FAFC" if mode == "dark" else "#334155"
        parts.append(
            f'<g opacity="0.65">'
            f'<g transform="translate(676, 118) scale(0.95)">'
            f'<path d="M0,20 Q8,24 18,22 L34,22 Q40,22 42,16 L38,14 L34,18 L14,18 L12,10 L4,10 L6,18 Z" fill="{sleigh_col}"/>'
            f'<circle cx="19" cy="11" r="4" fill="#FF4D5A"/>'
            f'<circle cx="24" cy="9" r="1.5" fill="#FFFFFF"/>'
            f'<path d="M40,17 L64,15" stroke="{sleigh_col}" stroke-width="1.2" opacity="0.7"/>'
            f'<path d="M64,15 L72,11 L78,12 L75,16 L77,22 L73,22 L71,17 L66,18 L64,22 L61,22 Z" fill="{sleigh_col}"/>'
            f'<circle cx="79" cy="12" r="1.6" fill="#FF4D5A"/>'
            f'</g>'
            f'<animateTransform attributeName="transform" type="translate" values="0,0;44,-8;0,0" dur="9s" repeatCount="indefinite"/>'
            f'</g>'
        )

    elif fid == "new_year":
        # Animated firework bursts in the upper right sky
        bursts = [(660, 74, "#FFD166", "0s"), (755, 118, "#00F5D4", "1.1s"), (835, 62, "#FF6B6B", "2.0s")]
        for cx, cy, col, delay in bursts:
            rays = []
            for deg in range(0, 360, 45):
                rad = math.radians(deg)
                x2 = cx + math.cos(rad) * 24
                y2 = cy + math.sin(rad) * 24
                rays.append(f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="2" stroke-linecap="round"/>')
            parts.append(
                f'<g opacity="0">'
                + "".join(rays)
                + f'<animate attributeName="opacity" values="0;0.9;0" dur="3.4s" begin="{delay}" repeatCount="indefinite"/>'
                f'</g>'
            )

    elif fid == "diwali":
        # Warm glowing golden diyas near bottom right & left corners
        for dx, dy in [(760, 272), (815, 272), (860, 272)]:
            parts.append(
                f'<g transform="translate({dx}, {dy})">'
                f'<path d="M-14,0 Q0,14 14,0 Z" fill="#D97706"/>'
                f'<path d="M0,-2 Q5,-12 0,-19 Q-5,-12 0,-2 Z" fill="#FDE047">'
                f'<animate attributeName="opacity" values="0.7;1;0.7" dur="1.6s" repeatCount="indefinite"/>'
                f'</path>'
                f'<circle cx="0" cy="-12" r="14" fill="#FBBF24" opacity="0.18"/>'
                f'</g>'
            )

    elif fid == "holi":
        splashes = [(670, 75, 18, "#FF3CAC"), (725, 125, 14, "#FFD166"), (820, 145, 16, "#00F5D4"), (590, 50, 11, "#A855F7")]
        for sx, sy, sr, scol in splashes:
            parts.append(
                f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{scol}" opacity="0.24">'
                f'<animate attributeName="r" values="{sr - 2};{sr + 4};{sr - 2}" dur="4s" repeatCount="indefinite"/>'
                f'</circle>'
            )

    elif fid == "halloween":
        bat_col = "#A855F7" if mode == "dark" else "#4C1D95"
        for bx, by, sc, dur in [(640, 68, 0.9, "6s"), (720, 108, 0.7, "7.5s"), (580, 48, 0.65, "8.2s")]:
            parts.append(
                f'<g opacity="0.72">'
                f'<path d="M{bx},{by} q-8,-8 -16,0 q6,2 8,6 q4,-4 8,-2 q4,-2 8,2 q2,-4 8,-6 q-8,-8 -16,0 z" fill="{bat_col}"/>'
                f'<animateTransform attributeName="transform" type="translate" values="0,0;22,-8;0,0" dur="{dur}" repeatCount="indefinite"/>'
                f'</g>'
            )

    elif fid == "india_day":
        # Subtle tricolor ribbon along top
        parts.append(
            '<rect x="0" y="0" width="900" height="4" fill="#FF9933"/>'
            '<rect x="0" y="4" width="900" height="3" fill="#FFFFFF" opacity="0.85"/>'
            '<rect x="0" y="7" width="900" height="4" fill="#138808"/>'
        )

    return "\n".join(parts)


def render_hero_svg(
    season: str,
    period: str,
    festival: dict[str, Any] | None,
    now_ist: dt.datetime,
    mode: str,
) -> str:
    pal = get_palette(season, period, festival, mode)
    greeting = get_greeting(period)
    season_icons = {"winter": "❄️", "spring": "🌸", "summer": "☀️", "autumn": "🍂"}
    period_icons = {"dawn": "🌅", "morning": "🌤️", "afternoon": "☀️", "evening": "🌇", "night": "🌙"}

    season_tag = f"{season_icons[season]} {season.upper()} {period.upper()}"
    if festival:
        pill_text = f"{season_tag}  •  {festival['label']}"
        bottom_right = f"{festival['sub']}"
    else:
        pill_text = f"{season_tag}  •  AUTO-THEMED PROFILE"
        bottom_right = f"Updated {now_ist.strftime('%d %b %Y, %H:%M')} IST"

    # Santa hat accent on hooded emblem during Christmas
    santa_hat = ""
    if festival and festival["id"] == "christmas":
        santa_hat = (
            '<g transform="translate(88, 66) rotate(-10)">'
            '<path d="M-28,28 Q-4,-16 32,8 Q14,14 26,28 Z" fill="#EF4444"/>'
            '<rect x="-32" y="24" width="60" height="10" rx="5" fill="#F8FAFC"/>'
            '<circle cx="33" cy="9" r="6.5" fill="#F8FAFC"/>'
            '</g>'
        )

    # Hooded sentinel ("Batman who helps you") vector emblem
    hood_fill = "#0B1120" if mode == "dark" else "#1E293B"
    emblem = f'''
    <g transform="translate(48, 36)">
      <!-- Glowing Aura -->
      <circle cx="88" cy="122" r="72" fill="{pal['accent']}" opacity="0.10">
        <animate attributeName="r" values="66;76;66" dur="4s" repeatCount="indefinite"/>
      </circle>
      <circle cx="88" cy="122" r="56" fill="none" stroke="{pal['accent']}" stroke-width="1.5" stroke-dasharray="6 6" opacity="0.45">
        <animateTransform attributeName="transform" type="rotate" from="0 88 122" to="360 88 122" dur="28s" repeatCount="indefinite"/>
      </circle>
      <!-- Shoulders & Cloak -->
      <path d="M26,184 Q34,148 64,138 L112,138 Q142,148 150,184 Z" fill="{hood_fill}" stroke="{pal['accent']}" stroke-width="2.5" stroke-linejoin="round"/>
      <!-- Hood -->
      <path d="M88,68 C58,68 44,98 48,142 C60,152 116,152 128,142 C132,98 118,68 88,68 Z" fill="{hood_fill}" stroke="{pal['accent']}" stroke-width="2.8" stroke-linejoin="round"/>
      <!-- Inner shadow face -->
      <path d="M88,82 C68,82 60,104 64,134 C74,142 102,142 112,134 C116,104 108,82 88,82 Z" fill="#050811"/>
      <!-- Glowing Batman-style Eyes -->
      <path d="M71,111 L82,115 L73,118 Z" fill="{pal['accent']}">
        <animate attributeName="opacity" values="0.7;1;0.7" dur="2.8s" repeatCount="indefinite"/>
      </path>
      <path d="M105,111 L94,115 L103,118 Z" fill="{pal['accent']}">
        <animate attributeName="opacity" values="0.7;1;0.7" dur="2.8s" repeatCount="indefinite"/>
      </path>
      {santa_hat}
    </g>
    '''

    # Subtle circuit lines in corners
    circuits = f'''
    <g stroke="{pal['accent']}" stroke-width="1.2" fill="none" opacity="0.18">
      <path d="M0,62 H60 L82,84 H115"/>
      <circle cx="115" cy="84" r="3" fill="{pal['accent']}"/>
      <path d="M0,258 H48 L68,238 H108"/>
      <circle cx="108" cy="238" r="3" fill="{pal['accent']}"/>
      <path d="M900,245 H832 L810,223 H765"/>
      <circle cx="765" cy="223" r="3" fill="{pal['accent2']}"/>
      <path d="M900,190 H852 L836,174 H805"/>
      <circle cx="805" cy="174" r="2.5" fill="{pal['accent']}"/>
    </g>
    '''

    celestial = render_celestial(period, pal, mode)
    particles = render_season_particles(season, pal, mode)
    fest_overlay = render_festival_overlay(festival, mode)

    title_shadow = f'filter="url(#glow)"' if mode == "dark" else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 320" width="900" height="320" role="img" aria-label="FORESTARMY Dynamic Profile Banner">
  <defs>
    <linearGradient id="skyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{pal['bg1']}"/>
      <stop offset="52%" stop-color="{pal['bg2']}"/>
      <stop offset="100%" stop-color="{pal['bg3']}"/>
    </linearGradient>
    <linearGradient id="accentBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{pal['accent']}"/>
      <stop offset="50%" stop-color="{pal['accent2']}"/>
      <stop offset="100%" stop-color="{pal['accent3']}"/>
    </linearGradient>
    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="cardClip">
      <rect x="0" y="0" width="900" height="320" rx="20"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- Sky Background -->
    <rect x="0" y="0" width="900" height="320" fill="url(#skyGrad)"/>

    <!-- Subtle Ambient Aurora Ribbon -->
    <path d="M0,248 Q220,210 450,245 T900,226 L900,320 L0,320 Z" fill="{pal['accent']}" opacity="0.06"/>
    <path d="M0,270 Q260,238 520,268 T900,255 L900,320 L0,320 Z" fill="{pal['accent2']}" opacity="0.07"/>

    {circuits}
    {celestial}
    {particles}
    {fest_overlay}
    {emblem}

    <!-- Live Theme Status Pill -->
    <rect x="236" y="48" width="450" height="28" rx="14" fill="{pal['pill_bg']}" stroke="{pal['accent']}" stroke-opacity="0.45" stroke-width="1.2"/>
    <circle cx="253" cy="62" r="4" fill="{pal['accent']}">
      <animate attributeName="opacity" values="0.35;1;0.35" dur="2s" repeatCount="indefinite"/>
    </circle>
    <text x="266" y="66.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{pal['accent']}" letter-spacing="0.6">{esc(pill_text)}</text>

    <!-- Main Identity -->
    <text x="236" y="138" font-family="{FONT_SANS}" font-size="52" font-weight="800" fill="{pal['text']}" letter-spacing="2.5" {title_shadow}>FORESTARMY</text>
    <text x="238" y="170" font-family="{FONT_SANS}" font-size="19" font-weight="600" fill="{pal['muted']}">Satyavir (Satyarthi)  •  @itsmesatyavir  •  aka SANDY</text>

    <!-- Divider Accent -->
    <rect x="238" y="187" width="380" height="3" rx="1.5" fill="url(#accentBar)"/>

    <!-- Core Mission -->
    <text x="238" y="218" font-family="{FONT_MONO}" font-size="14.5" font-weight="600" fill="{pal['accent']}">Exploring Free Tools  •  Powered by AI  •  Shared Freely</text>

    <!-- Bottom Live Greeting Bar -->
    <rect x="238" y="246" width="618" height="40" rx="10" fill="{pal['pill_bg']}" stroke="{pal['border']}" stroke-width="1"/>
    <text x="256" y="271" font-family="{FONT_SANS}" font-size="13.5" font-weight="600" fill="{pal['text']}">{period_icons[period]} {esc(greeting)} from India (IST)</text>
    <text x="838" y="271" text-anchor="end" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="{pal['muted']}">{esc(bottom_right)}</text>
  </g>

  <!-- Crisp Outer Border -->
  <rect x="0.75" y="0.75" width="898.5" height="318.5" rx="19.5" fill="none" stroke="{pal['border']}" stroke-width="1.5"/>
</svg>
'''


def render_world_zones_svg(
    season: str,
    period: str,
    festival: dict[str, Any] | None,
    now_utc: dt.datetime,
    mode: str,
) -> str:
    """Hemisphere-aware live World Zones card (India, Russia/Moscow, Europe, USA, Japan, Australia)."""
    pal = get_palette(season, period, festival, mode)

    zones = [
        {"name": "India", "city": "IST", "offset_min": 330, "hemi": "north", "tag": "Home Base"},
        {"name": "Russia", "city": "Moscow", "offset_min": 180, "hemi": "north", "tag": "Frost Zone"},
        {"name": "Europe", "city": "Berlin", "offset_min": 60, "hemi": "north", "tag": "CET"},
        {"name": "USA", "city": "New York", "offset_min": -300, "hemi": "north", "tag": "EST"},
        {"name": "Japan", "city": "Tokyo", "offset_min": 540, "hemi": "north", "tag": "JST"},
        {"name": "Australia", "city": "Sydney", "offset_min": 660, "hemi": "south", "tag": "South Hemi"},
    ]

    season_vibes = {
        "winter": ("❄️", "Winter • Snow/Cold"),
        "spring": ("🌸", "Spring • Blossoms"),
        "summer": ("☀️", "Summer • Warm"),
        "autumn": ("🍂", "Autumn • Falling Leaves"),
    }
    russia_winter_vibe = ("❄️", "Winter • Heavy Snow")
    india_winter_vibe = ("✨", "Winter • Cool Breeze")
    japan_spring_vibe = ("🌸", "Spring • Sakura")

    period_badge = {
        "dawn": ("🌅", "Dawn"),
        "morning": ("🌤️", "Morning"),
        "afternoon": ("☀️", "Day"),
        "evening": ("🌇", "Evening"),
        "night": ("🌙", "Night"),
    }

    tiles_svg: list[str] = []
    for idx, z in enumerate(zones):
        col = idx % 3
        row = idx // 3
        tx = 24 + col * 288
        ty = 64 + row * 80

        z_dt = now_utc + dt.timedelta(minutes=z["offset_min"])
        z_season = get_season(z_dt.month, z["hemi"])
        z_period = get_time_period(z_dt.hour)
        p_icon, p_label = period_badge[z_period]

        if z["name"] == "Russia" and z_season == "winter":
            s_icon, s_label = russia_winter_vibe
        elif z["name"] == "India" and z_season == "winter":
            s_icon, s_label = india_winter_vibe
        elif z["name"] == "Japan" and z_season == "spring":
            s_icon, s_label = japan_spring_vibe
        else:
            s_icon, s_label = season_vibes[z_season]

        time_str = z_dt.strftime("%H:%M")
        # Highlight Russia snow or Night/Day accent dot
        dot_col = "#38BDF8" if z_season == "winter" else ("#F59E0B" if z_season == "summer" else pal["accent"])

        tiles_svg.append(
            f'<g transform="translate({tx}, {ty})">'
            f'<rect x="0" y="0" width="272" height="66" rx="12" fill="{pal["tile_bg"]}" stroke="{pal["border"]}" stroke-width="1"/>'
            f'<rect x="0" y="14" width="4" height="38" rx="2" fill="{dot_col}"/>'
            f'<text x="16" y="27" font-family="{FONT_SANS}" font-size="15" font-weight="700" fill="{pal["text"]}">{esc(z["name"])} <tspan font-size="12" font-weight="500" fill="{pal["muted"]}">({esc(z["city"])})</tspan></text>'
            f'<text x="258" y="27" text-anchor="end" font-family="{FONT_MONO}" font-size="14" font-weight="700" fill="{pal["accent"]}">{p_icon} {time_str}</text>'
            f'<text x="16" y="49" font-family="{FONT_SANS}" font-size="12.5" font-weight="600" fill="{pal["muted"]}">{s_icon} {esc(s_label)}</text>'
            f'<text x="258" y="49" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{pal["subtle"]}">{esc(p_label)}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 232" width="900" height="232" role="img" aria-label="Live World Zones and Seasons">
  <rect x="0.75" y="0.75" width="898.5" height="230.5" rx="18" fill="{pal['card_bg']}" stroke="{pal['border']}" stroke-width="1.5"/>

  <!-- Header -->
  <text x="26" y="38" font-family="{FONT_SANS}" font-size="17" font-weight="800" fill="{pal['text']}">🌍 Live Global Time &amp; Seasonal Vibes</text>
  <text x="874" y="38" text-anchor="end" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="{pal['accent']}">Auto-Synced • North &amp; South Hemispheres</text>
  <line x1="24" y1="50" x2="876" y2="50" stroke="{pal['border']}" stroke-width="1"/>

  {"".join(tiles_svg)}
</svg>
'''


def render_stats_svg(
    stats: dict[str, Any],
    season: str,
    period: str,
    festival: dict[str, Any] | None,
    mode: str,
) -> str:
    """Self-hosted, 100% reliable live GitHub statistics & language breakdown card."""
    pal = get_palette(season, period, festival, mode)

    metrics = [
        ("Total Contributions", str(stats["total_contributions"]), "All-time commits & activity", pal["accent"]),
        ("Public Repositories", str(stats["public_repos"]), "Shared tools & scripts", pal["accent2"]),
        ("Total Stars Earned", str(stats["total_stars"]), "From the community", "#F59E0B"),
        ("GitHub Followers", str(stats["followers"]), f"Member since {stats['member_since']}", "#38BDF8"),
    ]

    metric_tiles = []
    for idx, (label, val, sub, col) in enumerate(metrics):
        c = idx % 2
        r = idx // 2
        x = 24 + c * 212
        y = 66 + r * 92
        metric_tiles.append(
            f'<g transform="translate({x}, {y})">'
            f'<rect x="0" y="0" width="200" height="80" rx="12" fill="{pal["tile_bg"]}" stroke="{pal["border"]}" stroke-width="1"/>'
            f'<circle cx="18" cy="22" r="4.5" fill="{col}"/>'
            f'<text x="30" y="26" font-family="{FONT_SANS}" font-size="12" font-weight="600" fill="{pal["muted"]}">{esc(label)}</text>'
            f'<text x="16" y="57" font-family="{FONT_MONO}" font-size="26" font-weight="800" fill="{pal["text"]}">{esc(val)}</text>'
            f'<text x="16" y="72" font-family="{FONT_SANS}" font-size="10.5" fill="{pal["subtle"]}">{esc(sub)}</text>'
            f'</g>'
        )

    # Language progress bar & rows on the right side
    langs = stats.get("languages") or []
    bar_x, bar_y, bar_w, bar_h = 472, 102, 396, 14
    bar_segs = []
    cur_x = bar_x
    for i, item in enumerate(langs):
        seg_w = max(6.0, bar_w * (float(item["pct"]) / 100.0))
        if i == len(langs) - 1:
            seg_w = max(6.0, (bar_x + bar_w) - cur_x)
        lcol = LANG_COLORS.get(item["name"], pal["accent"])
        bar_segs.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{lcol}"/>'
        )
        cur_x += seg_w

    lang_rows = []
    for i, item in enumerate(langs[:4]):
        c = i % 2
        r = i // 2
        lx = 472 + c * 204
        ly = 144 + r * 42
        lcol = LANG_COLORS.get(item["name"], pal["accent"])
        lang_rows.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<rect x="0" y="0" width="192" height="32" rx="8" fill="{pal["tile_bg"]}" stroke="{pal["border"]}" stroke-width="1"/>'
            f'<circle cx="14" cy="16" r="5" fill="{lcol}"/>'
            f'<text x="26" y="20" font-family="{FONT_SANS}" font-size="13" font-weight="700" fill="{pal["text"]}">{esc(item["name"])}</text>'
            f'<text x="180" y="20" text-anchor="end" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="{pal["muted"]}">{item["pct"]}%</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 264" width="900" height="264" role="img" aria-label="Live GitHub Stats for itsmesatyavir">
  <defs>
    <clipPath id="langBarClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"/>
    </clipPath>
  </defs>

  <rect x="0.75" y="0.75" width="898.5" height="262.5" rx="18" fill="{pal['card_bg']}" stroke="{pal['border']}" stroke-width="1.5"/>

  <!-- Header -->
  <text x="26" y="38" font-family="{FONT_SANS}" font-size="17" font-weight="800" fill="{pal['text']}">📊 Live GitHub Overview</text>
  <text x="874" y="38" text-anchor="end" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="{pal['accent']}">@itsmesatyavir • Direct GitHub API Sync</text>
  <line x1="24" y1="50" x2="876" y2="50" stroke="{pal['border']}" stroke-width="1"/>

  <!-- Left 2x2 Metrics -->
  {"".join(metric_tiles)}

  <!-- Vertical Divider -->
  <line x1="452" y1="68" x2="452" y2="238" stroke="{pal['border']}" stroke-width="1"/>

  <!-- Right Top Languages -->
  <text x="472" y="86" font-family="{FONT_SANS}" font-size="15" font-weight="700" fill="{pal['text']}">Languages Across Explored Repos</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7" fill="{pal['tile_bg']}"/>
  <g clip-path="url(#langBarClip)">
    {"".join(bar_segs)}
  </g>

  {"".join(lang_rows)}

  <!-- Streak Pill -->
  <rect x="472" y="224" width="396" height="20" rx="6" fill="none"/>
  <text x="472" y="241" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{pal['muted']}">🔥 Best Streak: {stats['best_streak']} days   •   🍴 Forks: {stats['total_forks']}   •   💚 100% Free</text>
</svg>
'''


def render_gratitude_svg(
    season: str,
    period: str,
    festival: dict[str, Any] | None,
    mode: str,
) -> str:
    """Crisp, animated, never-cropped Gratitude to AI & Open Source banner."""
    pal = get_palette(season, period, festival, mode)
    heart_col = pal["accent"]
    hand_col = pal["accent2"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 220" width="900" height="220" role="img" aria-label="Grateful to AI and Public Developers">
  <defs>
    <linearGradient id="gratBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{pal['bg1']}"/>
      <stop offset="55%" stop-color="{pal['bg2']}"/>
      <stop offset="100%" stop-color="{pal['bg3']}"/>
    </linearGradient>
    <clipPath id="gratClip">
      <rect x="0" y="0" width="900" height="220" rx="18"/>
    </clipPath>
  </defs>

  <g clip-path="url(#gratClip)">
    <rect x="0" y="0" width="900" height="220" fill="url(#gratBg)"/>

    <!-- Flowing Light Waves -->
    <path d="M-20,165 Q180,105 380,158 T920,120" fill="none" stroke="{heart_col}" stroke-width="2.2" opacity="0.24"/>
    <path d="M-20,185 Q240,145 480,180 T920,152" fill="none" stroke="{hand_col}" stroke-width="1.6" opacity="0.18"/>

    <!-- Glowing Circuit Heart & Hand Emblem (Left) -->
    <g transform="translate(122, 110)">
      <circle cx="0" cy="-6" r="68" fill="{heart_col}" opacity="0.11">
        <animate attributeName="r" values="62;74;62" dur="3.6s" repeatCount="indefinite"/>
      </circle>

      <!-- Glowing Rays around heart -->
      <g stroke="{heart_col}" stroke-width="2.2" stroke-linecap="round" opacity="0.75">
        <line x1="0" y1="-64" x2="0" y2="-52"/>
        <line x1="-38" y1="-50" x2="-30" y2="-40"/>
        <line x1="38" y1="-50" x2="30" y2="-40"/>
        <line x1="-54" y1="-16" x2="-42" y2="-14"/>
        <line x1="54" y1="-16" x2="42" y2="-14"/>
        <animate attributeName="opacity" values="0.35;0.95;0.35" dur="2.6s" repeatCount="indefinite"/>
      </g>

      <!-- Circuit Heart -->
      <path d="M0,18 C-28,-2 -42,-22 -30,-38 C-19,-51 -4,-44 0,-32 C4,-44 19,-51 30,-38 C42,-22 28,-2 0,18 Z"
            fill="none" stroke="{heart_col}" stroke-width="3.2" stroke-linejoin="round"/>
      <!-- Circuit traces inside heart -->
      <g stroke="{heart_col}" stroke-width="1.8" fill="none" stroke-linecap="round">
        <path d="M0,12 V-18"/>
        <path d="M0,-2 L-14,-16 V-28"/>
        <path d="M0,-6 L14,-20 V-30"/>
        <circle cx="0" cy="-20" r="2.6" fill="{heart_col}"/>
        <circle cx="-14" cy="-30" r="2.6" fill="{heart_col}"/>
        <circle cx="14" cy="-32" r="2.6" fill="{heart_col}"/>
      </g>

      <!-- Stylized Open Hand Cradling Heart -->
      <path d="M-54,44 C-38,32 -20,30 -4,34 L22,34 C32,34 40,26 48,22 C54,19 58,24 52,30 L34,44 C20,54 -8,56 -26,52 L-54,58 Z"
            fill="none" stroke="{hand_col}" stroke-width="2.6" stroke-linejoin="round"/>
    </g>

    <!-- Crisp Typography (Right — Generous Margins, Never Cropped) -->
    <text x="236" y="66" font-family="{FONT_SANS}" font-size="30" font-weight="800" fill="{pal['text']}">Grateful to AI &amp; Open Source</text>
    <text x="236" y="102" font-family="{FONT_SANS}" font-size="16" font-weight="500" fill="{pal['muted']}">I'm not a developer by title — I explore, learn with the help of AI,</text>
    <text x="236" y="126" font-family="{FONT_SANS}" font-size="16" font-weight="500" fill="{pal['muted']}">and share free tools built on the work of public developers.</text>

    <!-- Thank You Pill -->
    <rect x="236" y="148" width="530" height="36" rx="18" fill="{pal['pill_bg']}" stroke="{heart_col}" stroke-opacity="0.55" stroke-width="1.2"/>
    <text x="256" y="171" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" fill="{heart_col}">💚 Thank you, AI &amp; Public Developers — Forever Grateful</text>
  </g>

  <rect x="0.75" y="0.75" width="898.5" height="218.5" rx="17.5" fill="none" stroke="{pal['border']}" stroke-width="1.5"/>
</svg>
'''


def render_footer_svg(
    season: str,
    period: str,
    festival: dict[str, Any] | None,
    mode: str,
) -> str:
    """Animated seasonal wave footer with signature quote."""
    pal = get_palette(season, period, festival, mode)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 120" width="900" height="120" role="img" aria-label="FORESTARMY Seasonal Footer">
  <defs>
    <linearGradient id="waveGrad1" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{pal['accent']}"/>
      <stop offset="50%" stop-color="{pal['accent2']}"/>
      <stop offset="100%" stop-color="{pal['accent3']}"/>
    </linearGradient>
    <clipPath id="footClip">
      <rect x="0" y="0" width="900" height="120" rx="16"/>
    </clipPath>
  </defs>

  <g clip-path="url(#footClip)">
    <rect x="0" y="0" width="900" height="120" fill="{pal['card_bg']}"/>

    <!-- Animated Layered Waves -->
    <path fill="url(#waveGrad1)" opacity="0.22">
      <animate attributeName="d" dur="8s" repeatCount="indefinite"
        values="M0,48 Q225,18 450,48 T900,48 L900,120 L0,120 Z;
                M0,42 Q225,72 450,42 T900,42 L900,120 L0,120 Z;
                M0,48 Q225,18 450,48 T900,48 L900,120 L0,120 Z"/>
    </path>
    <path fill="url(#waveGrad1)" opacity="0.32">
      <animate attributeName="d" dur="6s" repeatCount="indefinite"
        values="M0,66 Q225,92 450,66 T900,66 L900,120 L0,120 Z;
                M0,74 Q225,44 450,74 T900,74 L900,120 L0,120 Z;
                M0,66 Q225,92 450,66 T900,66 L900,120 L0,120 Z"/>
    </path>

    <!-- Signature Quote -->
    <text x="450" y="54" text-anchor="middle" font-family="{FONT_SANS}" font-size="16" font-weight="700" font-style="italic" fill="{pal['text']}">"I'm not here to take your money. I'm here to give you power — for free."</text>
    <text x="450" y="84" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="{pal['text']}" opacity="0.82">FORESTARMY  •  @itsmesatyavir  •  Free Forever</text>
  </g>

  <rect x="0.75" y="0.75" width="898.5" height="118.5" rx="15.5" fill="none" stroke="{pal['border']}" stroke-width="1.2"/>
</svg>
'''


def apply_override(
    override: str,
    season: str,
    period: str,
    festival: dict[str, Any] | None,
    now_ist: dt.datetime,
) -> tuple[str, str, dict[str, Any] | None]:
    if not override or override == "auto":
        return season, period, festival
    if override in ("winter", "spring", "summer", "autumn"):
        return override, period, None
    if override == "day":
        return season, "morning", festival
    if override == "night":
        return season, "night", festival
    preset_dates = {
        "christmas": dt.datetime(now_ist.year, 12, 25, 20, 0),
        "new_year": dt.datetime(now_ist.year, 12, 31, 22, 0),
        "diwali": dt.datetime(2026, 11, 8, 20, 0),
        "holi": dt.datetime(2026, 3, 4, 11, 0),
        "halloween": dt.datetime(now_ist.year, 10, 31, 22, 0),
    }
    if override in preset_dates:
        sim = preset_dates[override]
        return get_season(sim.month, "north"), get_time_period(sim.hour), detect_festival(sim)
    return season, period, festival


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate dynamic GitHub profile SVGs")
    parser.add_argument("--override", default="auto", help="Theme override (auto, winter, spring, summer, autumn, christmas, new_year, diwali, holi, halloween, day, night)")
    args = parser.parse_args()

    now_utc = dt.datetime.now(dt.timezone.utc)
    now_ist = now_utc + dt.timedelta(hours=5, minutes=30)

    season = get_season(now_ist.month, "north")
    period = get_time_period(now_ist.hour)
    festival = detect_festival(now_ist)
    season, period, festival = apply_override(args.override, season, period, festival, now_ist)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    stats = fetch_github_stats(USERNAME, token)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        (ASSETS_DIR / f"hero-{mode}.svg").write_text(
            render_hero_svg(season, period, festival, now_ist, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"world-zones-{mode}.svg").write_text(
            render_world_zones_svg(season, period, festival, now_utc, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"stats-{mode}.svg").write_text(
            render_stats_svg(stats, season, period, festival, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"gratitude-{mode}.svg").write_text(
            render_gratitude_svg(season, period, festival, mode), encoding="utf-8"
        )
        (ASSETS_DIR / f"footer-{mode}.svg").write_text(
            render_footer_svg(season, period, festival, mode), encoding="utf-8"
        )

    fest_name = festival["id"] if festival else "none"
    print(f"Generated 10 SVGs | season={season} | period={period} | festival={fest_name} | repos={stats['public_repos']} | contribs={stats['total_contributions']}")


if __name__ == "__main__":
    main()
