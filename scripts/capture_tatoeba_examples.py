#!/usr/bin/env python3
"""Capture auditable Tatoeba examples and import a manifest-pinned snapshot."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import random
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "db/pep_senior_high_english.sqlite"
DEFAULT_SNAPSHOT = ROOT / "data/raw/pep-b1-tatoeba-examples.json"
DEFAULT_MANIFEST = ROOT / "data/raw/SOURCE-MANIFEST.json"
DEFAULT_REPORT = ROOT / "reports/pep-b1-tatoeba-examples-report.json"

SOURCE_ID = "source-tatoeba-cc-sentences"
PROVIDER = "Tatoeba"
API_URL = "https://api.tatoeba.org/v1/sentences"
SENTENCE_URL = "https://tatoeba.org/en/sentences/show/{sentence_id}"
USER_AGENT = "gaozhong-english/0.1 (local educational vocabulary capture)"


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def search_query(lemma: str) -> str:
    query = re.sub(r"\([^)]*\)", " ", lemma)
    query = re.sub(r"\b(?:sb|sth)\.?\b", " ", query, flags=re.IGNORECASE)
    query = query.replace("...", " ").replace("…", " ")
    return re.sub(r"\s+", " ", query).strip(" ,.;") or lemma.strip()


def _lemma_pattern(lemma: str) -> re.Pattern[str]:
    template = re.sub(r"\([^)]*\)", " ", lemma)
    template = re.sub(r"\b(?:sb|sth)\.?\b", " ", template, flags=re.IGNORECASE)
    separator = r"(?:[^A-Za-z]+)"

    def literal_pattern(part: str) -> str:
        tokens = re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)?", part)
        return separator.join(re.escape(token) for token in tokens)

    if re.search(r"\.\.\.|…", template):
        parts = re.split(r"(?:\.\.\.|…)+", template)
        body = literal_pattern(parts[0])
        slot = r"(?:[^A-Za-z]+[A-Za-z]+(?:['’][A-Za-z]+)?){1,8}"
        for part in parts[1:]:
            body += slot
            literal = literal_pattern(part)
            if literal:
                body += separator + literal
    else:
        body = literal_pattern(template)
    if not body:
        return re.compile(r"(?!)")
    return re.compile(rf"(?<![A-Za-z]){body}(?![A-Za-z])", re.IGNORECASE)


def _translations(result: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for translation in result.get("translations") or []:
        if (
            isinstance(translation, dict)
            and translation.get("lang") == "cmn"
            and translation.get("is_direct") is True
            and translation.get("is_unapproved") is not True
            and isinstance(translation.get("id"), int)
            and translation.get("text")
            and isinstance(translation.get("owner"), str)
            and translation["owner"].strip()
            and isinstance(translation.get("license"), str)
            and translation["license"].strip()
        ):
            yield translation


def _preferred_translation(result: dict[str, Any]) -> dict[str, Any] | None:
    translations = list(_translations(result))
    if not translations:
        return None
    return min(
        translations,
        key=lambda item: (
            0 if item.get("script") == "Hans" else 1,
            int(item.get("id") or 0),
        ),
    )


def select_example(lemma: str, results: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Choose one exact lemma/phrase occurrence with deterministic tie-breaking."""
    pattern = _lemma_pattern(lemma)
    candidates: list[tuple[tuple[int, int, int], dict[str, Any]]] = []
    for result in results:
        if not isinstance(result, dict) or result.get("lang") != "eng":
            continue
        if result.get("is_unapproved") is True:
            continue
        text = str(result.get("text") or "")
        sentence_id = result.get("id")
        license_name = result.get("license")
        if len(text) > 160 or not pattern.search(text) or not isinstance(sentence_id, int) or not license_name:
            continue
        translation = _preferred_translation(result)
        if translation is None:
            continue
        owner = result.get("owner")
        if not isinstance(owner, str) or not owner.strip():
            continue
        example = {
            "sentence_id": sentence_id,
            "sentence": text,
            "translation_id": translation["id"],
            "translation_zh": translation["text"],
            "translation_owner": translation.get("owner") or None,
            "translation_license": translation.get("license") or None,
            "owner": owner,
            "license": str(license_name),
            "url": SENTENCE_URL.format(sentence_id=sentence_id),
        }
        candidates.append(
            (
                (
                    0 if translation.get("script") == "Hans" else 1,
                    len(text),
                    sentence_id,
                ),
                example,
            )
        )
    return min(candidates, key=lambda item: item[0])[1] if candidates else None


