#!/usr/bin/env python3
"""Build the x1 official-appendix completeness oracle.

Parses data/raw/pep-x4-official-pages.json (the A-Z vocabulary index,
pages 118-123) into {lemma, page, unit_marker} rows.  The result is the
independently reviewed expected set used to verify official enrichment,
mirroring data/raw/pep-b3-official-expected-rows.json.

Format of the source text: a stream of entries

    lemma /IPA/ pos. Chinese (unit) lemma2 /IPA/ ...

where every entry ends with a half-width unit marker "(1)".."(5)".  The
page carries layout artifacts that must be stripped before parsing:
"Appendices"/"Vocabulary" running heads, printed folio numbers, the
"Vocabulary词汇表注: ..." footnote, and single-letter alphabetical section
markers glued to the first entry (e.g. "Aabnormal", "Bbacterium",
"Ccall on").  Lemma extraction keeps the leading English headword and
drops parenthesized variant annotations such as "(NAmE -ze)".
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "data/raw/pep-x4-official-pages.json"
OUT = ROOT / "data/raw/pep-x4-official-expected-rows.json"

UNIT_RE = re.compile(r"\(([1-5])\)")

# Part-of-speech markers that terminate lemma capture when they appear after
# an IPA token (they belong to the definition, not a multi-word lemma tail).
POS_RE = re.compile(r"\b(?:n\.|vt\.|vi\.|adj\.|adv\.|prep\.|num\.|abbr\.|pron\.|conj\.|int\.|art\.|det\.|aux\.)")

# English letters/digits/space plus the ASCII punctuation that can appear
# inside a lemma (plus the en dash used in "sci–fi").  A "/" is consumed only
# when the next character is an ASCII letter/digit (a "sth/doing sth" style
# slash); an IPA token starts with a non-ASCII symbol and therefore terminates
# the lemma.  This runs against the whole chunk so the lookahead can see the
# character after the slash.
HEAD_RE = re.compile(
    r"^[A-Za-z][A-Za-z0-9 .()'’\-–&]*(?:(?<=[A-Za-z0-9])/(?=[A-Za-z0-9])[A-Za-z0-9 .()'’\-–&]*)*"
)


def clean_page(text: str) -> str:
    # Running heads and folios: "...(2)113Vocabulary" / "...(5)118" / "Appendices..."
    text = re.sub(r"[0-9]+Vocabulary$", "", text)
    text = re.sub(r"[0-9]+$", "", text)
    text = re.sub(r"^Appendices", "", text)
    # Footnote about bold/white/triangle symbols.  Remove just the sentence,
    # wherever it appears: the pdfjs extraction interleaves the two columns of
    # the A-Z page, so a greedy ".*$" here would eat the second column's words.
    text = re.sub(
        r"(?:Vocabulary)?词汇表注：黑体部分为课标词和短语；白体部分为非课标词；带△符号的词汇为专有名词。",
        "",
        text,
    )
    text = text.replace("词汇表", "")
    return text


def strip_section_marker(text: str) -> str:
    # A single uppercase section letter glued to a lowercase-initial word
    # ("Aabnormal" -> "abnormal") or to a triangle-marked proper noun
    # ("J△ Jewish" -> "△ Jewish").  Proper nouns keep their capital
    # ("Albania" -> A+l does not equal a, so it is preserved).
    m = re.match(r"^([A-Z])([a-z△])", text)
    if m and m.group(1).lower() == m.group(2).lower():
        return text[1:]
    if m and m.group(2) == "△":
        return text[1:]
    return text


def leading_english(chunk: str) -> str:
    m = HEAD_RE.match(chunk.lstrip())
    return m.group(0).strip() if m else ""


def strip_variant_notes(lemma: str) -> str:
    # Drop parenthesized variant annotations that precede the first IPA token
    # (e.g. "analyse (NAmE -ze)").  Keep genuine phrase/abbreviation
    # parentheses such as "artificial intelligence (AI)" or
    # "commit oneself to (sth/doing sth/do sth)".
    lemma = re.sub(r"\s*\((?:NAmE(?: also)?[^)]*)\)\s*$", "", lemma)
    # "science fiction (informal sci–fi)(abbr. SF)": trailing parenthetical
    # variant/abbreviation notes that are not part of the headword.  Keep
    # genuine expansions such as "PETS (Public English Test System)" and
    # "disk (disc)", which start with a word rather than "informal"/"abbr.".
    lemma = re.sub(r"\s*\((?:informal|abbr\.)[^)]*\)(?:\s*\([^)]*\))*$", "", lemma)
    # Abbreviation entries without an IPA carry their POS in the lemma text
    # ("LED abbr.", "DDT n.", "delete /dɪˈliːt/ v.").
    lemma = re.sub(r"\s+(?:abbr\.|n\.|v\.|vt\.|vi\.|adj\.|adv\.|prep\.|num\.|pron\.)$", "", lemma)
    return lemma.strip()


def extract_lemma(chunk: str) -> str:
    chunk = strip_section_marker(chunk)
    chunk = chunk.lstrip()
    if chunk.startswith("△"):
        chunk = chunk[1:].lstrip()

    m = HEAD_RE.match(chunk)
    lemma = m.group(0).strip() if m else ""
    consumed = len(m.group(0)) if m else 0
    # A chunk split by a unit marker can begin with a secondary part-of-speech
    # sequence ("... n. 运动；战役 (3)vi. & vt. 参加运动；领导运动candidate ...")
    # where "vi. & vt." belongs to the previous entry.  Treat a bare POS-marker
    # head as empty so the recovery branch below lands on the real lemma.
    if lemma:
        pos_only = lemma.rstrip(" &").split("&")
        if all(part.strip() in ("n.", "vt.", "vi.", "adj.", "adv.", "prep.", "num.", "abbr.", "pron.") for part in pos_only):
            lemma = ""
    if not lemma:
        # Mid-entry marker split (PDF interleaving) can leave the real lemma
        # after a dangling plural note, e.g. "…(5)[pl.] 食品杂货Hhence…".
        # The real lemma is the last English run immediately before the first
        # IPA token (or before the Chinese definition for no-IPA entries).
        prefix = chunk
        ipa_start = re.search(r"/[^/]*/", chunk)
        if ipa_start:
            prefix = chunk[: ipa_start.start()]
        runs = list(re.finditer(r"[A-Za-z][A-Za-z0-9 .()'\-&/]*", prefix))
        if runs:
            candidate = runs[-1].group(0).strip()
            recovered = strip_variant_notes(strip_section_marker(candidate))
            if recovered:
                lemma = recovered
                consumed = chunk.index(candidate)
    if not lemma:
        return ""

    rest = chunk[consumed:]
    # Multi-word lemma with the IPA in the middle ("△ the Arctic /…/ Circle"):
    # capture the English tail after the IPA, up to a POS marker or Chinese.
    ipa = re.match(r"\s*/[^/]*/", rest)
    if ipa:
        after_ipa = rest[ipa.end() :]
        tail = leading_english(after_ipa)
        if tail and not POS_RE.search(tail) and len(tail) <= 24:
            lemma = f"{lemma} {tail}"
    return strip_variant_notes(lemma)


def main() -> None:
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    rows: list[dict[str, object]] = []
    for page in snapshot["pages"]:
        page_number = int(page["page"])
        text = clean_page(page["text"])
        pos = 0
        for m in UNIT_RE.finditer(text):
            chunk = text[pos : m.start()]
            lemma = extract_lemma(chunk)
            if lemma:
                rows.append({"lemma": lemma, "page": page_number, "unit_marker": m.group(1)})
            pos = m.end()
        # Trailing text without a unit marker (layout remainder).
        tail = text[pos:]
        if tail.strip():
            lemma = extract_lemma(tail)
            if lemma:
                rows.append({"lemma": lemma, "page": page_number, "unit_marker": None})

    out = {
        "textbook_id": "pep-2019-x4",
        "source": "independent review of data/raw/pep-x4-official-pages.json vocabulary appendix (pages 118-123)",
        "reviewed_at": "2026-08-16",
        "rows": rows,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows -> {OUT}")


if __name__ == "__main__":
    main()
