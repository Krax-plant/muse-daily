#!/usr/bin/env python3
"""Build interactive static site (index.html, archive/index.html, data/*.json)."""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import List
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"
SITE_DIR = ROOT / "site"
ARCHIVE_DIR = SITE_DIR / "archive"
DATA_OUT_DIR = SITE_DIR / "data"

sys.path.insert(0, str(TOOLS_DIR))
import parse_day_json  # noqa: E402


def safe_inline_json(obj: dict) -> str:
    """Serialize JSON safely for embedding in an inline <script> or a JS file."""
    raw = json.dumps(obj, ensure_ascii=False)
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_index_html(initial_day: dict) -> str:
    title = html.escape(f"每日学习三件套 · {initial_day['date']}", quote=True)
    payload = safe_inline_json(initial_day)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <link rel="icon" type="image/x-icon" href="favicon.ico" sizes="32x32" />
  <link rel="stylesheet" href="assets/style.css" />
</head>
<body>
  <div class="app-shell">
    <header id="topbar" class="topbar"></header>
    <div class="layout-grid">
      <main id="main-content" class="main-card"></main>
      <aside id="sidebar" class="sidebar"></aside>
    </div>
  </div>
  <script>window.__INITIAL_DAY__ = {payload};</script>
  <script>if (location.protocol === "file:") document.write('<script src="data/days.js"><\\/script>');</script>
  <script src="assets/app.js"></script>
</body>
</html>
"""


def render_archive_html(days: List[dict]) -> str:
    items_html = []
    for d in reversed(days):
        date_raw = str(d.get("date", ""))
        date_text = html.escape(date_raw, quote=True)
        date_query = html.escape(quote(date_raw, safe=""), quote=True)
        day_text = html.escape(str(d.get("day", "")), quote=True)
        subject_names = [str(s.get("name", "")) for s in d.get("subjects", []) or []]
        subjects = html.escape(" / ".join(subject_names), quote=True)
        items_html.append(
            f'<li class="archive-item">'
            f'<div><strong>{date_text}</strong> · Day {day_text} '
            f'<span class="archive-subjects">（{subjects}）</span></div>'
            f'<a href="../index.html?date={date_query}">打开学习页 →</a>'
            f"</li>"
        )
    body = "\n".join(items_html) if items_html else '<li class="empty-hint">暂无历史归档</li>'
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>历史归档 · 每日学习三件套</title>
  <link rel="icon" type="image/x-icon" href="../favicon.ico" sizes="32x32" />
  <link rel="stylesheet" href="../assets/style.css" />
</head>
<body>
  <div class="app-shell">
    <header class="topbar">
      <div class="archive-topbar">
        <h1 class="archive-title">📜 历史归档 · 每日学习三件套</h1>
        <a class="archive-back" href="../index.html">← 返回今日学习页</a>
      </div>
    </header>
    <main class="main-card">
      <ul class="archive-list">
        {body}
      </ul>
    </main>
  </div>
</body>
</html>
"""


def build() -> int:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    DATA_OUT_DIR.mkdir(parents=True, exist_ok=True)

    md_files = sorted(ARCHIVE_DIR.glob("????-??-??.md"))
    if not md_files:
        print("BUILD_ERROR: No archive markdown files found in site/archive/", file=sys.stderr)
        return 1

    days: List[dict] = []
    for md_path in md_files:
        date_str = md_path.stem
        parsed = parse_day_json.parse_day(date_str, md_path)
        out_json = DATA_OUT_DIR / f"{date_str}.json"
        out_json.write_text(json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        days.append(parsed)

    latest = days[-1]
    manifest = {
        "latest": latest["date"],
        "dates": [d["date"] for d in days],
        "count": len(days),
    }
    (DATA_OUT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    days_map = {d["date"]: d for d in days}
    (DATA_OUT_DIR / "days.js").write_text(
        "window.__MUSE_DAYS__ = " + safe_inline_json(days_map) + ";\n",
        encoding="utf-8",
    )

    (SITE_DIR / "index.html").write_text(render_index_html(latest), encoding="utf-8")
    (ARCHIVE_DIR / "index.html").write_text(render_archive_html(days), encoding="utf-8")
    print(f"BUILD_OK: {len(days)} day(s), latest={latest['date']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
