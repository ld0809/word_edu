#!/usr/bin/env python3
"""Enrich the Book 1 vocabulary database from the official Smart Education PDF.

The PDF is read from a browser-captured text snapshot rather than by storing a
login, cookie, or password.  The appendix uses a legacy textbook font for IPA;
this script converts that encoding to Unicode while retaining the raw value for
auditability.  Official pronunciation rows are deliberately kept pending:
provenance is strong, but the platform's redistribution terms are not stated.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:
    from scripts.pep_book_config import (
        DATABASE_PATH,
        DEFAULT_TEXTBOOK_ID,
        get_book_config,
    )
except ModuleNotFoundError:  # running the script directly (python3 scripts/x.py)
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    from pep_book_config import (
        DATABASE_PATH,
        DEFAULT_TEXTBOOK_ID,
        get_book_config,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / DATABASE_PATH
DEFAULT_SNAPSHOT = ROOT / "data/raw/pep-b1-official-pages.json"
DEFAULT_REPORT = ROOT / "reports/pep-b1-official-enrichment-report.json"
MANIFEST_PATH = ROOT / "data/raw/SOURCE-MANIFEST.json"

# Historical Book 1 defaults, kept for backward compatibility.  Per-book
# values (URLs, snapshot, page range, aliases) live in scripts/pep_book_config.py.
TEXTBOOK_ID = DEFAULT_TEXTBOOK_ID
OFFICIAL_SOURCE_ID = get_book_config("pep-2019-b1")["official_source_id"]
LEMMA_SOURCE_ID = "source-lemminflect-0.2.3"
DICTIONARY_SOURCE_ID = "source-dictionaryapi-dev"

OFFICIAL_SOURCE_URL = get_book_config("pep-2019-b1")["official_source_url"]
OFFICIAL_ASSET_URL = get_book_config("pep-2019-b1")["official_asset_url"]

# PEP's PDF embeds a legacy IPA font.  These code points are stable in the
# extracted text and correspond to the textbook's traditional IPA glyphs.
LEGACY_IPA = {
    "\uf022": "ˈ",  # primary stress
    "\uf025": "ˌ",  # secondary stress
    "\uf033": "ɜ",
    "\uf040": "ə",
    "\uf041": "ɑ",
    "\uf044": "ð",
    "\uf051": "ɒ",
    "\uf053": "ʃ",
    "\uf054": "θ",
    "\uf055": "ʊ",
    "\uf056": "ʌ",
    "\uf05a": "ʒ",
    "\uf07b": "æ",
    # Book 2+ additions reverse-engineered from known-word IPA alignment.
    "\uf049": "ɪ",
    "\uf04e": "ŋ",
    "\uf04f": "ɔ",
    "\uf03a": "ː",
    "\uf03b": ";",
    # Book 3 additions: the b3 PDF mixes ASCII transcription glyphs with the
    # legacy font.  \uf020 is a word-space, \uf06a is the /j/ glide, \uf075 is /u/.
    "\uf020": " ",
    "\uf06a": "j",
    "\uf075": "u",
    # \u9009\u5fc5\u4e8c (x2) additions reverse-engineered from known-word IPA alignment.
    "\uf02d": "-",  # dictionary abbreviation hyphen: "NAmE \u02c8va\u026at-" = \u02c8va\u026at\u0259m\u026an
    "\uf07e": "\u0303",  # combining tilde (French nasal vowel): Jean /\u0292\u0251\u0303\u02d0n/
    # Italic latin letters (the appendix italicizes some entries).
    "\uf061": "a",
    "\uf062": "b",
    "\uf064": "d",
    "\uf065": "e",
    "\uf066": "f",
    "\uf067": "g",
    "\uf068": "h",
    "\uf069": "i",
    "\uf06b": "k",
    "\uf06c": "l",
    "\uf06d": "m",
    "\uf06e": "n",
    "\uf070": "p",
    "\uf072": "r",
    "\uf073": "s",
    "\uf074": "t",
    "\uf076": "v",
    "\uf077": "w",
    "\uf07a": "z",
    "\uf028": "(",
    "\uf029": ")",
}
# Wraps an italic IPA token; not an IPA symbol, stripped in convert_ipa().
ITALIC_MARKER = "\uf02f"


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize(value: str) -> str:
    value = value.replace("（", "(").replace("）", ")").replace("…", "...")
    # Unify curly quotes/apostrophes so half-width (source JSON) and full-width
    # (official appendix) spellings compare equal.
    value = value.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", value.strip()).casefold()


def canonical_lemma(lemma: str, textbook_id: str = TEXTBOOK_ID) -> str:
    value = lemma.replace("（", "(").replace("）", ")").replace("…", "...")
    # Unify curly quotes so source-JSON lemmas (half-width) match the official
    # appendix (full-width) spellings.
    value = value.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    config = get_book_config(textbook_id)
    # The source JSON stores inflection notes in the lemma for a few Book 1
    # entries; parenthesized phrase content such as "date back (to ...)" or
    # "break away (from sb/sth)" is meaningful and must be preserved.  The
    # strip rule is per-book because parentheses mean different things there.
    strip_pattern = config.get("strip_paren_prefix")
    if strip_pattern and re.search(strip_pattern, value, re.IGNORECASE):
        value = value.split("(", 1)[0].rstrip()
    if config.get("sign_up_normalize") and value.casefold().startswith("sign up("):
        value = "sign up (for sth)"
    return value.strip()


def collapse(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalize(value)).strip("-") or "unknown"


OFFICIAL_EXTRA_LEMMAS = [
    "Alberta", "a.m.", "apart", "Arabic", "BCE", "beg", "CE", "Chandra Theeravit", "Colombo",
    "compare ... with/to ...", "Cusco", "cut ... out", "Danish", "Denmark", "date back (to ...)",
    "Disneyland", "Ecuador", "FIFA", "Iceland", "Indonesia", "Korean", "Lake Titicaca",
    "leave ... alone", "Machu Picchu", "Malaysia", "Memphis", "million", "Neuschwanstein",
    "no matter where, who, what, etc.", "Peru", "p.m.", "prefer ... to ...", "pretend to do sth",
    "quit", "reference", "sign up (for sth)", "Spain", "Spanish", "Sri Lanka", "stadium", "Sumatra",
    "survival", "sweep", "Thailand", "the Amazon", "the Andes", "the Eiffel Tower", "the Inca",
    "the Terracotta", "the Uros",
]


def convert_ipa(raw: str) -> str:
    """Convert PEP's legacy IPA notation to readable Unicode IPA."""
    value = collapse(raw)
    # Strip the italic-marker that wraps some appendix IPA tokens.
    value = value.replace(ITALIC_MARKER, "")
    for old, new in LEGACY_IPA.items():
        value = value.replace(old, new)
    # Protect the editorial token before applying the old-font character rules.
    value = value.replace("NAmE", "\x01")
    value = value.replace("aI", "aɪ").replace("aU", "aʊ").replace("eI", "eɪ")
    value = value.replace("i:", "iː").replace("u:", "uː").replace("A:", "ɑː")
    value = value.replace("O:", "ɔː")
    value = value.replace("I", "ɪ").replace("O", "ɔ").replace("N", "ŋ")
    value = value.replace("\x01", "NAmE")
    # Book 3 PDF ASCII transcription glyphs (mirror of the legacy font).
    value = value.replace("@", "ə").replace("{", "æ")
    value = value.replace("S", "ʃ").replace("Q", "ɒ")
    value = value.replace("3", "ɜ").replace("T", "θ").replace("%", "ˌ")
    value = re.sub(r"([ɑɜɒɔ])\s*:", r"\1ː", value)
    # PDF line wrapping can put spaces around a single IPA glyph (nation,
    # push-up, and similar entries).  Remove only those internal breaks while
    # preserving word separators such as the two words in "BCE".
    for symbol in ("ɜ", "ə", "ɑ", "ð", "ɒ", "ʃ", "θ", "ʊ", "ʌ", "ʒ", "æ"):
        value = re.sub(rf"(\w)\s+{re.escape(symbol)}\s+(\w)", rf"\1{symbol}\2", value)
    value = re.sub(r"\s+", " ", value).strip()
    return f"/{value}/"


