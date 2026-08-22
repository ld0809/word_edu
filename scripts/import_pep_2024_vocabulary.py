#!/usr/bin/env python3
"""Append the PEP 2024 revision (2022 curriculum standard) primary school vocabulary.

Six textbooks (三上/三下/四上/四下/五上/六上) of the 2024 revision of
人教版小学英语（PEP，三年级起点）are appended to the shared vocabulary
database (``db/pep_senior_high_english.sqlite``).  五下/六下 are not published
yet (spring 2027) and are out of scope.

The 2024 revision has no machine-readable word book: the word lists were
hand-transcribed from public teaching-resource pages on 21世纪教育网 into
JSONL files (``headWord`` / ``unit`` / ``glossZh``) under
``data/raw/pep-2024-wordbooks/`` — see SOURCE-MANIFEST.json for provenance.

Data reuse strategy (nothing is ever guessed):
- Chinese definitions come verbatim from the transcribed textbook word lists.
- Part of speech comes from, in order: an explicit per-book override, an
  explicit curated mapping, a proper-noun phrase list, an existing
  ``word_senses`` row for the same normalized lemma in this database, or the
  form-based phrase rule (multi-word entries are phrases); records with no
  resolvable POS are rejected into ``import_rejections``.
- IPA (UK/US) is reused verbatim from existing ``pronunciations`` rows of the
  same normalized lemma, keeping the original source id; lemmas with no
  existing pronunciation stay without IPA (filled later by enrichment).

Everything stays ``pending``: the transcription sources are internet-collected
study aids, not publisher-issued digital word lists.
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
    from scripts.import_pep_primary_vocabulary import CURATED_POS as LEGACY_CURATED_POS
    from scripts.pep_2024_book_config import (
        DATABASE_PATH,
        PEP_2024_BOOKS,
        PEP_2024_ORDER,
        SOURCE_ID,
        WORDBOOK_DIRECTORY,
        get_2024_book_config,
    )
except ModuleNotFoundError:  # running the script directly (python3 scripts/x.py)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from import_pep_vocabulary import normalize, slug, utc_now
    from import_pep_primary_vocabulary import CURATED_POS as LEGACY_CURATED_POS
    from pep_2024_book_config import (
        DATABASE_PATH,
        PEP_2024_BOOKS,
        PEP_2024_ORDER,
        SOURCE_ID,
        WORDBOOK_DIRECTORY,
        get_2024_book_config,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / DATABASE_PATH
DEFAULT_REPORT = ROOT / "reports/pep-2024-import-report.json"
DEFAULT_MANIFEST = ROOT / "data/raw/SOURCE-MANIFEST.json"
SOURCE_TITLE = "PEP 2024 revision primary school English word lists (hand-transcribed from 21cnjy teaching resources)"
SOURCE_URL = "https://zy.21cnjy.com/"

# Human-curated POS for 2024-revision words that carry no resolvable POS from
# the existing database.  Elementary words with unambiguous dictionary POS;
# listed explicitly (no runtime inference) so it can be reviewed word by word.
CURATED_POS_2024: dict[str, str] = {
    # 三年级上册
    "can": "modal v.", "smile": "v.", "listen": "v.", "goodbye": "int.",
    "good": "adj.", "me": "pron.", "have": "v.", "baby": "n.", "some": "det.",
    "pet": "n.", "go": "v.", "Miss": "专有名词", "lion": "n.", "air": "n.",
    "sun": "n.", "give": "v.", "colour": "n.", "make": "v.",
    "purple": "n. & adj.", "cut": "v.", "piece": "n.",
    # 三年级下册
    "where": "adv.", "from": "prep.", "Mr": "专有名词",
    "about": "prep. & adv.", "classmate": "n.", "English": "n. & adj.",
    "who": "pron.", "very": "adv.", "neighbour": "n.", "has": "v.",
    "card": "n.", "talk": "v.", "much": "det. & pron.", "bye": "int.",
    "taste": "v.", "hear": "v.", "touch": "v.", "sense": "n.", "paper": "n.",
    "see": "v.", "smell": "v.", "time": "n.", "noodle": "n.",
    "colourful": "adj.", "yummy": "adj.", "meat": "n.", "home": "n. & adv.",
    "doll": "n.", "put": "v.", "choose": "v.", "save": "v.", "spend": "v.",
    "pay": "v.", "back": "adv.",
    # 四年级上册
    "PE": "abbr.", "chore": "n.", "room": "n.", "Chinese": "n. & adj.",
    "football": "n.", "afternoon": "n.", "toilet": "n.", "community": "n.",
    "place": "n.", "story": "n.", "firefighter": "n.", "cleaner": "n.",
    "rain": "n. & v.", "closed": "adj.", "fun": "n.", "T-shirt": "n.",
    "then": "adv.",
    # 四年级下册
    "sorry": "adj.", "rule": "n.", "tidy": "adj.", "music": "n.",
    "understand": "v.", "newspaper": "n.", "workbook": "n.", "wet": "adj.",
    "run": "v.", "safe": "adj.", "sleep": "v.", "think": "v.",
    "hard": "adv. & adj.", "art": "n.", "maths": "n.", "minute": "n.",
    "trousers": "n.", "pair": "n.", "free": "adj.", "large": "adj.",
    "list": "n.", "feed": "v.", "chopstick": "n.", "waste": "v. & n.",
    "week": "n.", "ad": "n.",
    # 五年级上册
    "team": "n.", "player": "n.", "jump": "v.", "rope": "n.", "chess": "n.",
    "Australia": "专有名词", "matter": "n.", "project": "n.", "centre": "n.",
    "agree": "v.", "parent": "n.", "subject": "n.", "answer": "v. & n.",
    "night": "n.", "enough": "adj.", "habit": "n.", "rest": "n. & v.",
    "check": "v.", "less": "det.", "brush": "v.", "tooth": "n.",
    "twice": "adv.", "hour": "n.", "hungry": "adj.", "dumpling": "n.",
    "coconut": "n.", "stem": "n.", "lotus": "n.", "round": "adj.", "waterfall": "n.",
    "famous": "adj.", "wind": "n.", "dangerous": "adj.", "heavy": "adj.",
    "close": "v.", "raincoat": "n.", "fog": "n.", "fire": "n.", "bring": "v.",
    # 六年级上册
    "was": "v.", "climb": "v.", "kilometre": "n.", "thousand": "num.",
    "dry": "adj.",
    "inspiring": "adj.", "airport": "n.", "paste": "v.", "gala": "n.",
    "as": "prep.", "cheer": "v.", "writer": "n.", "notice": "n.", "wake": "v.",
    "later": "adv.", "begin": "v.", "winner": "n.", "ever": "adv.",
    "exciting": "adj.", "soon": "adv.", "fever": "n.", "cough": "n. & v.",
    "discuss": "v.", "cry": "v.", "another": "det.", "call": "v.",
    "unhappy": "adj.", "glass": "n.", "add": "v.", "video": "n.",
    "money": "n.", "service": "n.", "haircut": "n.", "lucky": "adj.",
    "ticket": "n.", "manage": "v.", "difficult": "adj.", "sell": "v.",
    "planet": "n.", "earth": "n.", "sky": "n.", "daytime": "n.",
    "cloud": "n.", "marble": "n.", "rover": "n.", "into": "prep.",
    "month": "n.", "spaceship": "n.", "toothpaste": "n.", "taikonaut": "n.",
    "question": "n.", "sunset": "n.", "heat": "v. & n.", "change": "v.",
    "quick": "adj.", "shower": "n.", "unplug": "v.", "difference": "n.",
    "drive": "v.", "reuse": "v.", "own": "adj.", "market": "n.",
    "top": "adj.", "side": "n.", "useful": "adj.",
}

CURATED_POS = {**LEGACY_CURATED_POS, **CURATED_POS_2024}

# Per-book POS overrides where the 2024 textbook sense differs from the
# generic dictionary/legacy POS for the same headword.
BOOK_POS_OVERRIDES: dict[tuple[str, str], str] = {
    ("pep-2024-3a", "orange"): "n.",       # 橙子（U4）；U5 颜色义项因册内去重被拒
    ("pep-2024-4b", "can"): "n.",          # （盛食品或饮料的）金属罐
    ("pep-2024-4b", "milk"): "v.",         # 挤奶
    ("pep-2024-4b", "study"): "n.",        # 书房
    ("pep-2024-6a", "cold"): "n.",         # 感冒
    ("pep-2024-6a", "light"): "v.",        # 照亮
    ("pep-2024-6a", "cool"): "v.",         # （使）变凉
}

# Multi-word entries that are proper nouns rather than phrases.
PROPER_NOUN_PHRASES = {
    "New Zealand",
    "Hong Kong-Zhuhai-Macao Bridge",
    "Paris",
    "Eiffel Tower",
    "Terracotta Warriors",
    "Jinggangshan Revolution Museum",
    "the Red Army",
}


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
            if not head_word or not gloss or not isinstance(unit, int):
                raise ValueError(f"{path.name}: malformed record {record!r}")
            records.append({"head_word": head_word, "unit": unit, "gloss": gloss})
    return records


def validate_manifest(manifest_path: Path) -> dict[str, Any]:
    """Verify every wordbook file hash against SOURCE-MANIFEST.json."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source = next(
        (item for item in manifest.get("sources", []) if item.get("id") == SOURCE_ID),
        None,
    )
    if not isinstance(source, dict):
        raise ValueError(f"manifest has no source entry for {SOURCE_ID}")
    if source.get("license") is not None or source.get("license_status") != "unavailable":
        raise ValueError("manifest must explicitly record the upstream source license as unavailable")
    files = {item.get("source_file"): item.get("sha256") for item in source.get("files", [])}
    for textbook_id in PEP_2024_ORDER:
        config = get_2024_book_config(textbook_id)
        path = ROOT / WORDBOOK_DIRECTORY / config["wordbook"]
        expected = files.get(f"{WORDBOOK_DIRECTORY}/{config['wordbook']}")
        if not expected:
            raise ValueError(f"manifest has no file entry for {config['wordbook']}")
        actual = sha256_of(path)
        if actual != expected:
            raise ValueError(
                f"source SHA-256 mismatch for {path}: expected {expected}, got {actual}"
            )
    return {
        "verified": True,
        "reason": "manifest file hashes verified for all 6 PEP 2024 wordbooks",
        "manifest_scope": manifest.get("scope"),
    }


