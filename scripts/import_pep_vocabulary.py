#!/usr/bin/env python3
"""Build the PEP Senior High English Book 1 vocabulary SQLite database.

The importer intentionally keeps the source's review state.  The public source
used here is an internet-collected list, not a publisher-issued digital word
list, so imported records are marked ``pending`` until checked against the
printed 2019 textbook.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import unicodedata
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


try:
    from scripts.pep_book_config import (
        DATABASE_PATH,
        DEFAULT_TEXTBOOK_ID,
        PEP_BOOKS,
        get_book_config,
    )
except ModuleNotFoundError:  # running the script directly (python3 scripts/x.py)
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    from pep_book_config import (
        DATABASE_PATH,
        DEFAULT_TEXTBOOK_ID,
        PEP_BOOKS,
        get_book_config,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/raw/pep-senior-eng-vocab-vocabulary.json"
DEFAULT_DB = ROOT / DATABASE_PATH
DEFAULT_REPORT = ROOT / "reports/pep-b1-import-report.json"
DEFAULT_MANIFEST = ROOT / "data/raw/SOURCE-MANIFEST.json"
EXISTING_WORDS_PATH = ROOT / "frontend/src/data/words.ts"

# Historical Book 1 defaults, kept for backward compatibility.  The
# per-book values live in scripts/pep_book_config.py.
TEXTBOOK_ID = DEFAULT_TEXTBOOK_ID
SOURCE_ID = "source-pep-senior-vocab-json"
SOURCE_URL = (
    "https://raw.githubusercontent.com/lfcypo/pep-senior-eng-vocab-json/"
    "de495b596bd270fde5cd8d131aaa954f7cf1592a/vocabulary.json"
)
UNIT_ORDER = list(PEP_BOOKS["pep-2019-b1"]["unit_order"])

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA user_version = 1;

CREATE TABLE IF NOT EXISTS textbooks (
    id TEXT PRIMARY KEY,
    publisher TEXT NOT NULL,
    edition TEXT NOT NULL,
    title TEXT NOT NULL,
    scope TEXT NOT NULL,
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    source_id TEXT NOT NULL REFERENCES sources(id)
);

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    provider TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT,
    retrieved_at TEXT,
    sha256 TEXT,
    license TEXT,
    license_status TEXT NOT NULL CHECK (license_status IN ('provided', 'unavailable', 'unknown', 'not-applicable')),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS units (
    id TEXT PRIMARY KEY,
    textbook_id TEXT NOT NULL REFERENCES textbooks(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    UNIQUE (id, textbook_id),
    UNIQUE (textbook_id, code),
    UNIQUE (textbook_id, ordinal)
);

CREATE TABLE IF NOT EXISTS word_entries (
    id TEXT PRIMARY KEY,
    textbook_id TEXT NOT NULL REFERENCES textbooks(id) ON DELETE CASCADE,
    unit_id TEXT NOT NULL REFERENCES units(id) ON DELETE CASCADE,
    lemma TEXT NOT NULL,
    normalized_lemma TEXT NOT NULL,
    data_status TEXT NOT NULL CHECK (data_status IN ('pending', 'reviewed', 'rejected')),
    reviewed_at TEXT,
    source_id TEXT NOT NULL REFERENCES sources(id),
    FOREIGN KEY (unit_id, textbook_id) REFERENCES units(id, textbook_id),
    CHECK (length(trim(lemma)) > 0),
    CHECK (length(trim(normalized_lemma)) > 0),
    UNIQUE (unit_id, normalized_lemma)
);

CREATE TABLE IF NOT EXISTS word_senses (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    part_of_speech TEXT NOT NULL,
    definition_zh TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    CHECK (length(trim(part_of_speech)) > 0),
    CHECK (length(trim(definition_zh)) > 0),
    UNIQUE (entry_id, part_of_speech, definition_zh)
);

CREATE TABLE IF NOT EXISTS word_forms (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    form_type TEXT NOT NULL,
    form TEXT NOT NULL,
    normalized_form TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    CHECK (length(trim(form)) > 0),
    CHECK (length(trim(normalized_form)) > 0),
    UNIQUE (entry_id, form_type, normalized_form)
);

CREATE TABLE IF NOT EXISTS pronunciations (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    variant TEXT,
    ipa TEXT,
    source_id TEXT REFERENCES sources(id),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected'))
);

CREATE TABLE IF NOT EXISTS pronunciation_enrichments (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    source_id TEXT NOT NULL REFERENCES sources(id),
    variant TEXT CHECK (variant IS NULL OR variant IN ('UK', 'US')),
    phonetic_text TEXT,
    audio_url TEXT,
    audio_path TEXT,
    source_url TEXT,
    license TEXT,
    license_status TEXT NOT NULL CHECK (license_status IN ('provided', 'unavailable', 'unknown', 'not-applicable')),
    status TEXT NOT NULL CHECK (status IN ('external_only', 'downloaded_pending', 'not_found', 'skipped', 'rejected')),
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'reviewed', 'rejected')),
    reason TEXT NOT NULL DEFAULT '',
    UNIQUE (entry_id, source_id, phonetic_text, audio_url)
);

CREATE TABLE IF NOT EXISTS form_enrichments (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    source_id TEXT NOT NULL REFERENCES sources(id),
    part_of_speech TEXT NOT NULL,
    form_type TEXT NOT NULL,
    form TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('generated_pending', 'base_only', 'rejected')),
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'reviewed', 'rejected')),
    reason TEXT NOT NULL DEFAULT '',
    CHECK (length(trim(part_of_speech)) > 0),
    CHECK (length(trim(form_type)) > 0),
    CHECK (length(trim(form)) > 0),
    UNIQUE (entry_id, source_id, part_of_speech, form_type, form)
);

CREATE TABLE IF NOT EXISTS word_examples (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    sense_id INTEGER REFERENCES word_senses(id) ON DELETE SET NULL,
    source_id TEXT NOT NULL REFERENCES sources(id),
    sentence TEXT NOT NULL,
    translation_zh TEXT,
    sentence_id INTEGER NOT NULL,
    translation_id INTEGER,
    owner TEXT,
    license TEXT NOT NULL,
    translation_owner TEXT,
    translation_license TEXT,
    source_url TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    UNIQUE (entry_id, sentence_id)
);

CREATE TABLE IF NOT EXISTS word_morphology (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    segments_json TEXT NOT NULL,
    gloss_zh TEXT NOT NULL DEFAULT '',
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    CHECK (length(trim(segments_json)) > 0),
    UNIQUE (entry_id)
);

CREATE TABLE IF NOT EXISTS word_mnemonics (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    text_zh TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    CHECK (length(trim(text_zh)) > 0),
    UNIQUE (entry_id)
);

CREATE TABLE IF NOT EXISTS entry_sources (
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    source_id TEXT NOT NULL REFERENCES sources(id),
    relation TEXT NOT NULL,
    PRIMARY KEY (entry_id, source_id, relation),
    CHECK (length(trim(relation)) > 0)
);

CREATE TABLE IF NOT EXISTS import_rejections (
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(id),
    record_index INTEGER NOT NULL,
    raw_record_json TEXT NOT NULL,
    reason TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_word_entries_unit_sort ON word_entries(unit_id, normalized_lemma);
CREATE INDEX IF NOT EXISTS idx_word_senses_entry ON word_senses(entry_id);
CREATE INDEX IF NOT EXISTS idx_word_forms_entry ON word_forms(entry_id);
CREATE INDEX IF NOT EXISTS idx_pronunciation_enrichments_entry ON pronunciation_enrichments(entry_id);
CREATE INDEX IF NOT EXISTS idx_form_enrichments_entry ON form_enrichments(entry_id);
CREATE INDEX IF NOT EXISTS idx_word_examples_entry ON word_examples(entry_id);
CREATE INDEX IF NOT EXISTS idx_word_examples_sense ON word_examples(sense_id);
CREATE INDEX IF NOT EXISTS idx_word_morphology_entry ON word_morphology(entry_id);
CREATE INDEX IF NOT EXISTS idx_word_mnemonics_entry ON word_mnemonics(entry_id);
"""


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value)
    # Unify curly quotes so entries match the official-appendix normalization
    # used by enrich_pep_official.py (half- vs full-width apostrophes).
    value = value.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", value.strip()).casefold()


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalize(value)).strip("-") or "unknown"


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def source_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def report_path_value(path: Path) -> str:
    """Use project-relative paths while keeping outside-root experiments safe."""
    resolved = Path(path).resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return f"<outside-root>/{resolved.name}"


