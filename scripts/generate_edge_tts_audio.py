#!/usr/bin/env python3
"""Generate local Edge TTS MP3 files for one textbook's word entries.

Generated audio is deliberately kept separate from official IPA and dictionary
pronunciation rows.  The Microsoft Edge voice service's redistribution terms
are not asserted here, so every successful row remains ``downloaded_pending``
with ``license_status=unknown`` until it is reviewed.
"""

from __future__ import annotations

import argparse
import asyncio
import concurrent.futures
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Callable, Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "db/pep_senior_high_english_book1.sqlite"
DEFAULT_OUTPUT_DIR = ROOT / "data/audio"
DEFAULT_REPORT = ROOT / "reports/pep-b1-edge-tts-audio-report.json"
DEFAULT_VOICE = "en-US-AvaNeural"
DEFAULT_RATE = "-10%"
SOURCE_ID = "source-edge-tts"
EDGE_TTS_URL = "https://github.com/rany2/edge-tts"
EDGE_TTS_WRAPPER_URL = "https://github.com/travisvn/openai-edge-tts"
EDGE_TTS_PACKAGE = "edge-tts"
MAX_RETRIES = 3


@dataclass(frozen=True)
class Entry:
    entry_id: str
    lemma: str


@dataclass(frozen=True)
class AudioResult:
    entry: Entry
    status: str
    audio_path: Path | None
    error: str = ""


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._") or "entry"


