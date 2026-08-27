#!/usr/bin/env python3
"""Generate JSONL wordbook for PEP 2024 9B (九年级下册).

Data sourced from https://zy.21cnjy.com/26355261
"(2024最新人教版)九下英语 全册背诵清单+默写清单"

5 units, 100 core words + key phrases.
"""
import json
from pathlib import Path

# (headWord, unit, glossZh, pos)
WORDS = [
    # Unit 1 Let's Celebrate!
    ("eve", 1, "前夕；前夜", "n."),
    ("tomb", 1, "坟墓；墓穴", "n."),
    ("sweep", 1, "扫；打扫", "v."),
    ("ancestor", 1, "祖先；祖宗", "n."),
    ("feast", 1, "盛宴；节日聚餐", "n."),
    ("harvest", 1, "丰收；收割", "n. & v."),
    ("decorate", 1, "装饰；装点", "v."),
    ("decoration", 1, "装饰品；装饰", "n."),
    ("flame", 1, "火焰；火苗", "n."),
    ("ceremony", 1, "仪式；典礼", "n."),
    ("tradition", 1, "传统；惯例", "n."),
    ("traditional", 1, "传统的", "adj."),
    ("gather", 1, "聚集；相聚", "v."),
    ("reunion", 1, "团聚；重逢", "n."),
    ("bless", 1, "祝福；保佑", "v."),
    ("blessing", 1, "祝福；福气", "n."),
    ("lunar", 1, "农历的；月亮的", "adj."),
    ("solar", 1, "阳历的；太阳的", "adj."),
    ("custom", 1, "习俗；风俗", "n."),
    ("occasion", 1, "时刻；节庆场合", "n."),
    # Unit 2 A Taste of Art
    ("art", 2, "艺术；美术", "n."),
    ("artistic", 2, "艺术的；有艺术天赋的", "adj."),
    ("paint", 2, "绘画；涂色；颜料", "v. & n."),
    ("painting", 2, "绘画；画作", "n."),
    ("painter", 2, "画家；油漆工", "n."),
    ("sculpture", 2, "雕塑；雕刻品", "n."),
    ("sculpt", 2, "雕刻", "v."),
    ("craft", 2, "手艺；工艺", "n."),
    ("creative", 2, "有创造力的", "adj."),
    ("creativity", 2, "创造力；创意", "n."),
    ("classic", 2, "经典的；古典的；经典作品", "adj. & n."),
    ("elegant", 2, "优雅的；精美的", "adj."),
    ("vivid", 2, "生动的；鲜艳的", "adj."),
    ("unique", 2, "独特的；独一无二的", "adj."),
    ("style", 2, "风格；样式", "n."),
    ("master", 2, "大师；能手；精通", "n. & v."),
    ("appreciate", 2, "欣赏；感激", "v."),
    ("appreciation", 2, "欣赏；鉴赏", "n."),
    ("exhibit", 2, "展览；展示；展品", "v. & n."),
    ("exhibition", 2, "展览会；展览", "n."),
    # Unit 3 Amazing Science
    ("science", 3, "科学", "n."),
    ("scientific", 3, "科学的", "adj."),
    ("scientist", 3, "科学家", "n."),
    ("invent", 3, "发明；创造", "v."),
    ("invention", 3, "发明物；发明", "n."),
    ("inventor", 3, "发明家", "n."),
    ("explore", 3, "探索；探究", "v."),
    ("exploration", 3, "探索；勘测", "n."),
    ("discover", 3, "发现；发觉", "v."),
    ("discovery", 3, "发现；新发现", "n."),
    ("advance", 3, "进步；推进", "v. & n."),
    ("advanced", 3, "先进的；高级的", "adj."),
    ("technology", 3, "科技；技术", "n."),
    ("technological", 3, "科技的", "adj."),
    ("smart", 3, "智能的；聪明的", "adj."),
    ("intelligent", 3, "智慧的；智能的", "adj."),
    ("experiment", 3, "实验；做实验", "n. & v."),
    ("research", 3, "研究；调研", "n. & v."),
    ("theory", 3, "理论；学说", "n."),
    ("breakthrough", 3, "突破；重大进展", "n."),
    # Unit 4 Reduce, Reuse, Recycle
    ("reduce", 4, "减少；降低", "v."),
    ("reuse", 4, "重复使用；再利用", "v."),
    ("recycle", 4, "回收利用；循环使用", "v."),
    ("recyclable", 4, "可回收的", "adj."),
    ("waste", 4, "浪费；废弃物", "v. & n."),
    ("wasteful", 4, "浪费的", "adj."),
    ("pollute", 4, "污染", "v."),
    ("pollution", 4, "污染；污染物", "n."),
    ("protect", 4, "保护", "v."),
    ("protection", 4, "保护；防护", "n."),
    ("environment", 4, "环境", "n."),
    ("environmental", 4, "环境的", "adj."),
    ("resource", 4, "资源；物力", "n."),
    ("conserve", 4, "节约；保护", "v."),
    ("conservation", 4, "节约；保育", "n."),
    ("sustainable", 4, "可持续的", "adj."),
    ("eco-friendly", 4, "环保的", "adj."),
    ("plastic", 4, "塑料；塑料的", "n. & adj."),
    ("litter", 4, "垃圾；乱扔", "n. & v."),
    # Unit 5 Power of Ideas
    ("idea", 5, "想法；观点；思想", "n."),
    ("thoughtful", 5, "深思熟虑的；体贴的", "adj."),
    ("thinker", 5, "思想家；思考者", "n."),
    ("wisdom", 5, "智慧；才智", "n."),
    ("wise", 5, "明智的；智慧的", "adj."),
    ("inspire", 5, "启发；鼓舞", "v."),
    ("inspiration", 5, "灵感；鼓舞人心的人/事", "n."),
    ("create", 5, "创造；创作", "v."),
    # "creative" already in Unit 2 — skip duplicate
    ("innovation", 5, "创新；革新", "n."),
    ("opinion", 5, "观点；看法", "n."),
    ("viewpoint", 5, "观点；视角", "n."),
    ("logical", 5, "合乎逻辑的", "adj."),
    ("logic", 5, "逻辑；道理", "n."),
    ("analyze", 5, "分析；剖析", "v."),
    ("analysis", 5, "分析；解析", "n."),
    ("reflect", 5, "反思；思考；反映", "v."),
    ("reflection", 5, "反思；感悟", "n."),
    ("value", 5, "价值；珍视", "n. & v."),
    ("valuable", 5, "有价值的", "adj."),
]

OUTPUT = Path(__file__).resolve().parents[1] / "data/raw/pep-2024-middle-wordbooks/pep-2024-9b.json"

def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    count = 0
    with OUTPUT.open("w", encoding="utf-8") as f:
        for head_word, unit, gloss, pos in WORDS:
            if head_word in seen:
                print(f"  SKIP duplicate: {head_word}")
                continue
            seen.add(head_word)
            f.write(json.dumps({
                "headWord": head_word,
                "unit": unit,
                "glossZh": gloss,
                "pos": pos,
            }, ensure_ascii=False) + "\n")
            count += 1
    print(f"Wrote {count} entries to {OUTPUT}")

if __name__ == "__main__":
    main()