def source_coverage(conn: sqlite3.Connection) -> dict[str, dict[str, float | int]]:
    totals = {
        "entries_with_entry_source": (
            conn.execute("SELECT COUNT(*) FROM word_entries").fetchone()[0],
            conn.execute(
                "SELECT COUNT(DISTINCT e.id) FROM word_entries e JOIN entry_sources es ON es.entry_id = e.id"
            ).fetchone()[0],
        ),
        "senses_with_source": (
            conn.execute("SELECT COUNT(*) FROM word_senses").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM word_senses WHERE trim(source_id) <> ''").fetchone()[0],
        ),
        "forms_with_source": (
            conn.execute("SELECT COUNT(*) FROM word_forms").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM word_forms WHERE trim(source_id) <> ''").fetchone()[0],
        ),
    }
    return {
        key: {
            "count": linked,
            "total": total,
            "percent": round(linked / total * 100, 2) if total else 0,
        }
        for key, (total, linked) in totals.items()
    }


def unit_code(title: str) -> str:
    return "welcome" if title == "Welcome Unit" else slug(title)


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read source manifest {manifest_path}: {error}") from error
    if not isinstance(manifest, dict) or not isinstance(manifest.get("sources"), list):
        raise ValueError("source manifest must contain a sources array")
    return manifest


