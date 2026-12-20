#!/usr/bin/env python3
"""Parse daily learning pack Markdown into structured JSON for the SPA frontend."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SUBJECTS_FILE = DATA_DIR / "subjects.json"
PROGRESS_FILE = DATA_DIR / "state" / "progress.json"
START_DATE = dt.date(2026, 12, 20)

LEGACY_HEADINGS = {
    "英语文章": "english",
    "蓝桥杯 Python B 组 × 数据结构": "lanqiao",
    "考研数学 · 张宇课程": "math",
}

H2_RE = re.compile(r"^##[ \t]+([一二三四五六七八九十]+)、[ \t]*(.+?)[ \t]*$", re.MULTILINE)
H3_RE = re.compile(r"^###[ \t]+(.+?)[ \t]*$", re.MULTILINE)
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})([A-Za-z0-9_+-]*)\s*$")
WORD_TOKEN_RE = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*")
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
CHECKBOX_RE = re.compile(r"^\s*[-*]\s*\[([ xX])\]\s*(.+?)\s*$")
BULLET_RE = re.compile(r"^\s*[-*]\s+(.+?)\s*$")
NUM_ITEM_RE = re.compile(r"^\s*\d+\.\s+(.+?)\s*$")
COMMENTED_CODE_RE = re.compile(
    r"^(?:def|class|if|elif|else|for|while|try|except|finally|with|return|yield|import|from|pass|break|continue|raise|assert|print|lambda)\b"
    r"|^[A-Za-z_][A-Za-z0-9_\.]*(?:\s*\[[^\]]*\])?\s*(?:=(?!=)|[+\-*/%]=|//=|\*\*=|==|!=|<=|>=|<|>)"
)


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def mask_code_fences(text: str) -> str:
    """Replace fenced code block lines with spaces while preserving offsets."""
    out: List[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        eol = line[len(stripped):]
        if not in_fence:
            m = FENCE_OPEN_RE.match(stripped)
            if m:
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                out.append(" " * len(stripped) + eol)
                continue
            out.append(line)
        else:
            if re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped):
                in_fence = False
            out.append(" " * len(stripped) + eol)
    return "".join(out)


def extract_first_code_block(text: str) -> Optional[Tuple[str, str, str]]:
    """Return (lang, code, trailing_text) for the first fenced code block (supports CRLF, ~~~, variable fences)."""
    lines = text.splitlines(keepends=True)
    in_fence = False
    fence_char = ""
    fence_len = 0
    lang = "python"
    code_lines: List[str] = []
    for i, line in enumerate(lines):
        stripped = line.rstrip("\r\n")
        if not in_fence:
            m = FENCE_OPEN_RE.match(stripped)
            if m:
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                lang = m.group(2) or "python"
        else:
            if re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped):
                trailing = "".join(lines[i + 1 :]).strip()
                return lang, "".join(code_lines).rstrip(), trailing
            code_lines.append(line)
    return None


def split_subsections(body: str) -> Tuple[str, List[Tuple[str, str]]]:
    masked = mask_code_fences(body)
    matches = list(H3_RE.finditer(masked))
    if not matches:
        return body.strip(), []
    preamble = body[: matches[0].start()].strip()
    subs: List[Tuple[str, str]] = []
    for idx, m in enumerate(matches):
        title = m.group(1).strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        subs.append((title, body[start:end].strip()))
    return preamble, subs


def split_table_row(line: str) -> List[str]:
    """Split a Markdown table row honoring backslash escapes and inline code spans."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    cells: List[str] = []
    buf: List[str] = []
    in_code = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|" and not in_code:
            buf.append("|")
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
            i += 1
            continue
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def parse_markdown_table(text: str) -> List[List[str]]:
    rows: List[List[str]] = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = split_table_row(s)
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def tokenize_english(text: str) -> List[str]:
    normalized = text.replace("\u2019", "'").replace("\u2018", "'")
    normalized = INLINE_CODE_RE.sub(" ", normalized)
    normalized = MD_LINK_RE.sub(r"\1", normalized)
    normalized = normalized.replace("**", "")
    return WORD_TOKEN_RE.findall(normalized)


def strip_bold(text: str) -> str:
    return text.replace("**", "").strip()


