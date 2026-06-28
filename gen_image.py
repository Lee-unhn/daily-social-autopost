#!/usr/bin/env python3
"""
gen_image.py — 個人頁每日配圖（ComfyUI）。

規則（Lee 定）：
- **底層一定有一位美女**，遠景/全身/動態、融入場景（非近距正臉）。
- **風格隨機切換**：scifi 科幻寫實（DreamShaper）↔ comic 漫畫風（Animagine XL 4.0）。
- **人物外型每次隨機**（髮型髮色 + 服裝），所以每天人物有變化。
- **動作由呼叫端 prompt 帶**（當天依專案主題給不同動作場景）。

用法：
  python gen_image.py --prompt "<主題場景+動作>" --out out.png            # 風格隨機
  python gen_image.py --prompt "..." --out out.png --style scifi|comic    # 指定風格
依賴：stdlib only。
"""
import argparse
import json
import random
import time
import urllib.request
import urllib.parse
import sys
import os

COMFY = os.environ.get("COMFYUI_BASE_URL", "http://127.0.0.1:8188")
CLIENT_ID = "daily-personal"

# 兩種風格各自的模型 + 參數 + 前綴 + 負面
STYLES = {
    "scifi": {
        "ckpt": "dreamshaper-xl-turbo-v2.1.safetensors",
        "prefix": "cinematic wide shot, photorealistic, highly detailed, sci-fi, futuristic, ",
        "suffix": ", 8k, sharp focus, atmospheric depth",
        "neg": "anime, cartoon, illustration, painting, lowres, bad anatomy, text, watermark, "
               "signature, worst quality, low quality, blurry, deformed, close-up face",
        "steps": 8, "cfg": 2.0, "sampler": "dpmpp_sde", "scheduler": "karras",
    },
    "comic": {
        "ckpt": "animagine-xl-4.0.safetensors",
        "prefix": "anime style, manga style, vibrant cel shading, dynamic composition, ",
        "suffix": ", masterpiece, high score, great quality, detailed background",
        "neg": "photorealistic, 3d render, lowres, bad anatomy, bad hands, extra digits, text, "
               "watermark, signature, worst quality, low quality, blurry, close-up face",
        "steps": 28, "cfg": 6.0, "sampler": "euler_ancestral", "scheduler": "normal",
    },
}

# 美女基底（遠景/全身/動態/融入環境，避免大頭照）
WOMAN_BASE = ("a beautiful young woman seen from a distance, full body in frame, "
              "dynamic motion, blended into the environment, back or three-quarter view")

# 人物外型隨機池（每次不同 → 人物有變化）
HAIR = ["long flowing black hair", "short silver bob", "red hair in a high ponytail",
        "blue twin-tails", "white pixie cut", "long brown wavy hair", "purple short hair",
        "blonde braid", "teal medium hair", "pink wavy hair", "platinum long hair"]
OUTFIT = ["sleek tech bodysuit", "futuristic hooded jacket", "cyber armor", "neon-accent streetwear",
          "flowing high-tech dress", "tactical jumpsuit", "holographic trench coat"]


def build_workflow(positive, negative, seed, w, h, st):
    return {
        "3": {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": st["steps"], "cfg": st["cfg"],
            "sampler_name": st["sampler"], "scheduler": st["scheduler"], "denoise": 1.0,
            "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["5", 0]}},
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": st["ckpt"]}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": positive, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["4", 1]}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "daily_personal", "images": ["8", 0]}},
    }


def _post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def _get(url):
    return json.loads(urllib.request.urlopen(url, timeout=30).read())


def generate(scene_prompt, out_path, style=None, seed=None, width=1024, height=1024, timeout=360):
    style = style if style in STYLES else random.choice(list(STYLES))
    st = STYLES[style]
    seed = seed if seed is not None else random.randint(0, 10**15)
    character = f"{random.choice(HAIR)}, wearing {random.choice(OUTFIT)}"
    positive = f"{st['prefix']}{WOMAN_BASE}, {character}, {scene_prompt}{st['suffix']}"

    wf = build_workflow(positive, st["neg"], seed, width, height, st)
    sub = _post(f"{COMFY}/prompt", {"prompt": wf, "client_id": CLIENT_ID})
    pid = sub.get("prompt_id")
    if not pid:
        raise RuntimeError(f"ComfyUI 沒回 prompt_id: {sub}")
    print(f"[gen_image] style={style} seed={seed} char=({character}) 等算圖…", file=sys.stderr)

    deadline = time.time() + timeout
    info = None
    while time.time() < deadline:
        time.sleep(2)
        hist = _get(f"{COMFY}/history/{pid}")
        if pid in hist:
            for node in hist[pid].get("outputs", {}).values():
                if node.get("images"):
                    info = node["images"][0]
                    break
            if info:
                break
    if not info:
        raise TimeoutError(f"算圖逾時 {timeout}s")

    q = urllib.parse.urlencode({"filename": info["filename"],
                                "subfolder": info.get("subfolder", ""),
                                "type": info.get("type", "output")})
    img = urllib.request.urlopen(f"{COMFY}/view?{q}", timeout=60).read()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(img)
    print(f"[gen_image] 已存 {out_path} ({len(img)} bytes, style={style})", file=sys.stderr)
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True, help="主題場景 + 當天動作（英文）")
    ap.add_argument("--out", required=True)
    ap.add_argument("--style", default="random", choices=["random", "scifi", "comic"])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=1024)
    args = ap.parse_args()
    try:
        generate(args.prompt, args.out,
                 style=None if args.style == "random" else args.style,
                 seed=args.seed, width=args.width, height=args.height)
    except Exception as e:  # noqa: BLE001
        print(f"[gen_image] 失敗: {e}", file=sys.stderr)
        sys.exit(1)
