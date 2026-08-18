#!/usr/bin/env python3
"""Per-book configuration for the PEP vocabulary pipeline.

All data scripts read per-textbook constants from this module instead of
hard-coding Book 1 values.  The canonical database is the single multi-book
``db/pep_senior_high_english.sqlite``; each textbook has its own id, book
selector (the ``book`` field in the internet-collected source JSON), unit
order, official snapshot metadata, and Book-1-specific parsing rules.

The ``pep-2019-b1`` entry keeps the historical values so existing behavior is
unchanged and existing reports/tests keep working.  Later books are appended
with ``--mode append``.
"""

from __future__ import annotations

from typing import Any, Literal

DATABASE_PATH = "db/pep_senior_high_english.sqlite"

# The internet-collected source JSON marks the selective-compulsory books as
# "选必修第N册"; the official textbook title is "选择性必修第N册".  The
# selector is the source value; ``title`` is the official name.
PEP_BOOKS: dict[str, dict[str, Any]] = {
    "pep-2019-b1": {
        "book_selector": "必修第一册",
        "title": "普通高中教科书 英语 必修第一册",
        "textbook_scope": "PEP 2019 ordinary senior high school English, compulsory book 1 (Welcome Unit and Units 1-5)",
        "unit_order": ["Welcome Unit", "Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"],
        "report_prefix": "pep-b1",
        "official_source_id": "source-pep-2019-b1-smartedu-textbook",
        "official_source_url": "https://basic.smartedu.cn/tchMaterial/detail?contentType=assets_document&contentId=8e62f140-1990-411e-8831-59a69bb53c1d&catalogType=tchMaterial&subCatalog=dzjc&page=19",
        "official_asset_url": "https://r3-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/8e62f140-1990-411e-8831-59a69bb53c1d.pkg/%E6%99%AE%E9%80%9A%E9%AB%98%E4%B8%AD%E6%95%99%E7%A7%91%E4%B9%A6%20%E8%8B%B1%E8%AF%AD%20%E5%BF%85%E4%BF%AE%20%E7%AC%AC%E4%B8%80%E5%86%8C_1756191750259.pdf",
        "snapshot": "data/raw/pep-b1-official-pages.json",
        "appendix_page_range": [125, 131],
        # Book 1 phrase/proper-noun entries present only in the official
        # appendix (the internet-collected source omits them).
        "extra_lemmas": [
            "Alberta", "a.m.", "apart", "Arabic", "BCE", "beg", "CE", "Chandra Theeravit",
            "Colombo", "compare ... with/to ...", "Cusco", "cut ... out", "Danish",
            "Denmark", "date back (to ...)", "Disneyland", "Ecuador", "FIFA", "Iceland",
            "Indonesia", "Korean", "Lake Titicaca", "leave ... alone", "Machu Picchu",
            "Malaysia", "Memphis", "million", "Neuschwanstein",
            "no matter where, who, what, etc.", "Peru", "p.m.", "prefer ... to ...",
            "pretend to do sth", "quit", "reference", "sign up (for sth)", "Spain",
            "Spanish", "Sri Lanka", "stadium", "Sumatra", "survival", "sweep",
            "Thailand", "the Amazon", "the Andes", "the Eiffel Tower", "the Inca",
            "the Terracotta", "the Uros",
        ],
        # canonical_lemma() strips parenthesized inflection notes for a few
        # Book 1 lemmas whose parentheses are NOT phrase content.
        "strip_paren_prefix": r"^(?:quit|sweep|stadium)\s*\(",
        "sign_up_normalize": True,
        # lemma_variants() aliases, scoped to Book 1.
        "lemma_variants_aliases": {
            "bc": ["BCE"],
            "sign up（for sth.）": ["sign up (for sth)"],
            "date back (to...)": ["date back (to ...)"],
            "no matter where,who, what, etc": ["no matter where, who, what, etc."],
        },
        # canonicalize_existing_aliases() maps internet-source spellings to the
        # official appendix spelling for existing rows.
        "canonicalize_aliases": {
            "date back (to...)": "date back (to ...)",
            "a.m": "a.m.",
            "p.m": "p.m.",
            "compare ... with/to": "compare ... with/to ...",
            "prefer ... to": "prefer ... to ...",
            "no matter where,who, what, etc.": "no matter where, who, what, etc.",
            "pretend to do sth.": "pretend to do sth",
            "quit (quit,quit)": "quit",
            "sign up（for sth.）": "sign up (for sth)",
            "stadium (pl. stadiums or stadia)": "stadium",
            "sweep (swept,swept)": "sweep",
        },
        "bce_alias": True,
    },
    "pep-2019-b2": {
        "book_selector": "必修第二册",
        "title": "普通高中教科书 英语 必修第二册",
        "textbook_scope": "PEP 2019 ordinary senior high school English, compulsory book 2 (Units 1-5)",
        "unit_order": ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"],
        "report_prefix": "pep-b2",
        "official_source_id": "source-pep-2019-b2-smartedu-textbook",
        "official_source_url": "https://basic.smartedu.cn/tchMaterial/detail?contentType=assets_document&contentId=144425f4-87a0-4a3a-82b7-ea7be112856c&catalogType=tchMaterial&subCatalog=dzjc",
        "official_asset_url": "https://r2-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/144425f4-87a0-4a3a-82b7-ea7be112856c.pkg/%E6%99%AE%E9%80%9A%E9%AB%98%E4%B8%AD%E6%95%99%E7%A7%91%E4%B9%A6%20%E8%8B%B1%E8%AF%AD%20%E5%BF%85%E4%BF%AE%20%E7%AC%AC%E4%BA%8C%E5%86%8C_1756191751090.pdf",
        "snapshot": "data/raw/pep-b2-official-pages.json",
        "appendix_page_range": [113, 120],
        "extra_lemmas": [],
        "strip_paren_prefix": None,
        "sign_up_normalize": False,
        "lemma_variants_aliases": {},
        # Book 2 internet-source spellings mapped to the official appendix
        # spelling so official entries are matched instead of reported as
        # unmatched legacy extras.
        "canonicalize_aliases": {
            "bagpipes (pl.)": "bagpipes",
            "keep balance": "keep a balance",
            "keep（……）in mind": "keep (...) in mind",
            "remind sb. of sb./sth.": "remind sb of sb/sth",
        },
        "bce_alias": False,
    },
    "pep-2019-b3": {
        "book_selector": "必修第三册",
        "title": "普通高中教科书 英语 必修第三册",
        "textbook_scope": "PEP 2019 ordinary senior high school English, compulsory book 3 (Units 1-5)",
        "unit_order": ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"],
        "report_prefix": "pep-b3",
        "official_source_id": "source-pep-2019-b3-smartedu-textbook",
        "official_source_url": "https://basic.smartedu.cn/tchMaterial/detail?contentType=assets_document&contentId=bf54b36f-4c75-4c91-8b9c-53ce15e4f903&catalogType=tchMaterial&subCatalog=tchMaterial",
        "official_asset_url": "https://r1-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/bf54b36f-4c75-4c91-8b9c-53ce15e4f903.pkg/%E6%99%AE%E9%80%9A%E9%AB%98%E4%B8%AD%E6%95%99%E7%A7%91%E4%B9%A6%20%E8%8B%B1%E8%AF%AD%20%E5%BF%85%E4%BF%AE%20%E7%AC%AC%E4%B8%89%E5%86%8C_1756191752621.pdf",
        "snapshot": "data/raw/pep-b3-official-pages.json",
        "appendix_page_range": [115, 123],
        "extra_lemmas": ["dress (sb) up", "to ... extent"],
        "strip_paren_prefix": None,
        "sign_up_normalize": False,
        "lemma_variants_aliases": {},
        "canonicalize_aliases": {
            "（at）first hand": "(at) first hand",
            "a great deal（of）": "a great deal (of)",
            "so as to（do sth）": "so as to (do sth)",
            "range from…to…": "range from ... to ...",
            "in a…manner": "in a ... manner",
            "Thanksgiving（day）": "Thanksgiving",
            "tend to to sth": "tend to do sth",
            "Sputnik “": "Sputnik",
            "cm abbr.（centimetre or centimeter）": "cm",
            "GPS abbr. global positioning system": "GPS",
        },
        "bce_alias": False,
    },
    "pep-2019-x1": {
        "book_selector": "选必修第一册",
        "title": "普通高中教科书 英语 选择性必修第一册",
        "textbook_scope": "PEP 2019 ordinary senior high school English, selective compulsory book 1 (Units 1-5)",
        "unit_order": ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"],
        "report_prefix": "pep-x1",
        "official_source_id": "source-pep-2019-x1-smartedu-textbook",
        "official_source_url": "https://basic.smartedu.cn/tchMaterial/detail?contentType=assets_document&contentId=ec1adf40-7bf0-48a4-9902-89162f59277d&catalogType=tchMaterial&subCatalog=tchMaterial",
        "official_asset_url": "https://r1-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/ec1adf40-7bf0-48a4-9902-89162f59277d.pkg/%E6%99%AE%E9%80%9A%E9%AB%98%E4%B8%AD%E6%95%99%E7%A7%91%E4%B9%A6%20%E8%8B%B1%E8%AF%AD%20%E9%80%89%E6%8B%A9%E6%80%A7%E5%BF%85%E4%BF%AE%20%E7%AC%AC%E4%B8%80%E5%86%8C_1756191751842.pdf",
        "snapshot": "data/raw/pep-x1-official-pages.json",
        # Pages 119-125 are the pure A-Z vocabulary index; pages 113-118 are
        # the per-unit word lists without unit markers, so only the A-Z pages
        # are parsed (matching the b3 approach).
        "appendix_page_range": [119, 125],
        # Words present in the official A-Z appendix but omitted entirely from
        # the internet-collected source (no typo form to alias).
        "extra_lemmas": ["batch", "brilliant", "inference", "melt"],
        "strip_paren_prefix": None,
        "sign_up_normalize": False,
        "lemma_variants_aliases": {},
        # x1 source-JSON typos/annotations mapped to the official appendix
        # spelling so extract_official matches instead of reporting them as
        # unmatched legacy extras.  Keys are the exact imported lemma strings
        # (record["english"].strip()); the appendix text is cleaned in
        # enrich_pep_official.source_rows() to strip running heads and glued
        # letter-section markers ("Aabnormal", "Hhence").
        "canonicalize_aliases": {
            "analyse (NAmE -ze]": "analyse",
            "analyse (NAmE -ze)": "analyse",
            "aquarium ( pl. aquariums or aquaria /-ria/ )": "aquarium",
            "artificial intelligence [AI]": "artificial intelligence (AI)",
            "bacterium ( pl. -ria/-ria/)": "bacterium",
            "bend /bend/ ( bent, bent)": "bend",
            "botanical adi.": "botanical",
            "commit oneself to do": "commit oneself to (sth/doing sth/do sth)",
            "crisis ( pl. crises   )": "crisis",
            "fertiliser ( NAmE -izer )": "fertiliser",
            "flee ( fled, fled )": "flee",
            "flow /": "flow",
            "genius ( pl. geniuses)": "genius",
            "innovation /": "innovation",
            "inquire   (= enquire)": "inquire",
            "iower": "lower",
            "keep in touch (with...) ( .....": "keep in touch (with ...)",
            "LED abbr( light- emitting diode )": "LED",
            "librarian   nI.": "librarian",
            "moustache [especially US mustache]": "moustache (especially US mustache)",
            "overcome ( overcame, overcome)": "overcome",
            "SARS   abbr.": "SARS",
            "swing ( swung, swung)": "swing",
            "the Arctic /'a:ktrk/ Circle": "the Arctic Circle",
            "tive off": "live off",
            "urban  /": "urban",
        },
        "bce_alias": False,
    },
    "pep-2019-x2": {
        "book_selector": "选必修第二册",
        "title": "普通高中教科书 英语 选择性必修第二册",
        "textbook_scope": "PEP 2019 ordinary senior high school English, selective compulsory book 2 (Units 1-5)",
        "unit_order": ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"],
        "report_prefix": "pep-x2",
        "official_source_id": "source-pep-2019-x2-smartedu-textbook",
        "official_source_url": "https://basic.smartedu.cn/tchMaterial/detail?contentType=assets_document&contentId=0d537335-d02c-4774-85e2-7554c86fea7e&catalogType=tchMaterial&subCatalog=tchMaterial",
        "official_asset_url": "https://r2-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/0d537335-d02c-4774-85e2-7554c86fea7e.pkg/%E6%99%AE%E9%80%9A%E9%AB%98%E4%B8%AD%E6%95%99%E7%A7%91%E4%B9%A6%20%E8%8B%B1%E8%AF%AD%20%E9%80%89%E6%8B%A9%E6%80%A7%E5%BF%85%E4%BF%AE%20%E7%AC%AC%E4%BA%8C%E5%86%8C_1756191753453.pdf",
        "snapshot": "data/raw/pep-x2-official-pages.json",
        # Pages 122-128 are the pure A-Z vocabulary index; pages 118-121 are
        # the per-unit word lists without unit markers, so only the A-Z pages
        # are parsed (matching the x1/b3 approach). Page 129 is the
        # Irregular Verbs table.
        "appendix_page_range": [122, 128],
        # Entries present in the official A-Z appendix but omitted from the
        # internet-collected source.  Mostly proper nouns (marked △ in the
        # textbook) and phrases that the source JSON does not carry; the
        # enrich step pulls their IPA/pos/definition straight from the
        # appendix page.  Appendix spellings only.
        "extra_lemmas": [
            "a bunch of", "advisor", "Aisha", "attend to", "Butchart Gardens",
            "Cambridge", "chilli", "consist of", "CPR", "Edmonton",
            "electric shock", "Fred Hoyle", "freezing cold", "Halifax",
            "Heimlich manoeuvre", "Jasper", "Jean", "Jean-Philippe", "Kazak",
            "Lake Huron", "Lake Louise", "Montreal", "motivate",
            "mouth-to-mouth rescue breathing", "Niagara Falls",
            "non-Newtonian fluid", "Nova Scotia", "Ontario", "outcome",
            "participation", "proceed to sth", "Quebec City", "Queen Victoria",
            "regardless", "Rome", "slice ... off", "St Andrews",
            "Stephen Hawking", "St Lawrence River", "surroundings", "Taylor",
            "the Belt and Road Initiative", "the Jet Propulsion Laboratory",
            "Toronto", "Vancouver", "ward", "Winnipeg",
        ],
        "strip_paren_prefix": None,
        "sign_up_normalize": False,
        "lemma_variants_aliases": {},
        # x2 source-JSON spellings mapped to the official appendix spelling so
        # extract_official matches instead of reporting them as unmatched
        # legacy extras.  Keys are the exact imported lemma strings.
        "canonicalize_aliases": {
            "come down": "come down with",
            "dinner": "diner",
            "electric shock victim": "victim",
            "bean curd=tofu": "bean curd",
            "junk food=junk": "junk food",
            "take one’s breath away": "take sb’s breath away",
        },
        "bce_alias": False,
    },
    "pep-2019-x3": {
        "book_selector": "选必修第三册",
        "title": "普通高中教科书 英语 选择性必修第三册",
        "textbook_scope": "PEP 2019 ordinary senior high school English, selective compulsory book 3 (Units 1-5)",
        "unit_order": ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"],
        "report_prefix": "pep-x3",
        "official_source_id": "source-pep-2019-x3-smartedu-textbook",
        "official_source_url": "https://basic.smartedu.cn/tchMaterial/detail?contentType=assets_document&contentId=671e59b0-608f-49c6-8f23-e076decf27e2&catalogType=tchMaterial&subCatalog=tchMaterial",
        "official_asset_url": "https://r1-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/671e59b0-608f-49c6-8f23-e076decf27e2.pkg/%E6%99%AE%E9%80%9A%E9%AB%98%E4%B8%AD%E6%95%99%E7%A7%91%E4%B9%A6%20%E8%8B%B1%E8%AF%AD%20%E9%80%89%E6%8B%A9%E6%80%A7%E5%BF%85%E4%BF%AE%20%E7%AC%AC%E4%B8%89%E5%86%8C_1756191754199.pdf",
        "snapshot": "data/raw/pep-x3-official-pages.json",
        "appendix_page_range": [119, 125],
        # Entries in the official A-Z appendix that were either rejected at
        # import (source record carried no POS, e.g. assign/qualified) or
        # omitted entirely from the internet-collected source (delete, nursery,
        # nursery rhyme, sympathy).  The enrich step pulls their IPA/pos/
        # definition straight from the appendix page.
        "extra_lemmas": [
            "assign", "delete", "nursery", "nursery rhyme", "qualified", "sympathy",
        ],
        "strip_paren_prefix": None,
        "sign_up_normalize": False,
        "lemma_variants_aliases": {},
        # x3 source-JSON spellings/typos mapped to the official appendix
        # spelling so extract_official matches instead of reporting them as
        # unmatched legacy extras.  Keys are the exact imported lemma strings.
        "canonicalize_aliases": {
            "be made up of....": "be made up of",
            "bring .. to life": "bring ... to life",
            "dozen (-)": "dozen",
            "Ernest Shacklton": "Ernest Shackleton",
            "People's Liberation Army (PLA]": "People's Liberation Army (PLA)",
            "shelf ( pl. shelves  )": "shelf",
            "sink (sank  or sunk , sunk)": "sink",
            "sow ( sowed, sown sowed )": "sow",
            "stress out": "stressed out",
            "submit  L&": "submit",
            "undergo ( underwent, undergone )": "undergo",
            "vigour  (NAmE vigor)": "vigour",
            "water lily m.": "water lily",
        },
        "bce_alias": False,
    },
    "pep-2019-x4": {
        "book_selector": "选必修第四册",
        "title": "普通高中教科书 英语 选择性必修第四册",
        "textbook_scope": "PEP 2019 ordinary senior high school English, selective compulsory book 4 (Units 1-5)",
        "unit_order": ["Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"],
        "report_prefix": "pep-x4",
        "official_source_id": "source-pep-2019-x4-smartedu-textbook",
        "official_source_url": "https://basic.smartedu.cn/tchMaterial/detail?contentType=assets_document&contentId=5f0829b2-fc05-479b-a51e-47f871598eba&catalogType=tchMaterial&subCatalog=tchMaterial",
        "official_asset_url": "https://r1-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/5f0829b2-fc05-479b-a51e-47f871598eba.pkg/%E6%99%AE%E9%80%9A%E9%AB%98%E4%B8%AD%E6%95%99%E7%A7%91%E4%B9%A6%20%E8%8B%B1%E8%AF%AD%20%E9%80%89%E6%8B%A9%E6%80%A7%E5%BF%85%E4%BF%AE%20%E7%AC%AC%E5%9B%9B%E5%86%8C_1756191754953.pdf",
        "snapshot": "data/raw/pep-x4-official-pages.json",
        "appendix_page_range": [118, 123],
        # Entries in the official A-Z appendix that are omitted entirely from
        # the internet-collected source (a proper noun and two phrases).
        "extra_lemmas": ["James Cook", "on a ... basis", "superior to"],
        "strip_paren_prefix": None,
        "sign_up_normalize": False,
        "lemma_variants_aliases": {},
        # x4 source-JSON spellings/typos mapped to the official appendix
        # spelling so extract_official matches instead of reporting them as
        # unmatched legacy extras.  Keys are the exact imported lemma strings.
        # (Note: "Larry Delmont" is a source typo of appendix "Larry Belmont".)
        "canonicalize_aliases": {
            "( real ) estate agent": "estate agent",
            "backwards (NAmE backward]": "backwards",
            "behold ( beheld, beheld)": "behold",
            "Braille (also braille]": "Braille (also braille)",
            "conflict with ....": "conflict with",
            "coverage /'kvard3/": "coverage",
            "criterion ( pl. criteria /-ri/ )": "criterion",
            "CV (BrE)": "CV",
            "disk": "disk (disc)",
            "dive ( dived/dove, dived )": "dive",
            "Larry Delmont": "Larry Belmont",
            "rigid /'rd3yd/": "rigid",
            "science fiction (informal sci-fi]": "science fiction",
            "sew ( sewed, sewn/sewed )": "sew",
            "take for granted": "take (...) for granted",
            "withdraw ( withdrew, withdrawn)": "withdraw",
        },
        "bce_alias": False,
    },
}


