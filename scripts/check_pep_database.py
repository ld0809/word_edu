#!/usr/bin/env python3
"""Run integrity, ordering, uniqueness, and source-coverage checks."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "db/pep_senior_high_english_book1.sqlite"
DEFAULT_REPORT = ROOT / "reports/pep-b1-db-check.json"
EXPECTED_UNITS = ["Welcome Unit", "Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"]


def now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def check_official_display_order(conn: sqlite3.Connection) -> dict[str, Any]:
    """Validate the deterministic display order assigned after official enrichment.

    Official enrichment may add rows after the initial importer, so SQLite rowid
    is not a valid ordering signal.  ``display_order`` is the persisted order;
    this check requires it to be complete, unique/strictly increasing per unit,
    and alphabetically ordered by normalized lemma.
    """
    entry_columns = {row[1] for row in conn.execute("PRAGMA table_info(word_entries)")}
    if "display_order" not in entry_columns:
        return {
            "display_order_column_present": False,
            "missing_display_order": 0,
            "duplicate_display_order": 0,
            "non_increasing_display_order": 0,
            "lemma_order_violations": 0,
        }

    missing = conn.execute(
        "SELECT COUNT(*) FROM word_entries WHERE display_order IS NULL"
    ).fetchone()[0]
    duplicate = conn.execute(
        """
        SELECT COUNT(*) FROM (
          SELECT unit_id, display_order
          FROM word_entries
          GROUP BY unit_id, display_order
          HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]
    non_increasing = conn.execute(
        """
        WITH ranked AS (
          SELECT e.unit_id, e.display_order,
                 LAG(e.display_order) OVER (
                   PARTITION BY e.unit_id ORDER BY e.display_order, e.id
                 ) AS previous_order
          FROM word_entries e
        )
        SELECT COUNT(*) FROM ranked
        WHERE previous_order IS NOT NULL AND display_order <= previous_order
        """
    ).fetchone()[0]
    lemma_violations = conn.execute(
        """
        WITH ranked AS (
          SELECT e.unit_id, e.normalized_lemma,
                 LAG(e.normalized_lemma) OVER (
                   PARTITION BY e.unit_id ORDER BY e.display_order, e.id
                 ) AS previous_lemma
          FROM word_entries e
        )
        SELECT COUNT(*) FROM ranked
        WHERE previous_lemma IS NOT NULL AND normalized_lemma <= previous_lemma
        """
    ).fetchone()[0]
    return {
        "display_order_column_present": True,
        "missing_display_order": missing,
        "duplicate_display_order": duplicate,
        "non_increasing_display_order": non_increasing,
        "lemma_order_violations": lemma_violations,
    }


def check_edge_tts_audio(conn: sqlite3.Connection) -> dict[str, Any]:
    """Check local Edge-TTS files when the generated-audio source is present."""
    source_ids = [
        row[0]
        for row in conn.execute(
            "SELECT id FROM sources WHERE id = 'source-edge-tts' OR id LIKE 'source-edge-tts-%' ORDER BY id"
        )
    ]
    source_present = bool(source_ids)
    result = {
        "source_present": source_present,
        "rows": 0,
        "entries_with_audio": 0,
        "expected_entries": 0,
        "missing_files": 0,
        "bad_status": 0,
        "source_ids": source_ids,
        "incomplete_sources": [],
    }
    if not source_present:
        return result

    result["expected_entries"] = conn.execute("SELECT COUNT(*) FROM word_entries").fetchone()[0]
    placeholders = ",".join("?" for _ in source_ids)
    rows = conn.execute(
        f"SELECT source_id, entry_id, audio_path, status FROM pronunciation_enrichments WHERE source_id IN ({placeholders})",
        source_ids,
    ).fetchall()
    result["rows"] = len(rows)
    result["entries_with_audio"] = len({row[1] for row in rows if row[2]})
    for source_id in source_ids:
        source_entries = {row[1] for row in rows if row[0] == source_id and row[2]}
        if len(source_entries) != result["expected_entries"]:
            result["incomplete_sources"].append(
                {"source_id": source_id, "entries_with_audio": len(source_entries)}
            )
    for source_id, entry_id, audio_path, status in rows:
        if status != "downloaded_pending":
            result["bad_status"] += 1
        if not audio_path:
            result["missing_files"] += 1
            continue
        path = Path(audio_path)
        try:
            resolved = path.resolve() if path.is_absolute() else (ROOT / path).resolve()
            resolved.relative_to(ROOT)
            if not resolved.is_file() or resolved.stat().st_size < 256:
                result["missing_files"] += 1
        except (OSError, ValueError):
            result["missing_files"] += 1
    return result


