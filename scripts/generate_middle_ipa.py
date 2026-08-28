#!/usr/bin/env python3
"""Backfill IPA pronunciations for middle-school entries that have none.

Uses the free dictionaryapi.dev API (real dictionary IPA, with UK/US audio
hints). Falls back to the offline eng-to-ipa CMUdict transcriber for words the
API does not list (proper nouns, some phrases) so coverage is maximised.

Results are written to the `pronunciations` table:
  - variant: 'US' / 'UK' / NULL, inferred from the audio URL suffix
  - ipa: the phonetic text, slashes stripped to match the kajweb/smartedu mix
  - source_id: source-dictionaryapi-ipa-2026 (primary) or
               source-cmudict-ipa-2026 (fallback)
  - verification_status: 'pending'

Idempotent: INSERT OR IGNORE on (entry_id, variant, ipa) effectively; only
entries that currently have NO pronunciation row are processed.

Usage:
    python3 scripts/generate_middle_ipa.py            # apply
    python3 scripts/generate_middle_ipa.py --dry-run  # report only
    python3 scripts/generate_middle_ipa.py --limit 50 # quick smoke
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "pep_senior_high_english.sqlite"

MIDDLE_BOOKS = [
    "pep-2024-7a", "pep-2024-7b",
    "pep-2024-8a", "pep-2024-8b",
    "pep-2024-9a", "pep-2024-9b",
]

SOURCE_API = "source-dictionaryapi-ipa-2026"
SOURCE_CMU = "source-cmudict-ipa-2026"
API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{q}"
UA = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36"
    )
}

DELAY = 0.1
TIMEOUT = 5
MAX_RETRIES = 1
WORKERS = 8


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def backup_database(conn: sqlite3.Connection) -> Path:
    bdir = ROOT / "data" / "backups"
    bdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = bdir / f"{DB_PATH.name}.bak-ipa-{stamp}"
    dst = sqlite3.connect(backup)
    try:
        conn.backup(dst)
    finally:
        dst.close()
    return backup


def register_sources(conn: sqlite3.Connection, now: str) -> None:
    rows = [
        (
            SOURCE_API, "api", "dictionaryapi.dev free dictionary API",
            "https://dictionaryapi.dev/", now, None,
            "CC BY-SA 3.0 (Wiktionary)", "provided", "pending",
            "Real-dictionary IPA fetched from the free dictionaryapi.dev API "
            "(backed by Wiktionary data). UK/US variants inferred from the "
            "audio URL suffix when present.",
            "DictionaryAPI",
        ),
        (
            SOURCE_CMU, "script-generated",
            "CMUdict IPA transcriber (eng-to-ipa) fallback",
            None, now, None,
            "CMUdict 0.7b (public domain)", "not-applicable", "pending",
            "Fallback American-pronunciation IPA generated offline via the "
            "eng-to-ipa library (CMUdict) for words not found in "
            "dictionaryapi.dev. Lower fidelity than the dictionary source; "
            "used only to avoid leaving an entry without any pronunciation.",
            "CMUdict",
        ),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO sources
           (id, source_type, title, url, retrieved_at, sha256,
            license, license_status, verification_status, note, provider)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )


def fetch_api(lemma: str) -> list[dict]:
    """Return list of {text, audio, variant} dicts from the API."""
    url = API_URL.format(q=urllib.parse.quote(lemma))
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                raw = r.read()
            if not raw or not raw.strip():
                return []
            data = json.loads(raw)
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []  # word not in dictionary
            if attempt < MAX_RETRIES:
                time.sleep(1.0 * (attempt + 1))
                continue
            return []
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
            if attempt < MAX_RETRIES:
                time.sleep(1.0 * (attempt + 1))
                continue
            return []
    else:
        return []
    out: list[dict] = []
    seen: set[str] = set()
    for entry in data if isinstance(data, list) else []:
        for p in entry.get("phonetics", []) or []:
            text = (p.get("text") or "").strip()
            if not text or text in seen:
                continue
            seen.add(text)
            audio = p.get("audio") or ""
            au_low = audio.lower()
            if "us" in au_low and "uk" not in au_low:
                variant = "US"
            elif "uk" in au_low or "gb" in au_low:
                variant = "UK"
            else:
                variant = None
            # strip surrounding slashes for storage consistency
            clean = text.strip("/")
            out.append({"text": clean, "variant": variant, "audio": audio})
    return out


def cmu_fallback(lemma: str) -> str | None:
    try:
        import eng_to_ipa as ipa
    except Exception:
        return None
    r = ipa.convert(lemma)
    if not r or "NOT_FOUND" in r:
        return None
    # strip the '*' guess marker
    r = r.replace("*", "").strip()
    if not r or r == lemma:
        return None
    return r


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--no-backup", action="store_true")
    args = parser.parse_args()

    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA busy_timeout=30000")
    placeholders = ",".join("?" * len(MIDDLE_BOOKS))
    rows = conn.execute(
        f"""SELECT id, lemma FROM word_entries
            WHERE textbook_id IN ({placeholders})
              AND NOT EXISTS (
                  SELECT 1 FROM pronunciations pr WHERE pr.entry_id = word_entries.id)
            ORDER BY textbook_id, lemma""",
        MIDDLE_BOOKS,
    ).fetchall()
    if args.limit:
        rows = rows[: args.limit]
    print(f"entries needing IPA: {len(rows)}")

    now = utc_now()
    if not args.no_backup:
        backup = backup_database(conn)
        print(f"backup: {backup.name}")
    if not args.dry_run:
        register_sources(conn, now)
        conn.commit()

    inserted = 0
    api_hits = 0
    cmu_hits = 0
    missed: list[str] = []
    insert_rows: list[tuple] = []
    results: dict[int, list[dict]] = {}

    def work(item):
        i, entry_id, lemma = item
        phons = fetch_api(lemma)
        src = SOURCE_API
        if not phons:
            fb = cmu_fallback(lemma)
            if fb:
                phons = [{"text": fb, "variant": "US", "audio": ""}]
                src = SOURCE_CMU
            else:
                return (i, entry_id, lemma, [], src)
        return (i, entry_id, lemma, phons, src)

    items = [(i, eid, lem) for i, (eid, lem) in enumerate(rows, 1)]
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        done = 0
        for fut in as_completed(ex.submit(work, it) for it in items):
            i, entry_id, lemma, phons, src = fut.result()
            done += 1
            if not phons:
                missed.append(lemma)
            else:
                if src == SOURCE_API:
                    api_hits += 1
                else:
                    cmu_hits += 1
                for p in phons:
                    insert_rows.append(
                        (entry_id, p["variant"], p["text"], src, "pending")
                    )
            if done % 50 == 0 or done == len(rows):
                # Incremental write: flush accumulated rows to DB
                if not args.dry_run and insert_rows:
                    conn.executemany(
                        """INSERT OR IGNORE INTO pronunciations
                           (entry_id, variant, ipa, source_id, verification_status)
                           VALUES (?, ?, ?, ?, ?)""",
                        insert_rows,
                    )
                    conn.commit()
                    insert_rows.clear()
                print(f"  [{done}/{len(rows)}] api={api_hits} cmu={cmu_hits} miss={len(missed)}", flush=True)

    print(f"api hits: {api_hits}, cmu fallback: {cmu_hits}, missed: {len(missed)}")
    if missed:
        print("  missed sample:", missed[:20])

    if not args.dry_run and insert_rows:
        conn.executemany(
            """INSERT OR IGNORE INTO pronunciations
               (entry_id, variant, ipa, source_id, verification_status)
               VALUES (?, ?, ?, ?, ?)""",
            insert_rows,
        )
        conn.commit()
        inserted = conn.total_changes
        print(f"rows inserted: {inserted}")

    covered = conn.execute(
        f"""SELECT COUNT(*) FROM word_entries e
            WHERE e.textbook_id IN ({placeholders})
              AND EXISTS (SELECT 1 FROM pronunciations pr WHERE pr.entry_id = e.id)""",
        MIDDLE_BOOKS,
    ).fetchone()[0]
    total = conn.execute(
        f"SELECT COUNT(*) FROM word_entries WHERE textbook_id IN ({placeholders})",
        MIDDLE_BOOKS,
    ).fetchone()[0]
    print(f"IPA coverage: {covered}/{total} ({covered/total*100:.1f}%)")
    conn.close()


if __name__ == "__main__":
    main()