def get_book_config(textbook_id: str) -> dict[str, Any]:
    """Return the config dict for a textbook id, defaulting to Book 1."""
    if textbook_id not in PEP_BOOKS:
        raise ValueError(
            f"unknown textbook_id {textbook_id!r}; expected one of {sorted(PEP_BOOKS)}"
        )
    return PEP_BOOKS[textbook_id]


def book_selector(textbook_id: str) -> str:
    return get_book_config(textbook_id)["book_selector"]


def unit_order(textbook_id: str) -> list[str]:
    return list(get_book_config(textbook_id)["unit_order"])


def report_prefix(textbook_id: str) -> str:
    return get_book_config(textbook_id)["report_prefix"]


def official_source_id(textbook_id: str) -> str:
    return get_book_config(textbook_id)["official_source_id"]


def official_source_url(textbook_id: str) -> str:
    return get_book_config(textbook_id)["official_source_url"]


def official_asset_url(textbook_id: str) -> str:
    return get_book_config(textbook_id)["official_asset_url"]


def snapshot_path(textbook_id: str) -> str:
    return get_book_config(textbook_id)["snapshot"]


def appendix_page_range(textbook_id: str) -> list[int]:
    return list(get_book_config(textbook_id)["appendix_page_range"])


def extra_lemmas(textbook_id: str) -> list[str]:
    return list(get_book_config(textbook_id)["extra_lemmas"])


def strip_paren_prefix(textbook_id: str) -> str | None:
    return get_book_config(textbook_id)["strip_paren_prefix"]


def sign_up_normalize(textbook_id: str) -> bool:
    return bool(get_book_config(textbook_id)["sign_up_normalize"])


def lemma_variants_aliases(textbook_id: str) -> dict[str, list[str]]:
    return dict(get_book_config(textbook_id)["lemma_variants_aliases"])


def canonicalize_aliases(textbook_id: str) -> dict[str, str]:
    return dict(get_book_config(textbook_id)["canonicalize_aliases"])


def bce_alias(textbook_id: str) -> bool:
    return bool(get_book_config(textbook_id)["bce_alias"])


# Historical default, kept for the default CLI behavior and existing tests.
DEFAULT_TEXTBOOK_ID: Literal["pep-2019-b1"] = "pep-2019-b1"
