#!/usr/bin/env python3
"""Per-book configuration for the PEP primary school vocabulary pipeline.

The primary school series is 人教版小学英语（PEP，三年级起点）: grades 3-6,
one 上/下 book per grade, eight books in total.  The internet-collected source
is the Youdao-format word books mirrored in the kajweb/dict repository
(``data/raw/pep-primary-wordbooks/PEPXiaoXue*.json``); each JSONL record
carries Youdao phonetics, a Chinese definition, synonyms with POS, and an
optional memory method.

Unlike the senior high books, the source carries NO per-unit breakdown, so
every primary textbook gets a single unit (``wordlist`` / 全册单词) and the
importer assigns ``display_order`` alphabetically within the book, matching
the display-order invariant enforced by ``check_pep_database.py``.

All imported rows stay ``pending``: the upstream list is internet-collected
and must be checked against the printed textbook before any review upgrade.
"""

from __future__ import annotations

from typing import Any

DATABASE_PATH = "db/pep_senior_high_english.sqlite"
SOURCE_ID = "source-kajweb-dict-pep-primary"
WORDBOOK_DIRECTORY = "data/raw/pep-primary-wordbooks"
UNIT_CODE = "wordlist"
UNIT_TITLE = "全册单词"

# textbook_id -> book config.  ``wordbook`` is the JSONL file inside
# WORDBOOK_DIRECTORY; ``upstream_url`` points at the original zip inside the
# kajweb/dict repository (recorded in SOURCE-MANIFEST.json for provenance).
PEP_PRIMARY_BOOKS: dict[str, dict[str, Any]] = {
    "pep-primary-3a": {
        "wordbook": "PEPXiaoXue3_1.json",
        "grade": 3,
        "semester": "上",
        "label": "三年级上",
        "title": "人教版小学英语（PEP）三年级上册",
        "textbook_scope": "PEP primary school English (three-year start), grade 3 semester 1",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1521164661774_PEPXiaoXue3_1.zip",
    },
    "pep-primary-3b": {
        "wordbook": "PEPXiaoXue3_2.json",
        "grade": 3,
        "semester": "下",
        "label": "三年级下",
        "title": "人教版小学英语（PEP）三年级下册",
        "textbook_scope": "PEP primary school English (three-year start), grade 3 semester 2",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1521164656604_PEPXiaoXue3_2.zip",
    },
    "pep-primary-4a": {
        "wordbook": "PEPXiaoXue4_1.json",
        "grade": 4,
        "semester": "上",
        "label": "四年级上",
        "title": "人教版小学英语（PEP）四年级上册",
        "textbook_scope": "PEP primary school English (three-year start), grade 4 semester 1",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1521164677447_PEPXiaoXue4_1.zip",
    },
    "pep-primary-4b": {
        "wordbook": "PEPXiaoXue4_2.json",
        "grade": 4,
        "semester": "下",
        "label": "四年级下",
        "title": "人教版小学英语（PEP）四年级下册",
        "textbook_scope": "PEP primary school English (three-year start), grade 4 semester 2",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1521164663086_PEPXiaoXue4_2.zip",
    },
    "pep-primary-5a": {
        "wordbook": "PEPXiaoXue5_1.json",
        "grade": 5,
        "semester": "上",
        "label": "五年级上",
        "title": "人教版小学英语（PEP）五年级上册",
        "textbook_scope": "PEP primary school English (three-year start), grade 5 semester 1",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1530101080610_PEPXiaoXue5_1.zip",
    },
    "pep-primary-5b": {
        "wordbook": "PEPXiaoXue5_2.json",
        "grade": 5,
        "semester": "下",
        "label": "五年级下",
        "title": "人教版小学英语（PEP）五年级下册",
        "textbook_scope": "PEP primary school English (three-year start), grade 5 semester 2",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1530101073491_PEPXiaoXue5_2.zip",
    },
    "pep-primary-6a": {
        "wordbook": "PEPXiaoXue6_1.json",
        "grade": 6,
        "semester": "上",
        "label": "六年级上",
        "title": "人教版小学英语（PEP）六年级上册",
        "textbook_scope": "PEP primary school English (three-year start), grade 6 semester 1",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1530101075331_PEPXiaoXue6_1.zip",
    },
    "pep-primary-6b": {
        "wordbook": "PEPXiaoXue6_2.json",
        "grade": 6,
        "semester": "下",
        "label": "六年级下",
        "title": "人教版小学英语（PEP）六年级下册",
        "textbook_scope": "PEP primary school English (three-year start), grade 6 semester 2",
        "upstream_url": "https://raw.githubusercontent.com/kajweb/dict/master/book/1521164632445_PEPXiaoXue6_2.zip",
    },
}

PEP_PRIMARY_ORDER = list(PEP_PRIMARY_BOOKS)


def get_primary_book_config(textbook_id: str) -> dict[str, Any]:
    if textbook_id not in PEP_PRIMARY_BOOKS:
        raise ValueError(
            f"unknown primary textbook_id {textbook_id!r}; expected one of {PEP_PRIMARY_ORDER}"
        )
    return PEP_PRIMARY_BOOKS[textbook_id]


def primary_unit_order(textbook_id: str) -> list[str]:
    get_primary_book_config(textbook_id)
    return [UNIT_TITLE]