def request_parameters(lemma: str) -> dict[str, str | int]:
    return {
        "lang": "eng",
        "q": search_query(lemma),
        "trans:lang": "cmn",
        "limit": 100,
        "sort": "relevance",
        "trans:is_direct": "yes",
        "is_unapproved": "no",
        "trans:is_unapproved": "no",
        "showtrans": "matching",
    }


def fetch_results(
    lemma: str,
    timeout: float = 20,
    retries: int = 2,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    params = urllib.parse.urlencode(request_parameters(lemma))
    request = urllib.request.Request(f"{API_URL}?{params}", headers={"User-Agent": USER_AGENT})
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            results = payload.get("data") if isinstance(payload, dict) else None
            if not isinstance(results, list):
                raise ValueError("Tatoeba response has no data array")
            paging = payload.get("paging") if isinstance(payload.get("paging"), dict) else {}
            return results, paging
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError) as error:
            last_error = error
            if attempt < retries:
                time.sleep((2**attempt) + random.random() * 0.25)
    raise RuntimeError(f"Tatoeba query failed after {retries + 1} attempts: {last_error}")


def _capture_entry(row: tuple[str, str], timeout: float, retries: int) -> dict[str, Any]:
    entry_id, lemma = row
    query = search_query(lemma)
    try:
        results, paging = fetch_results(lemma, timeout=timeout, retries=retries)
        example = select_example(lemma, results)
        return {
            "entry_id": entry_id,
            "lemma": lemma,
            "query": query,
            "status": "matched" if example else "unmatched",
            "result_count": len(results),
            "response": {
                "total": paging.get("total"),
                "has_next": paging.get("has_next"),
            },
            "captured_at": utc_now(),
            "example": example,
        }
    except RuntimeError as error:
        return {
            "entry_id": entry_id,
            "lemma": lemma,
            "query": query,
            "status": "error",
            "result_count": 0,
            "captured_at": utc_now(),
            "example": None,
            "error": str(error),
        }