def build_reuse_maps(conn: sqlite3.Connection) -> tuple[dict[str, str], dict[str, dict[str, tuple[str, str]]]]:
    """Map normalized lemma -> POS and normalized lemma -> {variant: (ipa, source_id)}."""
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
    pos_by_lemma: dict[str, str],
) -> tuple[str, str]:
    """Return (pos, provenance) or ('', '') when unresolvable."""
    override = BOOK_POS_OVERRIDES.get((textbook_id, head_word))
    if override:
        return override, "book-override"
    curated = CURATED_POS.get(head_word)
    if curated:
        return curated, "curated"
    if head_word in PROPER_NOUN_PHRASES:
        return "专有名词", "proper-noun-phrase"
    reused = pos_by_lemma.get(normalize(head_word))
    if reused:
        return reused, "database-reuse"
    if " " in head_word:
        return "短语", "form-rule"
    return "", ""


def import_book(
    conn: sqlite3.Connection,
    textbook_id: str,
    pos_by_lemma: dict[str, str],
    ipa_by_lemma: dict[str, dict[str, tuple[str, str]]],
    manifest_validation: dict[str, Any],
) -> dict[str, Any]:
    config = get_2024_book_config(textbook_id)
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
    # Group by unit, then sort alphabetically within each unit so
    # display_order matches the per-unit ordering invariant enforced by
    # check_pep_database.py (strictly increasing lemma with display_order).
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
                    {"lemma": head_word, "reason": "duplicate lemma within book (appears in more than one unit)"}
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

            pos, provenance = resolve_pos(textbook_id, head_word, pos_by_lemma)
            if not pos:
                rejections.append(
                    {"lemma": head_word, "reason": "no part of speech available from curated mapping or database reuse"}
                )
                conn.execute(
                    "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                    (SOURCE_ID, 0, json.dumps(record, ensure_ascii=False, sort_keys=True), "no part of speech available"),
                )
                continue

            unit_id = f"{textbook_id}-unit-{unit_number}"
            entry_id = f"{unit_id}-{entry_slug}"
            cursor = conn.execute(
                "INSERT OR IGNORE INTO word_entries(id, textbook_id, unit_id, lemma, normalized_lemma, data_status, reviewed_at, source_id, display_order) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (entry_id, textbook_id, unit_id, head_word, normalized, "pending", None, SOURCE_ID, display_order),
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
        "manifest_validation": manifest_validation,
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
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument(
        "--textbook-id",
        action="append",
        default=None,
        help="Restrict to one or more 2024 textbook ids; default imports all six.",
    )
    args = parser.parse_args()

    db_path = args.db.resolve()
    if not db_path.exists():
        raise SystemExit(f"append mode requires an existing database at {db_path}")
    manifest_validation = validate_manifest(args.manifest.resolve())

    textbook_ids = args.textbook_id or PEP_2024_ORDER
    for textbook_id in textbook_ids:
        get_2024_book_config(textbook_id)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise SystemExit("SQLite foreign_keys pragma could not be enabled")
    entry_columns = {row[1] for row in conn.execute("PRAGMA table_info(word_entries)")}
    if "display_order" not in entry_columns:
        raise SystemExit("target database is missing the display_order column; run the senior-high pipeline first")

    # Column names are spelled out: the live database's sources table was
    # created with a different column order than the fresh-import schema.
    conn.execute(
        "INSERT OR IGNORE INTO sources(id, source_type, provider, title, url, retrieved_at, sha256, license, license_status, verification_status, note) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            SOURCE_ID,
            "web-resource",
            "21世纪教育网 (zy.21cnjy.com)",
            SOURCE_TITLE,
            SOURCE_URL,
            utc_now(),
            None,
            None,
            "unavailable",
            "pending",
            "Word lists for the 2024 revision of 人教版小学英语（PEP，三年级起点）books 三上/三下/四上/四下/五上/六上, hand-transcribed from public teaching-resource pages on 21世纪教育网. Not publisher-issued digital word lists; pages declare no license. Chinese definitions come verbatim from the transcription; POS comes from an explicit curated/override mapping or is reused from existing word_senses rows of the same lemma; IPA is reused verbatim from existing pronunciations rows. 五下/六下 are not published yet (spring 2027). Verify against the printed textbook before marking reviewed.",
        ),
    )

    pos_by_lemma, ipa_by_lemma = build_reuse_maps(conn)

    book_reports = []
    try:
        for textbook_id in textbook_ids:
            book_reports.append(import_book(conn, textbook_id, pos_by_lemma, ipa_by_lemma, manifest_validation))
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
        "generated_at": utc_now(),
        "mode": "append",
        "source": {
            "id": SOURCE_ID,
            "provider": "21世纪教育网 (zy.21cnjy.com)",
            "url": SOURCE_URL,
            "license": None,
            "license_status": "unavailable",
            "verification_status": "pending",
            "manifest_validation": manifest_validation,
        },
        "books": book_reports,
        "totals": totals,
        "gaps": [
            "All imported rows stay pending until checked against the printed 2024 revision textbook.",
            "Chinese definitions come from internet-collected study-aid pages; the 四下 list comes from a 晨读晚默 study card set and may be less complete than the printed word list.",
            "五年级下册 and 六年级下册 of the 2024 revision are not published yet (spring 2027) and cannot be imported.",
            "IPA is only reused from existing rows; lemmas absent from the existing database have no IPA until enrichment fills them.",
            "Example sentences, morphology, word forms, and synonyms are filled by the enrichment pipeline (scripts/enrich_pep_2024.py).",
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Imported {totals['imported_entries']} entries / {totals['source_records']} source records "
        f"across {len(book_reports)} PEP 2024 book(s); reused IPA rows {totals['reused_pronunciations']}; "
        f"skipped-existing {totals['skipped_existing']}; rejected {totals['rejected_records']}. DB: {db_path}"
    )


if __name__ == "__main__":
    main()
