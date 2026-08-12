# Raw source

`pep-senior-eng-vocab-vocabulary.json` is the unmodified `vocabulary.json`
artifact fetched from the pinned commit in `SOURCE-MANIFEST.json`. The upstream
repository describes the list as internet-collected and manually organized. It
is therefore useful as a reproducible import input, but is not marked as an
official People Education Press source.

The import intentionally selects only `book == 必修第一册`, keeps the source
order information (`Welcome Unit` and `Unit 1` through `Unit 5`), and records
malformed rows in the SQLite `import_rejections` table. Run the importer again
after replacing this file only when the replacement's SHA-256 and provenance
have been recorded in the manifest.

`existing-challenge-sample.json` is the small, checked-in extraction of the
existing `challenge` record in `frontend/src/data/words.ts`. It is linked to the
corresponding SQLite entry as a cross-check, but it does not upgrade the
publisher/source verification status.

The upstream repository has no declared license: the GitHub API reported
`license: null`, and the pinned tree has no `LICENSE` file. This is recorded as
`license_status: unavailable` in both the manifest and SQLite source catalog;
the data must not be redistributed as if it had an open-source license.

SQLite does not persist the foreign-key pragma in the database file. Consumers
must execute `PRAGMA foreign_keys = ON` on every connection; the importer and
validator do this explicitly and the validator fails when the pragma is off.

`pep-b1-official-pages.json` is a browser-captured text snapshot of pages
119-138 of the official People Education Press Book 1 PDF on the National Smart
Education Platform. Pages 125-131 contain the alphabetical vocabulary appendix;
the snapshot preserves its source URL, asset URL, capture timestamp, page number,
unit marker, and legacy IPA text. The platform did not state redistribution terms,
so the source is recorded as `license_status: unknown` and `verification_status:
pending` for local study use. The snapshot contains no credentials, cookies, or
authentication tokens.

Run `npm run db:enrich` after `npm run db:import` to add the official appendix,
Unicode IPA, generated inflection candidates, and optional external-only metadata
from dictionaryapi.dev. Run `npm run db:audio-edge` with an environment installed
from `requirements-audio.txt` to generate local MP3 files under `data/audio/`; these are
Edge Neural output rather than official textbook recordings. The generated files
and their SQLite rows remain `downloaded_pending` with `license_status: unknown`
until the service terms are reviewed.

`pep-b1-tatoeba-examples.json` is an auditable snapshot from the Tatoeba v1
sentence API. Each matched row preserves the English sentence ID, direct
Mandarin translation ID, both owners and licenses when supplied by Tatoeba,
the sentence URL, exact request parameters, and capture time. Selection requires
an exact whole-word or normalized literal-phrase match and rejects unapproved,
indirect, or overlong results. Unmatched queries remain explicit, and examples
are imported with `sense_id = NULL` until a human can justify a semantic link.

Run `npm run db:examples:capture`, record the printed SHA-256 and provenance in
`SOURCE-MANIFEST.json`, then run `npm run db:examples:import`. Import refuses a
snapshot whose path or hash does not match the manifest. The API is public and
the capture stores no credentials, cookies, or tokens.
