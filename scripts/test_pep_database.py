#!/usr/bin/env python3
"""Regression tests for official-enrichment ordering validation."""

from __future__ import annotations

import sqlite3
import unittest

from scripts.check_pep_database import check_form_examples, check_official_display_order, check_tatoeba_examples


def connection_with_entries(entries: list[tuple[str, str, str, int | None]]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE units (id TEXT PRIMARY KEY, title TEXT, ordinal INTEGER);
        CREATE TABLE word_entries (
          id TEXT PRIMARY KEY,
          unit_id TEXT NOT NULL,
          normalized_lemma TEXT NOT NULL,
          display_order INTEGER
        );
        """
    )
    conn.execute("INSERT INTO units VALUES ('u1', 'Unit 1', 1)")
    conn.executemany(
        "INSERT INTO word_entries VALUES (?, ?, ?, ?)",
        entries,
    )
    return conn


class OfficialDisplayOrderTests(unittest.TestCase):
    def test_valid_order_is_strict_and_alphabetical(self) -> None:
        conn = connection_with_entries(
            [
                ("a", "u1", "alpha", 1),
                ("b", "u1", "beta", 2),
            ]
        )
        self.assertEqual(
            check_official_display_order(conn),
            {
                "display_order_column_present": True,
                "missing_display_order": 0,
                "duplicate_display_order": 0,
                "non_increasing_display_order": 0,
                "lemma_order_violations": 0,
            },
        )
        conn.close()


class TatoebaExampleCheckTests(unittest.TestCase):
    def test_auditable_tatoeba_rows_pass(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE sources (
              id TEXT PRIMARY KEY, provider TEXT, license_status TEXT,
              verification_status TEXT, sha256 TEXT
            );
            CREATE TABLE word_examples (
              id INTEGER PRIMARY KEY, entry_id TEXT, sense_id INTEGER, source_id TEXT,
              sentence TEXT, translation_zh TEXT, sentence_id INTEGER, translation_id INTEGER,
              owner TEXT, license TEXT, translation_owner TEXT, translation_license TEXT,
              source_url TEXT, captured_at TEXT, verification_status TEXT
            );
            INSERT INTO sources VALUES (
              'source-tatoeba-cc-sentences', 'Tatoeba', 'provided', 'pending',
              'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
            );
            INSERT INTO word_examples VALUES (
              1, 'aid', NULL, 'source-tatoeba-cc-sentences',
              'Perhaps you will seek his aid.', '你也许要寻求他的帮助。', 2403393, 2394810,
              'FeuDRenais2', 'CC BY 2.0 FR', 'fenfang557', 'CC BY 2.0 FR',
              'https://tatoeba.org/en/sentences/show/2403393', '2026-08-09T08:00:00Z', 'pending'
            );
            """
        )

        result = check_tatoeba_examples(conn)

        self.assertTrue(result["auditable"])
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["null_sense_rows"], 1)
        conn.close()

    def test_missing_translation_license_fails(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE sources (
              id TEXT PRIMARY KEY, provider TEXT, license_status TEXT,
              verification_status TEXT, sha256 TEXT
            );
            CREATE TABLE word_examples (
              id INTEGER PRIMARY KEY, entry_id TEXT, sense_id INTEGER, source_id TEXT,
              sentence TEXT, translation_zh TEXT, sentence_id INTEGER, translation_id INTEGER,
              owner TEXT, license TEXT, translation_owner TEXT, translation_license TEXT,
              source_url TEXT, captured_at TEXT, verification_status TEXT
            );
            INSERT INTO sources VALUES (
              'source-tatoeba-cc-sentences', 'Tatoeba', 'provided', 'pending',
              'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
            );
            INSERT INTO word_examples VALUES (
              1, 'aid', NULL, 'source-tatoeba-cc-sentences', 'Aid me.', '帮助我。', 1, 2,
              NULL, 'CC0 1.0', NULL, NULL,
              'https://tatoeba.org/en/sentences/show/1', '2026-08-09T08:00:00Z', 'pending'
            );
            """
        )

        self.assertEqual(check_tatoeba_examples(conn)["invalid_rows"], 1)
        conn.close()

    def test_anonymous_owner_fails_auditable_gate(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE sources (
              id TEXT PRIMARY KEY, provider TEXT, license_status TEXT,
              verification_status TEXT, sha256 TEXT
            );
            CREATE TABLE word_examples (
              id INTEGER PRIMARY KEY, entry_id TEXT, sense_id INTEGER, source_id TEXT,
              sentence TEXT, translation_zh TEXT, sentence_id INTEGER, translation_id INTEGER,
              owner TEXT, license TEXT, translation_owner TEXT, translation_license TEXT,
              source_url TEXT, captured_at TEXT, verification_status TEXT
            );
            INSERT INTO sources VALUES (
              'source-tatoeba-cc-sentences', 'Tatoeba', 'provided', 'pending',
              'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
            );
            INSERT INTO word_examples VALUES (
              1, 'aid', NULL, 'source-tatoeba-cc-sentences', 'Aid me.', '帮助我。', 1, 2,
              NULL, 'CC0 1.0', 'translator', 'CC0 1.0',
              'https://tatoeba.org/en/sentences/show/1', '2026-08-09T08:00:00Z', 'pending'
            );
            """
        )

        result = check_tatoeba_examples(conn)

        self.assertEqual(result["missing_owner_rows"], 1)
        self.assertFalse(result["auditable"])
        conn.close()

    def test_table_without_tatoeba_source_fails_coverage(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE sources (
              id TEXT PRIMARY KEY, provider TEXT, license_status TEXT,
              verification_status TEXT, sha256 TEXT
            );
            CREATE TABLE word_examples (
              id INTEGER PRIMARY KEY, entry_id TEXT, sense_id INTEGER, source_id TEXT,
              sentence TEXT, translation_zh TEXT, sentence_id INTEGER, translation_id INTEGER,
              owner TEXT, license TEXT, translation_owner TEXT, translation_license TEXT,
              source_url TEXT, captured_at TEXT, verification_status TEXT
            );
            """
        )

        result = check_tatoeba_examples(conn)

        self.assertTrue(result["table_present"])
        self.assertFalse(result["source_present"])
        self.assertFalse(result["auditable"])
        conn.close()

    def test_duplicate_display_order_fails_strict_check(self) -> None:
        conn = connection_with_entries(
            [
                ("a", "u1", "alpha", 1),
                ("b", "u1", "beta", 1),
            ]
        )
        result = check_official_display_order(conn)
        self.assertEqual(result["duplicate_display_order"], 1)
        self.assertEqual(result["non_increasing_display_order"], 1)
        conn.close()

    def test_normalized_lemma_order_is_checked_independently(self) -> None:
        conn = connection_with_entries(
            [
                ("a", "u1", "zeta", 1),
                ("b", "u1", "alpha", 2),
            ]
        )
        result = check_official_display_order(conn)
        self.assertEqual(result["lemma_order_violations"], 1)
        conn.close()

    def test_missing_display_order_is_reported(self) -> None:
        conn = connection_with_entries(
            [("a", "u1", "alpha", None)]
        )
        self.assertEqual(check_official_display_order(conn)["missing_display_order"], 1)
        conn.close()


class FormExamplesCheckTests(unittest.TestCase):
    def test_form_examples_auditable(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE sources (
              id TEXT PRIMARY KEY, provider TEXT, license_status TEXT,
              verification_status TEXT, sha256 TEXT
            );
            CREATE TABLE word_entries (
              id TEXT PRIMARY KEY, textbook_id TEXT NOT NULL, unit_id TEXT NOT NULL,
              lemma TEXT NOT NULL, display_order INTEGER
            );
            CREATE TABLE word_form_examples (
              id INTEGER PRIMARY KEY, entry_id TEXT, form TEXT, form_type TEXT,
              part_of_speech TEXT, sentence TEXT, translation_zh TEXT,
              sentence_id INTEGER, translation_id INTEGER, owner TEXT, license TEXT,
              translation_owner TEXT, translation_license TEXT, source_url TEXT,
              captured_at TEXT, verification_status TEXT
            );
            INSERT INTO sources VALUES (
              'source-tatoeba-cc-sentences', 'Tatoeba', 'provided', 'pending',
              'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
            );
            INSERT INTO word_entries VALUES ('aid', 'pep-2019-b1', 'unit-a', 'aid', 1);
            INSERT INTO word_form_examples VALUES (
              1, 'aid', 'aided', 'past_tense', 'v.',
              'He aided the rescue effort.', '他帮助了救援工作。', 555001, 555002,
              'form-owner', 'CC BY 2.0 FR', 'trans-owner', 'CC BY 2.0 FR',
              'https://tatoeba.org/en/sentences/show/555001', '2026-08-09T09:00:00Z', 'pending'
            );
            """
        )
        result = check_form_examples(conn)
        self.assertTrue(result["table_present"])
        self.assertTrue(result["auditable"])
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["entries"], 1)
        conn.close()

    def test_form_examples_missing_owner_fails(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE sources (
              id TEXT PRIMARY KEY, provider TEXT, license_status TEXT,
              verification_status TEXT, sha256 TEXT
            );
            CREATE TABLE word_entries (
              id TEXT PRIMARY KEY, textbook_id TEXT NOT NULL, unit_id TEXT NOT NULL,
              lemma TEXT NOT NULL, display_order INTEGER
            );
            CREATE TABLE word_form_examples (
              id INTEGER PRIMARY KEY, entry_id TEXT, form TEXT, form_type TEXT,
              part_of_speech TEXT, sentence TEXT, translation_zh TEXT,
              sentence_id INTEGER, translation_id INTEGER, owner TEXT, license TEXT,
              translation_owner TEXT, translation_license TEXT, source_url TEXT,
              captured_at TEXT, verification_status TEXT
            );
            INSERT INTO sources VALUES (
              'source-tatoeba-cc-sentences', 'Tatoeba', 'provided', 'pending',
              'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
            );
            INSERT INTO word_entries VALUES ('aid', 'pep-2019-b1', 'unit-a', 'aid', 1);
            INSERT INTO word_form_examples VALUES (
              1, 'aid', 'aided', 'past_tense', 'v.', 'Aid me.', '帮助我。', 1, 2,
              NULL, 'CC0 1.0', NULL, NULL,
              'https://tatoeba.org/en/sentences/show/1', '2026-08-09T08:00:00Z', 'pending'
            );
            """
        )
        result = check_form_examples(conn)
        self.assertFalse(result["auditable"])
        self.assertEqual(result["missing_owner_rows"], 1)
        conn.close()


if __name__ == "__main__":
    unittest.main()
