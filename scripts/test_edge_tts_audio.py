#!/usr/bin/env python3
"""Focused tests for Edge TTS output paths and DB provenance rows."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.generate_edge_tts_audio import (
    DEFAULT_RATE,
    DEFAULT_VOICE,
    SOURCE_ID,
    normalize_tts_text,
    output_path,
    run_generation,
    source_id_for_voice,
    validate_textbook_id,
    voice_component,
    voice_variant,
)


def fixture_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE sources (
          id TEXT PRIMARY KEY, source_type TEXT NOT NULL, title TEXT NOT NULL,
          url TEXT, retrieved_at TEXT, sha256 TEXT, license TEXT,
          license_status TEXT NOT NULL, verification_status TEXT NOT NULL,
          note TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE textbooks (id TEXT PRIMARY KEY);
        CREATE TABLE units (id TEXT PRIMARY KEY, textbook_id TEXT);
        CREATE TABLE word_entries (
          id TEXT PRIMARY KEY, textbook_id TEXT NOT NULL, unit_id TEXT NOT NULL,
          lemma TEXT NOT NULL, normalized_lemma TEXT NOT NULL,
          data_status TEXT NOT NULL, reviewed_at TEXT, source_id TEXT NOT NULL
        );
        CREATE TABLE pronunciation_enrichments (
          id INTEGER PRIMARY KEY, entry_id TEXT NOT NULL, source_id TEXT NOT NULL,
          variant TEXT, phonetic_text TEXT, audio_url TEXT, audio_path TEXT,
          source_url TEXT, license TEXT, license_status TEXT NOT NULL,
          status TEXT NOT NULL, review_status TEXT NOT NULL, reason TEXT NOT NULL DEFAULT ''
        );
        INSERT INTO textbooks VALUES ('pep-test');
        INSERT INTO units VALUES ('u1', 'pep-test');
        INSERT INTO word_entries VALUES ('entry-a', 'pep-test', 'u1', 'alpha', 'alpha', 'pending', NULL, 'source-test');
        INSERT INTO word_entries VALUES ('entry-b', 'pep-test', 'u1', 'beta', 'beta', 'pending', NULL, 'source-test');
        """
    )
    conn.commit()
    conn.close()


def fake_synth(entry, voice, rate, destination, retries):
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(f"fake:{entry.entry_id}:{voice}:{rate}:{retries}".encode())


class EdgeTtsAudioTests(unittest.TestCase):
    def test_tts_text_drops_placeholder_ellipses(self) -> None:
        self.assertEqual(normalize_tts_text("compare ... with/to ..."), "compare with/to")

    def test_voice_variant_matches_voice_locale(self) -> None:
        self.assertEqual(voice_variant("en-US-AvaNeural"), "US")
        self.assertEqual(voice_variant("en-GB-SoniaNeural"), "UK")

    def test_voice_sources_are_isolated(self) -> None:
        self.assertEqual(source_id_for_voice(DEFAULT_VOICE), SOURCE_ID)
        self.assertNotEqual(source_id_for_voice("en-GB-SoniaNeural"), SOURCE_ID)
        self.assertNotEqual(voice_component("en-US-Ava Neural"), voice_component("en-US-Ava/Neural"))

    def test_textbook_id_rejects_path_traversal(self) -> None:
        with self.assertRaises(ValueError):
            validate_textbook_id("../outside")

    def test_multiple_voices_keep_separate_provenance_rows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "test.sqlite"
            fixture_db(db)
            run_generation(
                db_path=db,
                textbook_id="pep-test",
                output_dir=root / "audio",
                limit=1,
                report_path=root / "us.json",
                synthesizer=fake_synth,
                voice="en-US-AvaNeural",
            )
            run_generation(
                db_path=db,
                textbook_id="pep-test",
                output_dir=root / "audio",
                limit=1,
                report_path=root / "uk.json",
                synthesizer=fake_synth,
                voice="en-GB-SoniaNeural",
            )
            conn = sqlite3.connect(db)
            rows = conn.execute(
                "SELECT source_id, variant FROM pronunciation_enrichments ORDER BY source_id"
            ).fetchall()
            self.assertEqual(rows, [(SOURCE_ID, "US"), (source_id_for_voice("en-GB-SoniaNeural"), "UK")])
            conn.close()

    def test_stable_output_path_uses_textbook_voice_and_entry_id(self) -> None:
        path = output_path(Path("/tmp/audio"), "pep-test", DEFAULT_VOICE, "entry-a")
        self.assertEqual(path.as_posix(), "/tmp/audio/pep-test/en-US-AvaNeural/entry-a.mp3")

    def test_success_writes_audio_and_pending_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "test.sqlite"
            report = root / "report.json"
            fixture_db(db)
            result = run_generation(
                db_path=db,
                textbook_id="pep-test",
                output_dir=root / "audio",
                limit=1,
                report_path=report,
                synthesizer=fake_synth,
            )
            self.assertEqual(result["counts"]["downloaded"], 1)
            self.assertTrue((root / "audio/pep-test/en-US-AvaNeural/entry-a.mp3").exists())
            conn = sqlite3.connect(db)
            row = conn.execute(
                "SELECT source_id, variant, audio_path, license_status, status, review_status FROM pronunciation_enrichments"
            ).fetchone()
            self.assertEqual(row, (SOURCE_ID, "US", "<outside-root>/entry-a.mp3", "unknown", "downloaded_pending", "pending"))
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM sources WHERE id = ?", (SOURCE_ID,)).fetchone()[0], 1)
            conn.close()
            self.assertEqual(json.loads(report.read_text())["status"], "pass")

    def test_failure_is_reported_and_kept_in_db(self) -> None:
        def failing_synth(*args, **kwargs):
            raise RuntimeError("simulated service failure")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "test.sqlite"
            fixture_db(db)
            result = run_generation(
                db_path=db,
                textbook_id="pep-test",
                output_dir=root / "audio",
                limit=1,
                report_path=root / "report.json",
                synthesizer=failing_synth,
                retries=1,
            )
            self.assertEqual(result["counts"]["failed"], 1)
            conn = sqlite3.connect(db)
            row = conn.execute("SELECT status, review_status, reason FROM pronunciation_enrichments").fetchone()
            self.assertEqual(row, ("rejected", "pending", "simulated service failure"))
            conn.close()

    def test_dry_run_does_not_write_files_or_db_rows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "test.sqlite"
            fixture_db(db)
            result = run_generation(
                db_path=db,
                textbook_id="pep-test",
                output_dir=root / "audio",
                report_path=root / "report.json",
                dry_run=True,
                synthesizer=fake_synth,
            )
            self.assertEqual(result["status"], "dry-run")
            self.assertFalse((root / "audio").exists())
            conn = sqlite3.connect(db)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM pronunciation_enrichments").fetchone()[0], 0)
            conn.close()


if __name__ == "__main__":
    unittest.main()
