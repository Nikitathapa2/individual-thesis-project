"""
Stage 1 - Data Collection.

Pulls real comments from Nepal-protest YouTube videos (2020-2024) and saves them
to data/raw/raw_comments.csv. This is the genuine, code-mixed Romanized
Nepali-English text the project is built around.

Usage (from the nepal-protest folder):
    python src/01_collect_youtube.py

Requires a free YouTube Data API v3 key set in src/config.py or the
YOUTUBE_API_KEY environment variable.
"""

import csv
import os
import sys
import time

# Windows consoles default to cp1252 and choke on emoji in video titles.
# Force UTF-8 so prints never crash the run.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config


def get_service():
    if config.YOUTUBE_API_KEY in ("", "PASTE_YOUR_KEY_HERE"):
        sys.exit(
            "No API key found. Set YOUTUBE_API_KEY in src/config.py or as an "
            "environment variable. See config.py for instructions."
        )
    return build("youtube", "v3", developerKey=config.YOUTUBE_API_KEY)


def find_video_ids(youtube):
    """Return a list of (video_id, title) using the configured search queries."""
    if config.VIDEO_IDS:
        print(f"Using {len(config.VIDEO_IDS)} pinned video IDs from config.")
        return [(vid, "(pinned)") for vid in config.VIDEO_IDS]

    found = []
    seen = set()
    for query in config.SEARCH_QUERIES:
        print(f"Searching: {query!r}")
        try:
            resp = youtube.search().list(
                q=query,
                part="id,snippet",
                type="video",
                maxResults=config.MAX_VIDEOS_PER_QUERY,
                publishedAfter=config.PUBLISHED_AFTER,
                publishedBefore=config.PUBLISHED_BEFORE,
                relevanceLanguage="ne",
            ).execute()
        except HttpError as e:
            print(f"  search failed: {e}")
            continue

        for item in resp.get("items", []):
            vid = item["id"]["videoId"]
            if vid not in seen:
                seen.add(vid)
                found.append((vid, item["snippet"]["title"]))
        time.sleep(0.2)
    print(f"Found {len(found)} unique videos.")
    return found


def fetch_comments(youtube, video_id, video_title):
    """Yield comment dicts for one video, up to MAX_COMMENTS_PER_VIDEO."""
    collected = 0
    page_token = None
    while collected < config.MAX_COMMENTS_PER_VIDEO:
        try:
            resp = youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=100,
                textFormat="plainText",
                pageToken=page_token,
            ).execute()
        except HttpError as e:
            # Comments disabled / video removed - skip quietly.
            print(f"  skip {video_id}: {e.resp.status}")
            return

        for item in resp.get("items", []):
            top = item["snippet"]["topLevelComment"]["snippet"]
            yield {
                "comment_id": item["snippet"]["topLevelComment"]["id"],
                "video_id": video_id,
                "video_title": video_title,
                "author": top.get("authorDisplayName", ""),
                "text": top.get("textDisplay", "").replace("\n", " ").strip(),
                "like_count": top.get("likeCount", 0),
                "published_at": top.get("publishedAt", ""),
            }
            collected += 1
            if collected >= config.MAX_COMMENTS_PER_VIDEO:
                break

        page_token = resp.get("nextPageToken")
        if not page_token:
            break
        time.sleep(0.2)


def main():
    os.makedirs(config.RAW_DIR, exist_ok=True)
    youtube = get_service()
    videos = find_video_ids(youtube)

    fields = [
        "comment_id", "video_id", "video_title",
        "author", "text", "like_count", "published_at",
    ]
    total = 0
    with open(config.RAW_COMMENTS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i, (vid, title) in enumerate(videos, 1):
            print(f"[{i}/{len(videos)}] comments from {vid} - {title[:60]}")
            for row in fetch_comments(youtube, vid, title):
                writer.writerow(row)
                total += 1

    print(f"\nDone. Saved {total} comments to {config.RAW_COMMENTS_CSV}")


if __name__ == "__main__":
    main()
