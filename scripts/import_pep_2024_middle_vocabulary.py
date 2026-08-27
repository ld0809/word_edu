#!/usr/bin/env python3
"""Import PEP 2024 revision middle school vocabulary into the shared database.

Six textbooks (七上/七下/八上/八下/九上/九下) of the 2024 revision of
人教版初中英语（PEP）are appended to the shared vocabulary database
(``db/pep_senior_high_english.sqlite``).

Reuses the import pattern from import_pep_2024_vocabulary.py: JSONL
wordbooks under ``data/raw/pep-2024-middle-wordbooks/`` with
``headWord`` / ``unit`` / ``glossZh`` fields.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any


try:
    from scripts.import_pep_vocabulary import normalize, slug, utc_now
    from scripts.pep_2024_middle_book_config import (
        DATABASE_PATH,
        PEP_2024_MIDDLE_BOOKS,
        PEP_2024_MIDDLE_ORDER,
        SOURCE_ID,
        WORDBOOK_DIRECTORY,
        get_middle_book_config,
    )
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from import_pep_vocabulary import normalize, slug, utc_now
    from pep_2024_middle_book_config import (
        DATABASE_PATH,
        PEP_2024_MIDDLE_BOOKS,
        PEP_2024_MIDDLE_ORDER,
        SOURCE_ID,
        WORDBOOK_DIRECTORY,
        get_middle_book_config,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / DATABASE_PATH
DEFAULT_REPORT = ROOT / "reports/pep-2024-middle-import-report.json"
DEFAULT_MANIFEST = ROOT / "data/raw/SOURCE-MANIFEST.json"
SOURCE_TITLE = "PEP 2024 revision middle school English word lists (hand-transcribed from 21cnjy teaching resources)"
SOURCE_URL = "https://zy.21cnjy.com/"

# Multi-word entries that are proper nouns rather than phrases.
PROPER_NOUN_PHRASES = {
    "New Zealand", "Hong Kong", "Singapore", "Australia",
    "Sydney", "London", "Ireland", "Mapo tofu",
    "Beijing roast duck", "hot pot", "Chinese chess",
    "PLA", "VR", "WHO", "PRC", "UN", "CD",
    "PE", "IT", "UK", "US", "AM", "PM",
    "Mombasa", "Mogao Caves",
    "William Shakespeare", "Florence Nightingale",
    "National Day", "CPC Founding Day", "PLA Day",
    "Timo Halla", "home economics",
}

# Proper noun single-word entries.
PROPER_NOUNS = {
    "Helen", "Ella", "Emma", "Peter", "Brown", "Miller",
    "Green", "Smith", "Lisa", "Tom", "Sally", "Wood",
    "Pauline", "Lee", "Coco", "David", "Jim", "Kate",
    "Lily", "Fred", "Sam", "Jane", "Jack", "Sarah",
    "Oscar", "Lucy", "Flora", "Baker", "Mike", "Davis",
    "Kenyan", "Irene", "Amelia", "Earhart", "Atlantic",
    "Michael", "Faraday", "Marie", "Curie", "Nobel",
    "Isaac", "Newton", "Isambard", "Brunel", "Alan",
    "Turing", "Confucius", "Victor", "Hugo", "Louvre",
    "Frank", "Cathy", "Terry", "Luca", "Bruno",
    "Maya", "Badal", "Ben", "Nancy", "Jeff",
    "James", "Allen", "Kelly", "Cooper",
    "Linda", "Alice", "Bill", "White", "Jenny",
    "Timo", "Halla", "Helsinki", "Finland", "Finnish",
    "Judy", "Clark", "Canada", "French",
}


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_pos(raw: str) -> str:
    """Normalise the POS string from 21cnjy word lists to match database conventions.

    - "interj." → "int."
    - "n.&adj." → "n. & adj." (add spaces around &)
    - Strips surrounding whitespace.
    """
    pos = raw.strip()
    if not pos or pos == "—":
        return ""
    pos = pos.replace("interj.", "int.")
    # Normalise "&" usage: ensure spaces around it
    if "&" in pos:
        # Collapse existing spaces around & then add single spaces
        pos = pos.replace(" & ", "&").replace("&", " & ")
    return pos


def load_wordbook(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError(f"{path.name}: non-object JSONL record")
            head_word = str(record.get("headWord", "")).strip()
            gloss = str(record.get("glossZh", "")).strip()
            unit = record.get("unit")
            pos_raw = str(record.get("pos", "")).strip()
            if not head_word or not gloss or not isinstance(unit, int):
                raise ValueError(f"{path.name}: malformed record {record!r}")
            records.append({
                "head_word": head_word,
                "unit": unit,
                "gloss": gloss,
                "pos": normalize_pos(pos_raw),
            })
    return records


def build_reuse_maps(conn: sqlite3.Connection) -> tuple[dict[str, str], dict[str, dict[str, tuple[str, str]]]]:
    pos_by_lemma: dict[str, str] = {}
    for row in conn.execute(
        "SELECT e.normalized_lemma AS nl, s.part_of_speech AS pos "
        "FROM word_entries e JOIN word_senses s ON s.entry_id = e.id "
        "ORDER BY e.id, s.rowid"
    ):
        pos_by_lemma.setdefault(row["nl"], row["pos"])
    ipa_by_lemma: dict[str, dict[str, tuple[str, str]]] = {}
    for row in conn.execute(
        "SELECT e.normalized_lemma AS nl, p.variant AS variant, p.ipa AS ipa, p.source_id AS src "
        "FROM word_entries e JOIN pronunciations p ON p.entry_id = e.id "
        "WHERE p.ipa IS NOT NULL AND p.ipa != '' ORDER BY e.id, p.rowid"
    ):
        ipa_by_lemma.setdefault(row["nl"], {}).setdefault(row["variant"], (row["ipa"], row["src"]))
    return pos_by_lemma, ipa_by_lemma


def resolve_pos(
    textbook_id: str,
    head_word: str,
    pos_from_wordbook: str,
    pos_by_lemma: dict[str, str],
) -> tuple[str, str]:
    # 1. Proper noun / phrase check (highest priority)
    if head_word in PROPER_NOUNS or head_word in PROPER_NOUN_PHRASES:
        return "专有名词", "proper-noun"
    # 2. POS from wordbook (21cnjy transcription)
    if pos_from_wordbook:
        return pos_from_wordbook, "wordbook"
    # 3. Database reuse
    reused = pos_by_lemma.get(normalize(head_word))
    if reused:
        return reused, "database-reuse"
    # 4. Phrase heuristic
    if " " in head_word:
        return "短语", "form-rule"
    # 5. Fallback: uppercase-initial single word → proper noun
    if head_word[0].isupper():
        return "专有名词", "proper-noun-fallback"
    return "", ""


def import_book(
    conn: sqlite3.Connection,
    textbook_id: str,
    pos_by_lemma: dict[str, str],
    ipa_by_lemma: dict[str, dict[str, tuple[str, str]]],
) -> dict[str, Any]:
    config = get_middle_book_config(textbook_id)
    wordbook_path = ROOT / WORDBOOK_DIRECTORY / config["wordbook"]
    records = load_wordbook(wordbook_path)

    conn.execute(
        "INSERT OR IGNORE INTO textbooks VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            textbook_id,
            "人民教育出版社",
            "2024（2022 课标）",
            config["title"],
            config["textbook_scope"],
            "pending",
            SOURCE_ID,
        ),
    )
    for unit_number, unit_title in config["units"].items():
        conn.execute(
            "INSERT OR IGNORE INTO units VALUES (?, ?, ?, ?, ?)",
            (f"{textbook_id}-unit-{unit_number}", textbook_id, f"unit-{unit_number}", unit_title, unit_number),
        )

    imported = 0
    skipped_existing = 0
    senses = 0
    pronunciations = 0
    reused_pronunciations = 0
    pos_provenance: dict[str, int] = {}
    rejections: list[dict[str, Any]] = []

    seen_normalized: set[str] = set()
    seen_slugs: set[str] = set()
    by_unit: dict[int, list[dict[str, Any]]] = {}
    for record in records:
        by_unit.setdefault(record["unit"], []).append(record)
    for unit_number in sorted(by_unit):
        unit_title = config["units"].get(unit_number)
        if unit_title is None:
            raise ValueError(f"{textbook_id}: record references unknown unit {unit_number}")
        ordered = sorted(by_unit[unit_number], key=lambda item: normalize(item["head_word"]))
        for display_order, record in enumerate(ordered, 1):
            head_word = record["head_word"]
            normalized = normalize(head_word)
            if not normalized:
                continue
            if normalized in seen_normalized:
                rejections.append(
                    {"lemma": head_word, "reason": "duplicate lemma within book"}
                )
                conn.execute(
                    "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                    (SOURCE_ID, 0, json.dumps(record, ensure_ascii=False, sort_keys=True), "duplicate lemma within book"),
                )
                continue
            entry_slug = slug(head_word)
            if entry_slug in seen_slugs:
                rejections.append(
                    {"lemma": head_word, "reason": "duplicate entry id (source variant)"}
                )
                continue
            seen_normalized.add(normalized)
            seen_slugs.add(entry_slug)

            pos, provenance = resolve_pos(textbook_id, head_word, record.get("pos", ""), pos_by_lemma)
            if not pos:
                rejections.append(
                    {"lemma": head_word, "reason": "no part of speech available from database reuse"}
                )
                conn.execute(
                    "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                    (SOURCE_ID, 0, json.dumps(record, ensure_ascii=False, sort_keys=True), "no part of speech available"),
                )
                continue

            unit_id = f"{textbook_id}-unit-{unit_number}"
            entry_id = f"{unit_id}-{entry_slug}"

            # Check if display_order column exists
            entry_columns = {row[1] for row in conn.execute("PRAGMA table_info(word_entries)")}
            if "display_order" in entry_columns:
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO word_entries(id, textbook_id, unit_id, lemma, normalized_lemma, data_status, reviewed_at, source_id, display_order) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (entry_id, textbook_id, unit_id, head_word, normalized, "pending", None, SOURCE_ID, display_order),
                )
            else:
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO word_entries(id, textbook_id, unit_id, lemma, normalized_lemma, data_status, reviewed_at, source_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (entry_id, textbook_id, unit_id, head_word, normalized, "pending", None, SOURCE_ID),
                )
            if cursor.rowcount == 0:
                skipped_existing += 1
                continue

            conn.execute(
                "INSERT OR IGNORE INTO word_forms(entry_id, form_type, form, normalized_form, source_id, verification_status) VALUES (?, ?, ?, ?, ?, ?)",
                (entry_id, "lemma", head_word, normalized, SOURCE_ID, "pending"),
            )
            conn.execute(
                "INSERT OR IGNORE INTO entry_sources VALUES (?, ?, ?)",
                (entry_id, SOURCE_ID, "textbook-word-list"),
            )
            imported += 1
            pos_provenance[provenance] = pos_provenance.get(provenance, 0) + 1
            conn.execute(
                "INSERT OR IGNORE INTO word_senses(entry_id, part_of_speech, definition_zh, source_id, verification_status) VALUES (?, ?, ?, ?, ?)",
                (entry_id, pos, record["gloss"], SOURCE_ID, "pending"),
            )
            senses += 1
            for variant, (ipa, ipa_source_id) in ipa_by_lemma.get(normalized, {}).items():
                conn.execute(
                    "INSERT OR IGNORE INTO pronunciations(entry_id, variant, ipa, source_id, verification_status) VALUES (?, ?, ?, ?, ?)",
                    (entry_id, variant, ipa, ipa_source_id, "pending"),
                )
                pronunciations += 1
                reused_pronunciations += 1

    return {
        "textbook_id": textbook_id,
        "title": config["title"],
        "source_file": f"{WORDBOOK_DIRECTORY}/{config['wordbook']}",
        "source_sha256": sha256_of(wordbook_path),
        "counts": {
            "source_records": len(records),
            "imported_entries": imported,
            "imported_senses": senses,
            "base_forms": imported,
            "imported_pronunciations": pronunciations,
            "reused_pronunciations": reused_pronunciations,
            "skipped_existing": skipped_existing,
            "rejected_records": len(rejections),
        },
        "pos_provenance": pos_provenance,
        "rejections": rejections,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument(
        "--textbook-id",
        action="append",
        default=None,
        help="Restrict to one or more middle school textbook ids; default imports all six.",
    )
    args = parser.parse_args()

    db_path = args.db.resolve()
    if not db_path.exists():
        raise SystemExit(f"append mode requires an existing database at {db_path}")

    textbook_ids = args.textbook_id or PEP_2024_MIDDLE_ORDER
    for textbook_id in textbook_ids:
        get_middle_book_config(textbook_id)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise SystemExit("SQLite foreign_keys pragma could not be enabled")

    now = utc_now()
    conn.execute(
        "INSERT OR IGNORE INTO sources(id, source_type, provider, title, url, retrieved_at, sha256, license, license_status, verification_status, note) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            SOURCE_ID,
            "web-resource",
            "21世纪教育网 (zy.21cnjy.com)",
            SOURCE_TITLE,
            SOURCE_URL,
            now,
            None,
            None,
            "unavailable",
            "pending",
            "Word lists for the 2024 revision of 人教版初中英语 books 七上/七下/八上/八下/九上/九下, "
            "hand-transcribed from public teaching-resource pages on 21世纪教育网. "
            "Not publisher-issued digital word lists; pages declare no license. "
            "Chinese definitions come verbatim from the transcription; POS is reused from "
            "existing word_senses rows of the same lemma or inferred from proper-noun/phrase rules. "
            "IPA is reused verbatim from existing pronunciations rows. Verify against the printed textbook.",
        ),
    )

    pos_by_lemma, ipa_by_lemma = build_reuse_maps(conn)

    book_reports = []
    try:
        for textbook_id in textbook_ids:
            book_reports.append(import_book(conn, textbook_id, pos_by_lemma, ipa_by_lemma))
        conn.commit()
    finally:
        conn.close()

    totals = {
        key: sum(book["counts"][key] for book in book_reports)
        for key in (
            "source_records",
            "imported_entries",
            "imported_senses",
            "base_forms",
            "imported_pronunciations",
            "reused_pronunciations",
            "skipped_existing",
            "rejected_records",
        )
    }
    report = {
        "generated_at": now,
        "mode": "append",
        "source": {
            "id": SOURCE_ID,
            "provider": "21世纪教育网 (zy.21cnjy.com)",
            "url": SOURCE_URL,
            "license": None,
            "license_status": "unavailable",
            "verification_status": "pending",
        },
        "books": book_reports,
        "totals": totals,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Imported {totals['imported_entries']} entries / {totals['source_records']} source records "
        f"across {len(book_reports)} PEP 2024 middle book(s); reused IPA rows {totals['reused_pronunciations']}; "
        f"skipped-existing {totals['skipped_existing']}; rejected {totals['rejected_records']}. DB: {db_path}"
    )


if __name__ == "__main__":
    main()
