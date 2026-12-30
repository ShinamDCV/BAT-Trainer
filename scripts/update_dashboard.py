import datetime as dt
import html
import json
import os
from collections import Counter
import requests

LEETCODE_USERNAME = os.environ.get("LEETCODE_USERNAME", "Shinam")
CF_HANDLE = os.environ.get("CF_HANDLE", "ShinamDCV")

HEADERS = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
ASSETS_DIR = "assets"


def fetch_leetcode():
    url = "https://leetcode.com/graphql"
    query = """
    query userDashboard($username: String!) {
      allQuestionsCount {
        difficulty
        count
      }
      matchedUser(username: $username) {
        submitStatsGlobal {
          acSubmissionNum {
            difficulty
            count
          }
        }
        userCalendar {
          streak
          totalActiveDays
          submissionCalendar
        }
      }
    }
    """
    resp = requests.post(
        url,
        json={"query": query, "variables": {"username": LEETCODE_USERNAME}},
        headers=HEADERS,
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json()["data"]
    user = data["matchedUser"]
    if not user:
        raise ValueError(f"LeetCode user '{LEETCODE_USERNAME}' not found.")

    totals = {x["difficulty"]: x["count"] for x in data["allQuestionsCount"]}
    solved = {x["difficulty"]: x["count"] for x in user["submitStatsGlobal"]["acSubmissionNum"]}
    cal = user["userCalendar"]
    daily_raw = json.loads(cal["submissionCalendar"] or "{}")
    daily = {
        dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).date(): count
        for ts, count in daily_raw.items()
    }

    return {
        "solved": solved,
        "totals": totals,
        "streak": cal.get("streak", 0),
        "active_days": cal.get("totalActiveDays", 0),
        "daily": daily,
    }


def fetch_codeforces():
    info_resp = requests.get(
        f"https://codeforces.com/api/user.info?handles={CF_HANDLE}",
        headers=HEADERS,
        timeout=20,
    )
    info_resp.raise_for_status()
    info = info_resp.json()["result"][0]

    status_resp = requests.get(
        f"https://codeforces.com/api/user.status?handle={CF_HANDLE}",
        headers=HEADERS,
        timeout=30,
    )
    status_resp.raise_for_status()
    submissions = status_resp.json()["result"]

    rating_history = []
    try:
        rating_resp = requests.get(
            f"https://codeforces.com/api/user.rating?handle={CF_HANDLE}",
            headers=HEADERS,
            timeout=20,
        )
        rating_resp.raise_for_status()
        rating_history = rating_resp.json().get("result", [])
    except requests.RequestException:
        rating_history = []

    unique_problems = {}
    daily = Counter()
    tags = Counter()

    for sub in submissions:
        ts = sub.get("creationTimeSeconds")
        if ts:
            day = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).date()
            daily[day] += 1

        if sub.get("verdict") == "OK":
            prob = sub.get("problem", {})
            key = (prob.get("contestId"), prob.get("index"))
            if key not in unique_problems:
                unique_problems[key] = prob
                for tag in prob.get("tags", []):
                    tags[tag] += 1

    return {
        "rating": info.get("rating", "Unrated"),
        "max_rating": info.get("maxRating", "Unrated"),
        "rank": info.get("rank", "unrated"),
        "max_rank": info.get("maxRank", "unrated"),
        "solved_count": len(unique_problems),
        "top_tags": tags.most_common(8),
        "daily": daily,
        "rating_history": rating_history,
    }


def make_bar(solved, total, width=16):
    if total <= 0:
        return "░" * width + " 0%"
    ratio = min(max(solved / total, 0.0), 1.0)
    filled = int(round(ratio * width))
    return "█" * filled + "░" * (width - filled) + f" {ratio * 100:.1f}%"


def badge_escape(text):
    return str(text).replace("-", "--").replace("_", "__").replace(" ", "%20")