def capture_snapshot(
    db_path: Path,
    snapshot_path: Path,
    workers: int = 4,
    timeout: float = 20,
    retries: int = 2,
    resume_errors: bool = False,
    refresh_entry_ids: set[str] | None = None,
) -> dict[str, Any]:
    db_path = Path(db_path).resolve()
    snapshot_path = Path(snapshot_path).resolve()
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            "SELECT id, lemma FROM word_entries ORDER BY unit_id, display_order, normalized_lemma, id"
        ).fetchall()
    finally:
        conn.close()
    targeted_entry_ids = set(refresh_entry_ids or ())
    if resume_errors and targeted_entry_ids:
        raise ValueError("--resume-errors and --refresh-entry-id cannot be combined")
    previous_snapshot: dict[str, Any] | None = None
    previous_by_entry: dict[str, dict[str, Any]] = {}
    if (resume_errors or targeted_entry_ids) and not snapshot_path.exists():
        raise ValueError("targeted/resume capture requires an existing snapshot")
    if (resume_errors or targeted_entry_ids) and snapshot_path.exists():
        previous_snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        if previous_snapshot.get("provider") != PROVIDER or not isinstance(previous_snapshot.get("queries"), list):
            raise ValueError("cannot resume an invalid or non-Tatoeba snapshot")
        previous_by_entry = {
            item["entry_id"]: item
            for item in previous_snapshot["queries"]
            if isinstance(item, dict) and item.get("entry_id")
        }
    known_entry_ids = {row[0] for row in rows}
    unknown_targets = targeted_entry_ids - known_entry_ids
    if unknown_targets:
        raise ValueError(f"unknown refresh entry IDs: {sorted(unknown_targets)}")
    rows_to_capture = [
        row
        for row in rows
        if (
            row[0] in targeted_entry_ids
            if targeted_entry_ids
            else (
                not resume_errors
                or row[0] not in previous_by_entry
                or previous_by_entry[row[0]].get("status") == "error"
            )
        )
    ]
    worker_count = max(1, min(int(workers), 4))
    with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
        captured = list(executor.map(lambda row: _capture_entry(row, timeout, retries), rows_to_capture))
    captured_by_entry = {item["entry_id"]: item for item in captured}
    previous_captured_at = previous_snapshot.get("captured_at") if previous_snapshot else None
    previous_hash = sha256(snapshot_path) if previous_snapshot else None
    queries = []
    for entry_id, _lemma in rows:
        item = captured_by_entry.get(entry_id) or previous_by_entry.get(entry_id)
        if item is None:
            raise ValueError(f"existing snapshot has no record for entry {entry_id}")
        item.setdefault("captured_at", previous_captured_at)
        queries.append(item)
    previous_capture = previous_snapshot.get("capture", {}) if previous_snapshot else {}
    previous_errors = list(previous_capture.get("previous_errors", []))
    previous_errors.extend(
        {
            "entry_id": item.get("entry_id"),
            "lemma": item.get("lemma"),
            "error": item.get("error"),
        }
        for item in (previous_snapshot.get("queries", []) if previous_snapshot else [])
        if item.get("status") == "error"
    )
    unique_previous_errors = list(
        {
            (item.get("entry_id"), item.get("error")): item
            for item in previous_errors
        }.values()
    )
    refresh_history = list(previous_capture.get("refresh_history", []))
    if targeted_entry_ids:
        refresh_history.append(
            {
                "refreshed_at": utc_now(),
                "entry_ids": sorted(targeted_entry_ids),
                "previous_snapshot_sha256": previous_hash,
            }
        )
    snapshot = {
        "schema_version": 1,
        "provider": PROVIDER,
        "source_url": API_URL,
        "captured_at": utc_now(),
        "capture": {
            "endpoint": API_URL,
            "parameters": {
                "lang": "eng",
                "q": "<per-entry normalized query>",
                "trans:lang": "cmn",
                "limit": 100,
                "sort": "relevance",
                "trans:is_direct": "yes",
                "is_unapproved": "no",
                "trans:is_unapproved": "no",
                "showtrans": "matching",
            },
            "sort": "relevance",
            "workers": worker_count,
            "timeout_seconds": timeout,
            "retries": retries,
            "resumed_errors_only": resume_errors,
            "retried_entries": len(rows_to_capture),
            "targeted_entry_ids": sorted(targeted_entry_ids),
            "previous_snapshot_sha256": previous_hash,
            "previous_errors": unique_previous_errors,
            "refresh_history": refresh_history,
        },
        "queries": queries,
    }
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return snapshot


def load_manifest_source(manifest_path: Path) -> dict[str, Any]:
    try:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read source manifest: {error}") from error
    sources = manifest.get("sources") if isinstance(manifest, dict) else None
    source = next((item for item in sources or [] if item.get("id") == SOURCE_ID), None)
    if not isinstance(source, dict):
        raise ValueError(f"manifest has no source entry for {SOURCE_ID}")
    return source


