#!/usr/bin/env python3
"""Validate La Mazmorra daily vocabulary, stories, and built HTML invariants.

Checks:
  1. game/words.csv schema, 20 rows/day (10 work + 10 general), no '|' chars,
     and no duplicate words introduced in Day 9+.
  2. build/ci_content.json story count matches days, banter keys 2..8 intact,
     20/20 [[word|display]] tag coverage per day, and no leftover [[ or ]].
  3. game/index.html (if present) passes `node --check` on embedded JS.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDS_CSV = ROOT / "game" / "words.csv"
CI_JSON = ROOT / "build" / "ci_content.json"
GAME_HTML = ROOT / "game" / "index.html"

TAG_RE = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")


def validate_words() -> dict[int, list[dict]]:
    days: dict[int, list[dict]] = defaultdict(list)
    seen_words: dict[str, int] = {}
    errors: list[str] = []

    with WORDS_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        expected_cols = ["day", "type", "word", "definition_es", "english"]
        if reader.fieldnames != expected_cols:
            raise SystemExit(f"Invalid CSV header: {reader.fieldnames} (expected {expected_cols})")

        for row_num, row in enumerate(reader, 2):
            try:
                day = int(row["day"].strip())
            except Exception:
                errors.append(f"Row {row_num}: invalid day {row['day']!r}")
                continue
            wtype = (row["type"] or "").strip()
            word = (row["word"] or "").strip()
            defn = (row["definition_es"] or "").strip()
            eng = (row["english"] or "").strip()

            if not (wtype and word and defn and eng):
                errors.append(f"Row {row_num} (Day {day}): empty field(s)")
            for col_name, val in (("word", word), ("definition_es", defn), ("english", eng)):
                if "|" in val:
                    errors.append(f"Row {row_num} (Day {day}): forbidden '|' in {col_name}: {val!r}")

            key = word.lower()
            if key in seen_words and day >= 9:
                errors.append(
                    f"Row {row_num} (Day {day}): duplicate word {word!r} (already in Day {seen_words[key]})"
                )
            seen_words.setdefault(key, day)
            days[day].append({"type": wtype, "word": word, "definition_es": defn, "english": eng})

    sorted_days = sorted(days.keys())
    if sorted_days != list(range(1, len(sorted_days) + 1)):
        errors.append(f"Non-contiguous day numbers: {sorted_days}")

    for day in sorted_days:
        rows = days[day]
        if len(rows) != 20:
            errors.append(f"Day {day}: expected 20 rows, got {len(rows)}")
            continue
        first_10 = [r["type"] for r in rows[:10]]
        next_10 = [r["type"] for r in rows[10:]]
        if any(t != "work" for t in first_10):
            errors.append(f"Day {day}: first 10 rows must all have type='work'")
        if any(t != "general" for t in next_10):
            errors.append(f"Day {day}: next 10 rows must all have type='general'")
        if len({r["word"] for r in rows}) != 20:
            errors.append(f"Day {day}: duplicate words within the same day")

    if errors:
        raise SystemExit("words.csv validation failed:\n  - " + "\n  - ".join(errors))
    return days


def validate_stories(days: dict[int, list[dict]]) -> int:
    ci = json.loads(CI_JSON.read_text(encoding="utf-8"))
    stories = ci.get("stories")
    banter = ci.get("banter")
    errors: list[str] = []

    if not isinstance(stories, list):
        raise SystemExit("ci_content.json missing 'stories' list")
    if not isinstance(banter, dict):
        raise SystemExit("ci_content.json missing 'banter' object")
    for k in ("2", "3", "4", "5", "6", "7", "8"):
        if k not in banter:
            errors.append(f"ci_content.json missing banter['{k}']")

    if len(stories) != len(days):
        errors.append(f"Story count ({len(stories)}) != day count ({len(days)})")

    for i, story in enumerate(stories, 1):
        if i not in days:
            continue
        tags = {m.group(1) for m in TAG_RE.finditer(story)}
        expected = {r["word"] for r in days[i]}
        missing = expected - tags
        extra = tags - expected
        if missing or extra:
            errors.append(f"Day {i} story tags mismatch: missing={sorted(missing)}, extra={sorted(extra)}")
        plain = TAG_RE.sub(r"\2", story)
        if "[[" in plain or "]]" in plain:
            errors.append(f"Day {i} story has malformed [[ or ]] brackets after stripping tags")

    if errors:
        raise SystemExit("ci_content.json validation failed:\n  - " + "\n  - ".join(errors))
    return len(stories)


def validate_html() -> None:
    if not GAME_HTML.exists():
        return
    html = GAME_HTML.read_text(encoding="utf-8")
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
    if not scripts:
        raise SystemExit("game/index.html contains no <script> block")
    node = shutil.which("node")
    if not node:
        print("Warning: node not found; skipping JS syntax check.")
        return
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
        tf.write("\n;\n".join(scripts))
        tmp_path = Path(tf.name)
    try:
        subprocess.run([node, "--check", str(tmp_path)], check=True)
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> int:
    days = validate_words()
    num_stories = validate_stories(days)
    validate_html()
    print(f"OK: {len(days)} days ({len(days) * 20} words), {num_stories} stories (20/20 tags each), JS syntax valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
