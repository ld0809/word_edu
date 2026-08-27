#!/usr/bin/env python3
"""Backfill Chinese translations for Exam-provider example sentences.

Reads batch-NN.json (sentence list) + batch-NN.zh.json (translations, same
order) from data/primary-enrichment/exam-translations/ and updates
word_examples.translation_zh for rows whose source provider is 'Exam',
matching by exact sentence text.

Idempotent: only overwrites rows where translation_zh IS NULL or ''.
Use --force to overwrite existing translations.
"""
import argparse
import glob
import json
import os
import shutil
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "db", "pep_senior_high_english.sqlite")
DEFAULT_DIR = os.path.join(ROOT, "data", "primary-enrichment", "exam-translations")


def load_pairs(translation_dir: str) -> dict[str, str]:
    """Return sentence -> translation mapping from batch files in a directory."""
    pairs: dict[str, str] = {}
    batches = sorted(glob.glob(os.path.join(translation_dir, "batch-*.json")))
    batches = [b for b in batches if not b.endswith(".zh.json")]
    for batch_path in batches:
        zh_path = batch_path.replace(".json", ".zh.json")
        if not os.path.exists(zh_path):
            # skip incomplete batches so translations can be applied incrementally
            continue
        sentences = json.load(open(batch_path))
        translations = json.load(open(zh_path))
        if len(sentences) != len(translations):
            sys.exit(
                f"length mismatch {batch_path}: {len(sentences)} vs {len(translations)}"
            )
        for item, zh in zip(sentences, translations):
            sentence = item["sentence"]
            if not zh or not zh.strip():
                sys.exit(f"empty translation for: {sentence!r}")
            if sentence in pairs and pairs[sentence] != zh:
                sys.exit(f"conflicting translations for: {sentence!r}")
            pairs[sentence] = zh
    return pairs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="overwrite existing translations")
    parser.add_argument("--dir", default=DEFAULT_DIR, help="translation batch directory")
    args = parser.parse_args()

    pairs = load_pairs(args.dir)
    print(f"loaded {len(pairs)} sentence translations (dir={args.dir})")

    conn = sqlite3.connect(DB_PATH)
    exam_rows = conn.execute(
        """SELECT e.id, e.sentence, e.translation_zh FROM word_examples e
           JOIN sources s ON s.id = e.source_id WHERE s.provider = 'Exam'"""
    ).fetchall()
    print(f"exam example rows in DB: {len(exam_rows)}")

    updates = []
    missing = []
    for row_id, sentence, current in exam_rows:
        zh = pairs.get(sentence)
        if zh is None:
            missing.append(sentence)
            continue
        if current and not args.force:
            continue
        updates.append((zh, row_id))

    print(f"rows to update: {len(updates)}")
    print(f"sentences without translation: {len(missing)}")
    for s in missing[:10]:
        print("  missing:", s[:80])

    if args.dry_run:
        print("dry run, no changes made")
        return

    if updates:
        backup = f"{DB_PATH}.bak-exam-translations-{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(DB_PATH, backup)
        print(f"backup: {backup}")
        conn.executemany(
            "UPDATE word_examples SET translation_zh = ? WHERE id = ?", updates
        )
        conn.commit()
        print(f"updated {len(updates)} rows")

    remaining = conn.execute(
        """SELECT COUNT(*) FROM word_examples e JOIN sources s ON s.id = e.source_id
           WHERE s.provider = 'Exam' AND (translation_zh IS NULL OR translation_zh = '')"""
    ).fetchone()[0]
    print(f"exam rows still without translation: {remaining}")
    conn.close()


if __name__ == "__main__":
    main()
