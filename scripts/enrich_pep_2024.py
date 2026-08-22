#!/usr/bin/env python3
"""Enrich the PEP 2024 revision entries imported by import_pep_2024_vocabulary.py.

Four enrichment passes, all additive and idempotent:

1. Example reuse  — copy word_examples / word_form_examples rows from existing
   entries with the same normalized lemma (same Tatoeba source, same license
   columns; only entry_id changes).
2. Morphology & mnemonic reuse — copy word_morphology / word_mnemonics rows the
   same way (source ids preserved).  scripts/enrich_memory_aids.py can be run
   afterwards to add more.
3. Word-form enrichment — copy form_enrichments rows by lemma; for lemmas with
   no existing rows, generate candidate inflections with an explicit rule
   engine (regular rules + hand-written irregular tables).  lemminflect cannot
   be installed in this environment (numpy dependency), so the rules live in
   this file and every generated row carries source-form-rules-2024 and stays
   generated_pending/pending.
4. Synonym distinctions — create the word_synonyms table (none existed) and
   fill it with hand-curated near-synonym pairs for words in the 2024 books,
   each with a Chinese distinction note.  Rows stay pending review.

Nothing is ever guessed silently: every generated/copied row keeps a source id
and a pending status.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any


try:
    from scripts.import_pep_vocabulary import normalize, utc_now
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from import_pep_vocabulary import normalize, utc_now


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "db/pep_senior_high_english.sqlite"
DEFAULT_REPORT = ROOT / "reports/pep-2024-enrichment-report.json"
FORM_RULES_SOURCE_ID = "source-form-rules-2024"
SYNONYMS_SOURCE_ID = "source-synonyms-curated-2024"
MAX_EXAMPLES_PER_ENTRY = 3
MAX_FORM_EXAMPLES_PER_ENTRY = 4

# ---------------------------------------------------------------------------
# Rule engine tables (only elementary-level words need coverage here).
# ---------------------------------------------------------------------------

# base verb -> (past_tense, past_participle, third_person_singular, present_participle)
IRREGULAR_VERBS: dict[str, tuple[str, str, str, str]] = {
    "go": ("went", "gone", "goes", "going"),
    "eat": ("ate", "eaten", "eats", "eating"),
    "see": ("saw", "seen", "sees", "seeing"),
    "take": ("took", "taken", "takes", "taking"),
    "run": ("ran", "run", "runs", "running"),
    "read": ("read", "read", "reads", "reading"),
    "sing": ("sang", "sung", "sings", "singing"),
    "wear": ("wore", "worn", "wears", "wearing"),
    "win": ("won", "won", "wins", "winning"),
    "begin": ("began", "begun", "begins", "beginning"),
    "wake": ("woke", "woken", "wakes", "waking"),
    "make": ("made", "made", "makes", "making"),
    "sleep": ("slept", "slept", "sleeps", "sleeping"),
    "feel": ("felt", "felt", "feels", "feeling"),
    "think": ("thought", "thought", "thinks", "thinking"),
    "buy": ("bought", "bought", "buys", "buying"),
    "tell": ("told", "told", "tells", "telling"),
    "know": ("knew", "known", "knows", "knowing"),
    "bring": ("brought", "brought", "brings", "bringing"),
    "sell": ("sold", "sold", "sells", "selling"),
    "spend": ("spent", "spent", "spends", "spending"),
    "pay": ("paid", "paid", "pays", "paying"),
    "put": ("put", "put", "puts", "putting"),
    "cut": ("cut", "cut", "cuts", "cutting"),
    "choose": ("chose", "chosen", "chooses", "choosing"),
    "find": ("found", "found", "finds", "finding"),
    "hear": ("heard", "heard", "hears", "hearing"),
    "give": ("gave", "given", "gives", "giving"),
    "speak": ("spoke", "spoken", "speaks", "speaking"),
    "swim": ("swam", "swum", "swims", "swimming"),
    "say": ("said", "said", "says", "saying"),
    "fly": ("flew", "flown", "flies", "flying"),
    "draw": ("drew", "drawn", "draws", "drawing"),
    "fall": ("fell", "fallen", "falls", "falling"),
    "sweep": ("swept", "swept", "sweeps", "sweeping"),
    "drive": ("drove", "driven", "drives", "driving"),
    "write": ("wrote", "written", "writes", "writing"),
    "ride": ("rode", "ridden", "rides", "riding"),
    "get": ("got", "got", "gets", "getting"),
    "keep": ("kept", "kept", "keeps", "keeping"),
    "teach": ("taught", "taught", "teaches", "teaching"),
    "catch": ("caught", "caught", "catches", "catching"),
    "leave": ("left", "left", "leaves", "leaving"),
    "meet": ("met", "met", "meets", "meeting"),
    "sit": ("sat", "sat", "sits", "sitting"),
    "come": ("came", "come", "comes", "coming"),
    "do": ("did", "done", "does", "doing"),
    "have": ("had", "had", "has", "having"),
    "send": ("sent", "sent", "sends", "sending"),
    "build": ("built", "built", "builds", "building"),
    "hold": ("held", "held", "holds", "holding"),
    "stand": ("stood", "stood", "stands", "standing"),
    "understand": ("understood", "understood", "understands", "understanding"),
    "lose": ("lost", "lost", "loses", "losing"),
    "drink": ("drank", "drunk", "drinks", "drinking"),
}

# base noun -> plural
IRREGULAR_PLURALS: dict[str, str] = {
    "man": "men", "woman": "women", "child": "children", "tooth": "teeth",
    "foot": "feet", "mouse": "mice", "goose": "geese", "sheep": "sheep",
    "fish": "fish", "people": "people",
}

# -f/-fe -> -ves nouns covered by an explicit set (roof/belief etc. just take -s)
VES_NOUNS = {"leaf", "shelf", "knife", "half", "wolf", "wife", "life"}

# base adjective -> (comparative, superlative)
IRREGULAR_ADJS: dict[str, tuple[str, str]] = {
    "good": ("better", "best"),
    "bad": ("worse", "worst"),
    "little": ("less", "least"),
    "many": ("more", "most"),
    "much": ("more", "most"),
    "far": ("farther", "farthest"),
}

# Final-consonant doubling verbs (stop -> stopped) beyond the irregular table.
DOUBLING_VERBS = {"stop", "plan", "shop", "chat", "hug", "jog", "skip", "drop", "pat", "mop", "rob"}
# Final-consonant doubling adjectives (big -> bigger).
DOUBLING_ADJS = {"big", "hot", "thin", "fat", "wet", "sad"}

# Lemmas that are themselves inflected (or plural-only) forms: never generate
# inflections for these.
KNOWN_INFLECTED = {
    "was", "were", "has", "had", "went", "ate", "saw", "took", "ran", "made",
    "sang", "wore", "won", "began", "woke", "said", "flew", "knew", "chose",
    "drove", "wrote", "rode", "bought", "brought", "thought", "taught",
    "caught", "found", "heard", "told", "sold", "spent", "paid", "slept",
    "felt", "kept", "left", "met", "sat", "came", "did", "done", "gone",
    "seen", "taken", "eaten", "spoken", "given", "chosen", "known", "worn",
    "begun", "woken", "swum", "drawn", "fallen", "swept", "driven", "written",
    "ridden", "got", "built", "lost", "held", "stood", "understood", "sent",
    "drank", "mice", "children", "teeth", "feet", "men", "women", "leaves",
    "better", "best", "worse", "worst", "less", "least", "more", "most",
    "goods", "clothes", "trousers", "shorts", "sunglasses", "news",
}

# ---------------------------------------------------------------------------
# Hand-curated synonym / near-synonym pairs with Chinese distinction notes.
# Only pairs whose both sides exist in the PEP 2024 word lists are included.
# ---------------------------------------------------------------------------

SYNONYM_PAIRS: list[tuple[str, str, str]] = [
    ("see", "watch", "see 强调看到的结果（看见）；watch 强调注视的动作，多用于观看移动或变化的事物，如 watch TV。"),
    ("listen", "hear", "listen 强调主动地听（倾听），常接 to；hear 强调听到的结果（听见）。"),
    ("speak", "say", "speak 强调说话的能力或开口说（说某种语言用 speak）；say 强调说的内容，后面直接接说的话。"),
    ("speak", "talk", "speak 可指单方面说话或演说；talk 多指双方交谈，常用 talk with/to sb。"),
    ("say", "talk", "say 后接说的内容；talk 指交谈这一行为本身，常用 talk about sth 谈论某事。"),
    ("tell", "say", "tell 强调告诉某人某事，接双宾语（tell sb sth）；say 强调说话的内容（say sth to sb）。"),
    ("big", "large", "big 更口语化，可指体积、程度、重要性；large 更正式，多指面积、体积、数量。"),
    ("small", "little", "small 中性地描述小；little 常带感情色彩（小巧可爱），也有“少许”的意思。"),
    ("quick", "fast", "quick 强调动作快、耗时短（a quick answer）；fast 强调速度快（a fast car）。"),
    ("good", "nice", "good 用法最广，指好的质量、人品；nice 偏向令人愉快的、友善的。"),
    ("good", "fine", "good 泛指好；fine 多指身体好、天气晴朗或“还好、不错”。"),
    ("cute", "lovely", "cute 指可爱讨喜（多用于小动物、小孩）；lovely 指美丽动人、美好宜人。"),
    ("photo", "picture", "photo 专指照片；picture 含义更广，可指图画、图片、照片。"),
    ("sad", "unhappy", "sad 语义较强，指悲伤难过；unhappy 语气较轻，指不快乐、不满意。"),
    ("excited", "exciting", "excited 形容人（感到兴奋的）；exciting 形容事物（令人兴奋的）。"),
    ("mum", "mother", "mum 是口语称呼（妈妈）；mother 是书面语（母亲）。"),
    ("dad", "father", "dad 是口语称呼（爸爸）；father 是书面语（父亲）。"),
    ("grandma", "grandmother", "grandma 是口语称呼（奶奶/姥姥）；grandmother 是书面语（祖母/外祖母）。"),
    ("grandpa", "grandfather", "grandpa 是口语称呼（爷爷/姥爷）；grandfather 是书面语（祖父/外祖父）。"),
    ("study", "learn", "study 强调学习的过程（用功、钻研）；learn 强调学会、掌握的结果（learn to swim）。"),
    ("job", "work", "job 是可数名词，指一份工作、职业；work 不可数，指工作、劳动本身。"),
    ("house", "home", "house 指房屋建筑本身；home 指家，带有居住和情感归属的含义。"),
    ("hat", "cap", "hat 泛指帽子（一般有帽檐）；cap 多指无檐帽或棒球帽。"),
    ("few", "little", "few 修饰可数名词（很少几个）；little 修饰不可数名词（很少一点），little 还有“小的”之意。"),
    ("some", "any", "some 多用于肯定句；any 多用于否定句和疑问句。"),
    ("begin", "start", "begin 与 start 都表示开始，常可互换；start 更口语化，还可表示“出发、启动”。"),
    ("choose", "pick", "choose 指从多个中挑选、做出选择；pick 指采摘、拾起，口语中也可表示挑选。"),
    ("spend", "pay", "spend 指花费时间或金钱（spend money/time on sth）；pay 指支付、付款（pay for sth）。"),
    ("look after", "take care of", "两者都表示照顾、照料，常可互换；look after 更口语常用。"),
    ("child", "kid", "child 是正式用语（儿童）；kid 是口语（小孩），更随意亲切。"),
    ("beautiful", "lovely", "beautiful 形容美丽好看；lovely 强调可爱、美好宜人的整体感受。"),
    ("hot", "warm", "hot 指热的、温度高；warm 指温暖的，程度比 hot 轻，令人舒适。"),
    ("cold", "cool", "cold 指冷的、寒冷的；cool 指凉的、凉爽的，程度较轻，口语中还可指“酷”。"),
    ("clean", "tidy", "clean 指干净、无污垢；tidy 指整洁、摆放有条理。"),
    ("understand", "know", "know 指知道、了解信息；understand 指理解、明白其中的含义。"),
    ("hard", "difficult", "hard 与 difficult 都表示困难，常可互换；difficult 更正式，hard 更口语且还有“努力地”之意。"),
    ("delicious", "yummy", "delicious 指美味的，较正式；yummy 更口语，多用于孩子，指好吃。"),
    ("interesting", "fun", "interesting 指有趣的、引起兴趣的；fun 指有趣的、令人快乐的，也可作名词“乐趣”。"),
    ("sea", "ocean", "sea 指海、大海（日常常用）；ocean 指大洋，范围比 sea 大（四大洋）。"),
    ("telescope", "microscope", "telescope 望远镜，用来看远处的物体；microscope 显微镜，用来看微小的物体。"),
    ("astronaut", "taikonaut", "astronaut 泛指各国宇航员；taikonaut 特指中国航天员。"),
    ("bring", "take", "bring 指带来（朝说话人方向）；take 指带走（离开说话人方向）。"),
    ("dress", "wear", "dress 指穿衣服的动作（get dressed），也可指连衣裙；wear 强调穿着、戴着的持续状态。"),
    ("usually", "sometimes", "usually 指通常、经常（频率高）；sometimes 指有时（频率低）。"),
    ("market", "supermarket", "market 指集市、市场；supermarket 指自选购物的大型超市。"),
    ("sport", "PE", "sport 泛指体育运动；PE（Physical Education）特指学校的体育课。"),
    ("subject", "lesson", "subject 指学科、科目（如数学）；lesson 指一节课、课程内容。"),
    ("evening", "night", "evening 指傍晚到睡觉前的一段时间；night 指夜里，范围更晚。"),
]

# ---------------------------------------------------------------------------
# Inflection rule engine
# ---------------------------------------------------------------------------

def third_person(lemma: str) -> str:
    if lemma.endswith(("s", "x", "z", "ch", "sh", "o")):
        return lemma + "es"
    if re.search(r"[^aeiou]y$", lemma):
        return lemma[:-1] + "ies"
    return lemma + "s"


def regular_past(lemma: str) -> str:
    if lemma in DOUBLING_VERBS:
        return lemma + lemma[-1] + "ed"
    if re.search(r"[^aeiou]y$", lemma):
        return lemma[:-1] + "ied"
    if lemma.endswith("e"):
        return lemma + "d"
    return lemma + "ed"


def regular_ing(lemma: str) -> str:
    if lemma in DOUBLING_VERBS:
        return lemma + lemma[-1] + "ing"
    if lemma.endswith("ie"):
        return lemma[:-2] + "ying"
    if lemma.endswith("e") and not lemma.endswith("ee"):
        return lemma[:-1] + "ing"
    return lemma + "ing"


def regular_plural(lemma: str) -> str:
    if lemma in VES_NOUNS:
        return lemma.rstrip("fe") + "ves" if lemma.endswith("fe") else lemma[:-1] + "ves"
    if lemma.endswith(("s", "x", "z", "ch", "sh")):
        return lemma + "es"
    if re.search(r"[^aeiou]y$", lemma):
        return lemma[:-1] + "ies"
    return lemma + "s"


def syllable_count(word: str) -> int:
    return max(1, len(re.findall(r"[aeiouy]+", word)))


def regular_comparative(lemma: str) -> str:
    if lemma in IRREGULAR_ADJS:
        return IRREGULAR_ADJS[lemma][0]
    if lemma in DOUBLING_ADJS:
        return lemma + lemma[-1] + "er"
    if re.search(r"[^aeiou]y$", lemma):
        return lemma[:-1] + "ier"
    if lemma.endswith("e"):
        return lemma + "r"
    if syllable_count(lemma) >= 3 or (syllable_count(lemma) == 2 and not lemma.endswith("y")):
        return f"more {lemma}"
    return lemma + "er"


def regular_superlative(lemma: str) -> str:
    if lemma in IRREGULAR_ADJS:
        return IRREGULAR_ADJS[lemma][1]
    if lemma in DOUBLING_ADJS:
        return lemma + lemma[-1] + "est"
    if re.search(r"[^aeiou]y$", lemma):
        return lemma[:-1] + "iest"
    if lemma.endswith("e"):
        return lemma + "st"
    if syllable_count(lemma) >= 3 or (syllable_count(lemma) == 2 and not lemma.endswith("y")):
        return f"most {lemma}"
    return lemma + "est"


def classify_pos(pos: str) -> set[str]:
    kinds: set[str] = set()
    if "n." in pos and "pron" not in pos:
        kinds.add("noun")
    if "v." in pos or "vt" in pos or "vi" in pos:
        kinds.add("verb")
    if "adj" in pos:
        kinds.add("adj")
    return kinds


def generate_forms(lemma: str, pos: str) -> list[tuple[str, str, str]]:
    """Return [(form_type, form, part_of_speech)] candidates for a base lemma."""
    if " " in lemma or lemma in KNOWN_INFLECTED:
        return []
    if any(marker in pos for marker in ("专有名词", "短语", "缩约")):
        return []
    forms: list[tuple[str, str, str]] = []
    for kind in classify_pos(pos):
        if kind == "noun":
            plural = IRREGULAR_PLURALS.get(lemma) or regular_plural(lemma)
            if plural != lemma:
                forms.append(("plural", plural, "noun"))
        elif kind == "verb":
            if lemma in IRREGULAR_VERBS:
                past, participle, third, ing = IRREGULAR_VERBS[lemma]
            else:
                past, participle, third, ing = (
                    regular_past(lemma), regular_past(lemma),
                    third_person(lemma), regular_ing(lemma),
                )
            forms.extend([
                ("past_tense", past, "verb"),
                ("past_participle", participle, "verb"),
                ("third_person_singular", third, "verb"),
                ("present_participle", ing, "verb"),
            ])
        elif kind == "adj":
            forms.append(("comparative", regular_comparative(lemma), "adjective"))
            forms.append(("superlative", regular_superlative(lemma), "adjective"))
    # drop forms identical to the lemma (e.g. cut -> cut) to reduce noise
    return [(ftype, form, spos) for ftype, form, spos in forms if form != lemma]


# ---------------------------------------------------------------------------
# Enrichment passes
# ---------------------------------------------------------------------------

def pep_2024_entries(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT id, lemma, normalized_lemma FROM word_entries WHERE textbook_id LIKE 'pep-2024-%' ORDER BY id"
    ).fetchall()


def copy_rows_by_lemma(
    conn: sqlite3.Connection,
    table: str,
    columns: list[str],
    entries: list[sqlite3.Row],
    limit: int | None = None,
) -> int:
    """Copy rows from non-2024 entries sharing the normalized lemma.

    ``columns`` must NOT contain ``entry_id`` (added automatically) nor ``id``.
    Idempotent: entries that already own rows in ``table`` are skipped, and each
    insert goes through INSERT OR IGNORE (every target table has a natural
    unique key, e.g. word_examples UNIQUE (entry_id, sentence_id)).
    For word_examples, sense_id is remapped to the target entry's first sense
    (or NULL) so the row never points at another entry's sense.
    """
    inserted = 0
    remap_sense = "sense_id" in columns
    for entry in entries:
        already = conn.execute(
            f"SELECT COUNT(*) FROM {table} WHERE entry_id = ?", (entry["id"],)
        ).fetchone()[0]
        if already:
            continue
        rows = conn.execute(
            f"SELECT {', '.join('t.' + c for c in columns)} FROM {table} t "
            "JOIN word_entries e ON e.id = t.entry_id "
            "WHERE e.normalized_lemma = ? AND e.textbook_id NOT LIKE 'pep-2024-%' "
            f"ORDER BY t.id LIMIT {limit or -1}",
            (entry["normalized_lemma"],),
        ).fetchall()
        if not rows:
            continue
        target_sense_id = None
        if remap_sense:
            sense_row = conn.execute(
                "SELECT id FROM word_senses WHERE entry_id = ? ORDER BY rowid LIMIT 1",
                (entry["id"],),
            ).fetchone()
            target_sense_id = sense_row["id"] if sense_row else None
        col_list = ", ".join(["entry_id", *columns])
        placeholders = ", ".join("?" for _ in range(len(columns) + 1))
        for row in rows:
            values = [
                target_sense_id if name == "sense_id" else row[name]
                for name in columns
            ]
            cursor = conn.execute(
                f"INSERT OR IGNORE INTO {table}({col_list}) VALUES ({placeholders})",
                (entry["id"], *values),
            )
            inserted += max(cursor.rowcount, 0)
    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    conn = sqlite3.connect(args.db.resolve())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    entries = pep_2024_entries(conn)
    if not entries:
        raise SystemExit("no pep-2024 entries found; run import_pep_2024_vocabulary.py first")

    report: dict[str, Any] = {
        "generated_at": utc_now(),
        "entries": len(entries),
        "examples_copied": 0,
        "form_examples_copied": 0,
        "morphology_copied": 0,
        "mnemonics_copied": 0,
        "form_enrichments_copied": 0,
        "form_enrichments_generated": 0,
        "synonym_rows_inserted": 0,
        "form_generation_skipped": [],
    }

    # --- 1. examples -------------------------------------------------------
    example_cols = ["source_id", "sense_id", "sentence", "translation_zh", "sentence_id",
                    "translation_id", "owner", "license", "translation_owner",
                    "translation_license", "source_url", "captured_at", "verification_status"]
    report["examples_copied"] = copy_rows_by_lemma(
        conn, "word_examples", example_cols, entries, MAX_EXAMPLES_PER_ENTRY
    )
    form_example_cols = ["form", "form_type", "part_of_speech", "sentence", "translation_zh",
                         "sentence_id", "translation_id", "owner", "license",
                         "translation_owner", "translation_license", "source_url",
                         "captured_at", "verification_status"]
    report["form_examples_copied"] = copy_rows_by_lemma(
        conn, "word_form_examples", form_example_cols, entries, MAX_FORM_EXAMPLES_PER_ENTRY
    )

    # --- 2. morphology & mnemonics ----------------------------------------
    report["morphology_copied"] = copy_rows_by_lemma(
        conn, "word_morphology", ["segments_json", "gloss_zh", "source_id", "verification_status"], entries
    )
    report["mnemonics_copied"] = copy_rows_by_lemma(
        conn, "word_mnemonics", ["text_zh", "source_id", "verification_status"], entries
    )

    # --- 3. form enrichments -----------------------------------------------
    conn.execute(
        "INSERT OR IGNORE INTO sources(id, source_type, provider, title, url, retrieved_at, sha256, license, license_status, verification_status, note) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            FORM_RULES_SOURCE_ID,
            "script-generated",
            "scripts/enrich_pep_2024.py",
            "Rule-engine inflection candidates for PEP 2024 entries",
            None,
            utc_now(),
            None,
            None,
            "unavailable",
            "pending",
            "lemminflect (and its numpy dependency) could not be installed in this environment; inflections for PEP 2024 lemmas without existing form_enrichments rows are generated by the explicit regular-rule + irregular-table engine in scripts/enrich_pep_2024.py. All rows stay generated_pending and must be verified.",
        ),
    )
    for entry in entries:
        # reuse rows from any non-2024 entry with the same lemma (lemminflect etc.)
        rows = conn.execute(
            "SELECT f.part_of_speech, f.form_type, f.form, f.source_id, f.status, f.review_status, f.reason "
            "FROM form_enrichments f JOIN word_entries e ON e.id = f.entry_id "
            "WHERE e.normalized_lemma = ? AND e.textbook_id NOT LIKE 'pep-2024-%' "
            "ORDER BY f.id",
            (entry["normalized_lemma"],),
        ).fetchall()
        if rows:
            for row in rows:
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO form_enrichments(entry_id, source_id, part_of_speech, form_type, form, status, review_status, reason) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (entry["id"], row["source_id"], row["part_of_speech"], row["form_type"],
                     row["form"], row["status"], row["review_status"], row["reason"]),
                )
                report["form_enrichments_copied"] += max(cursor.rowcount, 0)
            continue
        sense = conn.execute(
            "SELECT part_of_speech FROM word_senses WHERE entry_id = ? ORDER BY rowid LIMIT 1",
            (entry["id"],),
        ).fetchone()
        if sense is None:
            continue
        generated = generate_forms(entry["lemma"], sense["part_of_speech"] or "")
        if not generated:
            report["form_generation_skipped"].append(entry["lemma"])
            continue
        for form_type, form, part_of_speech in generated:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO form_enrichments(entry_id, source_id, part_of_speech, form_type, form, status, review_status, reason) "
                "VALUES (?, ?, ?, ?, ?, 'generated_pending', 'pending', ?)",
                (entry["id"], FORM_RULES_SOURCE_ID, part_of_speech, form_type, form,
                 "Generated by the explicit rule engine in scripts/enrich_pep_2024.py; verify against textbook context."),
            )
            report["form_enrichments_generated"] += max(cursor.rowcount, 0)

    # --- 4. synonyms --------------------------------------------------------
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS word_synonyms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_id TEXT NOT NULL REFERENCES word_entries(id),
            synonym TEXT NOT NULL,
            distinction_zh TEXT NOT NULL,
            source_id TEXT NOT NULL,
            verification_status TEXT NOT NULL DEFAULT 'pending',
            UNIQUE (entry_id, synonym, source_id)
        )
        """
    )
    conn.execute(
        "INSERT OR IGNORE INTO sources(id, source_type, provider, title, url, retrieved_at, sha256, license, license_status, verification_status, note) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            SYNONYMS_SOURCE_ID,
            "script-generated",
            "scripts/enrich_pep_2024.py",
            "Hand-curated synonym distinctions for PEP 2024 primary entries",
            None,
            utc_now(),
            None,
            None,
            "unavailable",
            "pending",
            "Near-synonym pairs with Chinese usage distinctions, hand-curated for words in the PEP 2024 revision primary books. Rows stay pending until reviewed by a teacher.",
        ),
    )
    for word_a, word_b, distinction in SYNONYM_PAIRS:
        norm_a, norm_b = normalize(word_a), normalize(word_b)
        for side, other in ((norm_a, word_b), (norm_b, word_a)):
            for entry in entries:
                if entry["normalized_lemma"] != side:
                    continue
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO word_synonyms(entry_id, synonym, distinction_zh, source_id, verification_status) "
                    "VALUES (?, ?, ?, ?, 'pending')",
                    (entry["id"], other, distinction, SYNONYMS_SOURCE_ID),
                )
                report["synonym_rows_inserted"] += max(cursor.rowcount, 0)

    conn.commit()

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    conn.close()
    print(
        f"Enriched {report['entries']} PEP 2024 entries: "
        f"examples {report['examples_copied']}, form examples {report['form_examples_copied']}, "
        f"morphology {report['morphology_copied']}, mnemonics {report['mnemonics_copied']}, "
        f"forms copied {report['form_enrichments_copied']} / generated {report['form_enrichments_generated']}, "
        f"synonym rows {report['synonym_rows_inserted']}."
    )


if __name__ == "__main__":
    main()
