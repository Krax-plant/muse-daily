#!/usr/bin/env python3
"""Dynamic validator for daily learning pack Markdown files."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SUBJECTS_FILE = DATA_DIR / "subjects.json"
PROGRESS_FILE = DATA_DIR / "state" / "progress.json"
OVERRIDES_FILE = DATA_DIR / "state" / "overrides.json"
START_DATE = dt.date(2026, 12, 20)

VALID_STATUSES = {"active", "paused", "archived"}
CN_NUMS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]

# Compatibility mapping for historical Day 1 reference Markdown generated before display rename
LEGACY_HEADINGS = {
    "英语文章": "english",
    "蓝桥杯 Python B 组 × 数据结构": "lanqiao",
    "考研数学 · 张宇课程": "math",
}

RAW_HTML_RE = re.compile(
    r"<\s*/?\s*[A-Za-z][A-Za-z0-9:-]*(?:\s+[^<>]*)?/?>",
    re.IGNORECASE,
)
UNSAFE_LINK_RE = re.compile(r"\]\(\s*(?:javascript|vbscript|data)\s*:", re.IGNORECASE)
PUBLIC_PATH_LEAK_RE = re.compile(r"已存档[：:]|(?<![A-Za-z0-9])[A-Za-z]:\\")
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
WORD_TOKEN_RE = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*")
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
DECLARED_COUNT_RE = re.compile(r"(\d+)\s*词")
BOLD_WORD_RE = re.compile(r"^\|\s*\d+\s*\|\s*\*\*([A-Za-z][A-Za-z\-']*)\*\*")
H2_RE = re.compile(r"^##[ \t]+([一二三四五六七八九十]+)、[ \t]*(.+?)[ \t]*$", re.MULTILINE)
H3_RE = re.compile(r"^###[ \t]+(.+?)[ \t]*$", re.MULTILINE)
H5_PLUS_RE = re.compile(r"^#{5,}\s+", re.MULTILINE)

IRREGULAR_FORMS: Dict[str, Set[str]] = {
    "be": {"am", "is", "are", "was", "were", "been", "being"},
    "have": {"has", "had", "having"},
    "do": {"does", "did", "done", "doing"},
    "go": {"goes", "went", "gone", "going"},
    "make": {"makes", "made", "making"},
    "run": {"runs", "ran", "running"},
    "write": {"writes", "wrote", "written", "writing"},
    "take": {"takes", "took", "taken", "taking"},
    "give": {"gives", "gave", "given", "giving"},
    "come": {"comes", "came", "coming"},
    "equip": {"equips", "equipped", "equipping"},
    "prefer": {"prefers", "preferred", "preferring"},
    "travel": {"travels", "traveled", "traveling", "travelled", "travelling"},
    "occur": {"occurs", "occurred", "occurring"},
    "refer": {"refers", "referred", "referring"},
    "analysis": {"analyses"},
    "criterion": {"criteria"},
    "phenomenon": {"phenomena"},
    "curriculum": {"curricula", "curriculums"},
    "index": {"indices", "indexes"},
    "matrix": {"matrices", "matrixes"},
}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def mask_code_fences(text: str) -> str:
    """Replace fenced code block contents with spaces while preserving line/offset indices."""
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


def strip_code_fences(text: str) -> str:
    return mask_code_fences(text)


def tokenize_english(text: str) -> List[str]:
    normalized = text.replace("\u2019", "'").replace("\u2018", "'")
    normalized = INLINE_CODE_RE.sub(" ", normalized)
    normalized = MD_LINK_RE.sub(r"\1", normalized)
    normalized = normalized.replace("**", "")
    return WORD_TOKEN_RE.findall(normalized)


def extract_section(text: str, heading_pattern: str) -> Optional[str]:
    masked = mask_code_fences(text)
    m = re.search(heading_pattern, masked, flags=re.MULTILINE)
    if not m:
        return None
    start = m.end()
    next_h = re.search(r"^#{2,3}\s+", masked[start:], flags=re.MULTILINE)
    end = start + next_h.start() if next_h else len(text)
    return text[start:end].strip()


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


def inflection_forms(word: str) -> Set[str]:
    w = word.lower().strip()
    forms = {w}
    if not w:
        return forms

    if w in IRREGULAR_FORMS:
        forms.update(IRREGULAR_FORMS[w])

    # Plural / 3rd-person singular
    forms.add(w + "s")
    if w.endswith(("s", "x", "z", "ch", "sh", "o")):
        forms.add(w + "es")
    if len(w) > 1 and w.endswith("y") and w[-2] not in "aeiou":
        forms.add(w[:-1] + "ies")
        forms.add(w[:-1] + "ied")
        forms.add(w[:-1] + "ier")
        forms.add(w[:-1] + "iest")
        return forms

    if w.endswith("e") and len(w) > 2:
        stem = w[:-1]
        forms.add(w + "d")
        forms.add(w + "r")
        forms.add(w + "st")
        forms.add(stem + "ing")
        forms.add(stem + "ed")
        forms.add(stem + "er")
        forms.add(stem + "est")
        return forms

    # CVC doubled final consonant (e.g. stop -> stopped/stopping, pin -> pinned/pinning)
    if len(w) >= 3 and w[-1] not in "aeiouwxy" and w[-2] in "aeiou" and w[-3] not in "aeiou":
        dbl = w + w[-1]
        forms.add(dbl + "ed")
        forms.add(dbl + "ing")
        forms.add(dbl + "er")
        forms.add(dbl + "est")
        return forms

    for suffix in ("ed", "ing", "er", "est"):
        forms.add(w + suffix)
    return forms


def load_word_pack(day_idx: int) -> Tuple[List[str], Path]:
    path = DATA_DIR / "words" / f"Day{day_idx:03d}.md"
    if not path.is_file():
        raise FileNotFoundError(f"Word pack not found: {path}")
    words: List[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = BOLD_WORD_RE.match(line.strip())
        if m:
            words.append(m.group(1))
    return words, path


def validate_registry(subjects_data: dict, errors: List[str]) -> List[dict]:
    subjects = subjects_data.get("subjects")
    if not isinstance(subjects, list) or not subjects:
        errors.append("subjects.json: 'subjects' must be a non-empty list")
        return []

    seen_ids: Set[str] = set()
    for s in subjects:
        sid = s.get("id")
        if not sid or not isinstance(sid, str):
            errors.append(f"subjects.json: invalid subject id: {sid!r}")
            continue
        if sid in seen_ids:
            errors.append(f"subjects.json: duplicate id '{sid}'")
        seen_ids.add(sid)

        if s.get("status") not in VALID_STATUSES:
            errors.append(f"subjects.json[{sid}]: invalid status {s.get('status')!r}")
        if not isinstance(s.get("order"), int):
            errors.append(f"subjects.json[{sid}]: order must be int")

        start_date = s.get("start_date")
        if start_date is not None:
            if not isinstance(start_date, str):
                errors.append(f"subjects.json[{sid}]: start_date must be YYYY-MM-DD string")
            else:
                try:
                    dt.date.fromisoformat(start_date)
                except ValueError:
                    errors.append(f"subjects.json[{sid}]: invalid start_date {start_date!r}")

        for field in ("template", "rules", "plan"):
            rel = s.get(field)
            if rel and not (ROOT / rel).is_file():
                errors.append(f"subjects.json[{sid}]: missing referenced file {rel}")

    return subjects


def subject_started(subj: dict, learning_date: str) -> bool:
    start_date = subj.get("start_date")
    return not start_date or str(start_date) <= learning_date


def validate_progress(progress: dict, errors: List[str]) -> int:
    next_day = progress.get("next_day")
    if not isinstance(next_day, int) or next_day < 1:
        errors.append(f"progress.json: next_day must be int >= 1, got {next_day!r}")
        next_day = 1

    paused_until = progress.get("paused_until")
    if paused_until is not None:
        try:
            dt.date.fromisoformat(str(paused_until))
        except ValueError:
            errors.append(f"progress.json: invalid paused_until date {paused_until!r}")

    if not isinstance(progress.get("cursors", {}), dict):
        errors.append("progress.json: cursors must be an object")

    return next_day


def validate_english(section_md: str, word_pack_idx: int, errors: List[str], notes: List[str]) -> None:
    article = extract_section(section_md, r"^###[ \t]+英文原文[ \t]*$")
    if not article:
        errors.append("english: missing '### 英文原文' section")
        return

    tokens = tokenize_english(article)
    actual_count = len(tokens)
    if not (400 <= actual_count <= 600):
        errors.append(f"english: word count {actual_count} out of required range [400, 600]")

    # Check declared word count in bold meta line (e.g., '· 451 词 ·')
    meta_match = re.search(r"^\*\*[^\n]*?(\d+)\s*词[^\n]*\*\*$", section_md, flags=re.MULTILINE)
    if meta_match:
        declared = int(meta_match.group(1))
        if declared != actual_count:
            errors.append(f"english: declared word count {declared} != actual {actual_count}")
    else:
        errors.append("english: missing declared word count ('X 词') in section header meta line")

    # Word coverage check (strip possessive 's when matching base nouns)
    try:
        target_words, pack_path = load_word_pack(word_pack_idx)
    except FileNotFoundError as exc:
        errors.append(f"english: {exc}")
        return

    token_set: Set[str] = set()
    for t in tokens:
        low = t.lower()
        token_set.add(low)
        if low.endswith("'s") and len(low) > 2:
            token_set.add(low[:-2])
    missed: List[str] = []
    for w in target_words:
        candidates = inflection_forms(w)
        if not (candidates & token_set):
            missed.append(w)

    if missed:
        errors.append(
            f"english: target word coverage {len(target_words) - len(missed)}/{len(target_words)} "
            f"(pack {pack_path.name}); missed: {', '.join(missed)}"
        )
    else:
        notes.append(f"英语 {actual_count} 词（400–600）/词覆盖 {len(target_words)}/{len(target_words)}")

    vocab_section = extract_section(section_md, r"^###\s+词汇注释.*$")
    if not vocab_section:
        errors.append("english: missing '### 词汇注释' section")
        return
    table_rows: List[List[str]] = []
    for line in vocab_section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = split_table_row(stripped)
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c != ""):
            continue
        table_rows.append(cells)
    if len(table_rows) < 1:
        errors.append("english: missing vocab table header or rows")
        return

    data_rows = table_rows[1:]
    expected_words = [w.lower() for w in target_words]
    if len(data_rows) != len(expected_words):
        errors.append(
            f"english: vocab table has {len(data_rows)} row(s), expected {len(expected_words)}"
        )
    listed_words: List[str] = []
    for idx, row in enumerate(data_rows, start=1):
        if len(row) < 5:
            errors.append(f"english: vocab table row {idx} has {len(row)} column(s), expected 5")
            continue
        word_cell = row[1].replace("**", "").strip().lower()
        if not word_cell:
            errors.append(f"english: vocab table row {idx} has empty word cell")
            continue
        listed_words.append(word_cell)
    expected_set = set(expected_words)
    listed_set = set(listed_words)
    if listed_set != expected_set:
        missing = sorted(expected_set - listed_set)
        extra = sorted(listed_set - expected_set)
        detail = []
        if missing:
            detail.append(f"missing: {', '.join(missing)}")
        if extra:
            detail.append(f"unexpected: {', '.join(extra)}")
        errors.append(
            f"english: vocab table word coverage {len(expected_set & listed_set)}/{len(expected_set)}"
            + ("; " + "; ".join(detail) if detail else "")
        )
    elif len(listed_words) != len(listed_set):
        errors.append(
            f"english: vocab table has duplicate word rows (rows={len(listed_words)}, unique={len(listed_set)})"
        )


def validate_lanqiao(day_idx: int, plan_rel: Optional[str], errors: List[str], notes: List[str]) -> None:
    if not plan_rel:
        return
    plan = load_json(ROOT / plan_rel)
    days = plan.get("days", {})
    if len(days) != 56:
        errors.append(f"lanqiao: expected 56 days in plan, got {len(days)}")
    entry = days.get(str(day_idx))
    if not entry:
        errors.append(f"lanqiao: missing day '{day_idx}' in {plan_rel}")
    else:
        is_test = bool(entry.get("is_test", False))
        notes.append(f"编程 day={day_idx} is_test={str(is_test).lower()}")


def validate_math(learning_date: str, plan_rel: Optional[str], errors: List[str], notes: List[str]) -> None:
    if not plan_rel:
        return
    plan = load_json(ROOT / plan_rel)
    if learning_date not in plan:
        errors.append(f"math: missing learning_date '{learning_date}' in {plan_rel}")
    else:
        notes.append(f"数学 {learning_date} 已命中")


def validate(
    date_str: str,
    md_path: Path,
    day_override: Optional[int] = None,
    allow_legacy_headings: bool = False,
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    notes: List[str] = []

    if not md_path.is_file():
        return [f"markdown file not found: {md_path}"], notes

    try:
        subjects_data = load_json(SUBJECTS_FILE)
    except Exception as exc:
        return [f"subjects.json 无法解析: {exc}"], notes

    try:
        progress = load_json(PROGRESS_FILE)
    except Exception as exc:
        return [f"progress.json 无法解析: {exc}"], notes

    overrides = {}
    if OVERRIDES_FILE.is_file():
        try:
            overrides = load_json(OVERRIDES_FILE)
        except Exception as exc:
            errors.append(f"overrides.json 无法解析: {exc}")

    subjects = validate_registry(subjects_data, errors)
    next_day = validate_progress(progress, errors)
    cursors = progress.get("cursors", {})

    raw_md = md_path.read_text(encoding="utf-8")
    no_code_md = strip_code_fences(raw_md)

    # Day number: explicit --day wins; otherwise prefer the archive's own H1 title (Day N),
    # because progress.json is updated to next_day = N+1 in the same commit that publishes Day N.
    title_day_match = re.search(r"Day\s+(\d+)", raw_md.splitlines()[0]) if raw_md.splitlines() else None
    if day_override is not None:
        n_day = day_override
    elif title_day_match:
        n_day = int(title_day_match.group(1))
    else:
        n_day = next_day
    learning_date = (START_DATE + dt.timedelta(days=n_day - 1)).isoformat()
    # progress.json 已推进（next_day = N+1）时，cursors 是发布后的值；校验已发布存档需回退到生成时游标。
    state_advanced = next_day > n_day

    # Disallowed syntax checks (scanned outside fenced code blocks)
    html_hits = RAW_HTML_RE.findall(no_code_md)
    if html_hits:
        sample = ", ".join(html_hits[:5])
        errors.append(f"markdown: raw HTML tag(s) forbidden outside code fences: {sample}")
    if UNSAFE_LINK_RE.search(no_code_md):
        errors.append("markdown: unsafe link protocol (javascript:/vbscript:/data:) is forbidden")
    if PUBLIC_PATH_LEAK_RE.search(no_code_md):
        errors.append("markdown: local absolute path or archive footer is forbidden in public markdown")
    if "$$" in no_code_md:
        errors.append("markdown: LaTeX block '$$' is forbidden")
    if H5_PLUS_RE.search(no_code_md):
        errors.append("markdown: headings of level 5+ are forbidden")

    # Title line check
    first_line = raw_md.splitlines()[0].strip() if raw_md.splitlines() else ""
    if not first_line.startswith("# "):
        errors.append("markdown: first line must be an H1 title")

    # Active started subjects ordered by (order, id), minus overrides[learning_date][id].action == "skip"
    day_ov = overrides.get(learning_date, {}) if isinstance(overrides, dict) else {}
    active_subjects = sorted(
        [
            s
            for s in subjects
            if s.get("status") == "active" and subject_started(s, learning_date)
        ],
        key=lambda s: (s.get("order", 999), s.get("id", "")),
    )
    expected_subjects = [
        s for s in active_subjects if day_ov.get(s.get("id"), {}).get("action") != "skip"
    ]

    matches = list(H2_RE.finditer(no_code_md))
    if len(matches) != len(expected_subjects):
        errors.append(
            f"headings: expected {len(expected_subjects)} H2 section(s), found {len(matches)}"
        )

    for idx, (m, subj) in enumerate(zip(matches, expected_subjects)):
        num_str, heading_text = m.group(1), m.group(2)
        expected_num = CN_NUMS[idx] if idx < len(CN_NUMS) else str(idx + 1)
        if num_str != expected_num:
            errors.append(f"headings: section {idx + 1} numbering '{num_str}' != '{expected_num}'")

        sid = subj.get("id")
        expected_heading = subj.get("heading", "")
        if heading_text != expected_heading:
            legacy_sid = LEGACY_HEADINGS.get(heading_text)
            if not (allow_legacy_headings and legacy_sid == sid):
                errors.append(
                    f"headings: section {idx + 1} title '{heading_text}' != '{expected_heading}'"
                )

        # Slice body for this H2 section
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_md)
        body = raw_md[start:end]

        c = int(cursors.get(sid, 0))
        if state_advanced and c > 0:
            c -= 1
        cycle = int(subj.get("cycle_days") or 0)
        unit_idx = (c % cycle) + 1 if cycle > 0 else c + 1
        ov = day_ov.get(sid, {})
        if ov.get("action") == "replace" and isinstance(ov.get("data"), dict) and "idx" in ov["data"]:
            unit_idx = int(ov["data"]["idx"])

        kind = subj.get("kind")
        if kind == "english_words":
            validate_english(body, unit_idx, errors, notes)
        elif kind == "lanqiao":
            validate_lanqiao(unit_idx, subj.get("plan"), errors, notes)
        elif kind == "math_schedule":
            validate_math(learning_date, subj.get("plan"), errors, notes)
        else:
            notes.append(f"{subj.get('name', sid)} 第 {unit_idx} 讲 已校验结构")

    return errors, notes


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate daily learning pack Markdown.")
    parser.add_argument("date", help="Date string YYYY-MM-DD")
    parser.add_argument("--md", help="Explicit Markdown file path")
    parser.add_argument("--day", type=int, help="Override Day N (default: progress.json next_day)")
    parser.add_argument(
        "--allow-legacy-headings",
        action="store_true",
        help="Allow legacy Day 1 headings (英语文章 / 蓝桥杯... / 考研数学...)",
    )
    args = parser.parse_args()

    md_path = Path(args.md) if args.md else (ROOT / "site" / "archive" / f"{args.date}.md")
    errors, notes = validate(args.date, md_path, args.day, args.allow_legacy_headings)

    if notes:
        print("校验：" + " ｜ ".join(notes))
    if errors:
        print("FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"VALIDATE_OK ({args.date}, {md_path.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