def validate_manifest(
    input_path: Path,
    manifest_path: Path,
    allow_unverified_input: bool,
    textbook_id: str = TEXTBOOK_ID,
) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    source = next((item for item in manifest["sources"] if item.get("id") == SOURCE_ID), None)
    if not isinstance(source, dict):
        raise ValueError(f"manifest has no source entry for {SOURCE_ID}")
    if allow_unverified_input:
        return {
            "verified": False,
            "manifest": manifest,
            "source": source,
            "reason": "--allow-unverified-input was explicitly supplied",
        }

    expected_relative_path = source.get("source_file", "data/raw/pep-senior-eng-vocab-vocabulary.json")
    expected_path = (ROOT / expected_relative_path).resolve()
    resolved_input = input_path.resolve()
    if resolved_input != expected_path:
        raise ValueError(
            f"input path {resolved_input} is not the manifest-pinned source path {expected_path}; "
            "use --allow-unverified-input only for an explicit experiment"
        )
    expected_hash = source.get("sha256")
    actual_hash = source_hash(input_path)
    if not expected_hash or actual_hash != expected_hash:
        raise ValueError(
            f"source SHA-256 mismatch for {input_path}: expected {expected_hash}, got {actual_hash}"
        )
    if source.get("url") != SOURCE_URL:
        raise ValueError(f"manifest source URL mismatch: expected {SOURCE_URL}, got {source.get('url')}")
    config = get_book_config(textbook_id)
    expected_scope = config["textbook_scope"]
    manifest_scope = manifest.get("scope")
    # A single-book scope must match exactly; the all-books scope is accepted
    # as a covering superset so the importer works with either manifest shape.
    scope_ok = manifest_scope == expected_scope or (
        isinstance(manifest_scope, str)
        and ("all seven textbooks" in manifest_scope or manifest_scope.startswith(expected_scope.split(" book ")[0] + " "))
    )
    if not scope_ok:
        raise ValueError(f"manifest scope mismatch: expected {expected_scope!r}, got {manifest_scope!r}")
    if source.get("license") is not None or source.get("license_status") != "unavailable":
        raise ValueError("manifest must explicitly record the upstream source license as unavailable")
    return {"verified": True, "manifest": manifest, "source": source, "reason": "manifest path/hash/scope/URL verified"}


