"""
Stage 1b - 2025 Gen-Z protest collection (extension).

Collects comments about the September 2025 Nepal Gen-Z uprising using the
dedicated 2025 search terms and date window in config, saves them to
data/raw/raw_comments_2025.csv, and then MERGES them into the main
data/raw/raw_comments.csv (de-duplicated by comment_id).

Keeping this separate from Stage 1 means the original 2020-2024 collection is
never re-pulled, so the existing 2,000 labels stay linked to their comments.

Usage (from the nepal-protest folder):
    python src/01b_collect_2025.py
"""

import csv
import os
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config

FIELDS = [
    "comment_id", "video_id", "video_title",
    "author", "text", "like_count", "published_at",
]


def get_service():
    if not config.YOUTUBE_API_KEY:
        sys.exit("No API key found. Set YOUTUBE_API_KEY in .env or the environment.")
    return build("youtube", "v3", developerKey=config.YOUTUBE_API_KEY)


def find_video_ids(youtube):
    """Find 2025 Gen-Z protest videos using the dedicated 2025 queries/window."""
    found = []
    seen = set()
    for query in config.SEARCH_QUERIES_2025:
        print(f"Searching: {query!r}")
        try:
            resp = youtube.search().list(
                q=query,
                part="id,snippet",
                type="video",
                maxResults=config.MAX_VIDEOS_PER_QUERY,
                publishedAfter=config.PUBLISHED_AFTER_2025,
                publishedBefore=config.PUBLISHED_BEFORE_2025,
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
    print(f"Found {len(found)} unique 2025 videos.")
    return found


def fetch_comments(youtube, video_id, video_title):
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


def read_ids(path):
    if not os.path.exists(path):
        return set()
    with open(path, "r", newline="", encoding="utf-8") as f:
        return {row["comment_id"] for row in csv.DictReader(f)}


def merge_into_main():
    """Append rows from the 2025 file into the main raw file, de-duped by id."""
    existing = read_ids(config.RAW_COMMENTS_CSV)
    added = 0
    with open(config.RAW_COMMENTS_2025_CSV, "r", newline="", encoding="utf-8") as fin, \
         open(config.RAW_COMMENTS_CSV, "a", newline="", encoding="utf-8") as fout:
        writer = csv.DictWriter(fout, fieldnames=FIELDS)
        for row in csv.DictReader(fin):
            if row["comment_id"] in existing:
                continue
            existing.add(row["comment_id"])
            writer.writerow(row)
            added += 1
    print(f"Merged {added} new 2025 comments into {config.RAW_COMMENTS_CSV}")
    return added


def main():
    os.makedirs(config.RAW_DIR, exist_ok=True)
    youtube = get_service()
    videos = find_video_ids(youtube)

    total = 0
    with open(config.RAW_COMMENTS_2025_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for i, (vid, title) in enumerate(videos, 1):
            print(f"[{i}/{len(videos)}] comments from {vid} - {title[:60]}")
            for row in fetch_comments(youtube, vid, title):
                writer.writerow(row)
                total += 1

    print(f"\nCollected {total} raw 2025 comments to {config.RAW_COMMENTS_2025_CSV}")
    merge_into_main()


if __name__ == "__main__":
    main()
