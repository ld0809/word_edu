#!/usr/bin/env python3
"""Regression tests for auditable Tatoeba example capture and import."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.capture_tatoeba_examples import (
    SOURCE_ID,
    capture_snapshot,
    import_snapshot,
    request_parameters,
    select_example,
)


def tatoeba_result(
    sentence_id: int,
    text: str,
    translation_id: int | None = None,
    translation: str | None = None,
) -> dict:
    translations = []
    if translation_id is not None and translation is not None:
        translations = [
            {
                "id": translation_id,
                "lang": "cmn",
                "text": translation,
                "script": "Hans",
                "license": "CC BY 2.0 FR",
                "owner": "translator",
                "is_direct": True,
            }
        ]
    return {
        "id": sentence_id,
        "text": text,
        "lang": "eng",
        "license": "CC BY 2.0 FR",
        "owner": "FeuDRenais2",
        "is_unapproved": False,
        "translations": translations,
    }


class TatoebaSelectionTests(unittest.TestCase):
    def test_exact_lemma_selection_rejects_inflections_and_acronyms(self) -> None:
        results = [
            tatoeba_result(1, "Drinking wine aids digestion.", 11, "喝葡萄酒有助于消化。"),
            tatoeba_result(2, "AIDS remains a public health concern.", 12, "艾滋病仍是公共卫生问题。"),
            tatoeba_result(2403393, "Perhaps you will seek his aid.", 2394810, "你也许要寻求他的帮助。"),
        ]

        selected = select_example("aid", results)

        self.assertEqual(selected["sentence_id"], 2403393)
        self.assertEqual(selected["sentence"], "Perhaps you will seek his aid.")
        self.assertEqual(selected["translation_id"], 2394810)
        self.assertEqual(selected["translation_zh"], "你也许要寻求他的帮助。")
        self.assertEqual(selected["owner"], "FeuDRenais2")
        self.assertEqual(selected["license"], "CC BY 2.0 FR")
        self.assertEqual(selected["url"], "https://tatoeba.org/en/sentences/show/2403393")

    def test_unmatched_query_is_explicit(self) -> None:
        self.assertIsNone(select_example("aid", [tatoeba_result(1, "Drinking wine aids digestion.")]))

    def test_quality_gate_rejects_indirect_or_overlong_results(self) -> None:
        indirect = tatoeba_result(2, "I need aid.", 20, "我需要帮助。")
        indirect["translations"][0]["is_direct"] = False
        overlong = tatoeba_result(3, "aid " + "x" * 200, 30, "帮助")

        self.assertIsNone(select_example("aid", [indirect, overlong]))

    def test_quality_gate_requires_sentence_and_translation_owners(self) -> None:
        anonymous_sentence = tatoeba_result(6, "I need aid.", 60, "我需要帮助。")
        anonymous_sentence["owner"] = None
        anonymous_translation = tatoeba_result(7, "They need aid.", 70, "他们需要帮助。")
        anonymous_translation["translations"][0]["owner"] = " "

        self.assertIsNone(select_example("aid", [anonymous_sentence, anonymous_translation]))

    def test_query_and_selector_exclude_unapproved_content(self) -> None:
        parameters = request_parameters("aid")
        self.assertEqual(parameters["trans:is_direct"], "yes")
        self.assertEqual(parameters["is_unapproved"], "no")
        self.assertEqual(parameters["trans:is_unapproved"], "no")
        self.assertEqual(parameters["showtrans"], "matching")
        unapproved_sentence = tatoeba_result(4, "I need aid.", 40, "我需要帮助。")
        unapproved_sentence["is_unapproved"] = True
        unapproved_translation = tatoeba_result(5, "They need aid.", 50, "他们需要帮助。")
        unapproved_translation["translations"][0]["is_unapproved"] = True

        self.assertIsNone(select_example("aid", [unapproved_sentence, unapproved_translation]))

    def test_phrase_must_match_literal_normalized_phrase(self) -> None:
        results = [
            tatoeba_result(1, "The attractive display drew a crowd.", 11, "漂亮的展览吸引了人群。"),
            tatoeba_result(2, "Students may be attracted to music.", 12, "学生可能会被音乐吸引。"),
        ]

        selected = select_example("be attracted to", results)

        self.assertEqual(selected["sentence_id"], 2)

    def test_ellipsis_slots_require_both_sides_of_prefer_comparison(self) -> None:
        results = [
            tatoeba_result(1, "I'd prefer to go now.", 11, "我宁愿现在走。"),
            tatoeba_result(2, "I prefer cats to dogs.", 12, "比起狗，我更喜欢猫。"),
        ]

        selected = select_example("prefer ... to ...", results)

        self.assertEqual(selected["sentence_id"], 2)


class TatoebaImportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_directory = tempfile.TemporaryDirectory()
        root = Path(self.temp_directory.name)
        self.snapshot_path = root / "tatoeba.json"
        self.manifest_path = root / "SOURCE-MANIFEST.json"
        self.db_path = root / "vocabulary.sqlite"
        self.report_path = root / "report.json"
        snapshot = {
            "schema_version": 1,
            "provider": "Tatoeba",
            "source_url": "https://api.tatoeba.org/v1/sentences",
            "captured_at": "2026-08-09T08:00:00Z",
            "queries": [
                {
                    "entry_id": "aid-entry",
                    "lemma": "aid",
                    "query": "aid",
                    "status": "matched",
                    "example": {
                        "sentence_id": 2403393,
                        "sentence": "Perhaps you will seek his aid.",
                        "translation_id": 2394810,
                        "translation_zh": "你也许要寻求他的帮助。",
                        "translation_owner": "fenfang557",
                        "translation_license": "CC BY 2.0 FR",
                        "owner": "FeuDRenais2",
                        "license": "CC BY 2.0 FR",
                        "url": "https://tatoeba.org/en/sentences/show/2403393",
                    },
                },
                {
                    "entry_id": "missing-entry",
                    "lemma": "not-found",
                    "query": "not-found",
                    "status": "unmatched",
                    "example": None,
                },
            ],
        }
        self.snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
        snapshot_hash = hashlib.sha256(self.snapshot_path.read_bytes()).hexdigest()
        self.manifest_path.write_text(
            json.dumps(
                {
                    "sources": [
                        {
                            "id": SOURCE_ID,
                            "kind": "example-sentence-api",
                            "provider": "Tatoeba",
                            "url": "https://api.tatoeba.org/v1/sentences",
                            "source_file": str(self.snapshot_path),
                            "sha256": snapshot_hash,
                            "license": "Mixed per-sentence Creative Commons licenses",
                            "license_status": "provided",
                            "verification_status": "pending",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        conn = sqlite3.connect(self.db_path)
        conn.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE sources (
              id TEXT PRIMARY KEY,
              source_type TEXT NOT NULL,
              provider TEXT NOT NULL,
              title TEXT NOT NULL,
              url TEXT,
              retrieved_at TEXT,
              sha256 TEXT,
              license TEXT,
              license_status TEXT NOT NULL,
              verification_status TEXT NOT NULL,
              note TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE word_entries (id TEXT PRIMARY KEY, lemma TEXT NOT NULL);
            CREATE TABLE word_senses (id INTEGER PRIMARY KEY, entry_id TEXT NOT NULL);
            INSERT INTO word_entries VALUES ('aid-entry', 'aid'), ('missing-entry', 'not-found');
            INSERT INTO word_senses VALUES (263, 'aid-entry'), (264, 'aid-entry');
            """
        )
        conn.commit()
        conn.close()
    def tearDown(self) -> None:
        self.temp_directory.cleanup()

    def test_import_is_auditable_null_sense_and_idempotent(self) -> None:
        first = import_snapshot(
            self.db_path,
            self.snapshot_path,
            self.manifest_path,
            self.report_path,
        )
        second = import_snapshot(
            self.db_path,
            self.snapshot_path,
            self.manifest_path,
            self.report_path,
        )

        self.assertEqual(first["counts"], {"matched": 1, "unmatched": 1, "imported": 1})
        self.assertEqual(second["counts"], first["counts"])
        conn = sqlite3.connect(self.db_path)
        source = conn.execute(
            "SELECT provider, license_status, verification_status FROM sources WHERE id = ?",
            (SOURCE_ID,),
        ).fetchone()
        example = conn.execute(
            """
            SELECT sense_id, sentence, translation_zh, sentence_id, translation_id,
                   owner, license, translation_owner, translation_license,
                   source_url, verification_status
            FROM word_examples
            """
        ).fetchone()
        self.assertEqual(source, ("Tatoeba", "provided", "pending"))
        self.assertEqual(
            example,
            (
                None,
                "Perhaps you will seek his aid.",
                "你也许要寻求他的帮助。",
                2403393,
                2394810,
                "FeuDRenais2",
                "CC BY 2.0 FR",
                "fenfang557",
                "CC BY 2.0 FR",
                "https://tatoeba.org/en/sentences/show/2403393",
                "pending",
            ),
        )
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM word_examples").fetchone()[0], 1)
        conn.close()

    def test_tampered_snapshot_hash_is_rejected(self) -> None:
        self.snapshot_path.write_text('{"tampered": true}', encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            import_snapshot(
                self.db_path,
                self.snapshot_path,
                self.manifest_path,
                self.report_path,
            )

    def test_matching_import_preserves_manual_sense_and_review_status(self) -> None:
        import_snapshot(self.db_path, self.snapshot_path, self.manifest_path, self.report_path)
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "UPDATE word_examples SET sense_id = 263, verification_status = 'reviewed', owner = 'old-owner'"
        )
        conn.commit()
        conn.close()

        import_snapshot(self.db_path, self.snapshot_path, self.manifest_path, self.report_path)

        conn = sqlite3.connect(self.db_path)
        row = conn.execute(
            "SELECT sense_id, verification_status, owner FROM word_examples WHERE sentence_id = 2403393"
        ).fetchone()
        self.assertEqual(row, (263, "reviewed", "FeuDRenais2"))
        conn.close()

    def test_stale_cleanup_preserves_reviewed_rejected_and_sense_bound_rows(self) -> None:
        import_snapshot(self.db_path, self.snapshot_path, self.manifest_path, self.report_path)
        conn = sqlite3.connect(self.db_path)
        insert = conn.execute
        base = (
            "aid-entry", SOURCE_ID, "stale", "旧译文", 999,
            "owner", "CC0 1.0", "translator", "CC0 1.0",
            "https://tatoeba.org/en/sentences/show/999", "2026-08-09T08:00:00Z",
        )
        for offset, sense_id, status in (
            (0, None, "pending"),
            (1, None, "reviewed"),
            (2, None, "rejected"),
            (3, 263, "pending"),
        ):
            sentence_id = 999 + offset
            insert(
                """
                INSERT INTO word_examples
                  (entry_id, sense_id, source_id, sentence, translation_zh, sentence_id,
                   translation_id, owner, license, translation_owner, translation_license,
                   source_url, captured_at, verification_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    base[0], sense_id, base[1], f"stale {offset}", base[3], sentence_id,
                    1999 + offset, base[5], base[6], base[7], base[8],
                    f"https://tatoeba.org/en/sentences/show/{sentence_id}", base[10], status,
                ),
            )
        conn.commit()
        conn.close()

        import_snapshot(self.db_path, self.snapshot_path, self.manifest_path, self.report_path)

        conn = sqlite3.connect(self.db_path)
        stale = conn.execute(
            "SELECT sentence_id, sense_id, verification_status FROM word_examples WHERE sentence_id BETWEEN 999 AND 1002 ORDER BY sentence_id"
        ).fetchall()
        self.assertEqual(
            stale,
            [(1000, None, "reviewed"), (1001, None, "rejected"), (1002, 263, "pending")],
        )
        conn.close()


class TargetedCaptureTests(unittest.TestCase):
    def test_refreshes_only_requested_entry_and_preserves_other_queries(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db_path = root / "vocabulary.sqlite"
            snapshot_path = root / "snapshot.json"
            conn = sqlite3.connect(db_path)
            conn.executescript(
                """
                CREATE TABLE word_entries (
                  id TEXT PRIMARY KEY, lemma TEXT, unit_id TEXT,
                  display_order INTEGER, normalized_lemma TEXT
                );
                INSERT INTO word_entries VALUES
                  ('entry-a', 'aid', 'unit-a', 1, 'aid'),
                  ('entry-b', 'prefer ... to ...', 'unit-a', 2, 'prefer to');
                """
            )
            conn.close()
            snapshot_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "provider": "Tatoeba",
                        "source_url": "https://api.tatoeba.org/v1/sentences",
                        "captured_at": "2026-08-09T08:00:00Z",
                        "capture": {"previous_errors": []},
                        "queries": [
                            {"entry_id": "entry-a", "lemma": "aid", "status": "unmatched", "example": None},
                            {"entry_id": "entry-b", "lemma": "prefer ... to ...", "status": "unmatched", "example": None},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            refreshed = {
                "entry_id": "entry-b",
                "lemma": "prefer ... to ...",
                "query": "prefer to",
                "status": "matched",
                "result_count": 1,
                "captured_at": "2026-08-09T09:00:00Z",
                "example": {"sentence_id": 2},
            }

            with patch("scripts.capture_tatoeba_examples._capture_entry", return_value=refreshed) as capture:
                snapshot = capture_snapshot(
                    db_path,
                    snapshot_path,
                    refresh_entry_ids={"entry-b"},
                )

            capture.assert_called_once()
            self.assertEqual(snapshot["queries"][0]["status"], "unmatched")
            self.assertEqual(snapshot["queries"][1]["example"], {"sentence_id": 2})
            self.assertEqual(snapshot["capture"]["targeted_entry_ids"], ["entry-b"])

    def test_fresh_capture_without_previous_snapshot_does_not_crash(self) -> None:
        """Regression: a plain capture with no prior snapshot file must assemble the
        snapshot even when previous_snapshot is None (guard in previous_errors)."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db_path = root / "vocabulary.sqlite"
            snapshot_path = root / "snapshot.json"
            conn = sqlite3.connect(db_path)
            conn.executescript(
                """
                CREATE TABLE word_entries (
                  id TEXT PRIMARY KEY, lemma TEXT, unit_id TEXT,
                  display_order INTEGER, normalized_lemma TEXT
                );
                INSERT INTO word_entries VALUES
                  ('entry-a', 'aid', 'unit-a', 1, 'aid');
                """
            )
            conn.close()
            captured = {
                "entry_id": "entry-a",
                "lemma": "aid",
                "query": "aid",
                "status": "unmatched",
                "result_count": 0,
                "example": None,
            }

            with patch("scripts.capture_tatoeba_examples._capture_entry", return_value=captured):
                snapshot = capture_snapshot(db_path, snapshot_path)

            self.assertEqual(len(snapshot["queries"]), 1)
            self.assertEqual(snapshot["queries"][0]["status"], "unmatched")
            self.assertEqual(snapshot["capture"]["previous_errors"], [])
            self.assertEqual(snapshot["capture"]["targeted_entry_ids"], [])
            # the snapshot file itself is written before returning
            self.assertTrue(snapshot_path.exists())
            self.assertEqual(json.loads(snapshot_path.read_text(encoding="utf-8"))["queries"][0]["entry_id"], "entry-a")


class FormExampleCaptureTests(unittest.TestCase):
    def test_noise_form_detection(self) -> None:
        from scripts.capture_form_examples import is_noise_form

        # generated noise: ed/ing + er/est
        self.assertTrue(is_noise_form("addicteder", "adj", "comparative"))
        self.assertTrue(is_noise_form("advancedest", "adj", "superlative"))
        self.assertTrue(is_noise_form("alarminger", "adj", "comparative"))
        # polysyllabic adjective comparative/superlative mistakes
        self.assertTrue(is_noise_form("abnormaler", "adj", "comparative"))
        self.assertTrue(is_noise_form("abstractest", "adj", "superlative"))
        # legitimate forms are kept
        self.assertFalse(is_noise_form("challenged", "v", "past_tense"))
        self.assertFalse(is_noise_form("adventures", "n", "plural"))
        self.assertFalse(is_noise_form("attracted", "v", "past_tense"))
        self.assertFalse(is_noise_form("better", "adj", "comparative"))

    def test_collect_forms_skips_noise_and_lemma(self) -> None:
        from scripts.capture_form_examples import collect_forms

        import tempfile
        tmp = tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False)
        tmp.close()
        path = Path(tmp.name)
        conn = sqlite3.connect(path)
        conn.executescript(
            """
            CREATE TABLE word_entries (
              id TEXT PRIMARY KEY,
              textbook_id TEXT NOT NULL,
              unit_id TEXT NOT NULL,
              lemma TEXT NOT NULL,
              normalized_lemma TEXT NOT NULL,
              verification_status TEXT NOT NULL,
              image_url TEXT,
              source_id TEXT NOT NULL,
              display_order INTEGER NOT NULL
            );
            CREATE TABLE form_enrichments (
              id INTEGER PRIMARY KEY,
              entry_id TEXT NOT NULL,
              source_id TEXT NOT NULL,
              part_of_speech TEXT NOT NULL,
              form_type TEXT NOT NULL,
              form TEXT NOT NULL,
              status TEXT NOT NULL,
              review_status TEXT NOT NULL,
              reason TEXT NOT NULL
            );
            """
        )
        conn.execute(
            "INSERT INTO word_entries VALUES ('w1','b1','u1','challenge','challenge','pending',NULL,'s1',1)"
        )
        conn.execute(
            "INSERT INTO word_entries VALUES ('w2','b1','u1','abnormal','abnormal','pending',NULL,'s1',2)"
        )
        for form_type, form, pos in [
            ("past_tense", "challenged", "v"),
            ("plural", "challenges", "n"),
            ("comparative", "abnormaler", "adj"),
        ]:
            conn.execute(
                "INSERT INTO form_enrichments (entry_id, source_id, part_of_speech, form_type, form, status, review_status, reason) VALUES (?, 's1', ?, ?, ?, 'done', 'pending', 'gen')",
                ("w1" if form_type != "comparative" else "w2", pos, form_type, form),
            )
        conn.commit()
        conn.close()

        forms = collect_forms(path)
        got = {(entry_id, form) for form, _pos, _ftype, entry_id in forms}
        self.assertIn(("w1", "challenged"), got)
        self.assertIn(("w1", "challenges"), got)
        # abnormaler is noise -> excluded
        self.assertNotIn(("w2", "abnormaler"), got)
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
