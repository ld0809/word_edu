"""Machine-translate remaining middle-school exam sentences via MyMemory API.

Reads data/middle-enrichment/exam-translations/batch-NN.json files that lack a
matching .zh.json, translates each sentence, and writes batch-NN.zh.json.

Features:
- Detects MyMemory usage-limit / error payloads (translation starts with
  "MYMEMORY WARNING", "PLEASE SELECT TWO DISTINCT LANGUAGES", "QUERY LENGTH LIMIT"
  etc.) and treats them as failures.
- Retries transient errors; failed sentences are listed at the end and the
  batch file is only written when fully translated (safe to re-run).
- 4 concurrent workers with small delay to stay polite.

Usage:
    python scripts/machine_translate_exam_batches.py [--start 6] [--end 28] [--limit N]
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BATCH_DIR = ROOT / "data" / "middle-enrichment" / "exam-translations"

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
API = "https://api.mymemory.translated.net/get"
BAD_PREFIXES = (
    "MYMEMORY WARNING",
    "PLEASE SELECT TWO DISTINCT",
    "QUERY LENGTH LIMIT",
    "INVALID LANGUAGE PAIR",
    "INVALID SOURCE",
    "INVALID TARGET",
)


def translate(text: str, retries: int = 3) -> str | None:
    url = f"{API}?q={urllib.parse.quote(text)}&langpair=en|zh-CN"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=12) as r:
                d = json.load(r)
            out = (d.get("responseData") or {}).get("translatedText", "")
            status = d.get("responseStatus")
            if out and not out.upper().startswith(BAD_PREFIXES) and status in (200, "200"):
                # strip html entities artifacts
                return out.strip()
            if out.upper().startswith(BAD_PREFIXES):
                print(f"  LIMIT/ERR payload: {out[:80]}", flush=True)
                return None
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503):
                time.sleep(2 + attempt * 2)
                continue
            return None
        except Exception:
            time.sleep(1 + attempt)
            continue
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=99)
    parser.add_argument("--limit", type=int, default=0, help="translate at most N sentences this run")
    args = parser.parse_args()

    batches = sorted(BATCH_DIR.glob("batch-*.json"))
    batches = [b for b in batches if not b.name.endswith(".zh.json")]
    todo = []
    for b in batches:
        n = int(b.stem.split("-")[1])
        if not (args.start <= n <= args.end):
            continue
        if b.with_name(b.name.replace(".json", ".zh.json")).exists():
            continue
        todo.append(b)

    print(f"batches to translate: {[b.name for b in todo]}")
    budget = args.limit

    for b in todo:
        items = json.loads(b.read_text())
        sentences = [it["sentence"] for it in items]
        if budget:
            sentences = sentences[:budget]
        zh_path = b.with_name(b.name.replace(".json", ".zh.json"))
        results: dict[int, str] = {}
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = {pool.submit(translate, s): i for i, s in enumerate(sentences)}
            for fut in as_completed(futs):
                i = futs[fut]
                results[i] = fut.result()
        done = sum(1 for v in results.values() if v)
        print(f"{b.name}: {done}/{len(sentences)} translated in {time.time()-t0:.0f}s", flush=True)
        if done == len(sentences):
            ordered = [results[i] for i in range(len(sentences))]
            zh_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=1))
            print(f"  wrote {zh_path.name}", flush=True)
            if budget:
                budget -= len(sentences)
                if budget <= 0:
                    print("budget exhausted, stopping")
                    break
        else:
            failed = [sentences[i] for i, v in enumerate(results.values()) if not v]
            print(f"  INCOMPLETE ({len(failed)} failed); batch not written. Sample failures:", flush=True)
            for s in failed[:5]:
                print("   -", s[:90], flush=True)
            # do not write partial batch; stop to avoid wasting API quota
            break


if __name__ == "__main__":
    main()
