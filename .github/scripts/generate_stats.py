import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "AshokMendonsa")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.path.join("assets", "github-stats.svg")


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
    total_bytes = sum(size for _, size in top_langs) or 1

    # Build stacked language bar segments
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

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")
    svg = f"""<svg width="440" height="175" viewBox="0 0 440 175" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{USERNAME} GitHub Stats">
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
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