def clean_appendix_text(text: str) -> str:
    """Strip PDF layout artifacts from an appendix page before lemma matching.

    The textbook PDF runs a header ("Appendices"), a footer (folio number and
    sometimes "Vocabulary"), and a page-119 footnote ("Vocabulary词汇表注...")
    into the extracted text stream.  In the selective-compulsory books the
    header and the single-letter alphabetical section markers are glued to the
    entry that follows ("AppendicesAabnormal", "Bbacterium", "Hhence",
    "J△ Jewish"), which would break extract_official()'s word-boundary
    matching.  This mirrors the clean_page() logic in the expected-rows oracle
    builders so enrichment matches the same lemma set.
    """
    text = collapse(text)
    # Footnote about bold/white/triangle symbols.  Remove just the sentence,
    # wherever it appears: the pdfjs extraction interleaves the two columns of
    # the A-Z page, so a greedy ".*$" here would eat the second column's words
    # (above all ... advisor ... aerospace all fall on that trailing column).
    text = re.sub(
        r"(?:Vocabulary)?词汇表注：黑体部分为课标词和短语；白体部分为非课标词；带△符号的词汇为专有名词。",
        "",
        text,
    )
    # Running heads and folios: "...(2)113Vocabulary" / "...(5)118" / "Appendices...".
    text = re.sub(r"[0-9]+Vocabulary$", "", text)
    text = re.sub(r"[0-9]+$", "", text)
    text = re.sub(r"^Appendices", "", text)
    text = text.replace("词汇表", "")
    # Glued alphabetical section markers: "Aabnormal" -> "abnormal" and
    # "J△ Jewish" -> "△ Jewish".  The strip is conservative: it only removes
    # a leading uppercase letter when it duplicates the next letter's case
    # (or precedes the proper-noun triangle), so ordinary capitalized words
    # and proper nouns ("Albania", "△ Arctic") are preserved.
    def strip_marker(m: re.Match[str]) -> str:
        letter, nxt = m.group(1), m.group(2)
        if nxt == "△" or letter.lower() == nxt.lower():
            return nxt
        return m.group(0)

    return re.sub(r"(?<![A-Za-z])([A-Z])([a-z△])", strip_marker, text)