def generate_heatmap_svg(lc_daily, cf_daily, out_path):
    today = dt.datetime.now(tz=dt.timezone.utc).date()
    # Align start to the Sunday ~52 weeks ago
    end_sunday = today + dt.timedelta(days=(6 - today.weekday()) % 7)
    start_day = today - dt.timedelta(days=364)
    start_day -= dt.timedelta(days=(start_day.weekday() + 1) % 7)

    cell = 12
    gap = 3
    step = cell + gap
    left_pad = 32
    top_pad = 36
    weeks = ((end_sunday - start_day).days // 7) + 1
    width = left_pad + weeks * step + 18
    height = top_pad + 7 * step + 34

    colors = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

    def pick_color(cnt):
        if cnt <= 0:
            return colors[0]
        if cnt <= 1:
            return colors[1]
        if cnt <= 3:
            return colors[2]
        if cnt <= 6:
            return colors[3]
        return colors[4]

    rects = []
    month_labels = []
    last_month = None
    total_subs = 0

    for w in range(weeks):
        week_date = start_day + dt.timedelta(days=w * 7)
        if week_date.month != last_month and week_date <= today:
            month_labels.append(
                f'<text x="{left_pad + w * step}" y="{top_pad - 10}" '
                f'fill="#8b949e" font-size="10" font-family="sans-serif">'
                f'{week_date.strftime("%b")}</text>'
            )
            last_month = week_date.month

        for d in range(7):
            day = week_date + dt.timedelta(days=d)
            if day > today:
                continue
            lc_c = lc_daily.get(day, 0)
            cf_c = cf_daily.get(day, 0)
            tot = lc_c + cf_c
            total_subs += tot
            x = left_pad + w * step
            y = top_pad + d * step
            tip = html.escape(f"{day.isoformat()}: {tot} (LC {lc_c}, CF {cf_c})")
            rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                f'fill="{pick_color(tot)}"><title>{tip}</title></rect>'
            )

    day_labels = "".join(
        f'<text x="6" y="{top_pad + row * step + 10}" fill="#8b949e" '
        f'font-size="9" font-family="sans-serif">{lbl}</text>'
        for row, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]
    )

    legend_x = width - 135
    legend_y = height - 20
    legend = [
        f'<text x="{legend_x - 32}" y="{legend_y + 9}" fill="#8b949e" '
        f'font-size="9" font-family="sans-serif">Less</text>'
    ]
    for i, col in enumerate(colors):
        legend.append(
            f'<rect x="{legend_x + i * 14}" y="{legend_y}" width="10" height="10" rx="2" fill="{col}"/>'
        )
    legend.append(
        f'<text x="{legend_x + len(colors) * 14 + 4}" y="{legend_y + 9}" fill="#8b949e" '
        f'font-size="9" font-family="sans-serif">More</text>'
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" rx="8" fill="#0d1117" stroke="#30363d" stroke-width="1"/>
  <text x="16" y="18" fill="#c9d1d9" font-size="12" font-weight="600" font-family="sans-serif">
    Combined Activity Heatmap — {total_subs} submissions in the last year (LC + CF)
  </text>
  {"".join(month_labels)}
  {day_labels}
  {"".join(rects)}
  {"".join(legend)}
</svg>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)


def generate_cf_rating_svg(rating_history, out_path):
    width, height = 680, 220
    pad_l, pad_r, pad_t, pad_b = 52, 24, 38, 34

    if not rating_history:
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="120" viewBox="0 0 {width} 120">
  <rect width="100%" height="100%" rx="8" fill="#0d1117" stroke="#30363d" stroke-width="1"/>
  <text x="20" y="34" fill="#c9d1d9" font-size="13" font-weight="600" font-family="sans-serif">Codeforces Rating History</text>
  <text x="20" y="70" fill="#8b949e" font-size="12" font-family="sans-serif">No rated contests yet — graph will appear automatically after your first rated round.</text>
</svg>
"""
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(svg)
        return

    ratings = [pt.get("newRating", 0) for pt in rating_history]
    times = [pt.get("ratingUpdateTimeSeconds", 0) for pt in rating_history]

    min_r = max(0, (min(ratings) // 100) * 100 - 100)
    max_r = ((max(ratings) // 100) + 1) * 100 + 100
    r_span = max(max_r - min_r, 100)

    min_t, max_t = min(times), max(times)
    t_span = max(max_t - min_t, 1)

    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    def to_xy(t, r):
        if len(rating_history) == 1:
            x = pad_l + plot_w / 2
        else:
            x = pad_l + ((t - min_t) / t_span) * plot_w
        y = pad_t + plot_h - ((r - min_r) / r_span) * plot_h
        return x, y

    # Horizontal gridlines
    grid = []
    steps = 4
    for i in range(steps + 1):
        val = int(min_r + (r_span * i) / steps)
        y = pad_t + plot_h - (plot_h * i) / steps
        grid.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}" '
            f'stroke="#21262d" stroke-width="1"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#8b949e" '
            f'font-size="10" font-family="sans-serif">{val}</text>'
        )

    pts = [to_xy(pt["ratingUpdateTimeSeconds"], pt["newRating"]) for pt in rating_history]
    polyline_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    circles = []
    for (x, y), pt in zip(pts, rating_history):
        date_str = dt.datetime.fromtimestamp(
            pt["ratingUpdateTimeSeconds"], tz=dt.timezone.utc
        ).strftime("%Y-%m-%d")
        tip = html.escape(f"{date_str}: {pt['newRating']} ({pt.get('contestName', '')})")
        circles.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#58a6ff" stroke="#0d1117" stroke-width="1.5">'
            f'<title>{tip}</title></circle>'
        )

    first_date = dt.datetime.fromtimestamp(min_t, tz=dt.timezone.utc).strftime("%b %Y")
    last_date = dt.datetime.fromtimestamp(max_t, tz=dt.timezone.utc).strftime("%b %Y")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" rx="8" fill="#0d1117" stroke="#30363d" stroke-width="1"/>
  <text x="16" y="22" fill="#c9d1d9" font-size="12" font-weight="600" font-family="sans-serif">
    Codeforces Rating History ({len(rating_history)} contests) — Peak: {max(ratings)}
  </text>
  {"".join(grid)}
  <polyline fill="none" stroke="#58a6ff" stroke-width="2" points="{polyline_pts}"/>
  {"".join(circles)}
  <text x="{pad_l}" y="{height - 10}" fill="#8b949e" font-size="10" font-family="sans-serif">{first_date}</text>
  <text x="{width - pad_r}" y="{height - 10}" text-anchor="end" fill="#8b949e" font-size="10" font-family="sans-serif">{last_date}</text>
</svg>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(svg)


def build_recent_activity(lc_daily, cf_daily, days=14):
    today = dt.datetime.now(tz=dt.timezone.utc).date()
    rows = []
    for i in range(days):
        day = today - dt.timedelta(days=i)
        lc_cnt = lc_daily.get(day, 0)
        cf_cnt = cf_daily.get(day, 0)
        rows.append(f"| {day.isoformat()} | {lc_cnt} | {cf_cnt} | {lc_cnt + cf_cnt} |")
    return "\n".join(rows)


def generate_readme(lc, cf):
    updated = dt.datetime.now(tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lc_all = lc["solved"].get("All", 0)
    lc_all_tot = lc["totals"].get("All", 0)
    lc_e, lc_e_tot = lc["solved"].get("Easy", 0), lc["totals"].get("Easy", 0)
    lc_m, lc_m_tot = lc["solved"].get("Medium", 0), lc["totals"].get("Medium", 0)
    lc_h, lc_h_tot = lc["solved"].get("Hard", 0), lc["totals"].get("Hard", 0)

    total_combined = lc_all + cf["solved_count"]
    cf_rating_badge = f'{cf["rating"]} ({cf["rank"]})' if cf["rating"] != "Unrated" else "Unrated"

    tag_rows = "\n".join(f"| {tag} | {cnt} |" for tag, cnt in cf["top_tags"])
    activity_rows = build_recent_activity(lc["daily"], cf["daily"], days=14)

    return f"""# DSA Progress Dashboard

