#!/usr/bin/env python3
import json
import os
from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

import requests

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", ".")).resolve()
KEY = os.environ.get("TWITTERAPI_IO_KEY", "").strip()
ACCOUNTS_FILE = WORKSPACE / "accounts.json"
STATE_DIR = WORKSPACE / "monitors" / "state"
API_URL = "https://api.twitterapi.io/twitter/user/last_tweets"
LOOKBACK_HOURS = int(os.environ.get("LOOKBACK_HOURS", "72"))


def load_accounts():
    data = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
    return [a for a in data.get("accounts", []) if a.get("enabled")]


def state_path(username: str) -> Path:
    return STATE_DIR / f"{username}.json"


def load_state(username: str):
    p = state_path(username)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"seen_tweet_ids": []}


def save_state(username: str, state):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_path(username).write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def api_fetch(username: str):
    r = requests.get(API_URL, headers={"X-API-Key": KEY}, params={"userName": username}, timeout=30)
    r.raise_for_status()
    data = r.json()
    return data.get("tweets") or data.get("data", {}).get("tweets") or []


def photo_urls(tweet):
    out = []
    for m in (tweet.get("extendedEntities", {}).get("media", []) or tweet.get("media", []) or []):
        if m.get("type") == "photo":
            u = m.get("media_url_https") or m.get("media_url")
            if u:
                out.append(u)
    return out


def in_window(created_at: str):
    dt = parsedate_to_datetime(created_at)
    now = datetime.now(timezone.utc)
    return now - dt <= timedelta(hours=LOOKBACK_HOURS), dt


def clean_text(text: str):
    return " ".join((text or "").split())


def translate_to_zh(text: str):
    return clean_text(text)


def format_item(username: str, tweet: dict, photos: list[str]):
    tid = str(tweet.get("id") or tweet.get("id_str") or "")
    created = tweet.get("createdAt", "")
    text = clean_text(tweet.get("text", ""))
    zh = translate_to_zh(text)
    lines = [
        f"账号：@{username}",
        f"发布时间：{created}",
        f"帖子链接：https://x.com/{username}/status/{tid}",
        f"帖子ID：{tid}",
        "",
        "正文：",
        zh,
        "",
        "图片："
    ]
    for i, u in enumerate(photos, 1):
        lines.append(f"{i}. {u}")
    return "\n".join(lines)


def collect():
    accounts = load_accounts()
    items = []
    for acc in accounts:
        username = acc["username"]
        state = load_state(username)
        seen = set(state.get("seen_tweet_ids", []))
        tweets = api_fetch(username)
        fresh = []
        for tweet in tweets:
            tid = str(tweet.get("id") or tweet.get("id_str") or "")
            created = tweet.get("createdAt")
            if not tid or not created:
                continue
            ok, dt = in_window(created)
            if not ok:
                continue
            photos = photo_urls(tweet)
            if not photos:
                continue
            if tid in seen:
                continue
            fresh.append((dt, tid, tweet, photos))
        fresh.sort(key=lambda x: x[0])
        for _, tid, tweet, photos in fresh:
            items.append(format_item(username, tweet, photos))
            seen.add(tid)
        save_state(username, {"seen_tweet_ids": sorted(seen)})
    return items


if __name__ == "__main__":
    results = collect()
    if not results:
        print("NO_REPLY")
    else:
        print("\n---\n".join(results))
