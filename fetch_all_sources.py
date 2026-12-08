import json
import re
import urllib.request
from datetime import datetime, timezone, timedelta

SOURCES = {
    "ftp_movie": "https://raw.githubusercontent.com/sm-monirulislam/SM-Movie-Hup-Auto-Update/refs/heads/main/ftp_movie.m3u",
    "all_movie": "https://raw.githubusercontent.com/sm-monirulislam/SM-Movie-Hup-Auto-Update/refs/heads/main/All_movie.m3u",
    "movie_combined": "https://raw.githubusercontent.com/sm-monirulislam/SM-Movie-Hup-Auto-Update/refs/heads/main/Movie_Combined.m3u",
    "movie_series": "https://raw.githubusercontent.com/sm-monirulislam/SM-Movie-Hup-Auto-Update/refs/heads/main/movie_series.m3u",
}

OUTPUT_JSON = "all_sources.json"


def detect_type_and_category(title: str, group: str, url: str, source_key: str):
    combined = f"{title} {group} {url} {source_key}".lower()

    item_type = "series" if ("series" in combined or "season" in combined or "ep " in combined or "s0" in combined) else "movie"

    if any(k in combined for k in ["cartoon", "animation", "anime", "kids"]):
        category = "কার্টুন"
    elif any(k in combined for k in ["bangla", "bengali", "dhallywood", "natok"]):
        category = "বাংলা"
    elif any(k in combined for k in ["hindi", "bollywood", "dual"]):
        category = "হিন্দি"
    else:
        category = "ইংলিশ"

    return item_type, category


def parse_m3u_text(content: str, source_key: str) -> list[dict]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    items = []
    current_meta = None
    current_referrer = ""

    for line in lines:
        if line.startswith("#EXTINF"):
            logo_match = re.search(r'tvg-logo="([^"]*)"', line)
            group_match = re.search(r'group-title="([^"]*)"', line)
            title = line.split(",", 1)[1].strip() if "," in line else "Untitled"

            current_meta = {
                "title": title,
                "poster": logo_match.group(1).strip() if logo_match else "",
                "group": group_match.group(1).strip() if group_match else source_key,
            }
            current_referrer = ""

        elif line.startswith("#EXTVLCOPT:http-referrer="):
            current_referrer = line.split("=", 1)[1].strip()

        elif not line.startswith("#") and current_meta is not None:
            url = line.strip()
            ext = url.split("?")[0].split(".")[-1].lower() if "." in url.split("/")[-1] else ""
            item_type, category = detect_type_and_category(
                current_meta["title"], current_meta["group"], url, source_key
            )

            items.append({
                "title": current_meta["title"],
                "poster": current_meta["poster"],
                "group": current_meta["group"],
                "type": item_type,
                "category": category,
                "source": source_key,
                "format": ext,
                "referrer": current_referrer,
                "stream_url": url,
            })
            current_meta = None

    return items


def fetch_url(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def main():
    all_items = []
    source_counts = {}

    for key, url in SOURCES.items():
        try:
            raw = fetch_url(url)
            parsed = parse_m3u_text(raw, key)
            for idx, item in enumerate(parsed, start=1):
                item["id"] = f"{key}_{idx}"
            all_items.extend(parsed)
            source_counts[key] = len(parsed)
        except Exception as e:
            source_counts[key] = f"error: {e}"

    bd_time = datetime.now(timezone(timedelta(hours=6))).strftime("%Y-%m-%d %H:%M:%S BDT")
    payload = {
        "updated_at": bd_time,
        "total_items": len(all_items),
        "counts_by_source": source_counts,
        "items": all_items,
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print("Done:", source_counts)


if __name__ == "__main__":
    main()