def source_rows(snapshot: dict[str, Any], textbook_id: str = TEXTBOOK_ID) -> list[dict[str, Any]]:
    page_range = get_book_config(textbook_id)["appendix_page_range"]
    if not page_range:
        raise ValueError(f"textbook {textbook_id} has no configured appendix page range")
    low, high = page_range
    rows: list[dict[str, Any]] = []
    for page in snapshot.get("pages", []):
        page_number = int(page.get("page", 0))
        if low <= page_number <= high:
            text = clean_appendix_text(str(page.get("text", "")))
            # Unify curly quotes so source-lemma matching is stable across the
            # half-width (internet source) and full-width (PDF appendix) forms.
            text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
            rows.append({"page": page_number, "text": text})
    if not rows:
        raise ValueError(f"official snapshot has no vocabulary pages {low}-{high}")
    return rows


def validate_snapshot(snapshot_path: Path, textbook_id: str = TEXTBOOK_ID) -> None:
    config = get_book_config(textbook_id)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    source = next(
        (item for item in manifest.get("sources", []) if item.get("id") == config["official_source_id"]),
        None,
    )
    if not isinstance(source, dict):
        raise ValueError(f"manifest has no source entry for {config['official_source_id']}")
    expected = source.get("sha256")
    actual = hashlib.sha256(snapshot_path.read_bytes()).hexdigest()
    if expected and expected != actual:
        raise ValueError(f"official snapshot SHA-256 mismatch: expected {expected}, got {actual}")
    # Bind the snapshot's provenance fields to the manifest entry, as the
    # skill requires: a hash alone is not enough.
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    for field in ("source_url", "asset_url", "page_range"):
        snapshot_value = snapshot.get(field)
        manifest_value = source.get(field)
        if manifest_value is not None and snapshot_value is not None and manifest_value != snapshot_value:
            raise ValueError(
                f"official snapshot {field} mismatch: manifest has {manifest_value!r}, snapshot has {snapshot_value!r}"
            )


def lemma_variants(lemma: str, textbook_id: str = TEXTBOOK_ID) -> list[str]:
    value = canonical_lemma(lemma, textbook_id)
    variants = [value]
    for source_form, aliases in get_book_config(textbook_id)["lemma_variants_aliases"].items():
        if normalize(value) == normalize(source_form):
            variants.insert(0, aliases[0])
            variants.extend(aliases[1:])
    return list(dict.fromkeys(variants))


def extract_official(
    lemma: str, pages: list[dict[str, Any]], textbook_id: str = TEXTBOOK_ID
) -> dict[str, Any] | None:
    """Find an entry's nearest IPA token without crossing a Chinese definition."""
    for variant in lemma_variants(lemma, textbook_id):
        patterns = [re.compile(rf"(?<![A-Za-z]){re.escape(variant)}(?![A-Za-z])", re.IGNORECASE)]
        # The PEP appendix often breaks a multi-word lemma across an IPA token
        # (e.g. "Aswan /ˈæswɑːn/ Dam").  When the exact phrase does not match,
        # allow an IPA token to sit between the words so these official
        # entries are still captured instead of being reported unmatched.
        if " " in variant:
            parts = variant.split()
            gap = r"\s*(?:/[^/]{1,120}/)?\s*"
            relaxed = gap.join(re.escape(p) for p in parts)
            patterns.append(re.compile(rf"(?<![A-Za-z]){relaxed}(?![A-Za-z])", re.IGNORECASE))
        fallback: dict[str, Any] | None = None
        for page in pages:
            text = page["text"]
            for pattern in patterns:
                for match in pattern.finditer(text):
                    tail = text[match.end() : match.end() + 220]
                    marker_match = re.search(r"\((\d+|w)\)", tail)
                    marker = marker_match.group(1) if marker_match else None
                    if fallback is None:
                        if re.match(r"(?:词汇表|Vocabulary)\b", tail, re.IGNORECASE):
                            continue
                        fallback_before_marker = tail[: marker_match.start()] if marker_match else tail[:180]
                        fallback_pos = sorted(set(re.findall(r"\b(?:n\.|vt\.|vi\.|adj\.|adv\.|prep\.|num\.|abbr\.)", fallback_before_marker)))
                        fallback_chinese = "；".join(re.findall(r"[\u3400-\u9fff][\u3400-\u9fff；，、（）“”‘’·\- ]*", fallback_before_marker))
                        fallback = {
                            "lemma": variant,
                            "normalized_lemma": normalize(variant),
                            "page": page["page"],
                            "ipa_raw": None,
                            "ipa": None,
                            "part_of_speech": ", ".join(fallback_pos),
                            "definition_zh": fallback_chinese.strip("； "),
                            "unit_marker": marker,
                        }
                    for ipa_match in re.finditer(r"/([^/]{1,120})/", tail):
                        prefix = tail[: ipa_match.start()]
                        if re.search(r"[\u3400-\u9fff]", prefix):
                            continue
                        prefix_text = prefix.strip()
                        if prefix_text and not prefix_text.endswith(")") and re.search(r"[A-Za-z]{3,}", prefix_text):
                            # A preceding English headword (for example the
                            # "brochure" before the vocabulary entry) is not an
                            # annotation belonging to this lemma.
                            continue
                        raw_ipa = ipa_match.group(1).strip()
                        if not raw_ipa or raw_ipa.startswith("="):
                            continue
                        after = tail[ipa_match.end() :]
                        marker_match = re.search(r"\((\d+|w)\)", after)
                        marker = marker_match.group(1) if marker_match else None
                        before_marker = after[: marker_match.start()] if marker_match else after[:180]
                        pos = sorted(
                            set(re.findall(r"\b(?:n\.|vt\.|vi\.|adj\.|adv\.|prep\.|num\.|abbr\.)", before_marker))
                        )
                        chinese = "；".join(re.findall(r"[\u3400-\u9fff][\u3400-\u9fff；，、（）“”‘’·\- ]*", before_marker))
                        return {
                            "lemma": variant,
                            "normalized_lemma": normalize(variant),
                            "page": page["page"],
                            "ipa_raw": f"/{raw_ipa}/",
                            "ipa": convert_ipa(raw_ipa),
                            "part_of_speech": ", ".join(pos),
                            "definition_zh": chinese.strip("； "),
                            "unit_marker": marker,
                        }
        if fallback is not None:
            return fallback
    return None


