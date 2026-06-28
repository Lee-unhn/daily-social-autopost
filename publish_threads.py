#!/usr/bin/env python3
"""
publish_threads.py — Publish to Threads via the Threads API (graph.threads.net).
(API-posted IG does NOT auto-cross-post to Threads, so Threads is posted independently.)
發到 Threads（走 Threads 自己的 API）。

Reads same-dir .env:
  THREADS_USER_ID / THREADS_TOKEN
Image posts take a public URL (reuse publish_ig's ImgBB upload).

Usage:
  python publish_threads.py --text "..."                        # text-only
  python publish_threads.py --text "..." --image-url https://... # with image
  python publish_threads.py --text "..." --link https://...      # text-only + link card
"""
from __future__ import annotations
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def _env():
    e = dict(os.environ)
    if os.path.exists(ENV_FILE):
        for ln in open(ENV_FILE, encoding="utf-8", errors="ignore"):
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                k, v = ln.split("=", 1)
                e[k.strip()] = v.strip().strip('"').strip("'")
    return e


ENV = _env()
UID = ENV.get("THREADS_USER_ID", "")
TOKEN = ENV.get("THREADS_TOKEN", "")
BASE = "https://graph.threads.net/v1.0"


def _post(path, fields):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(f"{BASE}/{path}", data=data,
                                 headers={"Authorization": f"Bearer {TOKEN}"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


THREADS_MAX = 480  # Threads 上限 500，留 buffer


def _truncate(text: str, limit: int = THREADS_MAX) -> str:
    """超過上限 → 切在最後一個標點/空白處，避免硬切句子。"""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in ("。", "！", "～", "\n", "，", " "):
        i = cut.rfind(sep)
        if i >= limit * 0.6:  # 別切太前面
            return cut[:i + 1].rstrip()
    return cut.rstrip()


def publish(text: str, image_url: str = None, link: str = None) -> dict:
    if not UID or not TOKEN:
        raise RuntimeError("missing THREADS_USER_ID / THREADS_TOKEN")
    text = _truncate(text)
    fields = {"text": text}
    if image_url:
        # IMAGE 貼文無 link 附件 → 連結接到文字末（顯示來源）
        if link and link not in text:
            fields["text"] = _truncate(f"{text}\n\n{link}")
        fields.update({"media_type": "IMAGE", "image_url": image_url})
    else:
        # 純文字貼文可用 link_attachment 顯示連結預覽卡
        fields["media_type"] = "TEXT"
        if link:
            fields["link_attachment"] = link if link.startswith("http") else f"https://{link}"
    c = _post(f"{UID}/threads", fields)
    if "id" not in c:
        raise RuntimeError(f"建 container 失敗: {c}")
    time.sleep(5)  # Threads 建議發佈前等幾秒
    pub = _post(f"{UID}/threads_publish", {"creation_id": c["id"]})
    if "id" not in pub:
        raise RuntimeError(f"發佈失敗: {pub}")
    return pub


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--image-url", default=None)
    ap.add_argument("--link", default=None, help="純文字貼文用 link_attachment 顯示連結卡")
    args = ap.parse_args()
    try:
        r = publish(args.text, args.image_url, link=args.link)
        print(f"[publish_threads] 已發佈 id={r['id']}")
    except Exception as e:  # noqa: BLE001
        print(f"[publish_threads] 失敗: {e}")
        sys.exit(1)