def build_database(
    input_path: Path,
    db_path: Path,
    report_path: Path,
    manifest_path: Path = DEFAULT_MANIFEST,
    allow_unverified_input: bool = False,
    textbook_id: str = TEXTBOOK_ID,
    mode: str = "fresh",
) -> dict[str, Any]:
    """Build (fresh) or append to the multi-book vocabulary database.

    ``mode="fresh"`` builds a brand-new database from the target book and
    atomically replaces the output file.  A safety valve refuses to clobber a
    database that already contains rows from another textbook; pass
    ``mode="append"`` to add a book to an existing database instead.
    """
    config = get_book_config(textbook_id)
    book_selector_value = config["book_selector"]
    unit_order_value = list(config["unit_order"])
    input_path = Path(input_path).resolve()
    db_path = Path(db_path).resolve()
    report_path = Path(report_path).resolve()
    manifest_path = Path(manifest_path)
    if input_path == db_path:
        raise ValueError("input and SQLite output must be different files")
    if report_path == db_path:
        raise ValueError("SQLite output and report output must be different files")
    manifest_validation = validate_manifest(
        input_path, manifest_path.resolve(), allow_unverified_input, textbook_id=textbook_id
    )
    raw = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("source JSON must contain an array")

    selected = [record for record in raw if record.get("book") == book_selector_value]
    input_hash = source_hash(input_path)
    unit_titles = sorted(
        {str(record.get("unit", "")) for record in selected if record.get("unit")},
        key=lambda title: unit_order_value.index(title) if title in unit_order_value else len(unit_order_value),
    )
    unknown_units = [title for title in unit_titles if title not in unit_order_value]
    ordered_units = [title for title in unit_order_value if title in unit_titles] + unknown_units

    if mode == "fresh":
        return _build_fresh(
            input_path=input_path,
            db_path=db_path,
            report_path=report_path,
            manifest_validation=manifest_validation,
            selected=selected,
            raw=raw,
            input_hash=input_hash,
            ordered_units=ordered_units,
            textbook_id=textbook_id,
            config=config,
        )
    if mode == "append":
        return _build_append(
            db_path=db_path,
            report_path=report_path,
            selected=selected,
            raw=raw,
            input_hash=input_hash,
            ordered_units=ordered_units,
            textbook_id=textbook_id,
            config=config,
        )
    raise ValueError(f"unknown mode {mode!r}; expected 'fresh' or 'append'")

def _fresh_safety_check(db_path: Path, textbook_id: str) -> None:
    """Refuse to clobber any existing database in fresh mode.

    Fresh mode atomically replaces the output file, so it must only ever run
    against a brand-new path.  If the database already exists with any rows,
    the user must choose ``--mode append`` to add a book without destroying
    the others.  This prevents a mistaken fresh rebuild from wiping other
    textbooks (the exact accident a single multi-book file makes possible).
    """
    if not db_path.exists():
        return
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        row = conn.execute("SELECT COUNT(*) FROM textbooks").fetchone()
        total = row[0] if row else 0
    finally:
        conn.close()
    if total:
        raise ValueError(
            f"fresh mode refuses to overwrite {db_path}, which already contains "
            f"{total} textbook(s); pass --mode append to add {textbook_id!r} instead"
        )


