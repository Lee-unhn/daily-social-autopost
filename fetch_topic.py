#!/usr/bin/env python3
"""
fetch_topic.py — 每日素材抓取：GitHub trending 明星專案 + 科技新聞(Hacker News)

不用自己的專案當素材，改策展外部熱門題材（翻譯員定位）。
都走免費公開 API、stdlib urllib，免金鑰（給 GITHUB_TOKEN 可提高 rate limit）。

用法（CLI 測試）：
  python fetch_topic.py github
  python fetch_topic.py news
回傳 dict：{source, title, desc, url, stars/score, lang}
"""
from __future__ import annotations
import datetime as dt
import json
import os
import sys
import urllib.request

UA = {"User-Agent": "daily-personal-topic"}


def _get(url, headers=None, timeout=20):
    h = dict(UA)
    if headers:
        h.update(headers)
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout).read())


def fetch_github_trending(days_back: int = 14, n: int = 12):
    """近 days_back 天內建立、star 最多的 repo（近似 trending）。"""
    since = (dt.date.today() - dt.timedelta(days=days_back)).isoformat()
    q = urllib.parse.quote(f"created:>{since} stars:>50")
    url = f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page={n}"
    headers = {"Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN", "")
    if tok:
        headers["Authorization"] = f"token {tok}"
    data = _get(url, headers)
    out = []
    for r in data.get("items", []):
        out.append({
            "source": "github", "title": r["full_name"], "desc": r.get("description") or "",
            "url": r["html_url"], "stars": r.get("stargazers_count", 0),
            "lang": r.get("language") or "",
        })
    return out


# 科技/AI 關鍵字，用來從 HN 篩出相關新聞
_TECH_KW = ("ai", "llm", "gpt", "claude", "model", "openai", "anthropic", "google",
            "nvidia", "gpu", "agent", "ml ", "machine learning", "robot", "chip",
            "open source", "framework", "api", "developer", "coding", "rust", "python")


def fetch_tech_news(n: int = 12):
    """Hacker News top stories 篩科技/AI 相關。"""
    ids = _get("https://hacker-news.firebaseio.com/v0/topstories.json")[:60]
    out = []
    for i in ids:
        if len(out) >= n:
            break
        try:
            it = _get(f"https://hacker-news.firebaseio.com/v0/item/{i}.json")
        except Exception:  # noqa: BLE001
            continue
        title = (it or {}).get("title", "")
        if not title:
            continue
        low = title.lower()
        if any(k in low for k in _TECH_KW):
            out.append({
                "source": "news", "title": title, "desc": "",
                "url": it.get("url") or f"https://news.ycombinator.com/item?id={i}",
                "score": it.get("score", 0), "lang": "",
            })
    return out


def fetch(source: str, exclude: list[str] = None):
    """回傳一個未在 exclude（近期用過的 url）裡的素材。"""
    exclude = set(exclude or [])
    items = fetch_github_trending() if source == "github" else fetch_tech_news()
    for it in items:
        if it["url"] not in exclude:
            return it
    return items[0] if items else None


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "github"
    items = fetch_github_trending() if src == "github" else fetch_tech_news()
    print(f"=== {src} 抓到 {len(items)} 筆 ===")
    for it in items[:8]:
        extra = f"stars={it.get('stars')}" if src == "github" else f"score={it.get('score')}"
        print(f"- {it['title']} {extra} [{it.get('lang','')}]")
        if it["desc"]:
            print(f"    {it['desc'][:90]}")
        print(f"    {it['url']}")
