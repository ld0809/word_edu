# Project Contract

## Canonical paths

- Importer: `scripts/import_pep_vocabulary.py`
- Official parser/enricher: `scripts/enrich_pep_official.py`
- Database validator: `scripts/check_pep_database.py`
- Database tests: `scripts/test_pep_import.py`, `scripts/test_pep_enrichment.py`, `scripts/test_pep_database.py`
- Raw inputs and manifest: `data/raw/`
- SQLite outputs: `db/`
- Reports: `reports/`

## Snapshot contract

The official browser snapshot is JSON with `source_url`, `asset_url`, `retrieved_at`, `page_range`, and a `pages` array. Every page has an integer `page` and raw extracted `text`. Keep the source's legacy IPA text; conversion belongs in the enrichment script so the raw snapshot remains auditable. If `asset_url` is session-bound or signed, persist only a redacted stable path/origin.

For every new book, create a separate `data/raw/<book>-official-expected-rows.json` containing the independently reviewed normalized lemma, source page, and unit marker for each official appendix row. This expected set is the completeness oracle for enrichment.

## SQLite enrichment tables

- `textbooks`, `units`, `word_entries`: canonical textbook and unit ownership.
- `word_senses`, `word_forms`: imported meanings and base forms with source IDs.
- `official_word_list`: official appendix lemma, raw/converted IPA, POS, Chinese definition, unit marker, PDF page, and review status.
- `pronunciations`: official IPA linked to an entry.
- `pronunciation_enrichments`: generated local MP3 paths from `source-edge-tts` plus optional external metadata; generated files use `downloaded_pending` and remain pending license review.
- `form_enrichments`: generated inflection candidates; retain `generated_pending` until verified.
- `entry_sources`, `sources`, `import_rejections`: provenance, license state, and rejected source rows.

## Required invariants

1. Every word entry has an `entry_sources` row and every sense/form has a source ID.
2. Official IPA contains no private-use glyphs or legacy colon length markers; use Unicode `ː`.
3. Every entry has a non-null, unique `display_order` within its unit, and normalized lemmas increase in that order.
4. `matched_entries` equals entries actually linked with `official-vocabulary`; aliases must be called out in `legacy_source_extras`.
5. Unknown licenses and unreviewed official/generated records remain explicitly pending.
6. Generated audio paths are relative to the project root and stable per entry/voice; successful rows have a corresponding MP3 file, while failures are explicitly `rejected` and recorded in both SQLite and the audio report.
7. Every generated voice uses its own source ID/variant; rerunning one voice must not delete another voice's rows or files.

## Adding another book

The current project scripts are Book 1-specific. Before adding Book 2 or later:

1. Parameterize importer selection (`book`, `TEXTBOOK_ID`, `SOURCE_ID`, `UNIT_ORDER`), enrichment source IDs/page range, checker expected units/default paths, and the test fixtures.
2. Bind snapshot metadata (`source_url`, redacted/stable `asset_url`, `retrieved_at`, `page_range`, and SHA-256) to a target manifest entry.
3. Create an independent expected-headword manifest from the official appendix itself. Compare normalized lemma + page/unit marker sets against `official_word_list`; report every difference.
4. Write to an isolated target database until the target-specific gates pass. Merge databases only through an explicit migration with foreign-key and source-ID tests.