def ensure_schema(conn: sqlite3.Connection) -> None:
    source_columns = {row[1] for row in conn.execute("PRAGMA table_info(sources)")}
    if "provider" not in source_columns:
        # Databases created before the provider field was added remain readable.
        conn.execute("ALTER TABLE sources ADD COLUMN provider TEXT NOT NULL DEFAULT ''")
    entry_columns = {row[1] for row in conn.execute("PRAGMA table_info(word_entries)")}
    if "display_order" not in entry_columns:
        conn.execute("ALTER TABLE word_entries ADD COLUMN display_order INTEGER")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS official_word_list (
            id INTEGER PRIMARY KEY,
            textbook_id TEXT NOT NULL REFERENCES textbooks(id) ON DELETE CASCADE,
            lemma TEXT NOT NULL,
            normalized_lemma TEXT NOT NULL,
            ipa_raw TEXT,
            ipa TEXT,
            part_of_speech TEXT NOT NULL DEFAULT '',
            definition_zh TEXT NOT NULL DEFAULT '',
            unit_marker TEXT,
            pdf_page INTEGER NOT NULL,
            source_id TEXT NOT NULL REFERENCES sources(id),
            verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
            UNIQUE (textbook_id, normalized_lemma, pdf_page)
        );
        CREATE INDEX IF NOT EXISTS idx_official_word_list_lemma ON official_word_list(normalized_lemma);
        CREATE TABLE IF NOT EXISTS pronunciation_enrichments (
            id INTEGER PRIMARY KEY,
            entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
            source_id TEXT NOT NULL REFERENCES sources(id),
            variant TEXT CHECK (variant IS NULL OR variant IN ('UK', 'US')),
            phonetic_text TEXT,
            audio_url TEXT,
            audio_path TEXT,
            source_url TEXT,
            license TEXT,
            license_status TEXT NOT NULL CHECK (license_status IN ('provided', 'unavailable', 'unknown', 'not-applicable')),
            status TEXT NOT NULL CHECK (status IN ('external_only', 'downloaded_pending', 'not_found', 'skipped', 'rejected')),
            review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'reviewed', 'rejected')),
            reason TEXT NOT NULL DEFAULT '',
            UNIQUE (entry_id, source_id, phonetic_text, audio_url)
        );
        CREATE TABLE IF NOT EXISTS form_enrichments (
            id INTEGER PRIMARY KEY,
            entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
            source_id TEXT NOT NULL REFERENCES sources(id),
            part_of_speech TEXT NOT NULL,
            form_type TEXT NOT NULL,
            form TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('generated_pending', 'base_only', 'rejected')),
            review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'reviewed', 'rejected')),
            reason TEXT NOT NULL DEFAULT '',
            CHECK (length(trim(part_of_speech)) > 0),
            CHECK (length(trim(form_type)) > 0),
            CHECK (length(trim(form)) > 0),
            UNIQUE (entry_id, source_id, part_of_speech, form_type, form)
        );
        """
    )


def ensure_source(conn: sqlite3.Connection, source_id: str, source_type: str, provider: str, title: str, url: str | None, license_name: str | None, license_status: str, note: str) -> None:
    conn.execute(
        """
        INSERT INTO sources(id, source_type, provider, title, url, retrieved_at, sha256, license, license_status, verification_status, note)
        VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?, 'pending', ?)
        ON CONFLICT(id) DO UPDATE SET retrieved_at=excluded.retrieved_at, url=excluded.url, note=excluded.note
        """,
        (source_id, source_type, provider, title, url, utc_now(), license_name, license_status, note),
    )


def entry_id_for(conn: sqlite3.Connection, normalized_lemma: str, textbook_id: str = TEXTBOOK_ID) -> str | None:
    row = conn.execute(
        "SELECT id FROM word_entries WHERE textbook_id = ? AND normalized_lemma = ? ORDER BY id LIMIT 1",
        (textbook_id, normalized_lemma),
    ).fetchone()
    return row[0] if row else None


def canonicalize_existing_aliases(conn: sqlite3.Connection, textbook_id: str = TEXTBOOK_ID) -> None:
    aliases = get_book_config(textbook_id)["canonicalize_aliases"]
    for old, new in aliases.items():
        row = conn.execute("SELECT id FROM word_entries WHERE lemma = ?", (old,)).fetchone()
        if not row:
            continue
        conn.execute("UPDATE word_entries SET lemma = ?, normalized_lemma = ? WHERE id = ?", (new, normalize(new), row[0]))
        form_row = conn.execute("SELECT source_id, verification_status FROM word_forms WHERE entry_id = ? AND form_type = 'lemma' ORDER BY id LIMIT 1", (row[0],)).fetchone()
        conn.execute("DELETE FROM word_forms WHERE entry_id = ? AND form_type = 'lemma'", (row[0],))
        if form_row:
            conn.execute("INSERT INTO word_forms(entry_id, form_type, form, normalized_form, source_id, verification_status) VALUES (?, 'lemma', ?, ?, ?, ?)", (row[0], new, normalize(new), form_row[0], form_row[1]))


def upsert_official_entry(conn: sqlite3.Connection, item: dict[str, Any], textbook_id: str = TEXTBOOK_ID) -> str | None:
    config = get_book_config(textbook_id)
    official_source_id = config["official_source_id"]
    normalized = normalize(item["lemma"])
    entry_id = entry_id_for(conn, normalized, textbook_id)
    if not entry_id:
        marker = item.get("unit_marker")
        unit_code = "welcome" if marker == "w" else f"unit-{marker}" if marker else None
        unit_row = conn.execute("SELECT id FROM units WHERE textbook_id = ? AND code = ?", (textbook_id, unit_code)).fetchone() if unit_code else None
        if not unit_row:
            return None
        entry_id = f"{unit_row[0]}-{slug(item['lemma'])}"
        conn.execute(
            "INSERT OR IGNORE INTO word_entries(id, textbook_id, unit_id, lemma, normalized_lemma, data_status, reviewed_at, source_id) VALUES (?, ?, ?, ?, ?, 'pending', NULL, ?)",
            (entry_id, textbook_id, unit_row[0], item["lemma"], normalized, official_source_id),
        )
        conn.execute(
            "INSERT OR IGNORE INTO word_forms(entry_id, form_type, form, normalized_form, source_id, verification_status) VALUES (?, 'lemma', ?, ?, ?, 'pending')",
            (entry_id, item["lemma"], normalized, official_source_id),
        )
        part_of_speech = item.get("part_of_speech") or ("专有名词" if item["lemma"][:1].isupper() else "短语")
        definition = item.get("definition_zh") or "官方词表条目"
        conn.execute(
            "INSERT OR IGNORE INTO word_senses(entry_id, part_of_speech, definition_zh, source_id, verification_status) VALUES (?, ?, ?, ?, 'pending')",
            (entry_id, part_of_speech, definition, official_source_id),
        )
    return entry_id


def sync_entry_unit(conn: sqlite3.Connection, entry_id: str | None, marker: str | None, textbook_id: str = TEXTBOOK_ID) -> None:
    if not entry_id or not marker:
        return
    code = "welcome" if marker == "w" else f"unit-{marker}"
    row = conn.execute("SELECT id FROM units WHERE textbook_id = ? AND code = ?", (textbook_id, code)).fetchone()
    if row:
        conn.execute("UPDATE word_entries SET unit_id = ? WHERE id = ?", (row[0], entry_id))


def reorder_entries(conn: sqlite3.Connection, textbook_id: str = TEXTBOOK_ID) -> None:
    for unit_id, in conn.execute("SELECT id FROM units WHERE textbook_id = ?", (textbook_id,)):
        rows = conn.execute("SELECT id FROM word_entries WHERE unit_id = ? ORDER BY normalized_lemma, id", (unit_id,)).fetchall()
        for order, (entry_id,) in enumerate(rows, 1):
            conn.execute("UPDATE word_entries SET display_order = ? WHERE id = ?", (order, entry_id))


def add_bce_entry(conn: sqlite3.Connection, official: dict[str, Any], textbook_id: str = TEXTBOOK_ID) -> str | None:
    """Add BCE when the internet-collected source used the non-textbook BC label."""
    config = get_book_config(textbook_id)
    official_source_id = config["official_source_id"]
    existing = entry_id_for(conn, "bce", textbook_id)
    if existing:
        return existing
    unit_id = conn.execute("SELECT id FROM units WHERE textbook_id = ? AND code = 'unit-2'", (textbook_id,)).fetchone()
    if not unit_id:
        return None
    entry_id = f"{unit_id[0]}-bce"
    conn.execute(
        "INSERT INTO word_entries(id, textbook_id, unit_id, lemma, normalized_lemma, data_status, reviewed_at, source_id) VALUES (?, ?, ?, ?, ?, 'pending', NULL, ?)",
        (entry_id, textbook_id, unit_id[0], "BCE", "bce", official_source_id),
    )
    conn.execute(
        "INSERT INTO word_forms(entry_id, form_type, form, normalized_form, source_id, verification_status) VALUES (?, 'lemma', 'BCE', 'bce', ?, 'pending')",
        (entry_id, official_source_id),
    )
    conn.execute(
        "INSERT INTO word_senses(entry_id, part_of_speech, definition_zh, source_id, verification_status) VALUES (?, 'abbr.', '公元前', ?, 'pending')",
        (entry_id, official_source_id),
    )
    conn.execute(
        "INSERT INTO entry_sources(entry_id, source_id, relation) VALUES (?, ?, 'official-vocabulary')",
        (entry_id, official_source_id),
    )
    return entry_id


def enrich_forms(conn: sqlite3.Connection) -> int:
    try:
        from lemminflect import getInflection
    except ImportError:
        return 0
    conn.execute(
        "DELETE FROM form_enrichments WHERE source_id = ? AND review_status = 'pending'",
        (LEMMA_SOURCE_ID,),
    )
    inserted = 0
    rows = conn.execute(
        "SELECT e.id, e.lemma, GROUP_CONCAT(s.part_of_speech, ' ') FROM word_entries e LEFT JOIN word_senses s ON s.entry_id = e.id GROUP BY e.id"
    ).fetchall()
    for entry_id, lemma, pos_text in rows:
        if not re.fullmatch(r"[A-Za-z]+", lemma or ""):
            continue
        upos = "VERB" if re.search(r"\b(?:v\.|vt\.|vi\.)", pos_text or "") else "NOUN" if re.search(r"\bn\.", pos_text or "") else "ADJ" if re.search(r"\badj\.", pos_text or "") else None
        if not upos:
            continue
        tags_by_pos = {
            "VERB": {"VBZ": "third_person_singular", "VBD": "past_tense", "VBN": "past_participle", "VBG": "present_participle"},
            "NOUN": {"NNS": "plural"},
            "ADJ": {"JJR": "comparative", "JJS": "superlative"},
        }
        for tag, form_type in tags_by_pos[upos].items():
            forms = getInflection(lemma, tag=tag)
            for form in dict.fromkeys(forms):
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO form_enrichments(entry_id, source_id, part_of_speech, form_type, form, status, review_status, reason) VALUES (?, ?, ?, ?, ?, 'generated_pending', 'pending', ?)",
                    (entry_id, LEMMA_SOURCE_ID, upos.lower(), form_type, form, "Generated by lemminflect 0.2.3; verify against textbook context."),
                )
                inserted += max(cursor.rowcount, 0)
    return inserted


def fetch_audio(word: str) -> list[dict[str, str]]:
    if not re.fullmatch(r"[A-Za-z]+", word or ""):
        return []
    url = "https://api.dictionaryapi.dev/api/v2/entries/en/" + urllib.parse.quote(word)
    request = urllib.request.Request(url, headers={"User-Agent": "gaozhong-english/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return []
    if not isinstance(payload, list):
        return []
    results: list[dict[str, str]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        for phonetic in item.get("phonetics", []):
            if not isinstance(phonetic, dict) or not phonetic.get("audio"):
                continue
            results.append({"phonetic": str(phonetic.get("text") or ""), "audio": str(phonetic["audio"]), "source_url": url})
    return results


def enrich_database(
    db_path: Path,
    snapshot_path: Path,
    report_path: Path,
    with_audio: bool = False,
    textbook_id: str = TEXTBOOK_ID,
) -> dict[str, Any]:
    config = get_book_config(textbook_id)
    official_source_id = config["official_source_id"]
    official_source_url = config["official_source_url"]
    official_asset_url = config["official_asset_url"]
    extra_lemmas = config["extra_lemmas"]
    bce_alias_enabled = config["bce_alias"]
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    validate_snapshot(snapshot_path, textbook_id)
    pages = source_rows(snapshot, textbook_id)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    ensure_schema(conn)
    ensure_source(conn, official_source_id, "official-textbook", "国家中小学智慧教育平台 / 人民教育出版社", f"{config['title']}附录词汇表", official_source_url, None, "unknown", f"Official appendix captured from the logged-in browser session. PDF asset: {official_asset_url}. Platform redistribution terms were not stated; retain for local study use and keep pending.")
    ensure_source(conn, LEMMA_SOURCE_ID, "generated-data", "lemminflect", "lemminflect 0.2.3 inflection candidates", "https://github.com/bjascob/lemminflect", "MIT", "provided", "Generated candidates only; each form remains pending textbook verification.")
    if with_audio:
        ensure_source(conn, DICTIONARY_SOURCE_ID, "dictionary-api", "dictionaryapi.dev", "Free Dictionary API pronunciation metadata", "https://dictionaryapi.dev/", None, "unknown", "Audio URLs are external links from the free API. The API response does not provide a per-file license; no audio is redistributed in this repository.")

    canonicalize_existing_aliases(conn, textbook_id)
    conn.execute("DELETE FROM official_word_list WHERE source_id = ?", (official_source_id,))
    conn.execute("DELETE FROM pronunciations WHERE source_id = ?", (official_source_id,))
    entries = [row[0] for row in conn.execute("SELECT lemma FROM word_entries WHERE textbook_id = ?", (textbook_id,))]
    extracted: dict[str, dict[str, Any]] = {}
    pronunciation_keys: set[tuple[str, str]] = set()
    for lemma in entries + (["BCE"] if bce_alias_enabled else []):
        item = extract_official(lemma, pages, textbook_id)
        if not item:
            continue
        extracted[normalize(canonical_lemma(lemma, textbook_id))] = item
        entry_id = entry_id_for(conn, normalize(canonical_lemma(lemma, textbook_id)), textbook_id)
        if bce_alias_enabled and normalize(canonical_lemma(lemma, textbook_id)) == "bc":
            entry_id = add_bce_entry(conn, item, textbook_id)
        sync_entry_unit(conn, entry_id, item.get("unit_marker"), textbook_id)
        conn.execute(
            "INSERT OR IGNORE INTO official_word_list(textbook_id, lemma, normalized_lemma, ipa_raw, ipa, part_of_speech, definition_zh, unit_marker, pdf_page, source_id, verification_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')",
            (textbook_id, item["lemma"], normalize(item["lemma"]), item["ipa_raw"], item["ipa"], item["part_of_speech"], item["definition_zh"], item["unit_marker"], item["page"], official_source_id),
        )
        if entry_id:
            conn.execute("INSERT OR IGNORE INTO entry_sources(entry_id, source_id, relation) VALUES (?, ?, 'official-vocabulary')", (entry_id, official_source_id))
            pronunciation_key = (entry_id, item["ipa"] or "")
            if item["ipa"] and pronunciation_key not in pronunciation_keys:
                conn.execute(
                    "INSERT INTO pronunciations(entry_id, variant, ipa, source_id, verification_status) VALUES (?, NULL, ?, ?, 'pending')",
                    (entry_id, item["ipa"], official_source_id),
                )
                pronunciation_keys.add(pronunciation_key)

    # The internet-collected source omitted proper names and several phrases
    # that are present in the official appendix.  Add those canonical entries
    # from the same page/marker/IPA extraction used above.  Each book has its
    # own extra-lemma list because proper nouns differ per textbook.
    for lemma in extra_lemmas:
        item = extract_official(lemma, pages, textbook_id)
        if not item:
            continue
        entry_id = upsert_official_entry(conn, item, textbook_id)
        sync_entry_unit(conn, entry_id, item.get("unit_marker"), textbook_id)
        conn.execute(
            "INSERT OR IGNORE INTO official_word_list(textbook_id, lemma, normalized_lemma, ipa_raw, ipa, part_of_speech, definition_zh, unit_marker, pdf_page, source_id, verification_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')",
            (textbook_id, item["lemma"], normalize(item["lemma"]), item["ipa_raw"], item["ipa"], item["part_of_speech"], item["definition_zh"], item["unit_marker"], item["page"], official_source_id),
        )
        if entry_id:
            conn.execute("INSERT OR IGNORE INTO entry_sources(entry_id, source_id, relation) VALUES (?, ?, 'official-vocabulary')", (entry_id, official_source_id))
            pronunciation_key = (entry_id, item["ipa"] or "")
            if item["ipa"] and pronunciation_key not in pronunciation_keys:
                conn.execute("INSERT INTO pronunciations(entry_id, variant, ipa, source_id, verification_status) VALUES (?, NULL, ?, ?, 'pending')", (entry_id, item["ipa"], official_source_id))
                pronunciation_keys.add(pronunciation_key)

    forms_generated = enrich_forms(conn)
    audio_rows = 0
    audio_missing = 0
    if with_audio:
        conn.execute("DELETE FROM pronunciation_enrichments WHERE source_id = ?", (DICTIONARY_SOURCE_ID,))
        audio_entries = [row for row in conn.execute("SELECT id, lemma FROM word_entries WHERE textbook_id = ?", (textbook_id,)) if re.fullmatch(r"[A-Za-z]+", row[1] or "")]
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as executor:
            audio_results = executor.map(lambda row: (row, fetch_audio(row[1])), audio_entries)
            for (entry_id, lemma), found in audio_results:
                if not found:
                    audio_missing += 1
                    continue
                for item in found:
                    conn.execute(
                        "INSERT OR IGNORE INTO pronunciation_enrichments(entry_id, source_id, variant, phonetic_text, audio_url, audio_path, source_url, license, license_status, status, review_status, reason) VALUES (?, ?, NULL, ?, ?, NULL, ?, NULL, 'unknown', 'external_only', 'pending', ?)",
                        (entry_id, DICTIONARY_SOURCE_ID, item["phonetic"], item["audio"], item["source_url"], "External audio URL only; verify license before redistribution."),
                    )
                    audio_rows += 1

    reorder_entries(conn, textbook_id)
    conn.commit()
    counts = {
        "entries": conn.execute("SELECT COUNT(*) FROM word_entries WHERE textbook_id = ?", (textbook_id,)).fetchone()[0],
        "official_word_list_rows": conn.execute("SELECT COUNT(*) FROM official_word_list WHERE source_id = ?", (official_source_id,)).fetchone()[0],
        "official_pronunciations": conn.execute("SELECT COUNT(*) FROM pronunciations WHERE source_id = ?", (official_source_id,)).fetchone()[0],
        "generated_form_candidates": conn.execute("SELECT COUNT(*) FROM form_enrichments WHERE source_id = ?", (LEMMA_SOURCE_ID,)).fetchone()[0],
        "audio_metadata_rows": conn.execute("SELECT COUNT(*) FROM pronunciation_enrichments WHERE source_id = ?", (DICTIONARY_SOURCE_ID,)).fetchone()[0] if with_audio else 0,
    }
    matched_entry_count = conn.execute(
        """
        SELECT COUNT(DISTINCT e.id)
        FROM word_entries e
        JOIN entry_sources es ON es.entry_id = e.id
        WHERE e.textbook_id = ? AND es.source_id = ? AND es.relation = 'official-vocabulary'
        """,
        (textbook_id, official_source_id),
    ).fetchone()[0]
    legacy_source_extras = []
    for row in conn.execute(
        """
        SELECT e.lemma, GROUP_CONCAT(DISTINCT es.source_id)
        FROM word_entries e
        LEFT JOIN entry_sources official_es
          ON official_es.entry_id = e.id AND official_es.source_id = ?
        LEFT JOIN entry_sources es ON es.entry_id = e.id
        WHERE e.textbook_id = ? AND official_es.entry_id IS NULL
        GROUP BY e.id, e.lemma, e.normalized_lemma
        ORDER BY e.normalized_lemma
        """,
        (official_source_id, textbook_id),
    ):
        lemma, source_ids = row
        if normalize(lemma) == "bc":
            reason = "The legacy internet-collected source uses BC; the official appendix entry is BCE."
        else:
            reason = "Present in the legacy internet-collected source but not found in the official appendix snapshot."
        legacy_source_extras.append(
            {
                "lemma": lemma,
                "source_ids": sorted(source_ids.split(",")) if source_ids else [],
                "reason": reason,
            }
        )
    unmatched = [item["lemma"] for item in legacy_source_extras]
    report = {
        "generated_at": utc_now(),
        "textbook_id": textbook_id,
        "status": "pass" if counts["official_word_list_rows"] >= len(extracted) and not unmatched else "review",
        "source": {"id": official_source_id, "url": official_source_url, "asset_url": official_asset_url, "snapshot": str(snapshot_path.resolve().relative_to(ROOT)), "verification_status": "pending", "license_status": "unknown"},
        "counts": counts,
        "matched_entries": matched_entry_count,
        "unmatched_entries": unmatched,
        "non_official_extra_entries": unmatched,
        "legacy_source_extras": legacy_source_extras,
        "audio": {"requested": with_audio, "rows": counts["audio_metadata_rows"], "missing_entries": audio_missing, "source_id": DICTIONARY_SOURCE_ID if with_audio else None},
        "notes": ["Official PDF IPA is retained as raw_ipa and converted ipa; rows remain pending review.", "Generated inflections are candidates, not publisher-confirmed forms.", "Audio metadata uses external dictionaryapi.dev URLs; no audio files are downloaded or redistributed."],
    }
    conn.close()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--snapshot", type=Path, default=None, help="official appendix snapshot JSON (defaults to the textbook's configured snapshot path)")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument(
        "--textbook-id",
        default=TEXTBOOK_ID,
        help="Target textbook id, e.g. pep-2019-b1, pep-2019-b2 (default: pep-2019-b1).",
    )
    parser.add_argument("--audio", action="store_true", help="query dictionaryapi.dev for external audio metadata")
    args = parser.parse_args()
    snapshot = args.snapshot or Path(get_book_config(args.textbook_id)["snapshot"])
    print(
        json.dumps(
            enrich_database(args.db, snapshot, args.report, with_audio=args.audio, textbook_id=args.textbook_id),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
