import json
import re
import urllib.request
from datetime import datetime, timezone, timedelta

M3U_URL = "https://raw.githubusercontent.com/sm-monirulislam/SM-Movie-Hup-Auto-Update/refs/heads/main/All_movie.m3u"
OUTPUT_JSON = "all_movies.json"
DEFAULT_REFERRER = "https://fibwatch.art/"


def detect_category(title: str, group: str, url: str) -> str:
    combined = f"{title} {group} {url}".lower()
    if any(k in combined for k in ["cartoon", "animation", "anime", "kids"]):
        return "কার্টুন"
    if any(k in combined for k in ["bangla", "bengali", "dhallywood", "natok"]):
        return "বাংলা"
    if any(k in combined for k in ["hindi", "bollywood", "dual"]):
        return "হিন্দি"
    return "ইংলিশ"


def parse_all_m3u(content: str) -> list[dict]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    movies = []
    current_meta = None
    current_referrer = DEFAULT_REFERRER

    for line in lines:
        if line.startswith("#EXTINF"):
            logo_match = re.search(r'tvg-logo="([^"]*)"', line)
            group_match = re.search(r'group-title="([^"]*)"', line)
            title = line.split(",", 1)[1].strip() if "," in line else "Untitled Movie"

            current_meta = {
                "title": title,
                "poster": logo_match.group(1).strip() if logo_match else "",
                "group": group_match.group(1).strip() if group_match else "Latest Movie",
            }
            current_referrer = DEFAULT_REFERRER

        elif line.startswith("#EXTVLCOPT:http-referrer="):
            ref = line.split("=", 1)[1].strip()
            if ref:
                current_referrer = ref

        elif not line.startswith("#") and current_meta is not None:
            url = line.strip()
            ext = url.split("?")[0].split(".")[-1].lower() if "." in url.split("/")[-1] else ""
            category = detect_category(current_meta["title"], current_meta["group"], url)

            movies.append({
                "id": len(movies) + 1,
                "title": current_meta["title"],
                "poster": current_meta["poster"],
                "group": current_meta["group"],
                "category": category,
                "format": ext,
                "referrer": current_referrer,
                "stream_url": url,
            })
            current_meta = None

    return movies


def main():
    req = urllib.request.Request(
        M3U_URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw_text = resp.read().decode("utf-8", errors="replace")

    movies = parse_all_m3u(raw_text)
    bd_time = datetime.now(timezone(timedelta(hours=6))).strftime("%Y-%m-%d %H:%M:%S BDT")

    payload = {
        "updated_at": bd_time,
        "total_movies": len(movies),
        "movies": movies,
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Saved {len(movies)} movies to {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
