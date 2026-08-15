---
name: pep-vocabulary-capture
description: |
  Capture and enrich PEP senior-high English textbook vocabulary into this project's SQLite database from a logged-in National Smart Education Platform textbook, including raw browser snapshots, SHA-256 manifests, official IPA, local Edge-TTS MP3 generation, inflection candidates, provenance, and quality gates. Use when adding remaining books or units, rerunning a capture, generating pronunciation audio, or diagnosing missing words, pronunciations, audio, or forms.
---

# PEP Vocabulary Capture

## Goal

Use the project's existing import/enrichment scripts to add one new PEP textbook or unit reproducibly. Preserve the official browser snapshot, keep every source and license state explicit, and leave uncertain records `pending` rather than fabricating data.

Read [project-contract.md](references/project-contract.md) before changing the schema or adding a new textbook.

## Workflow

### 1. Select the target

- Identify the exact PEP edition, book, unit names, textbook ID, official source URL, and PDF asset URL.
- Inspect the existing database and scripts before editing. The current importer, enricher, checker, and tests all contain Book 1 constants (`TEXTBOOK_ID`, source IDs, `UNIT_ORDER`, `book == 必修第一册`, the default DB path, and vocabulary pages 125-131). Do not run a Book 2+ capture through those defaults. First add target-specific CLI/configuration and tests, or use an isolated database and target-specific checker.
- Preserve the existing Book 1 database. Back it up before a schema migration or multi-book merge.

### 2. Capture the official snapshot

- Use the already logged-in Edge session with the `browser-skill` Claude skill to open the official textbook. If the session is not logged in, ask the user to log in; never request, save, or print a password, cookie, token, or local-storage credential.
- Locate the appendix vocabulary pages and capture the smallest complete page range that contains the target word list. Keep the extracted text exactly as returned, including legacy IPA glyphs, page breaks, unit markers, and Chinese definitions.
- Write a JSON snapshot with this shape:

  ```json
  {
    "source_url": "...",
    "asset_url": "...",
    "retrieved_at": "2026-08-09T00:00:00Z",
    "page_range": [125, 131],
    "pages": [{"page": 125, "text": "..."}]
  }
  ```

- Store it under `data/raw/` with a book-specific name such as `pep-b2-official-pages.json`. Do not store screenshots, login pages, or unrelated PDF pages unless they are needed to establish provenance.

### 3. Pin provenance before parsing

- Add the snapshot to `data/raw/SOURCE-MANIFEST.json` with its source URL, asset URL, capture date, page range, SHA-256, `verification_status: pending`, and the actual license state. Bind the snapshot's `source_url`, `asset_url`, `retrieved_at`, and `page_range` to the manifest entry in target-specific validation; a hash alone is not enough. Official platform content normally remains `license_status: unknown` unless the terms explicitly grant reuse.
- If an asset URL contains a signed query, bearer value, session identifier, or other credential-like material, do not persist it. Store the stable textbook page URL and a redacted asset origin/path instead, and document that the asset was captured from the logged-in session.
- Calculate the hash with `shasum -a 256 data/raw/<snapshot>.json` and verify it before every enrichment run.
- Update `data/raw/README.md` only with reproducibility and local-use notes. Do not claim the snapshot or the internet-collected JSON is open-licensed.

### 4. Import and enrich

- For a new base JSON source, add a manifest-pinned source entry and run the importer. Do not bypass its hash/path checks except for a clearly labeled experiment:

  ```bash
  python3 scripts/import_pep_vocabulary.py \
    --input data/raw/<source>.json \
    --db db/<database>.sqlite \
    --report reports/<import-report>.json
  ```

- Extend the importer, enricher, checker, and tests for the target book before running them: use the target textbook/source IDs, database/report paths, `book` selector, unit order, page range, unit markers, official extras, and any book-specific IPA parsing rules. Keep Book 1 aliases such as `BC` -> `BCE` scoped to Book 1.
- Run official enrichment only after a one-word or three-word parser check has been inspected. Then run the complete pass:

  ```bash
  python3 scripts/enrich_pep_official.py \
    --db db/<database>.sqlite \
    --snapshot data/raw/<snapshot>.json \
    --report reports/<enrichment-report>.json \
    --audio
  ```

