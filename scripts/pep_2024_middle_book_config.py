#!/usr/bin/env python3
"""Per-book configuration for the PEP 2024 revision (2022 curriculum standard) middle school vocabulary pipeline.

The 2024 revision of 人教版初中英语（PEP）rolls out from autumn 2024
(grade 7 semester 1).  As of autumn 2026 all six books 七年级上册 through
九年级上册 are in use; 九年级下册 is published for spring 2027.

Book IDs: pep-2024-7a, pep-2024-7b, pep-2024-8a, pep-2024-8b,
pep-2024-9a, pep-2024-9b.

The 2024 revision middle school textbooks have NO machine-readable word book.
Word lists are hand-transcribed from public teaching-resource pages on
21世纪教育网 (zy.21cnjy.com) into JSONL files under
``data/raw/pep-2024-middle-wordbooks/`` with per-unit breakdown
(``headWord`` / ``unit`` / ``glossZh``).

All imported rows stay ``pending``: the transcription sources are
internet-collected study aids, not publisher-issued digital word lists.
"""

from __future__ import annotations

from typing import Any

DATABASE_PATH = "db/pep_senior_high_english.sqlite"
SOURCE_ID = "source-21cnjy-pep-2024-middle"
WORDBOOK_DIRECTORY = "data/raw/pep-2024-middle-wordbooks"

PEP_2024_MIDDLE_BOOKS: dict[str, dict[str, Any]] = {
    "pep-2024-7a": {
        "wordbook": "pep-2024-7a.json",
        "grade": 7,
        "semester": "上",
        "label": "七年级上",
        "title": "人教版初中英语（PEP）七年级上册（2024）",
        "textbook_scope": "PEP middle school English (2022 curriculum standard revision), grade 7 semester 1",
        "upstream_url": "https://zy.21cnjy.com/21102405",
        "units": {
            1: "Starter Unit 1 Hello!",
            2: "Starter Unit 2 What's This?",
            3: "Starter Unit 3 What Colour Is It?",
            4: "Unit 1 You and Me",
            5: "Unit 2 We're Family",
            6: "Unit 3 My School",
            7: "Unit 4 My Favourite Subject",
            8: "Unit 5 Here and Now",
            9: "Unit 6 A Day in the Life",
            10: "Unit 7 Happy Birthday",
        },
    },
    "pep-2024-7b": {
        "wordbook": "pep-2024-7b.json",
        "grade": 7,
        "semester": "下",
        "label": "七年级下",
        "title": "人教版初中英语（PEP）七年级下册（2024）",
        "textbook_scope": "PEP middle school English (2022 curriculum standard revision), grade 7 semester 2",
        "upstream_url": "https://zy.21cnjy.com/26292629",
        "units": {
            1: "Unit 1 Animal Friends",
            2: "Unit 2 No Rules, No Order",
            3: "Unit 3 Keep Fit",
            4: "Unit 4 Eat Well",
            5: "Unit 5 Here and Now",
            6: "Unit 6 Rain or Shine",
            7: "Unit 7 A Day to Remember",
            8: "Unit 8 Once upon a Time",
        },
    },
    "pep-2024-8a": {
        "wordbook": "pep-2024-8a.json",
        "grade": 8,
        "semester": "上",
        "label": "八年级上",
        "title": "人教版初中英语（PEP）八年级上册（2024）",
        "textbook_scope": "PEP middle school English (2022 curriculum standard revision), grade 8 semester 1",
        "upstream_url": "https://zy.21cnjy.com/23325055",
        "units": {
            1: "Unit 1 Happy Holiday",
            2: "Unit 2 Home Sweet Home",
            3: "Unit 3 Same or Different?",
            4: "Unit 4 Amazing Plants and Animals",
            5: "Unit 5 What a Delicious Meal!",
            6: "Unit 6 Plan for Yourself",
            7: "Unit 7 When Tomorrow Comes",
            8: "Unit 8 Let's Communicate!",
        },
    },
    "pep-2024-8b": {
        "wordbook": "pep-2024-8b.json",
        "grade": 8,
        "semester": "下",
        "label": "八年级下",
        "title": "人教版初中英语（PEP）八年级下册（2024）",
        "textbook_scope": "PEP middle school English (2022 curriculum standard revision), grade 8 semester 2",
        "upstream_url": "https://zy.21cnjy.com/24351655",
        "units": {
            1: "Unit 1 Time to Relax",
            2: "Unit 2 Stay Healthy",
            3: "Unit 3 Growing Up",
            4: "Unit 4 The Wonders of Nature",
            5: "Unit 5 Nature's Temper",
            6: "Unit 6 Crossing Cultures",
            7: "Unit 7 A Good Read",
            8: "Unit 8 Making a Difference",
        },
    },
    "pep-2024-9a": {
        "wordbook": "pep-2024-9a.json",
        "grade": 9,
        "semester": "上",
        "label": "九年级上",
        "title": "人教版初中英语（PEP）九年级上册（2024）",
        "textbook_scope": "PEP middle school English (2022 curriculum standard revision), grade 9 semester 1",
        "upstream_url": "https://zy.21cnjy.com/25425560",
        "units": {
            1: "Unit 1 Connecting",
            2: "Unit 2 Inspiring People",
            3: "Unit 3 Learning to Learn",
            4: "Unit 4 Think Before You Act",
            5: "Unit 5 Look into the Past",
            6: "Unit 6 Culture and Art",
            7: "Unit 7 Films and Entertainment",
            8: "Unit 8 Reading for Pleasure",
        },
    },
    "pep-2024-9b": {
        "wordbook": "pep-2024-9b.json",
        "grade": 9,
        "semester": "下",
        "label": "九年级下",
        "title": "人教版初中英语（PEP）九年级下册（2024）",
        "textbook_scope": "PEP middle school English (2022 curriculum standard revision), grade 9 semester 2",
        "upstream_url": "https://zy.21cnjy.com/25743221",
        "units": {
            1: "Unit 1 Let's Celebrate!",
            2: "Unit 2 A Taste of Art",
            3: "Unit 3 Amazing Science",
            4: "Unit 4 Reduce, Reuse, Recycle",
            5: "Unit 5 Power of Ideas",
        },
    },
}

PEP_2024_MIDDLE_ORDER = list(PEP_2024_MIDDLE_BOOKS)


def get_middle_book_config(textbook_id: str) -> dict[str, Any]:
    if textbook_id not in PEP_2024_MIDDLE_BOOKS:
        raise ValueError(
            f"unknown middle school textbook_id {textbook_id!r}; "
            f"expected one of {PEP_2024_MIDDLE_ORDER}"
        )
    return PEP_2024_MIDDLE_BOOKS[textbook_id]