def check_tatoeba_examples(conn: sqlite3.Connection) -> dict[str, Any]:
    """Validate example attribution when the optional Tatoeba source is present."""
    table_present = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'word_examples'"
    ).fetchone() is not None
    required_columns = {
        "id", "entry_id", "sense_id", "source_id", "sentence", "translation_zh",
        "sentence_id", "translation_id", "owner", "license", "translation_owner",
        "translation_license", "source_url", "captured_at", "verification_status",
    }
    columns = {row[1] for row in conn.execute("PRAGMA table_info(word_examples)")} if table_present else set()
    missing_columns = sorted(required_columns - columns)
    source = conn.execute(
        "SELECT provider, license_status, verification_status, sha256 FROM sources WHERE id = 'source-tatoeba-cc-sentences'"
    ).fetchone()
    result = {
        "table_present": table_present,
        "missing_columns": missing_columns,
        "source_present": source is not None,
        "source_valid": False,
        "rows": 0,
        "entries": 0,
        "total_entries": 0,
        "coverage_percent": 0,
        "invalid_rows": 0,
        "missing_owner_rows": 0,
        "missing_translation_owner_rows": 0,
        "orphan_entry_rows": 0,
        "orphan_sense_rows": 0,
        "orphan_source_rows": 0,
        "duplicate_rows": 0,
        "null_sense_rows": 0,
        "auditable": not table_present,
    }
    if not table_present or missing_columns or source is None:
        return result
    result["source_valid"] = (
        source[0] == "Tatoeba"
        and source[1] == "provided"
        and source[2] in {"pending", "reviewed"}
        and isinstance(source[3], str)
        and re.fullmatch(r"[0-9a-f]{64}", source[3]) is not None
    )
    result["rows"] = conn.execute(
        "SELECT COUNT(*) FROM word_examples WHERE source_id = 'source-tatoeba-cc-sentences'"
    ).fetchone()[0]
    result["entries"] = conn.execute(
        "SELECT COUNT(DISTINCT entry_id) FROM word_examples WHERE source_id = 'source-tatoeba-cc-sentences'"
    ).fetchone()[0]
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'word_entries'").fetchone():
        result["total_entries"] = conn.execute("SELECT COUNT(*) FROM word_entries").fetchone()[0]
        result["orphan_entry_rows"] = conn.execute(
            "SELECT COUNT(*) FROM word_examples x LEFT JOIN word_entries e ON e.id = x.entry_id WHERE e.id IS NULL"
        ).fetchone()[0]
    if result["total_entries"]:
        result["coverage_percent"] = round(result["entries"] / result["total_entries"] * 100, 2)
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'word_senses'").fetchone():
        result["orphan_sense_rows"] = conn.execute(
            "SELECT COUNT(*) FROM word_examples x LEFT JOIN word_senses s ON s.id = x.sense_id WHERE x.sense_id IS NOT NULL AND s.id IS NULL"
        ).fetchone()[0]
    result["orphan_source_rows"] = conn.execute(
        "SELECT COUNT(*) FROM word_examples x LEFT JOIN sources s ON s.id = x.source_id WHERE s.id IS NULL"
    ).fetchone()[0]
    result["duplicate_rows"] = conn.execute(
        "SELECT COUNT(*) FROM (SELECT entry_id, sentence_id FROM word_examples GROUP BY entry_id, sentence_id HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    result["null_sense_rows"] = conn.execute(
        "SELECT COUNT(*) FROM word_examples WHERE source_id = 'source-tatoeba-cc-sentences' AND sense_id IS NULL"
    ).fetchone()[0]
    result["missing_owner_rows"] = conn.execute(
        "SELECT COUNT(*) FROM word_examples WHERE source_id = 'source-tatoeba-cc-sentences' AND trim(COALESCE(owner, '')) = ''"
    ).fetchone()[0]
    result["missing_translation_owner_rows"] = conn.execute(
        "SELECT COUNT(*) FROM word_examples WHERE source_id = 'source-tatoeba-cc-sentences' AND trim(COALESCE(translation_owner, '')) = ''"
    ).fetchone()[0]
    result["invalid_rows"] = conn.execute(
        """
        SELECT COUNT(*) FROM word_examples
        WHERE source_id = 'source-tatoeba-cc-sentences'
          AND (
            trim(sentence) = '' OR trim(COALESCE(translation_zh, '')) = ''
            OR sentence_id IS NULL OR translation_id IS NULL
            OR trim(COALESCE(owner, '')) = '' OR trim(COALESCE(translation_owner, '')) = ''
            OR trim(license) = '' OR trim(COALESCE(translation_license, '')) = ''
            OR source_url <> 'https://tatoeba.org/en/sentences/show/' || sentence_id
            OR trim(captured_at) = ''
            OR verification_status NOT IN ('pending', 'reviewed')
          )
        """
    ).fetchone()[0]
    result["auditable"] = bool(
        result["source_valid"]
        and result["rows"] > 0
        and result["invalid_rows"] == 0
        and result["orphan_entry_rows"] == 0
        and result["orphan_sense_rows"] == 0
        and result["orphan_source_rows"] == 0
        and result["duplicate_rows"] == 0
        and result["missing_owner_rows"] == 0
        and result["missing_translation_owner_rows"] == 0
    )
    return result


