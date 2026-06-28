#!/usr/bin/env python3
"""
publish_all.py — 一張圖 + 三平台文案，一次發完（IG + FB粉專 + Threads）。
圖只上傳 ImgBB 一次，三平台共用同 URL。給每日排程調用。

用法：
  python publish_all.py --image x.png --ig-caption "..." --fb-caption "..." \
      --threads-text "..." --link "github.com/owner/repo"
  （沒設 Threads token → 自動跳過 Threads；--no-threads 強制跳過）
"""
from __future__ import annotations
import argparse
import json
import sys

import publish_ig
import publish_fb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--ig-caption", required=True)
    ap.add_argument("--fb-caption", required=True)
    ap.add_argument("--threads-text", default="")
    ap.add_argument("--link", default="", help="IG 第一則留言放的連結（FB 文案自己含連結）")
    ap.add_argument("--no-threads", action="store_true")
    args = ap.parse_args()

    result = {}
    # 1. 上傳一次
    url = publish_ig.upload_imgur(args.image)
    result["image_url"] = url
    print(f"[all] ImgBB {url}")

    # 2. IG（+連結留言）
    try:
        ig = publish_ig.publish(url, args.ig_caption)
        result["ig"] = ig.get("id")
        if args.link:
            publish_ig.add_comment(ig["id"], f"連結 👉 {args.link}")
        print(f"[all] IG OK {ig.get('id')}")
    except Exception as e:  # noqa: BLE001
        result["ig"] = f"FAIL {e}"
        print(f"[all] IG 失敗 {e}")

    # 3. FB 粉專
    try:
        fb = publish_fb.publish_photo(url, args.fb_caption)
        result["fb"] = fb.get("post_id") or fb.get("id")
        print(f"[all] FB OK {result['fb']}")
    except Exception as e:  # noqa: BLE001
        result["fb"] = f"FAIL {e}"
        print(f"[all] FB 失敗 {e}")

    # 4. Threads（有 token 才發）
    if not args.no_threads:
        try:
            import publish_threads
            if publish_threads.TOKEN and publish_threads.UID:
                # Threads IMAGE 貼文無 link 附件 → 連結寫進文字（顯示來源）
                t_text = args.threads_text or args.ig_caption[:400]
                if args.link and args.link not in t_text:
                    t_text = f"{t_text}\n\n{args.link}"
                t = publish_threads.publish(t_text, image_url=url)
                result["threads"] = t.get("id")
                print(f"[all] Threads OK {t.get('id')}")
            else:
                result["threads"] = "略過(無token)"
                print("[all] Threads 跳過（無 token）")
        except Exception as e:  # noqa: BLE001
            result["threads"] = f"FAIL {e}"
            print(f"[all] Threads 失敗 {e}")

    print("RESULT_JSON " + json.dumps(result, ensure_ascii=False))
    return result


if __name__ == "__main__":
    main()
