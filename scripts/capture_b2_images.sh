#!/usr/bin/env bash
# Batch-capture network images for the remaining b2 words, resuming
# automatically from the first still-missing word (per the manifest).
# Each batch is an independent capture_word_images.mjs invocation; the
# manifest is merged incrementally and the script skips already-captured
# words, so any number of kills can happen and a re-run just continues.
set -u
cd "$(dirname "$0")/.." || exit 1

DB="db/pep_senior_high_english.sqlite"
B2_FIRST_IDX=366         # first b2 word index in the ORDER BY id word list
B2_LAST_IDX=729          # last b2 word index in the ORDER BY id word list
BATCH=15
LOG="/tmp/b2-image-capture.log"

: > "$LOG"

# Compute the first missing index from the manifest.
start=$(
  python3 - "$B2_FIRST_IDX" "$B2_LAST_IDX" <<'PY'
import json, sqlite3, sys
first, last = int(sys.argv[1]), int(sys.argv[2])
conn = sqlite3.connect('db/pep_senior_high_english.sqlite')
full = [r[0] for r in conn.execute('SELECT id FROM word_entries ORDER BY id')]
try:
    m = json.load(open('data/word-image-manifest.json', encoding='utf-8'))
    have = set(e['wordId'] for e in m['entries'])
except Exception:
    have = set()
for i in range(first, last + 1):
    if i < len(full) and full[i] not in have:
        print(i)
        break
else:
    print(last + 1)
PY
)

if (( start > B2_LAST_IDX )); then
  echo "No missing b2 words; sweep complete." | tee -a "$LOG"
  exit 0
fi

echo "[$(date +%H:%M:%S)] resuming from index $start" | tee -a "$LOG"

for ((s = start; s <= B2_LAST_IDX; s += BATCH)); do
  remaining=$((B2_LAST_IDX - s + 1))
  if (( remaining < BATCH )); then
    limit=$remaining
  else
    limit=$BATCH
  fi
  echo "[$(date +%H:%M:%S)] batch start=$s limit=$limit" >> "$LOG"
  node scripts/capture_word_images.mjs --db "$DB" "--start=$s" "--limit=$limit" \
    >> "$LOG" 2>&1
  code=$?
  echo "[$(date +%H:%M:%S)] batch exit=$code" >> "$LOG"
  # Count b2 entries in the manifest after this batch.
  python3 - "$LOG" <<'PY' >> "$LOG"
import json, sys
try:
    m = json.load(open('data/word-image-manifest.json', encoding='utf-8'))
    b2 = [e for e in m['entries'] if e['wordId'].startswith('pep-2019-b2')]
    print(f"  b2 entries now: {len(b2)}", flush=True)
except Exception as exc:
    print("  manifest read failed:", exc, flush=True)
PY
done

echo "[$(date +%H:%M:%S)] sweep complete" >> "$LOG"
echo "b2 image sweep finished; see $LOG"