def sanitize_display(text: str) -> str:
    return text.replace("考研词", "核心词").replace("考研数学", "数学").replace("考研", "")


def parse_english(preamble: str, subs: List[Tuple[str, str]]) -> dict:
    meta_line = sanitize_display(strip_bold(preamble.splitlines()[0])) if preamble.splitlines() else ""
    topic_match = re.search(r"话题[：:]\s*([^·]+)", meta_line)
    topic = topic_match.group(1).strip() if topic_match else ""

    article_paragraphs: List[str] = []
    vocab: List[dict] = []
    translations: List[str] = []
    joke_or_proverb: Optional[str] = None
    phrases: List[str] = []
    quiz_prompt = ""
    quiz_questions: List[str] = []
    quiz_answer_line = ""
    quiz_explanations: List[str] = []
    review: List[str] = []
    extra_sections: List[dict] = []

    for title, content in subs:
        if title.startswith("英文原文"):
            article_paragraphs = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
        elif title.startswith("词汇注释"):
            rows = parse_markdown_table(content)
            for row in rows[1:] if len(rows) > 1 else []:
                if len(row) >= 5:
                    vocab.append(
                        {
                            "group": row[0],
                            "word": strip_bold(row[1]),
                            "phonetic": row[2],
                            "meaning": row[3],
                            "collocation": row[4],
                        }
                    )
        elif title.startswith("参考译文") or title == "答案":
            translations = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
        elif "笑话" in title or "俗语" in title:
            joke_or_proverb = content
        elif "短语" in title:
            phrases = [m.group(1) for line in content.splitlines() if (m := BULLET_RE.match(line))]
        elif title.startswith("语境小测") or "配套题" in title:
            ans_split = re.split(r"\*\*答案\*\*[：:]\s*", content, maxsplit=1)
            q_part = ans_split[0].strip()
            q_lines = [l.strip() for l in q_part.splitlines() if l.strip()]
            for line in q_lines:
                m = NUM_ITEM_RE.match(line)
                if m:
                    quiz_questions.append(m.group(1))
                elif not quiz_prompt:
                    quiz_prompt = line
            if len(ans_split) > 1:
                rest = ans_split[1].strip()
                exp_split = re.split(r"\*\*详解\*\*[：:]\s*", rest, maxsplit=1)
                quiz_answer_line = exp_split[0].strip()
                if len(exp_split) > 1:
                    quiz_explanations = [
                        m.group(1) for line in exp_split[1].splitlines() if (m := NUM_ITEM_RE.match(line))
                    ]
        elif title.startswith("今日复盘"):
            review = [m.group(1) for line in content.splitlines() if (m := BULLET_RE.match(line))]
        else:
            extra_sections.append({"title": sanitize_display(title), "content": content})

    word_count = len(tokenize_english("\n\n".join(article_paragraphs)))
    warnings: List[str] = []
    if not article_paragraphs:
        warnings.append("english: missing '### 英文原文'")
    if not vocab:
        warnings.append("english: missing or empty '### 词汇注释'")

    return {
        "meta_line": meta_line,
        "topic": topic,
        "word_count": word_count,
        "article_paragraphs": article_paragraphs,
        "vocab": vocab,
        "extras": {
            "joke_or_proverb": joke_or_proverb,
            "phrases": phrases,
        },
        "quiz": {
            "prompt": quiz_prompt,
            "questions": quiz_questions,
        },
        "answers": {
            "translations": translations,
            "quiz_answer_line": quiz_answer_line,
            "quiz_explanations": quiz_explanations,
        },
        "review": review,
        "extra_sections": extra_sections,
        "warnings": warnings,
    }


def extract_code_steps(code: str) -> List[str]:
    """Collect standalone comment steps, skipping blocks of commented-out code."""
    steps: List[str] = []
    lines = code.splitlines()
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped.startswith("#"):
            i += 1
            continue
        block: List[str] = []
        while i < len(lines) and lines[i].strip().startswith("#"):
            block.append(lines[i].strip().lstrip("#").strip())
            i += 1
        contents = [c for c in block if c]
        if any(COMMENTED_CODE_RE.match(c) for c in contents):
            continue
        steps.extend(contents)
    return steps


