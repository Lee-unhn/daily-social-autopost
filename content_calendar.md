# Daily content rotation calendar · 每日內容輪替日曆（curation-first）

> Goal · 目的：post daily but **rotate the narrative intent** so the algorithm keeps reaching new (non-follower) audiences; source from **external trending topics** (GitHub trending / Hacker News); a curator stance, not self-promotion.
> Write a different version per platform (don't cross-post the same text).
> Narrative formulas (F-series) are adapted from the open-source **social-post skill by Hao (github.com/Hao0321)**.

## 週意圖輪盤（對齊 prep INTENTS）

| 日 | 意圖 | 公式 | 素材來源 | CTA? | 圖風 |
|---|---|---|---|---|---|
| 一 | 工具開箱 | Mode B/F-TOOL | GitHub trending | ❌ | 開發者桌面 |
| 二 | 上手實測 | F3 | GitHub trending | ❌ | debug 氛圍 |
| 三 | 本週爆紅專案 | F6b | GitHub trending | ❌ | 興奮指螢幕 |
| 四 | 科技新聞 POV | F7 | Hacker News | ❌ | 科技未來感 |
| 五 | 趨勢反思 | Mode C/F22 | Hacker News | ❌ | 反思特寫 |
| 六 | 值得追的幾個專案 | F26 | GitHub trending | ✅ | 多 app 拼貼 |
| 日 | 本週科技回顧 | F25 | Hacker News | ❌ | 城市夜景 |

## 素材來源（`fetch_topic.py`）
- **GitHub trending**：官方 Search API，近 14 天 star 最多（`created:>date stars:>50`），免金鑰
- **科技新聞**：Hacker News top stories 篩 AI/科技關鍵字，免金鑰
- 去重：記最近 10 筆 url（`_rotation_state.json`），不重複抓同一題

## 文案產生
- prep **不寫文案**，只備「素材 + 圖」存草稿 + email
- **發文時 Claude** 讀草稿素材 → 用個人頁 voice 寫 FB/IG/Threads 各一版（品質最高、看得到當天的圖）

## Account safety · 帳號安全
- Curating external topics keeps self-promotion and spam-risk low.
- Use comment-CTAs sparingly (at most a couple times a week).
- Vary the intent daily so the account isn't classified as a single-note creator.
