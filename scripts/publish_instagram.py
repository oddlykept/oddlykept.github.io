"""Batch Instagram Graph API publisher (Carousels, Vetted Story, Story-Ad Reels).

Reads credentials from .env.ig and media URLs from output/2026-W50/ig_api_manifest.json.
Usage:
  python3 scripts/publish_instagram.py --check
  python3 scripts/publish_instagram.py --carousels
  python3 scripts/publish_instagram.py --story
  python3 scripts/publish_instagram.py --reel story_01_9pm_room.mp4
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env.ig"
MANIFEST = ROOT / "output" / "2026-W50" / "ig_api_manifest.json"


def load_env() -> dict[str, str]:
    if not ENV_FILE.exists():
        raise SystemExit("Missing .env.ig. Run scripts/setup_ig_auth.py first.")
    env = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def ig_get(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"GET failed ({e.code}): {e.read().decode('utf-8', 'ignore')}") from e


def ig_post(url: str, params: dict) -> dict:
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"POST failed ({e.code}): {e.read().decode('utf-8', 'ignore')}") from e


def wait_container(ver: str, cid: str, token: str, timeout_s: int = 180) -> None:
    start = time.time()
    while time.time() - start < timeout_s:
        res = ig_get(f"https://graph.facebook.com/{ver}/{cid}?fields=status_code,status&access_token={urllib.parse.quote(token)}")
        code = res.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container {cid} failed: {res}")
        time.sleep(4)
    raise TimeoutError(f"Container {cid} timed out after {timeout_s}s")


def publish_carousel(ver: str, ig_id: str, token: str, urls: list[str], caption: str) -> str:
    child_ids = []
    for u in urls:
        c = ig_post(f"https://graph.facebook.com/{ver}/{ig_id}/media", {
            "image_url": u,
            "is_carousel_item": "true",
            "access_token": token,
        })
        child_ids.append(c["id"])
        wait_container(ver, c["id"], token)

    parent = ig_post(f"https://graph.facebook.com/{ver}/{ig_id}/media", {
        "media_type": "CAROUSEL",
        "children": ",".join(child_ids),
        "caption": caption,
        "access_token": token,
    })
    wait_container(ver, parent["id"], token)
    pub = ig_post(f"https://graph.facebook.com/{ver}/{ig_id}/media_publish", {
        "creation_id": parent["id"],
        "access_token": token,
    })
    return pub["id"]


def publish_story(ver: str, ig_id: str, token: str, image_url: str) -> str:
    c = ig_post(f"https://graph.facebook.com/{ver}/{ig_id}/media", {
        "media_type": "STORIES",
        "image_url": image_url,
        "access_token": token,
    })
    wait_container(ver, c["id"], token)
    pub = ig_post(f"https://graph.facebook.com/{ver}/{ig_id}/media_publish", {
        "creation_id": c["id"],
        "access_token": token,
    })
    return pub["id"]


def publish_reel(ver: str, ig_id: str, token: str, video_url: str, caption: str, cover_url: str | None = None) -> str:
    params = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "share_to_feed": "true",
        "access_token": token,
    }
    if cover_url:
        params["cover_url"] = cover_url
    c = ig_post(f"https://graph.facebook.com/{ver}/{ig_id}/media", params)
    wait_container(ver, c["id"], token, timeout_s=300)
    pub = ig_post(f"https://graph.facebook.com/{ver}/{ig_id}/media_publish", {
        "creation_id": c["id"],
        "access_token": token,
    })
    return pub["id"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--carousels", action="store_true")
    parser.add_argument("--story", action="store_true")
    parser.add_argument("--reel", default="", help="Filename in story_ads (e.g. story_01_9pm_room.mp4)")
    args = parser.parse_args()

    env = load_env()
    ver = env.get("INSTAGRAM_API_VERSION", "v22.0")
    ig_id = env["INSTAGRAM_ACCOUNT_ID"]
    token = env["INSTAGRAM_ACCESS_TOKEN"]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    if args.check:
        info = ig_get(f"https://graph.facebook.com/{ver}/{ig_id}?fields=username,followers_count,media_count&access_token={urllib.parse.quote(token)}")
        quota = ig_get(f"https://graph.facebook.com/{ver}/{ig_id}/content_publishing_limit?access_token={urllib.parse.quote(token)}")
        print("Account:", info)
        print("Quota:", quota)

    if args.carousels:
        for item in manifest["carousels"]:
            mid = publish_carousel(ver, ig_id, token, item["image_urls"], item["caption"])
            print(f"Published carousel {item['slug']} -> media_id={mid}")

    if args.story:
        sid = publish_story(ver, ig_id, token, manifest["vetted_story_url"])
        print(f"Published Vetted Standard story -> media_id={sid}")

    if args.reel:
        match = [v for v in manifest["videos"]["story_ads"] + manifest["videos"]["reels"] if v["filename"] == args.reel]
        if not match:
            raise SystemExit(f"Unknown reel {args.reel}")
        mid = publish_reel(ver, ig_id, token, match[0]["video_url"], match[0]["caption"], match[0].get("cover_url"))
        print(f"Published reel {args.reel} -> media_id={mid}")


if __name__ == "__main__":
    main()