def parse_lanqiao(preamble: str, subs: List[Tuple[str, str]]) -> dict:
    meta_line = ""
    overview: List[dict] = []
    for line in preamble.splitlines():
        s = line.strip()
        if not s:
            continue
        if not meta_line and s.startswith("**") and s.endswith("**"):
            meta_line = strip_bold(s)
            continue
        kv = re.match(r"^\*\*([^*]+)\*\*[：:]\s*(.+)$", s)
        if kv:
            overview.append({"label": kv.group(1).strip(), "text": kv.group(2).strip()})
        else:
            overview.append({"label": "说明", "text": s})

    problem_md = ""
    concept_questions: List[str] = []
    approach: List[str] = []
    code_lang = "python"
    code = ""
    complexity = ""
    pitfalls: List[str] = []
    tasks: List[str] = []
    extra_sections: List[dict] = []

    for title, content in subs:
        if title.startswith("今日一题") or title == "编程题":
            problem_md = content
        elif "概念" in title:
            concept_questions = [
                m.group(1)
                for line in content.splitlines()
                if (m := NUM_ITEM_RE.match(line) or BULLET_RE.match(line))
            ]
        elif title == "思路":
            approach = [m.group(1) for line in content.splitlines() if (m := BULLET_RE.match(line))]
        elif "参考代码" in title:
            parsed_cb = extract_first_code_block(content)
            if parsed_cb:
                code_lang, code, complexity = parsed_cb
            else:
                code = content
        elif "易错点" in title:
            pitfalls = [m.group(1) for line in content.splitlines() if (m := BULLET_RE.match(line))]
        elif "今日任务" in title:
            tasks = [m.group(1) for line in content.splitlines() if (m := BULLET_RE.match(line))]
        else:
            extra_sections.append({"title": title, "content": content})

    # Official knowledge view pulls from 408/pyB overview + approach
    official_knowledge = [item for item in overview if any(k in item["label"] for k in ("408", "考点", "考法"))]

    return {
        "meta_line": meta_line,
        "overview": overview,
        "problem_md": problem_md,
        "concept_questions": concept_questions,
        "official_knowledge": {
            "items": official_knowledge,
            "approach": approach,
        },
        "answers": {
            "code_lang": code_lang,
            "code": code,
            "steps": extract_code_steps(code),
            "complexity": complexity,
            "pitfalls": pitfalls,
        },
        "tasks": tasks,
        "extra_sections": extra_sections,
    }


def parse_math(preamble: str, subs: List[Tuple[str, str]]) -> dict:
    meta_line = ""
    fields: List[dict] = []
    video_min = ""
    suggest_min = ""
    course_title = ""

    for line in preamble.splitlines():
        s = line.strip()
        if not s:
            continue
        if not meta_line and s.startswith("**") and s.endswith("**"):
            meta_line = strip_bold(s)
            continue
        if "预计视频" in s:
            vm = re.search(r"预计视频\*\*[：:]\s*([^｜|]+)", s)
            sm = re.search(r"建议总时长\*\*[：:]\s*([^｜|]+)", s)
            if vm:
                video_min = vm.group(1).strip()
            if sm:
                suggest_min = sm.group(1).strip()
        kv = re.match(r"^\*\*([^*]+)\*\*[：:]\s*(.+)$", s)
        if kv:
            label, val = kv.group(1).strip(), sanitize_display(kv.group(2).strip())
            if label == "今日课程":
                course_title = val
            fields.append({"label": label, "text": val})

    key_points: List[str] = []
    tasks: List[str] = []
    examples: List[str] = []
    checklist: List[dict] = []
    extra_sections: List[dict] = []

    for title, content in subs:
        if "抓重点" in title or "知识点" in title:
            key_points = [m.group(1) for line in content.splitlines() if (m := BULLET_RE.match(line))]
        elif "今日任务" in title:
            tasks = [
                m.group(1)
                for line in content.splitlines()
                if (m := NUM_ITEM_RE.match(line) or BULLET_RE.match(line))
            ]
        elif "例题" in title or "自测" in title:
            examples = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
        elif "打卡" in title:
            for line in content.splitlines():
                cm = CHECKBOX_RE.match(line)
                if cm:
                    checklist.append({"done": cm.group(1).lower() == "x", "text": cm.group(2)})
        else:
            extra_sections.append({"title": sanitize_display(title), "content": content})

    return {
        "meta_line": meta_line,
        "course_title": course_title,
        "video_min": video_min,
        "suggest_min": suggest_min,
        "fields": fields,
        "key_points": key_points,
        "tasks": tasks,
        "examples": examples,
        "checklist": checklist,
        "extra_sections": extra_sections,
    }


