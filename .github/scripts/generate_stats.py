import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "AshokMendonsa")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
STATS_PATH = os.path.join("assets", "github-stats.svg")
STREAK_PATH = os.path.join("assets", "github-streak.svg")


def graphql(query: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-stats-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fmt_short_date(iso_date: str | None) -> str:
    if not iso_date:
        return "-"
    dt = datetime.strptime(iso_date, "%Y-%m-%d")
    return f"{dt.strftime('%b')} {dt.day}"


def fmt_full_date(iso_date: str | None) -> str:
    if not iso_date:
        return "-"
    dt = datetime.strptime(iso_date, "%Y-%m-%d")
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


def compute_streaks(days: list[dict], today_iso: str) -> dict:
    # Filter up to today and sort chronologically
    active_days = sorted(
        (d for d in days if d.get("date", "") <= today_iso),
        key=lambda d: d["date"],
    )
    if not active_days:
        return {
            "first_active": None,
            "current": 0,
            "current_range": "No active days",
            "longest": 0,
            "longest_range": "No active days",
        }

    first_active = next(
        (d["date"] for d in active_days if d.get("contributionCount", 0) > 0),
        active_days[0]["date"],
    )

    longest = 0
    longest_start = None
    longest_end = None
    run = 0
    run_start = None

    for day in active_days:
        if day.get("contributionCount", 0) > 0:
            if run == 0:
                run_start = day["date"]
            run += 1
            if run >= longest:
                longest = run
                longest_start = run_start
                longest_end = day["date"]
        else:
            run = 0
            run_start = None

    # Current streak: walk backwards (skip today only if 0 commits so morning before first commit preserves streak)
    idx = len(active_days) - 1
    if idx >= 0 and active_days[idx]["date"] == today_iso and active_days[idx].get("contributionCount", 0) == 0:
        idx -= 1

    current = 0
    current_end = None
    current_start = None
    while idx >= 0 and active_days[idx].get("contributionCount", 0) > 0:
        if current == 0:
            current_end = active_days[idx]["date"]
        current_start = active_days[idx]["date"]
        current += 1
        idx -= 1

    current_range = (
        f"{fmt_short_date(current_start)} - {fmt_short_date(current_end)}"
        if current > 0
        else "Start today"
    )
    longest_range = (
        f"{fmt_short_date(longest_start)} - {fmt_short_date(longest_end)}"
        if longest > 0
        else "-"
    )

    return {
        "first_active": first_active,
        "current": current,
        "current_range": current_range,
        "longest": longest,
        "longest_range": longest_range,
    }


def build_stats_svg(
    *,
    commits: int,
    public_repos: int,
    stars: int,
    prs: int,
    top_langs: list[tuple[str, int]],
    lang_colors: dict[str, str],
    updated: str,
) -> str:
    total_bytes = sum(size for _, size in top_langs) or 1
    bar_x = 24
    bar_w = 392
    bar_rects = []
    legend_items = []
    cur_x = float(bar_x)
    for idx, (name, size) in enumerate(top_langs):
        pct = (size / total_bytes) * 100
        seg_w = (size / total_bytes) * bar_w
        color = lang_colors.get(name, "#14b8a6")
        bar_rects.append(
            f'<rect x="{cur_x:.1f}" y="114" width="{max(seg_w, 2):.1f}" height="8" fill="{color}" />'
        )
        cur_x += seg_w
        lx = 24 + (idx % 2) * 196
        ly = 140 + (idx // 2) * 18
        legend_items.append(
            f'<circle cx="{lx + 4}" cy="{ly - 4}" r="4" fill="{color}" />'
            f'<text x="{lx + 14}" y="{ly}" fill="#cbd5e1" font-size="11.5" font-family="Segoe UI, Ubuntu, sans-serif">{name} ({pct:.1f}%)</text>'
        )

    return f"""<svg width="440" height="175" viewBox="0 0 440 175" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{USERNAME} GitHub Stats">
  <rect x="0.5" y="0.5" width="439" height="174" rx="8" fill="#0f172a" stroke="#334155"/>
  <text x="24" y="32" fill="#2dd4bf" font-size="15" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{USERNAME} · GitHub Snapshot</text>
  <text x="416" y="32" text-anchor="end" fill="#64748b" font-size="10.5" font-family="Segoe UI, Ubuntu, sans-serif">Updated {updated}</text>

  <text x="24" y="62" fill="#f8fafc" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{commits}</text>
  <text x="24" y="78" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Commits (1y)</text>

  <text x="132" y="62" fill="#f8fafc" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{public_repos}</text>
  <text x="132" y="78" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Public Repos</text>

  <text x="244" y="62" fill="#f8fafc" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{stars}</text>
  <text x="244" y="78" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Total Stars</text>

  <text x="346" y="62" fill="#f8fafc" font-size="18" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{prs}</text>
  <text x="346" y="78" fill="#94a3b8" font-size="11" font-family="Segoe UI, Ubuntu, sans-serif">Pull Requests</text>

  <text x="24" y="104" fill="#94a3b8" font-size="11" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">Top Public Repo Languages</text>
  <clipPath id="barClip"><rect x="24" y="114" width="392" height="8" rx="4"/></clipPath>
  <g clip-path="url(#barClip)">
    {"".join(bar_rects)}
  </g>
  {"".join(legend_items)}
</svg>
"""


def build_streak_svg(*, total_contributions: int, streak: dict) -> str:
    total_range = f"{fmt_full_date(streak['first_active'])} - Present"
    return f"""<svg width="440" height="175" viewBox="0 0 440 175" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{USERNAME} GitHub Streak">
  <rect x="0.5" y="0.5" width="439" height="174" rx="8" fill="#0f172a" stroke="#334155"/>

  <line x1="146.5" y1="24" x2="146.5" y2="151" stroke="#334155" stroke-width="1"/>
  <line x1="293.5" y1="24" x2="293.5" y2="151" stroke="#334155" stroke-width="1"/>

  <!-- Total Contributions -->
  <text x="73" y="74" text-anchor="middle" fill="#f8fafc" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{total_contributions}</text>
  <text x="73" y="102" text-anchor="middle" fill="#94a3b8" font-size="12" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">Total Contributions</text>
  <text x="73" y="122" text-anchor="middle" fill="#64748b" font-size="10.5" font-family="Segoe UI, Ubuntu, sans-serif">{total_range}</text>

  <!-- Current Streak Ring + Flame -->
  <circle cx="220" cy="64" r="32" stroke="#2dd4bf" stroke-width="4" fill="none"/>
  <circle cx="220" cy="31" r="10" fill="#0f172a"/>
  <path d="M220 22 C222 25.5 224.8 27.5 224.8 31.2 C224.8 34.1 222.7 36.2 220 36.2 C217.3 36.2 215.2 34.1 215.2 31.2 C215.2 29.4 216 28 217.2 26.8 C217.2 28.4 218.2 29.3 219 29.3 C218.6 26.8 219.4 24.4 220 22 Z" fill="#2dd4bf"/>
  <text x="220" y="72" text-anchor="middle" fill="#f8fafc" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{streak['current']}</text>
  <text x="220" y="120" text-anchor="middle" fill="#2dd4bf" font-size="12.5" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">Current Streak</text>
  <text x="220" y="140" text-anchor="middle" fill="#94a3b8" font-size="10.5" font-family="Segoe UI, Ubuntu, sans-serif">{streak['current_range']}</text>

  <!-- Longest Streak -->
  <text x="367" y="74" text-anchor="middle" fill="#f8fafc" font-size="24" font-weight="700" font-family="Segoe UI, Ubuntu, sans-serif">{streak['longest']}</text>
  <text x="367" y="102" text-anchor="middle" fill="#94a3b8" font-size="12" font-weight="600" font-family="Segoe UI, Ubuntu, sans-serif">Longest Streak</text>
  <text x="367" y="122" text-anchor="middle" fill="#64748b" font-size="10.5" font-family="Segoe UI, Ubuntu, sans-serif">{streak['longest_range']}</text>
</svg>
"""


def main() -> None:
    query = f"""
    {{
      user(login: "{USERNAME}") {{
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {{
          totalCount
          nodes {{
            stargazerCount
            languages(first: 6, orderBy: {{field: SIZE, direction: DESC}}) {{
              edges {{
                size
                node {{
                  name
                  color
                }}
              }}
            }}
          }}
        }}
        contributionsCollection {{
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {{
            totalContributions
            weeks {{
              contributionDays {{
                date
                contributionCount
              }}
            }}
          }}
        }}
      }}
    }}
    """
    data = graphql(query)["data"]["user"]
    repos = data["repositories"]
    contrib = data["contributionsCollection"]

    public_repos = repos["totalCount"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    commits = contrib["totalCommitContributions"] + contrib["restrictedContributionsCount"]
    prs = contrib["totalPullRequestContributions"]

    lang_totals: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
            lang_colors[name] = edge["node"]["color"] or "#14b8a6"

    top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:4]
    now_utc = datetime.now(timezone.utc)
    updated = now_utc.strftime("%Y-%m-%d UTC")
    today_iso = now_utc.strftime("%Y-%m-%d")

    calendar = contrib["contributionCalendar"]
    days = [
        day
        for week in calendar.get("weeks", [])
        for day in week.get("contributionDays", [])
    ]
    streak = compute_streaks(days, today_iso)

    os.makedirs("assets", exist_ok=True)
    with open(STATS_PATH, "w", encoding="utf-8") as f:
        f.write(
            build_stats_svg(
                commits=commits,
                public_repos=public_repos,
                stars=stars,
                prs=prs,
                top_langs=top_langs,
                lang_colors=lang_colors,
                updated=updated,
            )
        )
    with open(STREAK_PATH, "w", encoding="utf-8") as f:
        f.write(
            build_streak_svg(
                total_contributions=calendar["totalContributions"],
                streak=streak,
            )
        )


if __name__ == "__main__":
    main()