def validate_textbook_id(textbook_id: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", textbook_id):
        raise ValueError("textbook_id must contain only letters, digits, '_' and '-' and cannot start with '-' or '_'")
    return textbook_id


def source_id_for_voice(voice: str) -> str:
    """Keep the historical default ID while isolating every other voice."""
    if voice == DEFAULT_VOICE:
        return SOURCE_ID
    return f"{SOURCE_ID}-{voice_component(voice)}"


def normalize_tts_text(lemma: str) -> str:
    """Remove ellipsis placeholders that are not meant to be spoken."""
    text = re.sub(r"\.{3,}", " ", str(lemma or ""))
    return re.sub(r"\s+", " ", text).strip()


def voice_component(voice: str) -> str:
    """Create a readable and collision-resistant path/source component."""
    readable = safe_name(voice)
    digest = hashlib.sha256(voice.encode("utf-8")).hexdigest()[:10]
    return f"{readable}-{digest}"


def voice_variant(voice: str) -> str:
    return "UK" if voice.startswith("en-GB-") else "US"


def relative_project_path(path: Path) -> str:
    resolved = Path(path).resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return f"<outside-root>/{resolved.name}"


def output_path(output_dir: Path, textbook_id: str, voice: str, entry_id: str) -> Path:
    """Return the stable path required by the audio data contract."""
    voice_dir = safe_name(voice) if voice == DEFAULT_VOICE else voice_component(voice)
    return Path(output_dir) / validate_textbook_id(textbook_id) / voice_dir / f"{safe_name(entry_id)}.mp3"


def parse_rate(rate: str) -> str:
    if not re.fullmatch(r"[+-]?\d+%", rate):
        raise ValueError("rate must be an Edge TTS percentage such as -10% or +5%")
    return rate


def ensure_schema(conn: sqlite3.Connection) -> None:
    columns = {row[1] for row in conn.execute("PRAGMA table_info(sources)")}
    if "provider" not in columns:
        conn.execute("ALTER TABLE sources ADD COLUMN provider TEXT NOT NULL DEFAULT ''")
    conn.executescript(
        """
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
        """
    )


def ensure_source(conn: sqlite3.Connection, retrieved_at: str, voice: str, source_id: str) -> None:
    conn.execute(
        """
        INSERT INTO sources(
            id, source_type, provider, title, url, retrieved_at, sha256,
            license, license_status, verification_status, note
        ) VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, 'pending', ?)
        ON CONFLICT(id) DO UPDATE SET
            provider=excluded.provider,
            title=excluded.title,
            url=excluded.url,
            retrieved_at=excluded.retrieved_at,
            license_status=excluded.license_status,
            verification_status='pending',
            note=excluded.note
        """,
        (
            source_id,
            "generated-audio",
            EDGE_TTS_PACKAGE,
            f"{EDGE_TTS_PACKAGE} generated speech ({voice})",
            EDGE_TTS_URL,
            retrieved_at,
            "unknown",
            "Edge TTS voice output terms require separate review before redistribution.",
        ),
    )


def select_entries(conn: sqlite3.Connection, textbook_id: str, limit: int | None = None) -> list[Entry]:
    columns = {row[1] for row in conn.execute("PRAGMA table_info(word_entries)")}
    order = "display_order, id" if "display_order" in columns else "normalized_lemma, id"
    query = f"SELECT id, lemma FROM word_entries WHERE textbook_id = ? ORDER BY {order}"
    params: list[object] = [textbook_id]
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    return [Entry(entry_id=row[0], lemma=row[1]) for row in conn.execute(query, params)]


def synthesize_entry(entry: Entry, voice: str, rate: str, destination: Path, retries: int = MAX_RETRIES) -> None:
    """Generate one MP3 and atomically publish it at ``destination``."""
    try:
        import edge_tts
    except ImportError as error:
        raise RuntimeError("edge-tts is required; install requirements.txt") from error

    destination.parent.mkdir(parents=True, exist_ok=True)

    async def run() -> None:
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            temporary = destination.with_name(f".{destination.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp")
            try:
                communicator = edge_tts.Communicate(normalize_tts_text(entry.lemma), voice, rate=rate)
                await communicator.save(str(temporary))
                if not temporary.exists() or temporary.stat().st_size == 0:
                    raise RuntimeError("edge-tts produced an empty file")
                os.replace(temporary, destination)
                return
            except Exception as error:  # retry transient service/network errors
                last_error = error
                temporary.unlink(missing_ok=True)
                if attempt < retries:
                    await asyncio.sleep(0.25 * attempt)
        raise RuntimeError(f"edge-tts failed after {retries} attempts: {last_error}")

    asyncio.run(run())


def _run_one(
    entry: Entry,
    voice: str,
    rate: str,
    destination: Path,
    overwrite: bool,
    retries: int,
    synthesizer: Callable[[Entry, str, str, Path, int], None],
) -> AudioResult:
    if destination.exists() and not overwrite:
        return AudioResult(entry, "existing", destination, "existing file reused; overwrite disabled")
    try:
        synthesizer(entry, voice, rate, destination, retries)
        return AudioResult(entry, "downloaded", destination)
    except Exception as error:
        return AudioResult(entry, "failed", None, str(error))


def run_generation(
    db_path: Path = DEFAULT_DB,
    textbook_id: str = "pep-2019-b1",
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    concurrency: int = 4,
    limit: int | None = None,
    overwrite: bool = False,
    dry_run: bool = False,
    report_path: Path = DEFAULT_REPORT,
    retries: int = MAX_RETRIES,
    synthesizer: Callable[[Entry, str, str, Path, int], None] = synthesize_entry,
) -> dict[str, object]:
    if concurrency < 1:
        raise ValueError("concurrency must be at least 1")
    if limit is not None and limit < 1:
        raise ValueError("limit must be at least 1")
    if retries < 1:
        raise ValueError("retries must be at least 1")
    rate = parse_rate(rate)
    textbook_id = validate_textbook_id(textbook_id)
    source_id = source_id_for_voice(voice)
    db_path = Path(db_path).resolve()
    output_dir = Path(output_dir).resolve()
    report_path = Path(report_path).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("SQLite foreign_keys pragma could not be enabled")
        ensure_schema(conn)
        entries = select_entries(conn, textbook_id, limit)
        if not entries:
            raise ValueError(f"no word entries found for textbook_id={textbook_id!r}")

        planned = [
            (entry, output_path(output_dir, textbook_id, voice, entry.entry_id))
            for entry in entries
        ]
        results: list[AudioResult] = []
        if dry_run:
            results = [
                AudioResult(
                    entry,
                    "existing" if destination.exists() and not overwrite else "planned",
                    destination if destination.exists() and not overwrite else None,
                    "dry-run; no file or database write",
                )
                for entry, destination in planned
            ]
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = [
                    executor.submit(
                        _run_one,
                        entry,
                        voice,
                        rate,
                        destination,
                        overwrite,
                        retries,
                        synthesizer,
                    )
                    for entry, destination in planned
                ]
                results = [future.result() for future in futures]

            ensure_source(conn, utc_now(), voice, source_id)
            conn.execute("DELETE FROM pronunciation_enrichments WHERE source_id = ? AND entry_id IN ({})".format(",".join("?" for _ in entries)), [source_id, *[entry.entry_id for entry in entries]])
            for result in results:
                if result.status in {"downloaded", "existing"} and result.audio_path is not None:
                    conn.execute(
                        """
                        INSERT INTO pronunciation_enrichments(
                            entry_id, source_id, variant, phonetic_text, audio_url,
                            audio_path, source_url, license, license_status, status,
                            review_status, reason
                        ) VALUES (?, ?, ?, NULL, NULL, ?, ?, NULL, 'unknown',
                                  'downloaded_pending', 'pending', ?)
                        """,
                        (
                            result.entry.entry_id,
                            source_id,
                            voice_variant(voice),
                            relative_project_path(result.audio_path),
                            EDGE_TTS_URL,
                            result.error,
                        ),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO pronunciation_enrichments(
                            entry_id, source_id, variant, phonetic_text, audio_url,
                            audio_path, source_url, license, license_status, status,
                            review_status, reason
                        ) VALUES (?, ?, ?, NULL, NULL, NULL, ?, NULL, 'unknown',
                                  'rejected', 'pending', ?)
                        """,
                        (result.entry.entry_id, source_id, voice_variant(voice), EDGE_TTS_URL, result.error),
                    )
            conn.commit()

        counts = {
            "selected": len(entries),
            "downloaded": sum(result.status == "downloaded" for result in results),
            "existing_reused": sum(result.status == "existing" for result in results),
            "planned": sum(result.status == "planned" for result in results),
            "failed": sum(result.status == "failed" for result in results),
        }
        failures = [
            {
                "entry_id": result.entry.entry_id,
                "lemma": result.entry.lemma,
                "reason": result.error,
            }
            for result in results
            if result.status == "failed"
        ]
        report: dict[str, object] = {
            "generated_at": utc_now(),
            "status": "dry-run" if dry_run else ("pass" if not failures else "partial"),
            "scope": {
                "textbook_id": textbook_id,
                "voice": voice,
                "rate": rate,
                "concurrency": concurrency,
                "limit": limit,
                "overwrite": overwrite,
                "dry_run": dry_run,
            },
            "output_dir": relative_project_path(output_dir),
            "source": {
                "id": SOURCE_ID,
                "voice_source_id": source_id,
                "provider": EDGE_TTS_PACKAGE,
                "url": EDGE_TTS_URL,
                "wrapper_url": EDGE_TTS_WRAPPER_URL,
                "license": None,
                "license_status": "unknown",
                "verification_status": "pending",
            },
            "counts": counts,
            "coverage": {
                "successful_or_reused": {
                    "count": counts["downloaded"] + counts["existing_reused"],
                    "total": counts["selected"],
                    "percent": round((counts["downloaded"] + counts["existing_reused"]) / counts["selected"] * 100, 2),
                },
                "failed": {
                    "count": counts["failed"],
                    "total": counts["selected"],
                    "percent": round(counts["failed"] / counts["selected"] * 100, 2),
                },
            },
            "failures": failures,
            "notes": [
                f"Audio rows use the {voice} voice and remain downloaded_pending/pending.",
                "The Edge TTS service/license terms are not asserted as redistribution permission; review before publishing audio.",
                "Official IPA, dictionary pronunciation rows, and generated word forms are not overwritten.",
            ],
        }
    finally:
        conn.close()

    temporary_fd, temporary_name = tempfile.mkstemp(prefix=f".{report_path.name}.", suffix=".tmp", dir=report_path.parent)
    os.close(temporary_fd)
    temporary_report = Path(temporary_name)
    try:
        temporary_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary_report, report_path)
        os.chmod(report_path, 0o644)
    finally:
        temporary_report.unlink(missing_ok=True)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--textbook-id", default="pep-2019-b1")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--rate", default=DEFAULT_RATE)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--retries", type=int, default=MAX_RETRIES)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    result = run_generation(
        db_path=args.db,
        textbook_id=args.textbook_id,
        output_dir=args.output_dir,
        voice=args.voice,
        rate=args.rate,
        concurrency=args.concurrency,
        limit=args.limit,
        overwrite=args.overwrite,
        dry_run=args.dry_run,
        retries=args.retries,
        report_path=args.report,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
