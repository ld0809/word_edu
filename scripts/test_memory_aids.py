#!/usr/bin/env python3
"""Regression tests for the memory-aids enrichment script."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.enrich_memory_aids import (
    AUTO_SOURCE_ID,
    CURATED_SOURCE_ID,
    SCHEMA_SQL,
    build_auto_gloss,
    build_auto_mnemonic,
    ensure_sources,
    split_lemma,
    write_auto,
    write_curated,
)

SUPPORT_SQL = """
CREATE TABLE sources (
    id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    url TEXT,
    retrieved_at TEXT,
    sha256 TEXT,
    license TEXT,
    license_status TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE word_entries (
    id TEXT PRIMARY KEY,
    textbook_id TEXT NOT NULL,
    unit_id TEXT NOT NULL,
    lemma TEXT NOT NULL,
    normalized_lemma TEXT NOT NULL,
    data_status TEXT NOT NULL,
    reviewed_at TEXT,
    source_id TEXT NOT NULL,
    display_order INTEGER
);
CREATE TABLE word_senses (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL,
    part_of_speech TEXT NOT NULL,
    definition_zh TEXT NOT NULL,
    source_id TEXT NOT NULL,
    verification_status TEXT NOT NULL
);
"""


class MemoryAidSplitTests(unittest.TestCase):
    def test_confidence_splits_into_con_fid_ence(self) -> None:
        segments = split_lemma("confidence")
        self.assertIsNotNone(segments)
        self.assertEqual([s["part"] for s in segments], ["con", "fid", "ence"])
        self.assertTrue(all(s["glossZh"] for s in segments))

    def test_transport_splits_into_trans_port(self) -> None:
        segments = split_lemma("transport")
        self.assertIsNotNone(segments)
        self.assertEqual([s["part"] for s in segments], ["trans", "port"])

    def test_double_prefix_works(self) -> None:
        segments = split_lemma("independent")
        self.assertIsNotNone(segments)
        self.assertEqual([s["part"] for s in segments], ["in", "de", "pend", "ent"])

    def test_unknown_root_is_rejected(self) -> None:
        # really now resolves via the real root (real+ly); pure noise stays out.
        segments = split_lemma("really")
        self.assertIsNotNone(segments)
        self.assertEqual([s["part"] for s in segments], ["real", "ly"])
        self.assertIsNone(split_lemma("happy"))
        self.assertIsNone(split_lemma("slowly"))

    def test_regressions_from_review(self) -> None:
        # Splitter regressions found during the curated review pass.
        self.assertEqual([s["part"] for s in split_lemma("coverage")], ["cover", "age"])
        self.assertEqual([s["part"] for s in split_lemma("reasonable")], ["reason", "able"])
        self.assertEqual([s["part"] for s in split_lemma("aside")], ["a", "side"])
        self.assertEqual([s["part"] for s in split_lemma("version")], ["vers", "ion"])
        self.assertEqual([s["part"] for s in split_lemma("impression")], ["im", "press", "sion"])
        self.assertEqual([s["part"] for s in split_lemma("solution")], ["solut", "ion"])
        self.assertEqual([s["part"] for s in split_lemma("constant")], ["con", "stant"])
        self.assertEqual([s["part"] for s in split_lemma("instance")], ["in", "stance"])
        self.assertIsNone(split_lemma("average"))
        self.assertIsNone(split_lemma("former"))

    def test_phrase_and_multiword_are_rejected(self) -> None:
        self.assertIsNone(split_lemma("sign up (for sth)"))
        self.assertIsNone(split_lemma("look forward to"))

    def test_gloss_and_mnemonic_build(self) -> None:
        segments = split_lemma("confidence")
        self.assertIsNotNone(segments)
        gloss = build_auto_gloss(segments)
        self.assertIn("con(共同；一起)", gloss)
        self.assertIn("fid(信任；相信)", gloss)
        mnemonic = build_auto_mnemonic(segments, ["n. 信心；信任"])
        self.assertTrue(mnemonic.endswith("信心；信任"))


class MemoryAidDbTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False)
        tmp.close()
        self.path = Path(tmp.name)
        self.conn = sqlite3.connect(self.path)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SUPPORT_SQL)
        self.conn.executescript(SCHEMA_SQL)
        ensure_sources(self.conn)

    def tearDown(self) -> None:
        self.conn.close()
        self.path.unlink(missing_ok=True)

    def test_curated_seeds_are_reviewed(self) -> None:
        self.conn.execute(
            """INSERT INTO word_entries
               VALUES ('w-conf', 'b1', 'u1', 'confidence', 'confidence',
                       'pending', NULL, 's1', 1)"""
        )
        self.conn.commit()
        written = write_curated(self.conn)
        self.assertGreater(written, 0)
        row = self.conn.execute(
            "SELECT verification_status, source_id FROM word_morphology WHERE entry_id = 'w-conf'"
        ).fetchone()
        self.assertEqual(row, ("reviewed", CURATED_SOURCE_ID))
        mnemonic = self.conn.execute(
            "SELECT text_zh FROM word_mnemonics WHERE entry_id = 'w-conf'"
        ).fetchone()
        self.assertIsNotNone(mnemonic)
        self.assertIn("信心", mnemonic[0])

    def test_auto_rows_are_pending_and_idempotent(self) -> None:
        self.conn.execute(
            """INSERT INTO word_entries
               VALUES ('w-conf', 'b1', 'u1', 'confidence', 'confidence',
                       'pending', NULL, 's1', 1)"""
        )
        self.conn.execute(
            """INSERT INTO word_senses
               VALUES (1, 'w-conf', 'n.', '信心；信任', 's1', 'pending')"""
        )
        self.conn.commit()
        first = write_auto(self.conn, None, False)
        second = write_auto(self.conn, None, False)
        self.assertEqual(first["written"], 1)
        self.assertEqual(second["written"], 0)
        row = self.conn.execute(
            """SELECT verification_status, source_id, gloss_zh
               FROM word_morphology WHERE entry_id = 'w-conf'"""
        ).fetchone()
        self.assertEqual(row[0], "pending")
        self.assertEqual(row[1], AUTO_SOURCE_ID)
        self.assertIn("fid", row[2])
        self.assertEqual(row[0], "pending")

    def test_curated_seed_covers_no_split_lemma(self) -> None:
        # average is in NO_SPLIT_LEMMAS but has a curated seed; the curated
        # seed must win (reviewed), never the auto tier.
        self.conn.execute(
            """INSERT INTO word_entries
               VALUES ('w-avg', 'b1', 'u1', 'average', 'average',
                       'pending', NULL, 's1', 1)"""
        )
        self.conn.commit()
        written = write_curated(self.conn)
        self.assertGreater(written, 0)
        write_auto(self.conn, None, True)
        row = self.conn.execute(
            "SELECT segments_json, verification_status, source_id FROM word_morphology WHERE entry_id = 'w-avg'"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[1], "reviewed")
        self.assertEqual(row[2], CURATED_SOURCE_ID)
        self.assertIn("aver", row[0])

    def test_replace_auto_clears_stale_rows(self) -> None:
        # An entry whose split now fails must lose its stale auto row when
        # --replace-auto runs (regression for average/former/ecology).
        self.conn.execute(
            """INSERT INTO word_entries
               VALUES ('w-conf', 'b1', 'u1', 'confidence', 'confidence',
                       'pending', NULL, 's1', 1)"""
        )
        self.conn.commit()
        # force a stale auto row for a lemma that split_lemma rejects
        self.conn.execute(
            """INSERT INTO word_morphology
               (entry_id, segments_json, gloss_zh, source_id, verification_status)
               VALUES ('w-conf', '[{"part":"stale"}]', 'stale', ?, 'pending')""",
            (AUTO_SOURCE_ID,),
        )
        write_auto(self.conn, None, True)
        row = self.conn.execute(
            "SELECT gloss_zh FROM word_morphology WHERE entry_id = 'w-conf' AND source_id = ?",
            (AUTO_SOURCE_ID,),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertIn("fid", row[0])

    def test_auto_does_not_overwrite_curated(self) -> None:
        self.conn.execute(
            """INSERT INTO word_entries
               VALUES ('w-conf', 'b1', 'u1', 'confidence', 'confidence',
                       'pending', NULL, 's1', 1)"""
        )
        self.conn.commit()
        write_curated(self.conn)
        write_auto(self.conn, None, False)
        row = self.conn.execute(
            "SELECT verification_status FROM word_morphology WHERE entry_id = 'w-conf'"
        ).fetchone()
        self.assertEqual(row, ("reviewed",))


if __name__ == "__main__":
    unittest.main()