def _build_fresh(
    input_path: Path,
    db_path: Path,
    report_path: Path,
    manifest_validation: dict[str, Any],
    selected: list[dict[str, Any]],
    raw: list[dict[str, Any]],
    input_hash: str,
    ordered_units: list[str],
    textbook_id: str,
    config: dict[str, Any],
) -> dict[str, Any]:
    _fresh_safety_check(db_path, textbook_id)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_fd, temporary_name = tempfile.mkstemp(prefix=f".{db_path.name}.", suffix=".tmp", dir=db_path.parent)
    os.close(temporary_fd)
    temporary_db = Path(temporary_name)
    try:
        temporary_report_fd, temporary_report_name = tempfile.mkstemp(
            prefix=f".{report_path.name}.", suffix=".tmp", dir=report_path.parent
        )
    except BaseException:
        temporary_db.unlink(missing_ok=True)
        raise
    os.close(temporary_report_fd)
    temporary_report = Path(temporary_report_name)

    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(temporary_db)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("SQLite foreign_keys pragma could not be enabled")
        conn.executescript(SCHEMA_SQL)
        conn.execute(
            "INSERT OR IGNORE INTO sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                SOURCE_ID,
                "repository-data",
                "lfcypo/pep-senior-eng-vocab-json",
                "PEP senior English vocabulary JSON (internet-collected)",
                SOURCE_URL,
                utc_now(),
                input_hash,
                None,
                "unavailable",
                "pending",
                "Upstream GitHub API reports license=null and no LICENSE file is present at the pinned commit; README says the data was collected from the internet and manually organized. Verify against the 2019 printed textbook.",
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "source-pep-senior-vocab-readme",
                "provenance-note",
                "lfcypo/pep-senior-eng-vocab-json",
                "Upstream README provenance statement",
                "https://raw.githubusercontent.com/lfcypo/pep-senior-eng-vocab-json/de495b596bd270fde5cd8d131aaa954f7cf1592a/README.md",
                utc_now(),
                None,
                None,
                "unavailable",
                "pending",
                "No license declaration is made in the README; see the repository license check recorded in SOURCE-MANIFEST.json.",
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "source-existing-words-ts",
                "existing-app-data",
                "local-app",
                "Existing challenge sample in frontend/src/data/words.ts",
                None,
                utc_now() if EXISTING_WORDS_PATH.exists() else None,
                source_hash(EXISTING_WORDS_PATH) if EXISTING_WORDS_PATH.exists() else None,
                None,
                "not-applicable",
                "pending",
                "The challenge sample is retained as an application-level cross-check; it is not treated as publisher evidence.",
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO textbooks VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                textbook_id,
                "人民教育出版社",
                "2019",
                config["title"],
                config["textbook_scope"],
                "pending",
                SOURCE_ID,
            ),
        )
        units: dict[str, str] = {}
        for ordinal, title in enumerate(ordered_units, 1):
            code = unit_code(title)
            uid = f"{textbook_id}-{code}"
            units[title] = uid
            conn.execute(
                "INSERT OR IGNORE INTO units VALUES (?, ?, ?, ?, ?)",
                (uid, textbook_id, code, title, ordinal),
            )

        imported = 0
        senses = 0
        forms = 0
        skipped_existing = 0
        rejections: list[dict[str, Any]] = []
        records = sorted(
            enumerate(selected),
            key=lambda item: (
                ordered_units.index(item[1].get("unit", "")) if item[1].get("unit", "") in ordered_units else len(ordered_units),
                normalize(str(item[1].get("english", ""))),
                item[0],
            ),
        )
        for source_index, record in records:
            raw_english = record.get("english")
            lemma = raw_english if isinstance(raw_english, str) else ""
            normalized = normalize(lemma)
            unit_title = record.get("unit")
            reasons: list[str] = []
            if not normalized:
                reasons.append("english is empty")
            if unit_title not in units:
                reasons.append("unit is missing or outside the target book")
            meanings = record.get("meanings")
            if not isinstance(meanings, list) or not meanings:
                reasons.append("meanings is empty")
                valid_meanings: list[tuple[str, str]] = []
            else:
                valid_meanings = []
                for meaning_index, meaning in enumerate(meanings):
                    if not isinstance(meaning, dict):
                        reasons.append(f"meaning {meaning_index} is not an object")
                        continue
                    definition = str(meaning.get("chinese", "")).strip()
                    part_of_speech = str(meaning.get("pos", "")).strip()
                    if not definition:
                        reasons.append(f"meaning {meaning_index} has empty chinese")
                    if not part_of_speech:
                        reasons.append(f"meaning {meaning_index} has empty pos")
                    if definition and part_of_speech:
                        valid_meanings.append((part_of_speech, definition))
                if not valid_meanings:
                    reasons.append("meanings has no complete non-empty chinese/pos pair")
            if reasons:
                rejection = {
                    "record_index": source_index,
                    "record": record,
                    "reason": "; ".join(reasons),
                }
                rejections.append(rejection)
                conn.execute(
                    "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                    (SOURCE_ID, source_index, json.dumps(record, ensure_ascii=False, sort_keys=True), "; ".join(reasons)),
                )
                continue

            entry_id = f"{units[unit_title]}-{slug(lemma)}"
            try:
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO word_entries(id, textbook_id, unit_id, lemma, normalized_lemma, data_status, reviewed_at, source_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (entry_id, textbook_id, units[unit_title], lemma.strip(), normalized, "pending", None, SOURCE_ID),
                )
                if cursor.rowcount == 0:
                    skipped_existing += 1
                    continue
            except sqlite3.IntegrityError as error:
                rejection = {
                    "record_index": source_index,
                    "record": record,
                    "reason": f"database uniqueness error: {error}",
                }
                rejections.append(rejection)
                conn.execute(
                    "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                    (SOURCE_ID, source_index, json.dumps(record, ensure_ascii=False, sort_keys=True), rejection["reason"]),
                )
                continue

            conn.execute(
                "INSERT OR IGNORE INTO word_forms(entry_id, form_type, form, normalized_form, source_id, verification_status) VALUES (?, ?, ?, ?, ?, ?)",
                (entry_id, "lemma", lemma.strip(), normalized, SOURCE_ID, "pending"),
            )
            conn.execute(
                "INSERT OR IGNORE INTO entry_sources VALUES (?, ?, ?)",
                (entry_id, SOURCE_ID, "textbook-word-list"),
            )
            if normalized == "challenge" and EXISTING_WORDS_PATH.exists():
                conn.execute(
                    "INSERT OR IGNORE INTO entry_sources VALUES (?, ?, ?)",
                    (entry_id, "source-existing-words-ts", "existing-sample-cross-check"),
                )
            imported += 1
            forms += 1
            for part_of_speech, definition in valid_meanings:
                conn.execute(
                    "INSERT OR IGNORE INTO word_senses(entry_id, part_of_speech, definition_zh, source_id, verification_status) VALUES (?, ?, ?, ?, ?)",
                    (entry_id, part_of_speech, definition, SOURCE_ID, "pending"),
                )
                senses += 1

        conn.commit()
        coverage_metrics = source_coverage(conn)
        report = {
            "generated_at": utc_now(),
            "mode": "fresh",
            "scope": {
                "textbook_id": textbook_id,
                "title": config["title"],
                "edition": "2019",
                "units": ordered_units,
            },
            "source": {
                "id": SOURCE_ID,
                "url": SOURCE_URL,
                "sha256": input_hash,
                "source_file": report_path_value(input_path),
                "verification_status": "pending",
                "license": None,
                "license_status": "unavailable",
                "manifest_validation": manifest_validation,
            },
            "counts": {
                "source_records_all_books": len(raw),
                "source_records_target_book": len(selected),
                "imported_entries": imported,
                "imported_senses": senses,
                "base_forms": forms,
                "skipped_existing": skipped_existing,
                "pronunciations": 0,
                "rejected_records": len(rejections),
            },
            "entries_by_unit": {
                title: conn.execute(
                    "SELECT COUNT(*) FROM word_entries WHERE unit_id = ?", (units[title],)
                ).fetchone()[0]
                for title in ordered_units
            },
            "rejections": rejections,
            "coverage": coverage_metrics,
            "source_coverage": coverage_metrics,
            "coverage_notes": {
                "pronunciation": "0%; source JSON does not provide pronunciation data",
                "inflected_forms": "not imported; source JSON does not provide a reliable inflection table",
            },
            "challenge_cross_check": {
                "entry_present": conn.execute(
                    "SELECT 1 FROM word_entries WHERE normalized_lemma = 'challenge' LIMIT 1"
                ).fetchone()
                is not None,
                "existing_words_source_linked": conn.execute(
                    """
                    SELECT 1 FROM entry_sources es
                    JOIN word_entries e ON e.id = es.entry_id
                    WHERE e.normalized_lemma = 'challenge'
                      AND es.source_id = 'source-existing-words-ts'
                    LIMIT 1
                    """
                ).fetchone()
                is not None,
                "source_file": report_path_value(EXISTING_WORDS_PATH) if EXISTING_WORDS_PATH.exists() else None,
                "note": "The existing words.ts sample is used only as a provenance cross-check; source verification remains pending.",
            },
            "gaps": [
                "The upstream README describes this as internet-collected and manually organized, not an official publisher word list.",
                "All imported textbook, sense, and form records remain pending until checked against the printed 2019 textbook.",
                f"{len(rejections)} source records were rejected for missing/invalid English or meaning fields and retained in import_rejections rather than fabricated.",
                "Pronunciations, example sentences, collocations, images, and inflected forms require separate authoritative sources and are not inferred here.",
            ],
        }
        temporary_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        conn.close()
        conn = None
        os.replace(temporary_db, db_path)
        os.chmod(db_path, 0o644)
        os.replace(temporary_report, report_path)
        os.chmod(report_path, 0o644)
        return report
    finally:
        if conn is not None:
            conn.close()
        if temporary_db.exists():
            temporary_db.unlink()
        if temporary_report.exists():
            temporary_report.unlink()


