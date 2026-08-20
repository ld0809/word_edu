#!/usr/bin/env python3
"""Capture auditable Tatoeba examples for inflectional word forms (challenged,
adventures, ...) that have no standalone entry of their own.

The script scans `form_enrichments` for non-lemma forms, filters out generated
noise (e.g. "addictedest", "advanceder"), and captures one compliant Tatoeba
example per form. Results are stored in `word_form_examples`, keyed by the
entry whose form this is, preserving full sentence/translation attribution.

Usage:
    python3 scripts/capture_form_examples.py [--db db/pep_senior_high_english.sqlite]
        [--limit N] [--resume] [--workers 4] [--timeout 25] [--retries 3]
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "db/pep_senior_high_english.sqlite"

sys.path.insert(0, str(ROOT / "scripts"))
import capture_tatoeba_examples as tatoeba  # noqa: E402

FORM_SOURCE_ID = tatoeba.SOURCE_ID  # reuse the Tatoeba source row


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def is_noise_form(form: str, pos: str, form_type: str) -> bool:
    """Generated forms that are linguistic noise and should never get examples.

    Examples: "addicteder", "advancedest" (ed/ing + er/est), and comparative/
    superlative of polysyllabic adjectives/adverbs (generator mistakes such as
    "abnormaler", "abstractest").
    """
    f = form.lower()
    if re.search(r"(?:ed|ing)(?:er|est)$", f):
        return True
    if form_type in ("comparative", "superlative") and pos in ("adj", "adv"):
        if len(f) > 6 and re.search(r"(?:er|est)$", f):
            return True
    return False


def collect_forms(db_path: Path) -> list[tuple[str, str, str, str]]:
    """Return (form, part_of_speech, form_type, entry_id) for every capturable
    form. One row per (entry_id, form) — if the same form appears under several
    entries, each entry gets its own capture record."""
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            """
            SELECT DISTINCT e.id, e.normalized_lemma, fe.form_type, fe.form,
                            fe.part_of_speech
            FROM form_enrichments fe
            JOIN word_entries e ON e.id = fe.entry_id
            WHERE fe.status <> 'rejected'
              AND fe.form_type <> 'lemma'
            ORDER BY e.normalized_lemma, fe.form
            """
        ).fetchall()
    finally:
        conn.close()
    result: list[tuple[str, str, str, str]] = []
    for entry_id, lemma, form_type, form, pos in rows:
        if is_noise_form(form, pos, form_type):
            continue
        # The form itself as the query; skip entries where the form equals the
        # lemma (those already have entry-level examples).
        if form.lower() == lemma.lower():
            continue
        result.append((form, pos, form_type, entry_id))
    return result


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS word_form_examples (
          id INTEGER PRIMARY KEY,
          entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
          form TEXT NOT NULL,
          form_type TEXT NOT NULL,
          part_of_speech TEXT,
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
          UNIQUE (entry_id, form, sentence_id)
        );
        CREATE INDEX IF NOT EXISTS idx_word_form_examples_entry
          ON word_form_examples(entry_id);
        """
    )


def capture_one(item: tuple[str, str, str, str], timeout: float, retries: int) -> dict[str, Any]:
    form, pos, form_type, entry_id = item
    try:
        results, _paging = tatoeba.fetch_results(form, timeout=timeout, retries=retries)
        example = tatoeba.select_example(form, results)
        return {
            "entry_id": entry_id,
            "form": form,
            "part_of_speech": pos,
            "form_type": form_type,
            "status": "matched" if example else "unmatched",
            "result_count": len(results),
            "example": example,
        }
    except RuntimeError as error:
        return {
            "entry_id": entry_id,
            "form": form,
            "part_of_speech": pos,
            "form_type": form_type,
            "status": "error",
            "result_count": 0,
            "error": str(error),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--limit", type=int, default=0, help="capture at most N forms (0 = all)")
    parser.add_argument("--resume", action="store_true", help="skip forms that already have a row")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=25)
    parser.add_argument("--retries", type=int, default=3)
    args = parser.parse_args()

    db_path = Path(args.db).resolve()
    forms = collect_forms(db_path)
    if args.limit:
        forms = forms[: args.limit]
    print(f"forms to capture: {len(forms)}", flush=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    ensure_schema(conn)
    if args.resume:
        existing = {
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT entry_id || chr(0) || form FROM word_form_examples"
            ).fetchall()
        }
        forms = [f for f in forms if f"{f[3]}\u0000{f[0]}" not in existing]
        print(f"after resume filter: {len(forms)}", flush=True)
    conn.close()

    if not forms:
        print("nothing to capture")
        return

    results: list[dict[str, Any]] = []
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, min(args.workers, 4))) as executor:
        futures = {executor.submit(capture_one, item, args.timeout, args.retries): item for item in forms}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:  # noqa: BLE001
                item = futures[future]
                results.append(
                    {
                        "entry_id": item[3],
                        "form": item[0],
                        "part_of_speech": item[1],
                        "form_type": item[2],
                        "status": "error",
                        "result_count": 0,
                        "error": str(error),
                    }
                )
            done += 1
            if done % 50 == 0:
                print(f"  {done}/{len(forms)}", flush=True)

    matched = [r for r in results if r["status"] == "matched"]
    unmatched = [r for r in results if r["status"] == "unmatched"]
    errors = [r for r in results if r["status"] == "error"]
    print(f"matched: {len(matched)}, unmatched: {len(unmatched)}, errors: {len(errors)}", flush=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            ensure_schema(conn)
            inserted = 0
            for item in matched:
                example = item["example"]
                cursor = conn.execute(
                    """
                    INSERT INTO word_form_examples
                      (entry_id, form, form_type, part_of_speech, sentence,
                       translation_zh, sentence_id, translation_id, owner, license,
                       translation_owner, translation_license, source_url,
                       captured_at, verification_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
                    ON CONFLICT(entry_id, form, sentence_id) DO UPDATE SET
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
                        item["entry_id"],
                        item["form"],
                        item["form_type"],
                        item["part_of_speech"],
                        example["sentence"],
                        example.get("translation_zh"),
                        example["sentence_id"],
                        example.get("translation_id"),
                        example.get("owner"),
                        example["license"],
                        example.get("translation_owner"),
                        example.get("translation_license"),
                        example["url"],
                        utc_now(),
                    ),
                )
                inserted += cursor.rowcount
            print(f"inserted/updated: {inserted}", flush=True)
    finally:
        conn.close()

    report = {
        "captured_at": utc_now(),
        "total": len(forms),
        "matched": len(matched),
        "unmatched": len(unmatched),
        "errors": len(errors),
        "error_forms": [
            {"form": r["form"], "entry_id": r["entry_id"], "error": r.get("error", "")}
            for r in errors
        ],
        "unmatched_forms": [r["form"] for r in unmatched][:200],
    }
    report_path = ROOT / "reports/pep-b1-form-examples-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"report: {report_path}", flush=True)


if __name__ == "__main__":
    main()
