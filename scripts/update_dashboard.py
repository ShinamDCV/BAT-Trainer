import datetime as dt
import json
import os
from collections import Counter
import requests

LEETCODE_USERNAME = os.environ.get("LEETCODE_USERNAME", "Shinam")
CF_HANDLE = os.environ.get("CF_HANDLE", "ShinamDCV")

HEADERS = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}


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
    }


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
    total_combined = lc["solved"].get("All", 0) + cf["solved_count"]
    tag_rows = "\n".join(f"| {tag} | {cnt} |" for tag, cnt in cf["top_tags"])
    activity_rows = build_recent_activity(lc["daily"], cf["daily"], days=14)

    return f"""# DSA Progress Dashboard

Combined tracker for **LeetCode** and **Codeforces** (auto-updated daily via GitHub Actions).

*Last updated:* `{updated}`

## Overview

| Metric | Count |
| --- | --- |
| **Total Unique Problems Solved** | **{total_combined}** |
| LeetCode Solved | {lc["solved"].get("All", 0)} |
| Codeforces Solved | {cf["solved_count"]} |

---

## LeetCode

Profile: [{LEETCODE_USERNAME}](https://leetcode.com/u/{LEETCODE_USERNAME}/)

| Difficulty | Solved | Total |
| --- | --- | --- |
| Easy | {lc["solved"].get("Easy", 0)} | {lc["totals"].get("Easy", 0)} |
| Medium | {lc["solved"].get("Medium", 0)} | {lc["totals"].get("Medium", 0)} |
| Hard | {lc["solved"].get("Hard", 0)} | {lc["totals"].get("Hard", 0)} |
| **All** | **{lc["solved"].get("All", 0)}** | **{lc["totals"].get("All", 0)}** |

* **Current Streak:** {lc["streak"]} days
* **Total Active Days:** {lc["active_days"]}

---

## Codeforces

Profile: [{CF_HANDLE}](https://codeforces.com/profile/{CF_HANDLE})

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
    lc = fetch_leetcode()
    cf = fetch_codeforces()
    readme = generate_readme(lc, cf)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)
    print("README.md updated successfully.")


if __name__ == "__main__":
    main()