- Generate primary audio with `scripts/generate_edge_tts_audio.py`, using a temporary Python environment with the `edge-tts` package. The default is `en-US-AvaNeural` at `-10%`; use `--limit 1` first and inspect the MP3 before a batch run:

  ```bash
  python3 -m venv /tmp/pep-edge-tts-venv
  /tmp/pep-edge-tts-venv/bin/pip install -r requirements-audio.txt
  /tmp/pep-edge-tts-venv/bin/python scripts/generate_edge_tts_audio.py \
    --db db/<database>.sqlite \
    --textbook-id <textbook-id> \
    --output-dir data/audio \
    --voice en-US-AvaNeural \
    --rate=-10% \
    --limit 1
  ```

- After approving the sample, rerun without `--limit` to generate every entry. Store stable relative `audio_path` values and `downloaded_pending`/`review_status=pending` rows in `pronunciation_enrichments`; do not overwrite official IPA or forms. The generated speech is not an official textbook recording, and the Microsoft Edge service's audio terms remain `license_status=unknown` until reviewed.
- Keep each voice isolated: the generator derives a voice-specific source ID and variant, so adding `en-GB-SoniaNeural` must not delete or orphan the existing US rows. Use a safe textbook ID containing only letters, digits, `_`, and `-`; reject path-like IDs before generation.
- Keep `--output-dir` inside the project root (normally `data/audio`) so SQLite `audio_path` values remain portable project-relative paths.
- The old `dictionaryapi.dev` `--audio` option may be used only as optional external metadata. Do not treat its URLs as the primary local audio or download them without a verified license.
- `lemminflect` output is a candidate set, not publisher-confirmed morphology.

### 5. Validate before delivery

Run all applicable gates and stop on the first failure:

```bash
npm run db:test
npm run db:check
npm run lint
npm run typecheck
npm run test
npm run build
npm audit --omit=dev --audit-level=high
```

Also inspect the enrichment report and run focused SQL checks:

```bash
sqlite3 db/<database>.sqlite \
  "SELECT COUNT(*) FROM official_word_list WHERE ipa LIKE '%:%';"
sqlite3 db/<database>.sqlite \
  "SELECT COUNT(*) FROM word_entries WHERE display_order IS NULL;"
sqlite3 db/<database>.sqlite \
  "SELECT COUNT(*) AS audio_rows, COUNT(audio_path) AS local_files FROM pronunciation_enrichments WHERE source_id = 'source-edge-tts';"
find data/audio/<textbook-id> -type f -name '*.mp3' | wc -l
```

Require zero legacy/private IPA markers, zero missing or duplicate display orders, a matching official-row count, and an explicit `legacy_source_extras` list for words present only in an older source. Build an independent expected-headword manifest directly from the complete official appendix snapshot (one normalized lemma plus page/unit marker per row), review its count, and compare its set to `official_word_list`; do not use the base JSON count or parser candidates as the completeness oracle. Investigate every missing, duplicate, or extra lemma. Keep the report `review` status when extras or licensing still require review; do not hide them to obtain `pass`.

## Guardrails

- Never overwrite another textbook's rows by reusing its `TEXTBOOK_ID`, source IDs, unit IDs, or snapshot manifest entry.
- Never invoke the Book 1 defaults for a new book. Require target-specific importer/checker configuration, target-specific fixtures, and an isolated output DB until a multi-book merge path has been tested.
- Never infer an official word, IPA, Chinese definition, audio license, or inflection from an untracked web result. Record the source and mark it `pending` or `unknown`.
- Never treat a source hash, base JSON count, or parser candidate count as proof that the official appendix is complete; use the independently reviewed expected-headword set and page-by-page coverage.
- Preserve malformed source rows in `import_rejections`; do not silently discard or repair them in place.
- Keep `entry_sources` complete. Official matches must be counted from actual `official-vocabulary` links, not from parser candidates or aliases.
- Keep the frontend sample behavior unchanged unless the user separately requests SQLite integration. The database pipeline and the demo UI are separate deliverables.

## Handoff

Report the database path, snapshot path, source hash, counts by unit, official IPA/audio/form coverage, generated MP3 count, failed audio entries, unmatched and legacy extra entries, commands run, and unresolved license/review risks. State explicitly whether credentials were persisted (the expected answer is no).