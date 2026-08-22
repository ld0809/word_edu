#!/usr/bin/env python3
"""Append the PEP primary school (three-year start, grades 3-6) vocabulary.

The source is the internet-collected Youdao-format word books mirrored in the
kajweb/dict repository (see ``data/raw/pep-primary-wordbooks/`` and
SOURCE-MANIFEST.json).  Eight textbooks are appended to the shared vocabulary
database (``db/pep_senior_high_english.sqlite``), one per grade/semester.

Everything imported stays ``pending``: this is not a publisher-issued digital
word list.  No field is ever inferred — definitions/phonetics come verbatim
from the source, and the part of speech comes from the source synonyms, a
form-based rule (multi-word entries are phrases), or the explicit curated
mapping below; records with no resolvable POS are rejected and retained in
``import_rejections``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import unicodedata
from pathlib import Path
from typing import Any


try:
    from scripts.import_pep_vocabulary import normalize, slug, utc_now
    from scripts.pep_primary_book_config import (
        DATABASE_PATH,
        PEP_PRIMARY_BOOKS,
        PEP_PRIMARY_ORDER,
        SOURCE_ID,
        UNIT_CODE,
        UNIT_TITLE,
        WORDBOOK_DIRECTORY,
        get_primary_book_config,
    )
except ModuleNotFoundError:  # running the script directly (python3 scripts/x.py)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from import_pep_vocabulary import normalize, slug, utc_now
    from pep_primary_book_config import (
        DATABASE_PATH,
        PEP_PRIMARY_BOOKS,
        PEP_PRIMARY_ORDER,
        SOURCE_ID,
        UNIT_CODE,
        UNIT_TITLE,
        WORDBOOK_DIRECTORY,
        get_primary_book_config,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / DATABASE_PATH
DEFAULT_REPORT = ROOT / "reports/pep-primary-import-report.json"
DEFAULT_MANIFEST = ROOT / "data/raw/SOURCE-MANIFEST.json"
SOURCE_TITLE = "PEP primary school English word books, Youdao format (internet-collected)"
SOURCE_URL = "https://github.com/kajweb/dict"

# Youdao synonym-POS values mapped to the dotted style used by the senior
# high vocabulary (n. / vt. / 短语 / 专有名词 ...).
SYNO_POS_MAP = {
    "n": "n.",
    "vt": "vt.",
    "vi": "vi.",
    "v": "v.",
    "adj": "adj.",
    "adv": "adv.",
    "prep": "prep.",
    "conj": "conj.",
    "pron": "pron.",
    "num": "num.",
    "int": "int.",
    "abbr": "abbr.",
    "aux": "aux. v.",
    "art": "art.",
}

# Human-curated POS for every source word that carries no synonym POS.  These
# are elementary words with unambiguous dictionary POS; the mapping is listed
# explicitly (no runtime inference) so it can be reviewed word by word.
CURATED_POS: dict[str, str] = {
    # 名词
    "pencil": "n.", "elephant": "n.", "giraffe": "n.", "children": "n.",
    "pear": "n.", "strawberry": "n.", "noodles": "n.", "chopsticks": "n.",
    "cousin": "n.", "aunt": "n.", "basketball": "n.", "TV": "n.",
    "sunglasses": "n.", "salad": "n.", "onion": "n.", "email": "n.",
    "grandparent": "n.", "chocolate": "n.", "museum": "n.",
    "supermarket": "n.", "mooncake": "n.", "studies": "n.", "basket": "n.",
    "scientist": "n.", "mice": "n.", "dinosaur": "n.", "sushi": "n.",
    "pizza": "n.", "Internet": "n.", "cheetah": "n.", "cycling": "n.",
    # 数词 / 序数词
    "nine": "num.", "ten": "num.", "eleven": "num.", "fourteen": "num.",
    "sixteen": "num.", "seventeen": "num.", "eighteen": "num.",
    "nineteen": "num.", "thirty": "num.", "twenty-first": "num.",
    "twenty-third": "num.", "thirtieth": "num.",
    # 代词
    "your": "pron.", "his": "pron.", "her": "pron.", "hers": "pron.",
    "them": "pron.", "these": "pron.", "those": "pron.", "yours": "pron.",
    "us": "pron.", "our": "pron.", "ours": "pron.", "him": "pron.",
    "their": "pron.", "theirs": "pron.", "its": "pron.", "whose": "pron.",
    "which": "pron.", "anything": "pron.",
    # 专有名词（地名、国名、星期、月份、节日、称谓）
    "UK": "专有名词", "Canada": "专有名词", "USA": "专有名词",
    "London": "专有名词", "Moscow": "专有名词", "Singapore": "专有名词",
    "Sydney": "专有名词", "Spain": "专有名词", "Munich": "专有名词",
    "Germany": "专有名词", "Alaska": "专有名词", "Scotland": "专有名词",
    "Canberra": "专有名词", "Turpan": "专有名词", "Monday": "专有名词",
    "Tuesday": "专有名词", "Wednesday": "专有名词", "Thursday": "专有名词",
    "Friday": "专有名词", "Saturday": "专有名词", "Sunday": "专有名词",
    "January": "专有名词", "February": "专有名词", "April": "专有名词",
    "June": "专有名词", "July": "专有名词", "September": "专有名词",
    "October": "专有名词", "November": "专有名词", "December": "专有名词",
    "Easter": "专有名词", "Thanksgiving": "专有名词",
    "Christmas": "专有名词", "Ms": "专有名词", "Mrs": "专有名词",
    # 形容词（含比较级）
    "favourite": "adj.", "younger": "adj.", "shorter": "adj.",
    "longer": "adj.", "bigger": "adj.", "stronger": "adj.",
    "faster": "adj.", "interesting": "adj.", "American": "adj.",
    "Canadian": "adj.",
    # 动词（六年级下册过去式等词形词条）
    "washed": "v.", "watched": "v.", "slept": "v.", "drank": "v.",
    "went": "v.", "rode": "v.", "ate": "v.", "bought": "v.",
    "licked": "v.", "laughed": "v.",
    # 其他
    "could": "modal v.", "every": "det.", "RSVP": "abbr.", "GPS": "abbr.",
    "a.m.": "abbr.", "p.m.": "abbr.", "yum": "int.", "o'clock": "adv.",
    "left": "n. & adv.", "tonight": "n. & adv.",
    "we'll": "缩约形式", "aren't": "缩约形式",
    "have...class": "短语", "having...class": "短语",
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
            records.append(record)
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
    for textbook_id in PEP_PRIMARY_ORDER:
        config = get_primary_book_config(textbook_id)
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
        "reason": "manifest file hashes verified for all 8 primary wordbooks",
        "manifest_scope": manifest.get("scope"),
    }


def resolve_pos(head_word: str, content: dict[str, Any]) -> tuple[str, str]:
    """Return (pos, provenance) or ('', '') when unresolvable."""
    curated = CURATED_POS.get(head_word)
    if curated:
        return curated, "curated"
    if " " in head_word:
        return "短语", "form-rule"
    for synonym in content.get("syno", {}).get("synos", []):
        raw = str(synonym.get("pos", "") or "").strip()
        if raw and raw in SYNO_POS_MAP:
            return SYNO_POS_MAP[raw], "source-syno"
    return "", ""


def parse_record(record: dict[str, Any]) -> dict[str, Any] | None:
    """Extract the importable fields from one Youdao wordbook record."""
    word = record.get("content", {}).get("word", {})
    content = word.get("content", {})
    head_word = str(record.get("headWord", "") or word.get("wordHead", "")).strip()
    if not head_word:
        return None
    trans = content.get("trans") or []
    definitions = [str(item.get("tranCn", "")).strip() for item in trans if isinstance(item, dict)]
    definitions = [definition for definition in definitions if definition]
    mnemonic = str(content.get("remMethod", {}).get("val", "") or "").strip()
    return {
        "head_word": head_word,
        "word_rank": record.get("wordRank"),
        "definitions": definitions,
        "uk_phone": str(content.get("ukphone", "") or "").strip(),
        "us_phone": str(content.get("usphone", "") or "").strip(),
        "mnemonic": mnemonic,
        "content": content,
    }


def import_book(
    conn: sqlite3.Connection,
    textbook_id: str,
    manifest_validation: dict[str, Any],
) -> dict[str, Any]:
    config = get_primary_book_config(textbook_id)
    wordbook_path = ROOT / WORDBOOK_DIRECTORY / config["wordbook"]
    records = [parsed for parsed in (parse_record(r) for r in load_wordbook(wordbook_path)) if parsed]

    conn.execute(
        "INSERT OR IGNORE INTO textbooks VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            textbook_id,
            "人民教育出版社",
            "三年级起点",
            config["title"],
            config["textbook_scope"],
            "pending",
            SOURCE_ID,
        ),
    )
    unit_id = f"{textbook_id}-{UNIT_CODE}"
    conn.execute(
        "INSERT OR IGNORE INTO units VALUES (?, ?, ?, ?, ?)",
        (unit_id, textbook_id, UNIT_CODE, UNIT_TITLE, 1),
    )

    imported = 0
    skipped_existing = 0
    senses = 0
    pronunciations = 0
    mnemonics = 0
    pos_provenance: dict[str, int] = {}
    rejections: list[dict[str, Any]] = []

    seen_normalized: set[str] = set()
    seen_slugs: set[str] = set()
    # Sort alphabetically so display_order matches the per-unit ordering
    # invariant enforced by check_pep_database.py (strictly increasing lemma
    # with display_order within a unit).
    ordered = sorted(records, key=lambda item: normalize(item["head_word"]))
    for display_order, parsed in enumerate(ordered, 1):
        head_word = parsed["head_word"]
        normalized = normalize(head_word)
        if not normalized:
            continue
        if normalized in seen_normalized:
            rejections.append(
                {"lemma": head_word, "reason": "duplicate lemma within book"}
            )
            continue
        entry_slug = slug(head_word)
        if entry_slug in seen_slugs:
            # e.g. source typos like "house." next to "house" collapse to the
            # same entry id; keep the clean spelling and record the variant.
            rejections.append(
                {"lemma": head_word, "reason": "duplicate entry id (source variant such as a trailing period)"}
            )
            conn.execute(
                "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                (SOURCE_ID, parsed.get("word_rank") or 0, json.dumps(parsed, ensure_ascii=False, sort_keys=True), "duplicate entry id (source variant)"),
            )
            continue
        seen_normalized.add(normalized)
        seen_slugs.add(entry_slug)

        if not parsed["definitions"]:
            rejections.append(
                {"lemma": head_word, "reason": "source record has no usable tranCn definition"}
            )
            conn.execute(
                "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                (SOURCE_ID, parsed.get("word_rank") or 0, json.dumps(parsed, ensure_ascii=False, sort_keys=True), "no usable tranCn definition"),
            )
            continue

        pos, provenance = resolve_pos(head_word, parsed["content"])
        if not pos:
            rejections.append(
                {"lemma": head_word, "reason": "no part of speech available from source/curated mapping"}
            )
            conn.execute(
                "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                (SOURCE_ID, parsed.get("word_rank") or 0, json.dumps(parsed, ensure_ascii=False, sort_keys=True), "no part of speech available"),
            )
            continue

        entry_id = f"{unit_id}-{slug(head_word)}"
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
        for definition in parsed["definitions"]:
            conn.execute(
                "INSERT OR IGNORE INTO word_senses(entry_id, part_of_speech, definition_zh, source_id, verification_status) VALUES (?, ?, ?, ?, ?)",
                (entry_id, pos, definition, SOURCE_ID, "pending"),
            )
            senses += 1
        if parsed["uk_phone"]:
            conn.execute(
                "INSERT OR IGNORE INTO pronunciations(entry_id, variant, ipa, source_id, verification_status) VALUES (?, ?, ?, ?, ?)",
                (entry_id, "UK", parsed["uk_phone"], SOURCE_ID, "pending"),
            )
            pronunciations += 1
        if parsed["us_phone"]:
            conn.execute(
                "INSERT OR IGNORE INTO pronunciations(entry_id, variant, ipa, source_id, verification_status) VALUES (?, ?, ?, ?, ?)",
                (entry_id, "US", parsed["us_phone"], SOURCE_ID, "pending"),
            )
            pronunciations += 1
        if parsed["mnemonic"]:
            conn.execute(
                "INSERT OR IGNORE INTO word_mnemonics(entry_id, text_zh, source_id, verification_status) VALUES (?, ?, ?, ?)",
                (entry_id, parsed["mnemonic"], SOURCE_ID, "pending"),
            )
            mnemonics += 1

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
            "imported_mnemonics": mnemonics,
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
        help="Restrict to one or more primary textbook ids; default imports all eight.",
    )
    args = parser.parse_args()

    db_path = args.db.resolve()
    if not db_path.exists():
        raise SystemExit(f"append mode requires an existing database at {db_path}")
    manifest_validation = validate_manifest(args.manifest.resolve())

    textbook_ids = args.textbook_id or PEP_PRIMARY_ORDER
    for textbook_id in textbook_ids:
        get_primary_book_config(textbook_id)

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
            "repository-data",
            "kajweb/dict",
            SOURCE_TITLE,
            SOURCE_URL,
            utc_now(),
            None,
            None,
            "unavailable",
            "pending",
            "Youdao-format word books for 人教版小学英语（PEP，三年级起点）grades 3-6, mirrored in the kajweb/dict repository. Internet-collected, not a publisher-issued digital word list; upstream repository declares no license. Definitions/phonetics come verbatim from the source; POS comes from source synonyms, a form-based phrase rule, or the curated mapping in this script. Verify against the printed textbook before marking reviewed.",
        ),
    )

    book_reports = []
    try:
        for textbook_id in textbook_ids:
            book_reports.append(import_book(conn, textbook_id, manifest_validation))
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
            "imported_mnemonics",
            "skipped_existing",
            "rejected_records",
        )
    }
    report = {
        "generated_at": utc_now(),
        "mode": "append",
        "source": {
            "id": SOURCE_ID,
            "provider": "kajweb/dict",
            "url": SOURCE_URL,
            "license": None,
            "license_status": "unavailable",
            "verification_status": "pending",
            "manifest_validation": manifest_validation,
        },
        "books": book_reports,
        "totals": totals,
        "gaps": [
            "All imported primary rows stay pending until checked against the printed PEP primary textbook.",
            "The source carries no per-unit breakdown, so each book has a single 全册单词 unit and display_order is alphabetical.",
            "Example sentences from the source are NOT imported (Youdao license is unclear); Tatoeba capture can be run separately.",
            "Edge-TTS audio for primary words is generated by scripts/generate_edge_tts_audio.py per textbook id.",
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Imported {totals['imported_entries']} entries / {totals['source_records']} source records "
        f"across {len(book_reports)} primary book(s); skipped-existing {totals['skipped_existing']}; "
        f"rejected {totals['rejected_records']}. DB: {db_path}"
    )


if __name__ == "__main__":
    main()
