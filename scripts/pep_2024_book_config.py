#!/usr/bin/env python3
"""Per-book configuration for the PEP 2024 (2022 curriculum standard) primary vocabulary pipeline.

The 2024 revision of 人教版小学英语（PEP，三年级起点）rolls out from autumn
2024 (grade 3 semester 1).  As of autumn 2026 the six books 三年级上册 through
六年级上册 are in use; 五年级下册 and 六年级下册 will not be published until
spring 2027 and are therefore NOT part of this pipeline yet.

Unlike the legacy kajweb word books, the 2024 revision has NO machine-readable
word book.  The word lists were collected from public teaching-resource pages
(21世纪教育网, see SOURCE-MANIFEST.json) and hand-transcribed into JSONL files
under ``data/raw/pep-2024-wordbooks/`` with per-unit breakdown
(``headWord`` / ``unit`` / ``glossZh``).  Every book keeps its real six units.

All imported rows stay ``pending``: the transcription sources are
internet-collected study aids, not publisher-issued digital word lists.
"""

from __future__ import annotations

from typing import Any

DATABASE_PATH = "db/pep_senior_high_english.sqlite"
SOURCE_ID = "source-21cnjy-pep-2024"
WORDBOOK_DIRECTORY = "data/raw/pep-2024-wordbooks"

# textbook_id -> book config.  ``units`` maps the unit number (1-6) to the
# unit title used in the textbook (English theme + Chinese gloss).
# ``upstream_url`` records the 21世纪教育网 resource page the word list was
# transcribed from.
PEP_2024_BOOKS: dict[str, dict[str, Any]] = {
    "pep-2024-3a": {
        "wordbook": "pep-2024-3a.json",
        "grade": 3,
        "semester": "上",
        "label": "三年级上",
        "title": "人教版小学英语（PEP）三年级上册（2024）",
        "textbook_scope": "PEP primary school English (three-year start, 2022 curriculum standard revision), grade 3 semester 1",
        "upstream_url": "https://zy.21cnjy.com/26168697",
        "units": {
            1: "Unit 1 Making Friends",
            2: "Unit 2 Different Families",
            3: "Unit 3 Amazing Animals",
            4: "Unit 4 Plants Around Us",
            5: "Unit 5 The Colourful World",
            6: "Unit 6 Useful Numbers",
        },
    },
    "pep-2024-3b": {
        "wordbook": "pep-2024-3b.json",
        "grade": 3,
        "semester": "下",
        "label": "三年级下",
        "title": "人教版小学英语（PEP）三年级下册（2024）",
        "textbook_scope": "PEP primary school English (three-year start, 2022 curriculum standard revision), grade 3 semester 2",
        "upstream_url": "https://zy.21cnjy.com/21747119",
        "units": {
            1: "Unit 1 Meeting new people",
            2: "Unit 2 Expressing yourself",
            3: "Unit 3 Learning better",
            4: "Unit 4 Healthy food",
            5: "Unit 5 Old toys",
            6: "Unit 6 Numbers in life",
        },
    },
    "pep-2024-4a": {
        "wordbook": "pep-2024-4a.json",
        "grade": 4,
        "semester": "上",
        "label": "四年级上",
        "title": "人教版小学英语（PEP）四年级上册（2024）",
        "textbook_scope": "PEP primary school English (three-year start, 2022 curriculum standard revision), grade 4 semester 1",
        "upstream_url": "https://zy.21cnjy.com/26168697",
        "units": {
            1: "Unit 1 Helping at Home",
            2: "Unit 2 My Friends",
            3: "Unit 3 Places We Live In",
            4: "Unit 4 Helping in the Community",
            5: "Unit 5 The Weather and Us",
            6: "Unit 6 Changing for the Seasons",
        },
    },
    "pep-2024-4b": {
        "wordbook": "pep-2024-4b.json",
        "grade": 4,
        "semester": "下",
        "label": "四年级下",
        "title": "人教版小学英语（PEP）四年级下册（2024）",
        "textbook_scope": "PEP primary school English (three-year start, 2022 curriculum standard revision), grade 4 semester 2",
        "upstream_url": "https://zy.21cnjy.com/25223195",
        "units": {
            1: "Unit 1 Class rules",
            2: "Unit 2 Family rules",
            3: "Unit 3 Time for school",
            4: "Unit 4 Going shopping",
            5: "Unit 5 Farms and us",
            6: "Unit 6 On the farm",
        },
    },
    "pep-2024-5a": {
        "wordbook": "pep-2024-5a.json",
        "grade": 5,
        "semester": "上",
        "label": "五年级上",
        "title": "人教版小学英语（PEP）五年级上册（2024）",
        "textbook_scope": "PEP primary school English (three-year start, 2022 curriculum standard revision), grade 5 semester 1",
        "upstream_url": "https://zy.21cnjy.com/26168697",
        "units": {
            1: "Unit 1 Different Friends",
            2: "Unit 2 Feelings",
            3: "Unit 3 My Week",
            4: "Unit 4 Healthy Habits",
            5: "Unit 5 Food and Plants",
            6: "Unit 6 Nature and Weather",
        },
    },
    "pep-2024-6a": {
        "wordbook": "pep-2024-6a.json",
        "grade": 6,
        "semester": "上",
        "label": "六年级上",
        "title": "人教版小学英语（PEP）六年级上册（2024）",
        "textbook_scope": "PEP primary school English (three-year start, 2022 curriculum standard revision), grade 6 semester 1",
        "upstream_url": "https://zy.21cnjy.com/26146921",
        "units": {
            1: "Unit 1 Amazing places",
            2: "Unit 2 Getting together",
            3: "Unit 3 Healthy life",
            4: "Unit 4 Managing money well",
            5: "Unit 5 Exploring space",
            6: "Unit 6 Energy, nature and us",
        },
    },
}

PEP_2024_ORDER = list(PEP_2024_BOOKS)


def get_2024_book_config(textbook_id: str) -> dict[str, Any]:
    if textbook_id not in PEP_2024_BOOKS:
        raise ValueError(
            f"unknown 2024 textbook_id {textbook_id!r}; expected one of {PEP_2024_ORDER}"
        )
    return PEP_2024_BOOKS[textbook_id]


def unit_code(unit_number: int) -> str:
    return f"unit-{unit_number}"


def unit_id_for(textbook_id: str, unit_number: int) -> str:
    return f"{textbook_id}-{unit_code(unit_number)}"