def validate_snapshot(snapshot_path: Path, manifest_path: Path) -> tuple[dict[str, Any], dict[str, Any], str]:
    snapshot_path = Path(snapshot_path).resolve()
    source = load_manifest_source(manifest_path)
    configured_path = Path(str(source.get("source_file") or DEFAULT_SNAPSHOT))
    expected_path = configured_path.resolve() if configured_path.is_absolute() else (ROOT / configured_path).resolve()
    if snapshot_path != expected_path:
        raise ValueError(f"snapshot path {snapshot_path} is not manifest-pinned path {expected_path}")
    actual_hash = sha256(snapshot_path)
    expected_hash = source.get("sha256")
    if not expected_hash or actual_hash != expected_hash:
        raise ValueError(f"source SHA-256 mismatch: expected {expected_hash}, got {actual_hash}")
    if source.get("provider") != PROVIDER or source.get("url") != API_URL:
        raise ValueError("manifest Tatoeba provider or URL mismatch")
    if source.get("license_status") != "provided":
        raise ValueError("manifest must record per-sentence license availability")
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if (
        not isinstance(snapshot, dict)
        or snapshot.get("schema_version") != 1
        or snapshot.get("provider") != PROVIDER
        or snapshot.get("source_url") != API_URL
        or not isinstance(snapshot.get("queries"), list)
    ):
        raise ValueError("invalid Tatoeba snapshot schema")
    return snapshot, source, actual_hash


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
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
          verification_status TEXT NOT NULL
            CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
          UNIQUE (entry_id, sentence_id)
        );
        CREATE INDEX IF NOT EXISTS idx_word_examples_entry ON word_examples(entry_id);
        CREATE INDEX IF NOT EXISTS idx_word_examples_sense ON word_examples(sense_id);
        """
    )


def import_snapshot(
    db_path: Path,
    snapshot_path: Path,
    manifest_path: Path,
    report_path: Path,
) -> dict[str, Any]:
    snapshot, source, source_hash = validate_snapshot(snapshot_path, manifest_path)
    conn = sqlite3.connect(Path(db_path).resolve())
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            ensure_schema(conn)
            conn.execute(
                """
                INSERT INTO sources
                  (id, source_type, provider, title, url, retrieved_at, sha256, license,
                   license_status, verification_status, note)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                  source_type=excluded.source_type, provider=excluded.provider,
                  title=excluded.title, url=excluded.url, retrieved_at=excluded.retrieved_at,
                  sha256=excluded.sha256, license=excluded.license,
                  license_status=excluded.license_status,
                  note=excluded.note
                """,
                (
                    SOURCE_ID,
                    "example-sentence-api",
                    PROVIDER,
                    "Tatoeba English sentences with Mandarin translations",
                    API_URL,
                    snapshot["captured_at"],
                    source_hash,
                    source.get("license"),
                    "provided",
                    "pending",
                    "Each imported row preserves its sentence-specific Tatoeba license and attribution. Sense links remain NULL until manually justified.",
                ),
            )
            conn.execute(
                """
                CREATE TEMP TABLE IF NOT EXISTS tatoeba_snapshot_keys (
                  entry_id TEXT NOT NULL,
                  sentence_id INTEGER NOT NULL,
                  PRIMARY KEY (entry_id, sentence_id)
                )
                """
            )
            conn.execute("DELETE FROM tatoeba_snapshot_keys")
            imported = 0
            for query in snapshot["queries"]:
                if not isinstance(query, dict) or query.get("status") not in {"matched", "unmatched", "error"}:
                    raise ValueError("invalid query record in Tatoeba snapshot")
                example = query.get("example")
                if query["status"] != "matched":
                    continue
                if not isinstance(example, dict):
                    raise ValueError("matched Tatoeba query has no example")
                entry_id = str(query.get("entry_id") or "")
                if conn.execute("SELECT 1 FROM word_entries WHERE id = ?", (entry_id,)).fetchone() is None:
                    raise ValueError(f"snapshot references unknown entry {entry_id}")
                conn.execute(
                    "INSERT INTO tatoeba_snapshot_keys(entry_id, sentence_id) VALUES (?, ?)",
                    (entry_id, example["sentence_id"]),
                )
                conn.execute(
                    """
                    INSERT INTO word_examples
                      (entry_id, sense_id, source_id, sentence, translation_zh, sentence_id,
                      translation_id, owner, license, translation_owner, translation_license,
                      source_url, captured_at, verification_status)
                    VALUES (?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
                    ON CONFLICT(entry_id, sentence_id) DO UPDATE SET
                      source_id=excluded.source_id,
                      sentence=excluded.sentence,
                      translation_zh=excluded.translation_zh,
                      translation_id=excluded.translation_id,
                      owner=excluded.owner,
                      license=excluded.license,
                      translation_owner=excluded.translation_owner,
                      translation_license=excluded.translation_license,
                      source_url=excluded.source_url,
                      captured_at=excluded.captured_at
                    """,
                    (
                        entry_id,
                        SOURCE_ID,
                        example["sentence"],
                        example.get("translation_zh"),
                        example["sentence_id"],
                        example.get("translation_id"),
                        example.get("owner"),
                        example["license"],
                        example.get("translation_owner"),
                        example.get("translation_license"),
                        example["url"],
                        query.get("captured_at") or snapshot["captured_at"],
                    ),
                )
                imported += 1
            stale_cleanup = conn.execute(
                """
                DELETE FROM word_examples
                WHERE source_id = ?
                  AND sense_id IS NULL
                  AND verification_status = 'pending'
                  AND NOT EXISTS (
                    SELECT 1 FROM tatoeba_snapshot_keys k
                    WHERE k.entry_id = word_examples.entry_id
                      AND k.sentence_id = word_examples.sentence_id
                  )
                """,
                (SOURCE_ID,),
            ).rowcount
            conn.execute("DROP TABLE tatoeba_snapshot_keys")
        counts = {
            "matched": sum(query.get("status") == "matched" for query in snapshot["queries"]),
            "unmatched": sum(query.get("status") == "unmatched" for query in snapshot["queries"]),
            "imported": imported,
        }
        form_table_present = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'form_enrichments'"
        ).fetchone() is not None
        form_coverage = {
            "rows": conn.execute("SELECT COUNT(*) FROM form_enrichments").fetchone()[0] if form_table_present else 0,
            "entries": conn.execute("SELECT COUNT(DISTINCT entry_id) FROM form_enrichments").fetchone()[0] if form_table_present else 0,
        }
        current_errors = [query.get("lemma") for query in snapshot["queries"] if query.get("status") == "error"]
        report = {
            "generated_at": utc_now(),
            "status": "pass" if not current_errors else "review",
            "source": {
                "id": SOURCE_ID,
                "provider": PROVIDER,
                "snapshot": str(Path(snapshot_path).resolve()),
                "sha256": source_hash,
                "verification_status": "pending",
            },
            "counts": counts,
            "stale_pending_rows_deleted": max(stale_cleanup, 0),
            "coverage_percent": round(counts["matched"] / len(snapshot["queries"]) * 100, 2) if snapshot["queries"] else 0,
            "unmatched_lemmas": [query.get("lemma") for query in snapshot["queries"] if query.get("status") == "unmatched"],
            "errors": current_errors,
            "recovered_errors": snapshot.get("capture", {}).get("previous_errors", []),
            "form_coverage": form_coverage,
            "credentials_persisted": False,
            "notes": [
                "Examples are not assigned to a sense until manual semantic review.",
                "Translations preserve Tatoeba response text; generated script transcriptions are not substituted.",
            ],
        }
    finally:
        conn.close()
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("capture", "import", "capture-and-import"))
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=20)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--resume-errors", action="store_true", help="reuse successful rows and retry only error records")
    parser.add_argument(
        "--refresh-entry-id",
        action="append",
        default=[],
        help="refresh one entry in an existing snapshot; repeat for multiple entries",
    )
    args = parser.parse_args()
    if args.mode in {"capture", "capture-and-import"}:
        snapshot = capture_snapshot(
            args.db,
            args.snapshot,
            args.workers,
            args.timeout,
            args.retries,
            args.resume_errors,
            set(args.refresh_entry_id),
        )
        print(
            json.dumps(
                {
                    "snapshot": str(args.snapshot),
                    "sha256": sha256(args.snapshot),
                    "matched": sum(item["status"] == "matched" for item in snapshot["queries"]),
                    "unmatched": sum(item["status"] == "unmatched" for item in snapshot["queries"]),
                    "errors": sum(item["status"] == "error" for item in snapshot["queries"]),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    if args.mode == "capture-and-import":
        raise SystemExit("update SOURCE-MANIFEST.json with the printed snapshot SHA-256 before importing")
    if args.mode == "import":
        print(json.dumps(import_snapshot(args.db, args.snapshot, args.manifest, args.report), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
