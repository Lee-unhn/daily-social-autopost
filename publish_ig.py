#!/usr/bin/env python3
"""
publish_ig.py — Publish a photo to an Instagram (Creator/Business) account via Graph API.
發到 IG（創作者/商業帳號）。

Flow: local image → ImgBB public URL → IG Graph API /media → poll → /media_publish.
Reads same-dir .env:
  IG_BUSINESS_ACCOUNT_ID / PAGE_TOKEN / IMGBB_KEY / FB_GRAPH_VERSION

Usage:
  python publish_ig.py --upload-only --image test.png      # test upload only
  python publish_ig.py --image x.png --caption "..."        # real publish
"""
from __future__ import annotations
import argparse
import base64
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def _load_env():
    env = dict(os.environ)
    if os.path.exists(ENV_FILE):
        for line in open(ENV_FILE, encoding="utf-8", errors="ignore"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


ENV = _load_env()
IG_ID = ENV.get("IG_BUSINESS_ACCOUNT_ID", "")
TOKEN = ENV.get("PAGE_TOKEN", "")
IMGUR = ENV.get("IMGBB_KEY", "")
VER = ENV.get("FB_GRAPH_VERSION", "v24.0") or "v24.0"
GRAPH = f"https://graph.facebook.com/{VER}"


def upload_imgur(image_path: str) -> str:
    # ImgBB image host (free) — get a key at https://api.imgbb.com
    if not IMGUR:
        raise RuntimeError("IMGBB_KEY not set")
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    data = urllib.parse.urlencode({"key": IMGUR, "image": b64}).encode()
    req = urllib.request.Request("https://api.imgbb.com/1/upload", data=data)
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if not r.get("success"):
        raise RuntimeError(f"ImgBB 上傳失敗: {r}")
    return r["data"]["url"]


def _post(url, fields):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {TOKEN}"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def _get(url):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def publish(image_url: str, caption: str) -> dict:
    if not IG_ID or not TOKEN:
        raise RuntimeError("missing IG_BUSINESS_ACCOUNT_ID / PAGE_TOKEN")
    # 1. 建 container
    c = _post(f"{GRAPH}/{IG_ID}/media", {"image_url": image_url, "caption": caption})
    if "id" not in c:
        raise RuntimeError(f"建 container 失敗: {c}")
    cid = c["id"]
    # 2. 輪詢狀態
    for _ in range(20):
        time.sleep(3)
        st = _get(f"{GRAPH}/{cid}?fields=status_code")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"container 處理失敗: {st}")
    # 3. 發佈
    pub = _post(f"{GRAPH}/{IG_ID}/media_publish", {"creation_id": cid})
    if "id" not in pub:
        raise RuntimeError(f"發佈失敗: {pub}")
    return pub


def add_comment(media_id: str, text: str) -> dict:
    """發完在貼文補第一則留言（放連結）。"""
    return _post(f"{GRAPH}/{media_id}/comments", {"message": text})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--caption", default="")
    ap.add_argument("--upload-only", action="store_true", help="只測 ImgBB 上傳，不發 IG")
    ap.add_argument("--comment", default="", help="發完補的第一則留言（放連結）")
    args = ap.parse_args()
    try:
        url = upload_imgur(args.image)
        print(f"[publish_ig] ImgBB OK: {url}")
        if args.upload_only:
            print("[publish_ig] --upload-only：不發 IG，結束")
            sys.exit(0)
        res = publish(url, args.caption)
        print(f"[publish_ig] IG 已發佈 media_id={res['id']}")
        if args.comment:
            c = add_comment(res["id"], args.comment)
            print(f"[publish_ig] 第一則留言 {'OK '+c['id'] if 'id' in c else c}")
    except Exception as e:  # noqa: BLE001
        print(f"[publish_ig] 失敗: {e}")
        sys.exit(1)