def parse_custom(preamble: str, subs: List[Tuple[str, str]]) -> dict:
    return {
        "preamble": preamble,
        "subsections": [{"title": sanitize_display(t), "content": c} for t, c in subs],
    }


def parse_day(date_str: str, md_path: Path, day_override: Optional[int] = None) -> dict:
    subjects_data = load_json(SUBJECTS_FILE)
    progress = load_json(PROGRESS_FILE)
    registry: Dict[str, dict] = {s["id"]: s for s in subjects_data.get("subjects", [])}
    heading_to_id: Dict[str, str] = {}
    for s in subjects_data.get("subjects", []):
        heading_to_id[s.get("heading", "")] = s["id"]
        heading_to_id[s.get("name", "")] = s["id"]
    for leg_title, sid in LEGACY_HEADINGS.items():
        heading_to_id.setdefault(leg_title, sid)

    raw_md = md_path.read_text(encoding="utf-8")
    # Strip trailing archive footer line after final horizontal rule
    raw_md = re.sub(r"\n---\s*\n\s*已存档[：:].*$", "", raw_md, flags=re.DOTALL).strip()

    lines = raw_md.splitlines()
    title_line = lines[0].lstrip("# ").strip() if lines else date_str
    day_match = re.search(r"Day\s+(\d+)", title_line)
    n_day = day_override if day_override is not None else (int(day_match.group(1)) if day_match else int(progress.get("next_day", 1)))
    learning_date = (START_DATE + dt.timedelta(days=n_day - 1)).isoformat()

    intro = ""
    for line in lines[1:6]:
        if line.strip().startswith(">"):
            intro = sanitize_display(line.strip().lstrip(">").strip())
            break

    masked_md = mask_code_fences(raw_md)
    matches = list(H2_RE.finditer(masked_md))
    parsed_subjects: List[dict] = []

    for idx, m in enumerate(matches):
        heading_raw = m.group(2).strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_md)
        body = raw_md[start:end].strip()
        preamble, subs = split_subsections(body)

        sid = heading_to_id.get(heading_raw, f"custom_{idx + 1}")
        meta = registry.get(sid, {})
        kind = meta.get("kind", "custom")
        display_name = meta.get("name") or sanitize_display(heading_raw)

        # Subjects that have not reached their start_date are not shown yet.
        if meta.get("start_date") and str(meta["start_date"]) > learning_date:
            continue

        if kind == "english_words":
            payload = parse_english(preamble, subs)
        elif kind == "lanqiao":
            payload = parse_lanqiao(preamble, subs)
        elif kind == "math_schedule":
            payload = parse_math(preamble, subs)
        else:
            payload = parse_custom(preamble, subs)

        parsed_subjects.append(
            {
                "id": sid,
                "name": display_name,
                "kind": kind,
                "intro": meta.get("intro", ""),
                "order": meta.get("order", idx + 1),
                "data": payload,
            }
        )

    return {
        "date": date_str,
        "title": title_line,
        "day": n_day,
        "learning_date": learning_date,
        "paused_until": progress.get("paused_until"),
        "intro": intro,
        "subjects": parsed_subjects,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Parse daily Markdown into JSON.")
    parser.add_argument("date", help="Date string YYYY-MM-DD")
    parser.add_argument("--md", help="Explicit Markdown input path")
    parser.add_argument("--out", help="Explicit JSON output path")
    parser.add_argument("--day", type=int, help="Override Day N")
    args = parser.parse_args()

    md_path = Path(args.md) if args.md else (ROOT / "site" / "archive" / f"{args.date}.md")
    out_path = Path(args.out) if args.out else (ROOT / "site" / "data" / f"{args.date}.json")
    if not md_path.is_file():
        raise SystemExit(f"Input markdown not found: {md_path}")

    result = parse_day(args.date, md_path, args.day)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PARSE_OK: {out_path} ({len(result['subjects'])} subjects)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
