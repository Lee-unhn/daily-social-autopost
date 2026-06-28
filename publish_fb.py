#!/usr/bin/env python3
"""
publish_fb.py — Publish a photo post to a Facebook Page via Graph API.
FB Pages have a publishing API (personal profiles do not), so this is fully automatable.
發到 FB 粉專（粉專有 Graph API、個人檔沒有）。

Reads same-dir .env:
  FB_PAGE_ID        — your Page's numeric id
  PAGE_TOKEN        — a user token with pages_manage_posts (auto-exchanged to a Page token)
  FB_GRAPH_VERSION  — default v24.0

Usage:
  python publish_fb.py --image-url https://... --caption "..."
"""
from __future__ import annotations
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def _env(key, default=""):
    if os.path.exists(ENV_FILE):
        for ln in open(ENV_FILE, encoding="utf-8", errors="ignore"):
            ln = ln.strip()
            if ln.startswith(key + "="):
                return ln.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get(key, default)


PAGE_ID = _env("FB_PAGE_ID")
USER_TOKEN = _env("PAGE_TOKEN")
VER = _env("FB_GRAPH_VERSION", "v24.0") or "v24.0"
GRAPH = f"https://graph.facebook.com/{VER}"


def _get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def get_page_token():
    """用用戶 token 換這個粉專的 Page token（發文用）。"""
    d = _get(f"{GRAPH}/{PAGE_ID}?fields=access_token", USER_TOKEN)
    if "access_token" not in d:
        raise RuntimeError(f"換 Page token 失敗（缺 pages_manage_posts？）: {d}")
    return d["access_token"]


def publish_photo(image_url: str, caption: str) -> dict:
    if not USER_TOKEN:
        raise RuntimeError("missing PAGE_TOKEN")
    page_token = get_page_token()
    data = urllib.parse.urlencode({"url": image_url, "caption": caption}).encode()
    req = urllib.request.Request(f"{GRAPH}/{PAGE_ID}/photos", data=data,
                                 headers={"Authorization": f"Bearer {page_token}"})
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if "id" not in r and "post_id" not in r:
        raise RuntimeError(f"FB 粉專發佈失敗: {r}")
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--image-url", required=True)
    ap.add_argument("--caption", default="")
    args = ap.parse_args()
    try:
        r = publish_photo(args.image_url, args.caption)
        print(f"[publish_fb] 粉專已發 {r}")
    except Exception as e:  # noqa: BLE001
        print(f"[publish_fb] 失敗: {e}")
        sys.exit(1)
