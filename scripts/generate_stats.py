#!/usr/bin/env python3
"""Generate a clean, self-hosted SVG overview card from GitHub public API data."""

from __future__ import annotations

import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USERNAME = "Nerd658"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "github-overview.svg"

LANGUAGE_COLORS = {
    "TypeScript": "#3178c6",
    "Python": "#3572a5",
    "Go": "#00add8",
    "JavaScript": "#f1e05a",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Dockerfile": "#384d54",
    "Shell": "#89e051",
    "C++": "#f34b7d",
    "C": "#555555",
    "Java": "#b07219",
    "Vue": "#41b883",
}


def fetch_json(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-stats",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_public_repos(username: str) -> list[dict]:
    repos: list[dict] = []
    page = 1
    while True:
        batch = fetch_json(
            f"https://api.github.com/users/{username}/repos?type=owner&per_page=100&page={page}"
        )
        if not isinstance(batch, list) or not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def build_svg(user: dict, repos: list[dict]) -> str:
    own_repos = [r for r in repos if not r.get("fork")]
    fork_count = sum(1 for r in repos if r.get("fork"))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in own_repos)
    public_repos = int(user.get("public_repos", len(repos)))
    followers = int(user.get("followers", 0))

    lang_counts: Counter[str] = Counter()
    for repo in own_repos:
        lang = repo.get("language")
        if lang:
            lang_counts[lang] += 1

    total_lang_repos = sum(lang_counts.values()) or 1
    top_langs = lang_counts.most_common(6)
    shown_total = sum(count for _, count in top_langs)
    other_count = total_lang_repos - shown_total

    # Stacked horizontal language bar segments
    bar_width = 780
    bar_x = 40
    bar_y = 114
    bar_segments: list[str] = []
    bar_entries = list(top_langs) + ([("Other", other_count)] if other_count > 0 else [])
    current_x = float(bar_x)
    for idx, (lang, count) in enumerate(bar_entries):
        seg_w = (count / total_lang_repos) * bar_width
        if idx == len(bar_entries) - 1:
            seg_w = (bar_x + bar_width) - current_x
        color = "#475569" if lang == "Other" else LANGUAGE_COLORS.get(lang, "#64748b")
        bar_segments.append(
            f'<rect x="{current_x:.2f}" y="{bar_y}" width="{max(seg_w, 1.0):.2f}" height="10" fill="{color}"/>'
        )
        current_x += seg_w

    # Legend items (3 columns x 2 rows)
    legend_items: list[str] = []
    for idx, (lang, count) in enumerate(top_langs):
        col = idx % 3
        row = idx // 3
        lx = 40 + col * 265
        ly = 150 + row * 24
        pct = (count / total_lang_repos) * 100
        unit = "repo" if count == 1 else "repos"
        color = LANGUAGE_COLORS.get(lang, "#64748b")
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="-4" r="5" fill="{color}"/>'
            f'<text x="18" y="0" fill="#e2e8f0" font-size="12.5" font-weight="600">{escape(lang)}</text>'
            f'<text x="155" y="0" fill="#94a3b8" font-size="12">{count} {unit} ({pct:.0f}%)</text>'
            f"</g>"
        )

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 205" width="860" height="205" role="img" aria-label="GitHub Engineering Overview">
  <defs>
    <clipPath id="bar-clip">
      <rect x="40" y="114" width="780" height="10" rx="5"/>
    </clipPath>
  </defs>

  <rect width="860" height="205" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>

  <text x="40" y="34" fill="#f0f6fc" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="15" font-weight="700">
    GitHub Public Engineering Footprint
  </text>
  <text x="820" y="34" text-anchor="end" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11">
    Synced {updated}
  </text>

  <!-- 4 Metric Boxes -->
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <rect x="40" y="50" width="183" height="48" rx="8" fill="#161b22" stroke="#30363d"/>
    <text x="54" y="70" fill="#8b949e" font-size="11">Original Public Repos</text>
    <text x="54" y="89" fill="#34d399" font-size="16" font-weight="700">{len(own_repos)}</text>

    <rect x="239" y="50" width="183" height="48" rx="8" fill="#161b22" stroke="#30363d"/>
    <text x="253" y="70" fill="#8b949e" font-size="11">Total Public Repos</text>
    <text x="253" y="89" fill="#38bdf8" font-size="16" font-weight="700">{public_repos}</text>

    <rect x="438" y="50" width="183" height="48" rx="8" fill="#161b22" stroke="#30363d"/>
    <text x="452" y="70" fill="#8b949e" font-size="11">Tracked Forks</text>
    <text x="452" y="89" fill="#f0f6fc" font-size="16" font-weight="700">{fork_count}</text>

    <rect x="637" y="50" width="183" height="48" rx="8" fill="#161b22" stroke="#30363d"/>
    <text x="651" y="70" fill="#8b949e" font-size="11">Followers / Stars</text>
    <text x="651" y="89" fill="#f0f6fc" font-size="16" font-weight="700">{followers} / {total_stars}</text>
  </g>

  <!-- Language Distribution Bar -->
  <rect x="40" y="114" width="780" height="10" rx="5" fill="#161b22"/>
  <g clip-path="url(#bar-clip)">
    {''.join(bar_segments)}
  </g>

  <!-- Language Legend -->
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    {''.join(legend_items)}
  </g>
</svg>
"""


def main() -> None:
    user = fetch_json(f"https://api.github.com/users/{USERNAME}")
    if not isinstance(user, dict):
        raise RuntimeError("Unexpected GitHub user payload")
    repos = fetch_all_public_repos(USERNAME)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(build_svg(user, repos), encoding="utf-8")


if __name__ == "__main__":
    main()
