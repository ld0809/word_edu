#!/usr/bin/env python3
"""Extract real exam sentences for primary-stage vocabulary.

Sources: dry-melon/Chinese-middle-school-English-exam-questions (CC BY 4.0)
- Reading comprehension contexts -> natural sentences
- Single-choice questions with one <blank> -> fill the blank with the correct
  choice to reconstruct a complete sentence
Output: data/primary-enrichment/exam-sentences.json
  { lemma: [ {"sentence": ..., "grade": 7|8|9, "questionType": ...}, ... ] }
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "primary-enrichment"
RAW_DIR = DATA_DIR / "exam-raw"
OUTPUT = DATA_DIR / "exam-sentences.json"

MAX_WORDS = 22
MIN_WORDS = 4
PER_LEMMA_LIMIT = 3

ALLOWED = re.compile(r"^[A-Za-z0-9 ,.'\"!?;:()\-&’‘“”…]+$")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'‘“A-Z])")

IRREGULAR_FORMS: dict[str, list[str]] = {
    "go": ["went", "goes", "going", "gone"],
    "eat": ["ate", "eats", "eating"],
    "buy": ["bought", "buys", "buying"],
    "drink": ["drank", "drinks", "drinking"],
    "give": ["gave", "gives", "giving"],
    "see": ["saw", "sees", "seeing", "seen"],
    "take": ["took", "takes", "taking", "taken"],
    "run": ["ran", "runs", "running"],
    "swim": ["swam", "swims", "swimming"],
    "sing": ["sang", "sings", "singing"],
    "sleep": ["slept", "sleeps", "sleeping"],
    "speak": ["spoke", "speaks", "speaking"],
    "ride": ["rode", "rides", "riding"],
    "write": ["wrote", "writes", "writing"],
    "make": ["made", "makes", "making"],
    "have": ["has", "had", "having"],
    "fall": ["fell", "falls", "falling"],
    "feel": ["felt", "feels", "feeling"],
    "find": ["found", "finds", "finding"],
    "teach": ["taught", "teaches", "teaching"],
    "win": ["won", "wins", "winning"],
    "hurt": ["hurts", "hurting"],
    "wake": ["woke", "wakes", "waking"],
    "sit": ["sat", "sits", "sitting"],
    "cut": ["cuts", "cutting"],
    "put": ["puts", "putting"],
    "brush": ["brushes", "brushing"],
    "wash": ["washed", "washes", "washing"],
    "watch": ["watched", "watches", "watching"],
    "cook": ["cooked", "cooks", "cooking"],
    "play": ["played", "plays", "playing"],
    "fly": ["flew", "flies", "flying"],
    "say": ["said", "says", "saying"],
    "tell": ["told", "tells", "telling"],
    "know": ["knew", "knows", "knowing", "known"],
    "think": ["thought", "thinks", "thinking"],
    "bring": ["brought", "brings", "bringing"],
    "child": ["children", "childs"],
    "tooth": ["teeth", "tooths"],
    "mouse": ["mice", "mouses"],
    "sheep": ["sheeps"],
    "foot": ["feet"],
}


def regular_forms(lemma: str, pos: str) -> list[str]:
    forms = [lemma]
    lower = lemma.lower()
    if "v" in pos.lower():
        forms += [lower + "s", lower + "es", lower + "ed", lower + "ing"]
        if lower.endswith("e"):
            forms += [lower[:-1] + "ing", lower + "d"]
        if lower.endswith("y"):
            forms += [lower[:-1] + "ies", lower[:-1] + "ied"]
        if len(lower) > 2 and lower[-1] not in "aeiou" and lower[-2] in "aeiou" and lower[-3] not in "aeiou":
            forms += [lower + lower[-1] + "ing", lower + lower[-1] + "ed"]
    if pos.lower().startswith("n") or pos == "短语":
        forms += [lower + "s", lower + "es"]
        if lower.endswith("y") and lower[-2] not in "aeiou":
            forms += [lower[:-1] + "ies"]
        if lower.endswith(("s", "x", "ch", "sh")):
            forms += [lower + "es"]
    if "adj" in pos.lower():
        forms += [lower + "er", lower + "est"]
        if lower.endswith("y") and len(lower) > 3 and lower[-2] not in "aeiou":
            forms += [lower[:-1] + "ier", lower[:-1] + "iest"]
        if lower.endswith("e"):
            forms += [lower[:-1] + "r", lower[:-1] + "st"]
    return sorted({f for f in forms if f})


def parse_questions(raw: str) -> list[dict]:
    if not raw:
        return []
    try:
        value = ast.literal_eval(raw)
        return value if isinstance(value, list) else []
    except (ValueError, SyntaxError):
        return []


def acceptable(sentence: str) -> bool:
    stripped = sentence.strip()
    if not stripped:
        return False
    words = stripped.split()
    if not (MIN_WORDS <= len(words) <= MAX_WORDS):
        return False
    if "<blank>" in stripped or "_" in stripped:
        return False
    if not ALLOWED.match(stripped):
        return False
    # 句首应为大写或引号
    if not stripped[0].isupper() and stripped[0] not in "\"'“‘":
        return False
    return True


def normalize(sentence: str) -> str:
    sentence = " ".join(sentence.split())
    sentence = sentence.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    sentence = sentence.replace("…", "...")
    if not sentence.endswith((".", "!", "?", '"', "'", ")")):
        sentence += "."
    return sentence


def sentences_from_context(context: str) -> list[str]:
    text = " ".join(context.split("\n"))
    parts = SENTENCE_SPLIT.split(text)
    results = []
    for part in parts:
        for chunk in re.findall(r'"[^"]{10,200}[.!?]"|[A-Z][^.!?"]{10,240}[.!?]', part):
            if acceptable(chunk):
                results.append(normalize(chunk))
    return results


def fill_single_blank(question: dict) -> str | None:
    text = (question.get("text") or "").strip()
    choices = question.get("choices") or {}
    answer = question.get("answer")
    if not text or "<blank>" not in text or not answer or not choices:
        return None
    if text.count("<blank>") != 1:
        return None
    correct = choices.get(str(answer))
    if not isinstance(correct, str) or not correct.strip():
        return None
    sentence = text.replace("<blank>", correct.strip())
    return sentence if acceptable(sentence) else None


def main() -> None:
    lemma_rows: list[tuple[str, str]] = []
    for line in (DATA_DIR / "lemmas.tsv").read_text(encoding="utf-8").strip().split("\n"):
        parts = line.split("\t")
        lemma_rows.append((parts[0], parts[1]))
    matchers: dict[str, list[re.Pattern[str]]] = {}
    for lemma, pos in lemma_rows:
        forms = regular_forms(lemma, pos) + IRREGULAR_FORMS.get(lemma.lower(), [])
        patterns = []
        for form in sorted(set(forms), key=len, reverse=True):
            patterns.append(re.compile(r"(?<![A-Za-z])" + re.escape(form) + r"(?![A-Za-z])", re.IGNORECASE))
        matchers[lemma] = patterns

    # lemma 短语优先：长词形先注册，短词形命中需排除已被更长短语覆盖的句子（由导入端按命中集合去重）
    collected: dict[str, list[dict]] = {}
    seen_sentences: set[str] = set()

    for path in sorted(RAW_DIR.glob("*.jsonl")):
        grade = int(path.name.split("-")[0].replace("grade", ""))
        qtype = path.stem.split("-", 1)[1]
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                context = record.get("context") or ""
                candidates: list[str] = []
                if context and "Reading" in qtype:
                    candidates.extend(sentences_from_context(context))
                for question in parse_questions(record.get("questions") or "[]"):
                    filled = fill_single_blank(question)
                    if filled:
                        candidates.append(filled)
                for sentence in candidates:
                    key = sentence.lower()
                    if key in seen_sentences:
                        continue
                    matched_lemmas = [
                        lemma
                        for lemma, patterns in matchers.items()
                        if any(p.search(sentence) for p in patterns)
                    ]
                    if not matched_lemmas:
                        continue
                    # 只归属最长（字符数最大）的匹配 lemma，避免 eat/ate 混淆或短语内单词重复归属
                    best = max(matched_lemmas, key=len)
                    if len(collected.setdefault(best, [])) < PER_LEMMA_LIMIT * 6:
                        collected[best].append(
                            {"sentence": sentence, "grade": grade, "questionType": qtype}
                        )
                    seen_sentences.add(key)

    # 按 lemma 收敛：优先低年级更易、短句优先，每词最多 PER_LEMMA_LIMIT 句
    final: dict[str, list[dict]] = {}
    for lemma, items in collected.items():
        items.sort(key=lambda x: (x["grade"], len(x["sentence"].split())))
        unique: list[dict] = []
        seen_local: set[str] = set()
        for item in items:
            if item["sentence"].lower() in seen_local:
                continue
            seen_local.add(item["sentence"].lower())
            unique.append(item)
            if len(unique) >= PER_LEMMA_LIMIT:
                break
        if unique:
            final[lemma] = unique

    OUTPUT.write_text(
        json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    total = sum(len(v) for v in final.values())
    print(f"覆盖 lemma: {len(final)} / {len(lemma_rows)}")
    print(f"例句总数: {total}")
    grades: dict[int, int] = {}
    for items in final.values():
        for item in items:
            grades[item["grade"]] = grades.get(item["grade"], 0) + 1
    print(f"年级分布: {dict(sorted(grades.items()))}")


if __name__ == "__main__":
    main()
