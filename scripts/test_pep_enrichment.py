#!/usr/bin/env python3
"""Regression tests for the official appendix parser and IPA conversion."""

from __future__ import annotations

import json
import sqlite3
import unittest

from scripts.enrich_pep_official import (
    DEFAULT_SNAPSHOT,
    convert_ipa,
    enrich_forms,
    extract_official,
    source_rows,
)


class OfficialEnrichmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pages = source_rows(json.loads(DEFAULT_SNAPSHOT.read_text(encoding="utf-8")))

    def test_legacy_ipa_is_unicode_and_readable(self) -> None:
        self.assertEqual(convert_ipa("\uf022t\uf053"), "/ˈtʃ/")
        self.assertNotRegex(convert_ipa("\uf022neI \uf053 n"), r"[\ue000-\uf8ff]|__")

    def test_x2_legacy_glyphs_decode_to_unicode(self) -> None:
        #  = dictionary abbreviation hyphen (NAmE ˈvaɪt- → ˈvaɪtəmən)
        self.assertEqual(convert_ipa(chr(0xF02D)), "/-/")
        #  = combining tilde for French nasal vowel (Jean /ʒɑ̃ːn/)
        self.assertEqual(convert_ipa("dʒɑ" + chr(0xF07E) + "ːn"), "/dʒɑ̃ːn/")
        self.assertNotRegex(convert_ipa("dʒɑ" + chr(0xF07E) + "ːn"), r"[-]|__")

    def test_header_does_not_steal_vocabulary_pronunciation(self) -> None:
        item = extract_official("vocabulary", self.pages)
        self.assertIsNotNone(item)
        self.assertEqual(item["page"], 131)
        self.assertEqual(item["ipa"], "/vəˈkæbjələri; NAmE -leri/")

    def test_phrases_without_ipa_remain_explicitly_unpronounced(self) -> None:
        item = extract_official("leave ... alone", self.pages)
        self.assertIsNotNone(item)
        self.assertIsNone(item["ipa"])
        self.assertEqual(item["unit_marker"], "w")

    def test_same_surface_is_preserved_for_distinct_inflection_types(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE word_entries (id TEXT PRIMARY KEY, lemma TEXT NOT NULL);
            CREATE TABLE word_senses (
              id INTEGER PRIMARY KEY,
              entry_id TEXT NOT NULL,
              part_of_speech TEXT NOT NULL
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
              reason TEXT NOT NULL DEFAULT '',
              UNIQUE (entry_id, source_id, part_of_speech, form_type, form)
            );
            INSERT INTO word_entries VALUES ('aid-entry', 'aid');
            INSERT INTO word_senses(entry_id, part_of_speech) VALUES ('aid-entry', 'vi. & vt.');
            """
        )

        enrich_forms(conn)

        rows = conn.execute(
            "SELECT form_type, form, review_status FROM form_enrichments ORDER BY form_type"
        ).fetchall()
        self.assertIn(("past_tense", "aided", "pending"), rows)
        self.assertIn(("past_participle", "aided", "pending"), rows)
        conn.close()

    def test_rerun_preserves_reviewed_and_rejected_form_decisions(self) -> None:
        conn = sqlite3.connect(":memory:")
        conn.executescript(
            """
            CREATE TABLE word_entries (id TEXT PRIMARY KEY, lemma TEXT NOT NULL);
            CREATE TABLE word_senses (
              id INTEGER PRIMARY KEY, entry_id TEXT NOT NULL, part_of_speech TEXT NOT NULL
            );
            CREATE TABLE form_enrichments (
              id INTEGER PRIMARY KEY, entry_id TEXT NOT NULL, source_id TEXT NOT NULL,
              part_of_speech TEXT NOT NULL, form_type TEXT NOT NULL, form TEXT NOT NULL,
              status TEXT NOT NULL, review_status TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '',
              UNIQUE (entry_id, source_id, part_of_speech, form_type, form)
            );
            INSERT INTO word_entries VALUES ('aid-entry', 'aid');
            INSERT INTO word_senses(entry_id, part_of_speech) VALUES ('aid-entry', 'vi. & vt.');
            """
        )
        enrich_forms(conn)
        conn.execute(
            "UPDATE form_enrichments SET review_status = 'reviewed' WHERE form_type = 'past_tense'"
        )
        conn.execute(
            "UPDATE form_enrichments SET review_status = 'rejected', status = 'rejected' WHERE form_type = 'past_participle'"
        )

        enrich_forms(conn)

        decisions = conn.execute(
            "SELECT form_type, form, status, review_status FROM form_enrichments WHERE form_type LIKE 'past_%' ORDER BY form_type"
        ).fetchall()
        self.assertEqual(
            decisions,
            [
                ("past_participle", "aided", "rejected", "rejected"),
                ("past_tense", "aided", "generated_pending", "reviewed"),
            ],
        )
        conn.close()


if __name__ == "__main__":
    unittest.main()