def run_checks(db_path: Path, report_path: Path) -> dict[str, Any]:
    # Accept the relative paths used by the project workflow and normalize them
    # before opening SQLite or writing the project-relative report field.
    db_path = Path(db_path).resolve()
    report_path = Path(report_path).resolve()
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    failures: list[str] = []
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        foreign_keys_enabled = conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        if not foreign_keys_enabled:
            failures.append("PRAGMA foreign_keys is not enabled")
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            failures.append(f"integrity_check={integrity}")
        foreign_keys = [dict(row) for row in conn.execute("PRAGMA foreign_key_check").fetchall()]
        if foreign_keys:
            failures.append(f"foreign_key_check returned {len(foreign_keys)} rows")

        units = [row[0] for row in conn.execute("SELECT title FROM units ORDER BY ordinal")]
        if units != EXPECTED_UNITS:
            failures.append(f"unexpected unit order: {units}")

        duplicate_entries = conn.execute(
            "SELECT unit_id, normalized_lemma, COUNT(*) AS n FROM word_entries GROUP BY unit_id, normalized_lemma HAVING n > 1"
        ).fetchall()
        if duplicate_entries:
            failures.append(f"duplicate unit/lemma keys: {len(duplicate_entries)}")

        textbook_unit_mismatches = conn.execute(
            """
            SELECT COUNT(*) FROM word_entries e
            JOIN units u ON u.id = e.unit_id
            WHERE e.textbook_id <> u.textbook_id
            """
        ).fetchone()[0]
        if textbook_unit_mismatches:
            failures.append(f"entry/unit textbook mismatches: {textbook_unit_mismatches}")

        official_table_present = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'official_word_list'"
        ).fetchone() is not None
        official_order = check_official_display_order(conn) if official_table_present else {
            "display_order_column_present": False,
            "missing_display_order": 0,
            "duplicate_display_order": 0,
            "non_increasing_display_order": 0,
            "lemma_order_violations": 0,
        }
        edge_tts_audio = check_edge_tts_audio(conn)
        tatoeba_examples = check_tatoeba_examples(conn)
        official_order_failures = [
            key for key in (
                "missing_display_order",
                "duplicate_display_order",
                "non_increasing_display_order",
                "lemma_order_violations",
            )
            if official_order[key]
        ]
        if official_table_present and not official_order["display_order_column_present"]:
            official_order_failures.append("display_order_column_missing")
        if official_order_failures:
            failures.append(
                "official display order invalid: " + ", ".join(official_order_failures)
            )

        unsorted = [] if official_table_present else conn.execute(
            """
            WITH ranked AS (
              SELECT e.id, e.normalized_lemma,
                     LAG(e.normalized_lemma) OVER (PARTITION BY e.unit_id ORDER BY e.rowid) AS previous_lemma
              FROM word_entries e
            )
            SELECT id FROM ranked
            WHERE previous_lemma IS NOT NULL AND normalized_lemma < previous_lemma
            """
        ).fetchall()
        if unsorted:
            failures.append(f"entries are not alphabetically sorted: {len(unsorted)}")

        missing_entry_sources = conn.execute(
            "SELECT COUNT(*) FROM word_entries e LEFT JOIN entry_sources es ON es.entry_id = e.id WHERE es.entry_id IS NULL"
        ).fetchone()[0]
        missing_sense_sources = conn.execute(
            "SELECT COUNT(*) FROM word_senses WHERE source_id IS NULL OR source_id = ''"
        ).fetchone()[0]
        missing_form_sources = conn.execute(
            "SELECT COUNT(*) FROM word_forms WHERE source_id IS NULL OR source_id = ''"
        ).fetchone()[0]
        entry_source_count = conn.execute(
            "SELECT COUNT(DISTINCT e.id) FROM word_entries e JOIN entry_sources es ON es.entry_id = e.id"
        ).fetchone()[0]
        sense_source_count = conn.execute(
            "SELECT COUNT(*) FROM word_senses WHERE trim(source_id) <> ''"
        ).fetchone()[0]
        form_source_count = conn.execute(
            "SELECT COUNT(*) FROM word_forms WHERE trim(source_id) <> ''"
        ).fetchone()[0]
        empty_senses = conn.execute(
            "SELECT COUNT(*) FROM word_senses WHERE trim(part_of_speech) = '' OR trim(definition_zh) = ''"
        ).fetchone()[0]
        duplicate_senses = conn.execute(
            """
            SELECT entry_id, part_of_speech, definition_zh, COUNT(*) AS n
            FROM word_senses
            GROUP BY entry_id, part_of_speech, definition_zh
            HAVING n > 1
            """
        ).fetchall()
        empty_forms = conn.execute(
            "SELECT COUNT(*) FROM word_forms WHERE trim(form) = '' OR trim(normalized_form) = ''"
        ).fetchone()[0]
        entries_without_senses = conn.execute(
            "SELECT COUNT(*) FROM word_entries e LEFT JOIN word_senses s ON s.entry_id = e.id WHERE s.entry_id IS NULL"
        ).fetchone()[0]
        source_license = conn.execute(
            "SELECT license, license_status FROM sources WHERE id = 'source-pep-senior-vocab-json'"
        ).fetchone()
        license_unavailable = source_license is not None and source_license[0] is None and source_license[1] == "unavailable"
        if not license_unavailable:
            failures.append("upstream source license is not explicitly recorded as unavailable")
        if missing_entry_sources or missing_sense_sources or missing_form_sources:
            failures.append("source coverage has unlinked rows")
        if empty_senses:
            failures.append(f"empty sense fields: {empty_senses}")
        if duplicate_senses:
            failures.append(f"duplicate senses: {len(duplicate_senses)}")
        if empty_forms:
            failures.append(f"empty form fields: {empty_forms}")
        if entries_without_senses:
            failures.append(f"entries without senses: {entries_without_senses}")
        if edge_tts_audio["source_present"] and (
            edge_tts_audio["entries_with_audio"] < edge_tts_audio["expected_entries"]
            or edge_tts_audio["missing_files"]
            or edge_tts_audio["bad_status"]
        ):
            failures.append(
            "edge TTS audio incomplete: "
                f"entries={edge_tts_audio['entries_with_audio']}/{edge_tts_audio['expected_entries']}, "
                f"missing_files={edge_tts_audio['missing_files']}, bad_status={edge_tts_audio['bad_status']}, "
                f"incomplete_sources={edge_tts_audio['incomplete_sources']}"
            )
        if tatoeba_examples["source_present"] and not tatoeba_examples["auditable"]:
            failures.append(
                "Tatoeba examples are not auditable: "
                f"source_valid={tatoeba_examples['source_valid']}, rows={tatoeba_examples['rows']}, "
                f"invalid_rows={tatoeba_examples['invalid_rows']}"
            )

        official_counts = {"rows": 0, "with_ipa": 0, "bad_ipa": 0, "marker_counts": {}}
        if official_table_present:
            official_counts["rows"] = conn.execute("SELECT COUNT(*) FROM official_word_list").fetchone()[0]
            official_counts["with_ipa"] = conn.execute("SELECT COUNT(*) FROM official_word_list WHERE ipa IS NOT NULL AND trim(ipa) <> ''").fetchone()[0]
            official_ipa_values = [row[0] or "" for row in conn.execute("SELECT ipa FROM official_word_list WHERE ipa IS NOT NULL")]
            official_counts["bad_ipa"] = sum(
                "__" in ipa or any(0xE000 <= ord(char) <= 0xF8FF for char in ipa)
                for ipa in official_ipa_values
            )
            official_counts["marker_counts"] = {
                row[0] or "none": row[1]
                for row in conn.execute("SELECT unit_marker, COUNT(*) FROM official_word_list GROUP BY unit_marker ORDER BY unit_marker")
            }
            if official_counts["bad_ipa"]:
                failures.append(f"official IPA contains legacy/private markers: {official_counts['bad_ipa']}")

        counts = {
            "textbooks": conn.execute("SELECT COUNT(*) FROM textbooks").fetchone()[0],
            "units": conn.execute("SELECT COUNT(*) FROM units").fetchone()[0],
            "entries": conn.execute("SELECT COUNT(*) FROM word_entries").fetchone()[0],
            "senses": conn.execute("SELECT COUNT(*) FROM word_senses").fetchone()[0],
            "forms": conn.execute("SELECT COUNT(*) FROM word_forms").fetchone()[0],
            "pronunciations": conn.execute("SELECT COUNT(*) FROM pronunciations").fetchone()[0],
            "audio_enrichments": conn.execute("SELECT COUNT(*) FROM pronunciation_enrichments").fetchone()[0],
            "rejections": conn.execute("SELECT COUNT(*) FROM import_rejections").fetchone()[0],
            "examples": tatoeba_examples["rows"],
        }
        entries_by_unit = {
            row["title"]: row["count"]
            for row in conn.execute(
                """
                SELECT u.title, COUNT(e.id) AS count
                FROM units u LEFT JOIN word_entries e ON e.unit_id = u.id
                GROUP BY u.id ORDER BY u.ordinal
                """
            )
        }
        source_coverage = {
            "entries_with_entry_source": {
                "count": entry_source_count,
                "total": counts["entries"],
                "percent": round(entry_source_count / counts["entries"] * 100, 2) if counts["entries"] else 0,
            },
            "senses_with_source": {
                "count": sense_source_count,
                "total": counts["senses"],
                "percent": round(sense_source_count / counts["senses"] * 100, 2) if counts["senses"] else 0,
            },
            "forms_with_source": {
                "count": form_source_count,
                "total": counts["forms"],
                "percent": round(form_source_count / counts["forms"] * 100, 2) if counts["forms"] else 0,
            },
        }
        report = {
            "generated_at": now(),
            "database": str(db_path.relative_to(ROOT)),
            "status": "pass" if not failures else "fail",
            "checks": {
                "sqlite_integrity": integrity == "ok",
                "foreign_keys_enabled": foreign_keys_enabled,
                "foreign_keys": not foreign_keys,
                "expected_unit_order": units == EXPECTED_UNITS,
                "unique_lemma_per_unit": not duplicate_entries,
                "entry_unit_textbook_consistency": textbook_unit_mismatches == 0,
                "alphabetical_entry_order": (
                    not unsorted
                    and not official_order["lemma_order_violations"]
                ),
                "entries_have_senses": entries_without_senses == 0,
                "sense_fields_non_empty": empty_senses == 0,
                "unique_senses": not duplicate_senses,
                "form_fields_non_empty": empty_forms == 0,
                "upstream_license_unavailable_recorded": license_unavailable,
                "official_word_list_present": official_table_present,
                "official_ipa_clean": official_counts["bad_ipa"] == 0,
                "official_display_order_strict": (
                    not official_order_failures
                ) if official_table_present else True,
                "official_display_order_matches_normalized_lemma": (
                    official_order["lemma_order_violations"] == 0
                ) if official_table_present else True,
                "edge_tts_audio_complete": (
                    not edge_tts_audio["source_present"]
                    or (
                        edge_tts_audio["entries_with_audio"] == edge_tts_audio["expected_entries"]
                        and edge_tts_audio["missing_files"] == 0
                        and edge_tts_audio["bad_status"] == 0
                        and not edge_tts_audio["incomplete_sources"]
                    )
                ),
                "tatoeba_examples_auditable": tatoeba_examples["auditable"],
            },
            "counts": counts,
            "entries_by_unit": entries_by_unit,
            "source_coverage": source_coverage,
            "official": official_counts,
            "official_display_order": official_order,
            "edge_tts_audio": edge_tts_audio,
            "tatoeba_examples": tatoeba_examples,
            "failures": failures,
            "notes": [
                "A passing integrity/coverage check does not turn the internet-collected source into an official textbook source.",
                "The database intentionally contains pending records and a rejected malformed source row.",
                "When official enrichment is present, entries added or moved from the browser snapshot do not have meaningful SQLite rowid insertion order; unit/lemma uniqueness and source links remain enforced.",
            ],
        }
    finally:
        conn.close()

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if failures:
        raise SystemExit("; ".join(failures))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    report = run_checks(args.db, args.report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