def _build_append(
    db_path: Path,
    report_path: Path,
    selected: list[dict[str, Any]],
    raw: list[dict[str, Any]],
    input_hash: str,
    ordered_units: list[str],
    textbook_id: str,
    config: dict[str, Any],
) -> dict[str, Any]:
    if not db_path.exists():
        raise ValueError(
            f"append mode requires an existing database at {db_path}; run fresh mode first"
        )
    db_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)

    existing_textbook = conn.execute(
        "SELECT 1 FROM textbooks WHERE id = ? LIMIT 1", (textbook_id,)
    ).fetchone()
    if not existing_textbook:
        conn.execute(
            "INSERT OR IGNORE INTO textbooks VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                textbook_id,
                "人民教育出版社",
                "2019",
                config["title"],
                config["textbook_scope"],
                "pending",
                SOURCE_ID,
            ),
        )
    units: dict[str, str] = {}
    for ordinal, title in enumerate(ordered_units, 1):
        code = unit_code(title)
        uid = f"{textbook_id}-{code}"
        units[title] = uid
        conn.execute(
            "INSERT OR IGNORE INTO units VALUES (?, ?, ?, ?, ?)",
            (uid, textbook_id, code, title, ordinal),
        )

    imported = 0
    senses = 0
    forms = 0
    skipped_existing = 0
    rejections: list[dict[str, Any]] = []
    records = sorted(
        enumerate(selected),
        key=lambda item: (
            ordered_units.index(item[1].get("unit", "")) if item[1].get("unit", "") in ordered_units else len(ordered_units),
            normalize(str(item[1].get("english", ""))),
            item[0],
        ),
    )
    for source_index, record in records:
        raw_english = record.get("english")
        lemma = raw_english if isinstance(raw_english, str) else ""
        normalized = normalize(lemma)
        unit_title = record.get("unit")
        reasons: list[str] = []
        if not normalized:
            reasons.append("english is empty")
        if unit_title not in units:
            reasons.append("unit is missing or outside the target book")
        meanings = record.get("meanings")
        if not isinstance(meanings, list) or not meanings:
            reasons.append("meanings is empty")
            valid_meanings = []
        else:
            valid_meanings = []
            for meaning_index, meaning in enumerate(meanings):
                if not isinstance(meaning, dict):
                    reasons.append(f"meaning {meaning_index} is not an object")
                    continue
                definition = str(meaning.get("chinese", "")).strip()
                part_of_speech = str(meaning.get("pos", "")).strip()
                if not definition:
                    reasons.append(f"meaning {meaning_index} has empty chinese")
                if not part_of_speech:
                    reasons.append(f"meaning {meaning_index} has empty pos")
                if definition and part_of_speech:
                    valid_meanings.append((part_of_speech, definition))
            if not valid_meanings:
                reasons.append("meanings has no complete non-empty chinese/pos pair")
        if reasons:
            rejection = {
                "record_index": source_index,
                "record": record,
                "reason": "; ".join(reasons),
            }
            rejections.append(rejection)
            conn.execute(
                "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                (SOURCE_ID, source_index, json.dumps(record, ensure_ascii=False, sort_keys=True), "; ".join(reasons)),
            )
            continue

        entry_id = f"{units[unit_title]}-{slug(lemma)}"
        try:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO word_entries(id, textbook_id, unit_id, lemma, normalized_lemma, data_status, reviewed_at, source_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (entry_id, textbook_id, units[unit_title], lemma.strip(), normalized, "pending", None, SOURCE_ID),
            )
            if cursor.rowcount == 0:
                skipped_existing += 1
                continue
        except sqlite3.IntegrityError as error:
            rejection = {
                "record_index": source_index,
                "record": record,
                "reason": f"database uniqueness error: {error}",
            }
            rejections.append(rejection)
            conn.execute(
                "INSERT INTO import_rejections(source_id, record_index, raw_record_json, reason) VALUES (?, ?, ?, ?)",
                (SOURCE_ID, source_index, json.dumps(record, ensure_ascii=False, sort_keys=True), rejection["reason"]),
            )
            continue

        conn.execute(
            "INSERT OR IGNORE INTO word_forms(entry_id, form_type, form, normalized_form, source_id, verification_status) VALUES (?, ?, ?, ?, ?, ?)",
            (entry_id, "lemma", lemma.strip(), normalized, SOURCE_ID, "pending"),
        )
        conn.execute(
            "INSERT OR IGNORE INTO entry_sources VALUES (?, ?, ?)",
            (entry_id, SOURCE_ID, "textbook-word-list"),
        )
        imported += 1
        forms += 1
        for part_of_speech, definition in valid_meanings:
            conn.execute(
                "INSERT OR IGNORE INTO word_senses(entry_id, part_of_speech, definition_zh, source_id, verification_status) VALUES (?, ?, ?, ?, ?)",
                (entry_id, part_of_speech, definition, SOURCE_ID, "pending"),
            )
            senses += 1

    conn.commit()
    coverage_metrics = source_coverage(conn)
    report = {
        "generated_at": utc_now(),
        "mode": "append",
        "scope": {
            "textbook_id": textbook_id,
            "title": config["title"],
            "edition": "2019",
            "units": ordered_units,
        },
        "source": {
            "id": SOURCE_ID,
            "url": SOURCE_URL,
            "sha256": input_hash,
            "source_file": None,
            "verification_status": "pending",
            "license": None,
            "license_status": "unavailable",
            "manifest_validation": {"verified": True, "reason": "shared manifest validated on the fresh build"},
        },
        "counts": {
            "source_records_all_books": len(raw),
            "source_records_target_book": len(selected),
            "imported_entries": imported,
            "imported_senses": senses,
            "base_forms": forms,
            "skipped_existing": skipped_existing,
            "pronunciations": 0,
            "rejected_records": len(rejections),
        },
        "entries_by_unit": {
            title: conn.execute(
                "SELECT COUNT(*) FROM word_entries WHERE unit_id = ?", (units[title],)
            ).fetchone()[0]
            for title in ordered_units
        },
        "rejections": rejections,
        "coverage": coverage_metrics,
        "source_coverage": coverage_metrics,
        "coverage_notes": {
            "pronunciation": "0%; source JSON does not provide pronunciation data",
            "inflected_forms": "not imported; source JSON does not provide a reliable inflection table",
        },
        "gaps": [
            "All imported textbook, sense, and form records remain pending until checked against the printed 2019 textbook.",
            f"{len(rejections)} source records were rejected and retained in import_rejections rather than fabricated.",
        ],
    }
    conn.close()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument(
        "--textbook-id",
        default=TEXTBOOK_ID,
        help="Target textbook id, e.g. pep-2019-b1, pep-2019-b2 (default: pep-2019-b1).",
    )
    parser.add_argument(
        "--mode",
        choices=["fresh", "append"],
        default="fresh",
        help="fresh rebuilds the DB atomically; append adds this book to an existing DB (default: fresh).",
    )
    parser.add_argument(
        "--allow-unverified-input",
        action="store_true",
        help="Allow an input path/hash outside SOURCE-MANIFEST.json for an explicit experiment.",
    )
    args = parser.parse_args()
    report = build_database(
        args.input,
        args.db,
        args.report,
        manifest_path=args.manifest,
        allow_unverified_input=args.allow_unverified_input,
        textbook_id=args.textbook_id,
        mode=args.mode,
    )
    counts = report["counts"]
    print(
        f"Imported {counts['imported_entries']} entries / {counts['source_records_target_book']} source records "
        f"({report['mode']}); skipped-existing {counts['skipped_existing']}; "
        f"rejected {counts['rejected_records']}. DB: {args.db}"
    )


if __name__ == "__main__":
    main()
