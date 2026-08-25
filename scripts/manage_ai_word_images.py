#!/usr/bin/env python3
"""管理 AI 单词助记图（frontend/public/images/ai-words/）。

子命令：
  plan    扫描词库与已生成图片，生成/刷新 data/ai-word-image-plan.json（断点续跑清单）
  rename  将 ImageGen 落盘的原始文件（如 addict__对__入迷的人__Vivid_...png）重命名为
          <wordId>.png 并在计划中标记 done；未匹配的文件保持原名并打印告警
  status  打印生成进度统计

约定：
- 同一单词在多个单元/册出现时共用一张图：图片以首个出现的 wordId 命名，
  服务端通过 sharedWordImageKey（去掉教材/单元前缀）做二级查找命中共享图。
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
VOCABULARY_DB = WORKSPACE_ROOT / 'db' / 'pep_senior_high_english.sqlite'
IMAGE_DIR = WORKSPACE_ROOT / 'frontend' / 'public' / 'images' / 'ai-words'
PLAN_PATH = WORKSPACE_ROOT / 'data' / 'ai-word-image-plan.json'

DEFAULT_TEXTBOOKS = ('pep-2019-b1', 'pep-2019-b2', 'pep-2019-b3')
IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp'}
WORD_UNIT_PREFIX_PATTERN = re.compile(r'^pep-[a-z0-9]+-[a-z0-9]+-(?:unit-\d+|welcome|wordlist)-')

UNIT_SORT_KEY = re.compile(r'^(?:welcome|unit-(\d+))$')


def unit_order(unit_id: str) -> tuple[int, int]:
    """welcome 排最前，unit-1..N 按序。"""
    suffix = unit_id.rsplit('-', 1)[-1]
    if suffix == 'welcome':
        return (0, 0)
    match = UNIT_SORT_KEY.match(suffix)
    if match and match.group(1):
        return (1, int(match.group(1)))
    return (2, 0)


def load_plan() -> dict:
    if PLAN_PATH.exists():
        try:
            return json.loads(PLAN_PATH.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            pass
    return {'items': []}


def save_plan(plan: dict) -> None:
    PLAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    PLAN_PATH.write_text(
        json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf-8'
    )


def list_image_files(directory: Path | None = None) -> list[Path]:
    target = directory or IMAGE_DIR
    if not target.exists():
        return []
    return sorted(
        p for p in target.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )


def build_plan(textbooks: list[str]) -> dict:
    connection = sqlite3.connect(f'file:{VOCABULARY_DB}?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    try:
        rows = connection.execute(
            """
            SELECT we.id, we.lemma, we.unit_id, we.textbook_id, we.display_order,
                   (SELECT GROUP_CONCAT(DISTINCT s.definition_zh)
                      FROM word_senses s WHERE s.entry_id = we.id) AS meanings
            FROM word_entries we
            WHERE we.data_status != 'rejected'
              AND we.textbook_id IN (%s)
            ORDER BY we.textbook_id, we.unit_id, we.display_order
            """
            % ','.join('?' * len(textbooks)),
            textbooks,
        ).fetchall()
    finally:
        connection.close()

    existing_shared_keys: dict[str, str] = {}
    for path in list_image_files():
        stem = path.stem
        shared = WORD_UNIT_PREFIX_PATTERN.sub('', stem)
        existing_shared_keys.setdefault(shared, stem)

    old_items = {item['slug']: item for item in load_plan().get('items', [])}
    items: list[dict] = []
    seen_slugs: set[str] = set()
    for row in rows:
        slug = WORD_UNIT_PREFIX_PATTERN.sub('', row['id'])
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        meaning = (row['meanings'] or '').split(',')[0] or ''
        meaning = meaning[:30]
        previous = old_items.get(slug, {})
        done = previous.get('done', False) or slug in existing_shared_keys
        items.append(
            {
                'slug': slug,
                'wordId': row['id'],
                'lemma': row['lemma'],
                'meaning': meaning,
                'textbookId': row['textbook_id'],
                'unitId': row['unit_id'],
                'done': done,
            }
        )

    plan = {
        'scope': textbooks,
        'totalSlugs': len(items),
        'items': items,
    }
    save_plan(plan)
    return plan


def rename_raw_files(dry_run: bool = False) -> None:
    plan = load_plan()
    items_by_slug = {item['slug']: item for item in plan.get('items', [])}
    pending_by_slug = {s: i for s, i in items_by_slug.items() if not i.get('done')}

    renamed = 0
    unmatched: list[str] = []
    raw_dirs = [IMAGE_DIR]
    generated_dir = WORKSPACE_ROOT / 'generated-images'
    if generated_dir.is_dir():
        raw_dirs.append(generated_dir)
    raw_paths = [p for d in raw_dirs for p in list_image_files(d)]
    for path in raw_paths:
        if path.name.startswith('pep-'):
            continue  # 已命名
        prefix = path.name.split('__', 1)[0]
        slug = prefix.lower().replace('_', '-')
        item = pending_by_slug.get(slug)
        if item is None:
            # 截断兜底：取能作为前缀的最长 slug
            candidates = [s for s in pending_by_slug if slug.startswith(s)]
            if candidates:
                best = max(candidates, key=len)
                item = pending_by_slug[best]
        if item is None:
            # 反向兜底：词条 id 带重复后缀（如 quit-quit-quit）
            candidates = [s for s in pending_by_slug if s.startswith(slug)]
            if candidates:
                # 优先 lemma 恰好等于 slug 的候选（sweep → sweep，而非 sweep-away）
                exact = [
                    s
                    for s in candidates
                    if pending_by_slug[s]['lemma'].lower().replace(' ', '-')
                    == slug
                ]
                best = min(exact or candidates, key=len)
                item = pending_by_slug[best]
        if item is None:
            unmatched.append(path.name)
            continue
        target = IMAGE_DIR / f"{item['wordId']}{path.suffix.lower()}"
        if target.exists():
            unmatched.append(f'{path.name} (target exists: {target.name})')
            continue
        if not dry_run:
            path.rename(target)
        item['done'] = True
        renamed += 1
        print(f'renamed {path.name} -> {target.name}')

    if not dry_run:
        save_plan(plan)
    print(f'\nrenamed: {renamed}, unmatched: {len(unmatched)}')
    for name in unmatched:
        print(f'  UNMATCHED: {name}')


def print_status() -> None:
    plan = load_plan()
    items = plan.get('items', [])
    done = sum(1 for item in items if item.get('done'))
    pending = [item for item in items if not item.get('done')]
    print(f'plan total: {len(items)}, done: {done}, pending: {len(pending)}')
    files = list_image_files()
    print(f'image files on disk: {len(files)}')
    print('\npending (first 40):')
    for item in pending[:40]:
        print(f"  {item['slug']} | {item['lemma']} | {item['meaning']}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'command', choices=['plan', 'rename', 'status'], help='要执行的子命令'
    )
    parser.add_argument(
        '--textbooks',
        default=','.join(DEFAULT_TEXTBOOKS),
        help='plan 范围，逗号分隔的 textbook id（默认高中必修三册）',
    )
    parser.add_argument('--dry-run', action='store_true', help='rename 只预览不落盘')
    args = parser.parse_args()

    if args.command == 'plan':
        textbooks = [t.strip() for t in args.textbooks.split(',') if t.strip()]
        plan = build_plan(textbooks)
        done = sum(1 for item in plan['items'] if item['done'])
        print(
            f"plan total: {plan['totalSlugs']}, done: {done}, "
            f"pending: {plan['totalSlugs'] - done}"
        )
    elif args.command == 'rename':
        rename_raw_files(dry_run=args.dry_run)
    else:
        print_status()
    return 0


if __name__ == '__main__':
    sys.exit(main())