![Total Solved](https://img.shields.io/badge/Total%20Solved-{total_combined}-2ea44f?style=for-the-badge)
![LeetCode](https://img.shields.io/badge/LeetCode-{lc_all}-FFA116?style=for-the-badge&logo=leetcode&logoColor=white)
![Codeforces Solved](https://img.shields.io/badge/Codeforces-{cf["solved_count"]}-1F8ACB?style=for-the-badge&logo=codeforces&logoColor=white)
![Codeforces Rating](https://img.shields.io/badge/CF%20Rating-{badge_escape(cf_rating_badge)}-6f42c1?style=for-the-badge)

Combined tracker for **LeetCode** and **Codeforces** (auto-updated daily via GitHub Actions).
*Last updated:* `{updated}`

---

## Activity Heatmap

![Combined Activity Heatmap](assets/heatmap.svg)

---

## LeetCode

Profile: [{LEETCODE_USERNAME}](https://leetcode.com/u/{LEETCODE_USERNAME}/)

| Difficulty | Solved | Total | Progress |
| --- | --- | --- | --- |
| Easy | {lc_e} | {lc_e_tot} | `{make_bar(lc_e, lc_e_tot)}` |
| Medium | {lc_m} | {lc_m_tot} | `{make_bar(lc_m, lc_m_tot)}` |
| Hard | {lc_h} | {lc_h_tot} | `{make_bar(lc_h, lc_h_tot)}` |
| **All** | **{lc_all}** | **{lc_all_tot}** | **`{make_bar(lc_all, lc_all_tot)}`** |

* **Current Streak:** {lc["streak"]} days
* **Total Active Days:** {lc["active_days"]}

---

## Codeforces

Profile: [{CF_HANDLE}](https://codeforces.com/profile/{CF_HANDLE})

![Codeforces Rating History](assets/cf_rating.svg)

| Metric | Value |
| --- | --- |
| Unique Problems Solved | {cf["solved_count"]} |
| Current Rating | {cf["rating"]} ({cf["rank"]}) |
| Max Rating | {cf["max_rating"]} ({cf["max_rank"]}) |

### Top Codeforces Tags

| Tag | Solved |
| --- | --- |
{tag_rows}

---

## Daily Activity (Last 14 Days, UTC)

| Date | LeetCode | Codeforces | Total |
| --- | --- | --- | --- |
{activity_rows}
"""


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    lc = fetch_leetcode()
    cf = fetch_codeforces()

    generate_heatmap_svg(lc["daily"], cf["daily"], os.path.join(ASSETS_DIR, "heatmap.svg"))
    generate_cf_rating_svg(cf["rating_history"], os.path.join(ASSETS_DIR, "cf_rating.svg"))

    readme = generate_readme(lc, cf)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print("README.md and SVG assets updated successfully.")


if __name__ == "__main__":
    main()