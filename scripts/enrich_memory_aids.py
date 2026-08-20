#!/usr/bin/env python3
"""Generate morphology (word-part) breakdowns and Chinese mnemonics for vocabulary.

Two provenance tiers, mirroring the existing form/pronunciation enrichment policy:

- curated: hand-authored rows in CURATED_SEEDS are written as ``reviewed`` and
  re-inserted on every run (source ``source-memory-aids-curated``). They are the
  authoritative priority list — every curriculum word worth learning first.
- auto: splits derived from the built-in AFFIX_LEXICON are written as
  ``pending`` (source ``source-memory-aids-auto``). They are inserted only when
  no row exists for the entry, so they never overwrite curated rows, and the UI
  must badge them as 待复核.

The split quality bar is deliberately strict: a split is accepted only when the
root is recognized **and** at least one affix is recognized, which keeps
garbage like ``re·al·ly`` or ``happ·y`` out of the pending tier.

Run after ``npm run db:import`` / ``npm run db:enrich``:

    python3 scripts/enrich_memory_aids.py
    python3 scripts/enrich_memory_aids.py --word=confidence   # single word
    python3 scripts/enrich_memory_aids.py --replace-auto      # regenerate pending rows
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:
    from scripts.import_pep_vocabulary import normalize, utc_now
    from scripts.pep_book_config import DATABASE_PATH
except ModuleNotFoundError:  # running the script directly (python3 scripts/x.py)
    import sys as _sys
    from pathlib import Path as _Path

    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    from import_pep_vocabulary import normalize, utc_now
    from pep_book_config import DATABASE_PATH

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / DATABASE_PATH
DEFAULT_REPORT = ROOT / "reports/pep-b1-memory-aids-report.json"

CURATED_SOURCE_ID = "source-memory-aids-curated"
AUTO_SOURCE_ID = "source-memory-aids-auto"

# --------------------------------------------------------------------------
# Affix lexicon (built-in, kept in one place so auto splits stay auditable).
# Longest affixes are matched first; glosses are shown verbatim in the UI.
# --------------------------------------------------------------------------

PREFIXES: dict[str, str] = {
    "inter": "在…之间",
    "trans": "跨越；穿过",
    "super": "超越；在上",
    "counter": "相反；对应",
    "under": "不足；在下",
    "multi": "多",
    "intro": "向内",
    "extra": "超出；额外",
    "anti": "反对；抗",
    "over": "过度；在上",
    "self": "自我",
    "fore": "在前；预先",
    "post": "之后",
    "down": "向下",
    "circum": "环绕；周围",
    "contra": "相反；对立",
    "enter": "在…之间；进入",
    "aero": "空气；航空",
    "astro": "星；太空",
    "auto": "自己；自动",
    "bio": "生命；生物",
    "cyber": "网络；数字",
    "eco": "生态；环境",
    "equi": "相等；相同",
    "geo": "地球；土地",
    "micro": "微小",
    "mono": "单一",
    "para": "旁边；辅助",
    "photo": "光；照片",
    "poly": "多",
    "psych": "心理；精神",
    "semi": "半",
    "sym": "相同；一起",
    "syn": "相同；一起",
    "tele": "远",
    "therm": "热",
    "con": "共同；一起",
    "com": "共同；一起",
    "cor": "共同；一起",
    "col": "共同；一起",
    "dis": "否定；分开",
    "pre": "在前；提前",
    "pro": "向前；公开",
    "sub": "在…之下",
    "sup": "在…之下",
    "sur": "越过；在上",
    "ex": "向外；出",
    "ef": "向外；出",
    "en": "使…",
    "em": "使…",
    "in": "向内；不",
    "im": "向内；不",
    "il": "不；无",
    "ir": "不；无",
    "un": "不；相反",
    "re": "再；回；反",
    "de": "向下；去除",
    "mis": "错误；坏",
    "dif": "分开；否定",
    "ab": "离开；相反",
    "ad": "朝向；加强",
    "at": "朝向；加强",
    "ap": "朝向；加强",
    "ob": "朝向；阻碍",
    "per": "完全；贯穿",
    "co": "共同；一起",
    "out": "向外；超过",
    "up": "向上",
    "non": "非；不",
    "bi": "二；双",
    "tri": "三",
    "a": "在…状态；朝向",
    "e": "向外；出",
}

SUFFIXES: dict[str, str] = {
    "isation": "名词后缀：…化",
    "ization": "名词后缀：…化",
    "ation": "名词后缀：行为/状态",
    "ition": "名词后缀：行为/状态",
    "ology": "名词后缀：…学",
    "graphy": "名词后缀：…学/书写法",
    "ance": "名词后缀：性质/状态",
    "ence": "名词后缀：性质/状态",
    "ment": "名词后缀：结果/状态",
    "ness": "名词后缀：性质/状态",
    "sion": "名词后缀：行为/状态",
    "tion": "名词后缀：行为/状态",
    "ship": "名词后缀：身份/关系",
    "hood": "名词后缀：时期/状态",
    "able": "形容词后缀：可…的",
    "ible": "形容词后缀：可…的",
    "less": "形容词后缀：无…的",
    "ous": "形容词后缀：充满…的",
    "ive": "形容词后缀：有…性质的",
    "ful": "形容词后缀：充满…的",
    "ity": "名词后缀：性质/状态",
    "ism": "名词后缀：主义/学说",
    "ist": "名词后缀：…的人",
    "ize": "动词后缀：使…化",
    "ise": "动词后缀：使…化",
    "ify": "动词后缀：使…化",
    "ian": "名词后缀：…的人",
    "ion": "名词后缀：行为/状态",
    "ical": "形容词后缀：…的",
    "ate": "动词/形容词后缀",
    "ure": "名词后缀：行为/结果",
    "age": "名词后缀：集合/费用",
    "ant": "…的 / …的人",
    "ent": "…的；名词后缀",
    "ary": "…的；名词后缀",
    "ory": "…的；名词后缀",
    "ward": "副词后缀：朝…方向",
    "ing": "分词/名词后缀",
    "ed": "过去式/过去分词",
    "en": "动词后缀：使…",
    "er": "名词后缀：…的人/物",
    "or": "名词后缀：…的人/物",
    "al": "形容词后缀：…的",
    "ic": "形容词后缀：…的",
    "ish": "形容词后缀：…似的",
    "ly": "副词后缀：…地",
    "y": "形容词/名词后缀",
    "th": "名词后缀（抽象）",
}

ROOTS: dict[str, str] = {
    "fid": "信任；相信",
    "spons": "承诺；保证",
    "port": "搬运；携带",
    "tract": "拉；拖",
    "spect": "看",
    "press": "压；按",
    "move": "移动",
    "mind": "心智；头脑",
    "duce": "引导",
    "duct": "引导",
    "vent": "来；到",
    "tect": "盖；护",
    "gress": "行走；走",
    "ject": "扔；投",
    "mit": "送；放出",
    "fer": "拿；带",
    "viv": "活；生命",
    "form": "形状；形成",
    "part": "部分",
    "pend": "悬挂；支付",
    "sign": "标记；签名",
    "scribe": "写",
    "script": "写",
    "cide": "切；杀",
    "centr": "中心",
    "nect": "绑；连接",
    "struct": "建造；结构",
    "tribute": "给予；奉献",
    "tribut": "给予；奉献",
    "ceive": "拿；取",
    "act": "行动",
    "cycle": "循环；轮",
    "turn": "转；翻转",
    "view": "看；视野",
    "vis": "看",
    "vid": "看",
    "way": "路；方式",
    "face": "脸；面",
    "usual": "平常的",
    "able": "能够",
    "known": "知道的",
    "like": "像；喜欢",
    "legal": "合法的",
    "ill": "病；坏的",
    "change": "更换；改变",
    "courage": "勇气",
    "sure": "确定；安全",
    "joy": "快乐",
    "take": "拿；取",
    "understand": "理解",
    "net": "网",
    "rupt": "断裂；打破",
    "rect": "直；正",
    "tain": "握住；保持",
    "clud": "关闭",
    "flu": "流",
    "gen": "产生；出生",
    "grad": "步；级",
    "nat": "出生；天生",
    "oper": "工作；操作",
    "popul": "民众；人",
    "pos": "放置",
    "mote": "移动",
    "vert": "转",
    "tend": "延伸；趋向",
    "tent": "延伸",
    "spond": "承诺；回应",
    "spir": "呼吸；精神",
    "solve": "解开；解决",
    "volv": "转；卷",
    "pens": "称量；支付",
    "fact": "做；制造",
    "fect": "做",
    "dict": "说；宣称",
    "lect": "选择；收集",
    "leg": "法律",
    "sist": "站立",
    "sta": "站立",
    "stat": "站立；固定",
    "stitut": "建立",
    "serve": "服务；看守",
    "fort": "强；坚固",
    "vers": "转",
    "test": "作证；证明",
    "place": "地方；放置",
    "cogn": "知道",
    "sci": "知道",
    "log": "说；言语",
    "loc": "地方",
    "medi": "中间",
    "memor": "记忆",
    "mob": "移动",
    "mot": "移动",
    "nov": "新",
    "pass": "通过；步伐",
    "path": "情感；疾病",
    "ped": "脚",
    "pel": "推；驱动",
    "puls": "推；驱动",
    "pet": "追求",
    "phon": "声音",
    "pon": "放置",
    "pound": "放置",
    "pot": "能力",
    "prim": "第一",
    "priv": "个人；私",
    "publ": "民众",
    "punct": "点；刺",
    "reg": "统治；管理",
    "sed": "坐",
    "sid": "坐",
    "sens": "感觉",
    "sent": "感觉",
    "sequ": "跟随",
    "simil": "相似",
    "soci": "同伴；社会",
    "sol": "单独",
    "son": "声音",
    "spec": "看",
    "strain": "拉紧",
    "strict": "拉紧",
    "string": "拉紧",
    "tact": "接触",
    "tang": "接触",
    "tempor": "时间",
    "ten": "握住",
    "termin": "界限",
    "text": "编织",
    "tom": "切",
    "ton": "音调",
    "tort": "扭曲",
    "tour": "转；旅行",
    "tox": "毒",
    "trud": "推",
    "trus": "推",
    "turb": "搅动",
    "uni": "一；单一",
    "urb": "城市",
    "vac": "空",
    "vad": "走",
    "val": "强；价值",
    "vari": "变化",
    "ven": "来",
    "ver": "真实",
    "vers": "转",
    "via": "路",
    "vig": "活力",
    "vinc": "征服",
    "vit": "生命",
    "voc": "声音；喊",
    "vor": "吃",
    "ced": "走；前进",
    "arch": "拱；弓",
    "bio": "生命；生物",
    "categor": "类别",
    "cept": "拿；取",
    "cern": "区分；关心",
    "chem": "化学",
    "cis": "切",
    "class": "等级；类别",
    "classic": "经典；古典",
    "cover": "覆盖",
    "creat": "创造",
    "critic": "批评；判断",
    "dic": "说；宣称",
    "dign": "尊严",
    "dit": "给；说",
    "domin": "统治",
    "don": "给予",
    "dramat": "戏剧",
    "dur": "持续",
    "eco": "生态；环境",
    "educ": "教育",
    "electr": "电",
    "emper": "统治",
    "empir": "帝国",
    "energ": "能量",
    "equip": "装备",
    "erg": "工作；能量",
    "err": "错误",
    "essent": "本质",
    "estim": "估价",
    "extern": "外部",
    "facil": "容易",
    "fenc": "防护",
    "fend": "抵挡",
    "fess": "说；承认",
    "fic": "做",
    "fict": "虚构",
    "fig": "形状；形成",
    "fin": "界限；结束",
    "financ": "财政",
    "finite": "有限的",
    "flect": "弯曲",
    "flex": "弯曲",
    "flict": "打击",
    "fortunate": "幸运的",
    "found": "建立",
    "frequ": "频繁",
    "frighten": "惊吓",
    "front": "前面",
    "frustrat": "挫败",
    "funct": "执行；功能",
    "fus": "倒；混合",
    "gener": "产生；种类",
    "gest": "携带；运送",
    "glob": "球",
    "gradu": "步；级",
    "graph": "写；画",
    "grate": "感激",
    "grati": "感激",
    "gratul": "祝贺",
    "grav": "重",
    "gredi": "步；进入",
    "guid": "引导",
    "habit": "居住；习惯",
    "harmony": "和谐",
    "hens": "抓；握",
    "herit": "继承",
    "hesit": "犹豫",
    "hibit": "持有；展示",
    "histor": "历史",
    "horr": "害怕",
    "hous": "房屋",
    "hunt": "打猎",
    "ident": "相同；身份",
    "init": "开始",
    "intern": "内部",
    "jun": "年轻",
    "jur": "法律；誓言",
    "just": "正义",
    "king": "国王",
    "lev": "举起；轻",
    "liber": "自由",
    "libr": "书",
    "license": "许可",
    "limit": "界限",
    "liter": "文字",
    "literal": "字面的",
    "liv": "活；生命",
    "lun": "月亮",
    "main": "手；主要",
    "maj": "大",
    "major": "大；主要的",
    "man": "停留；居住",
    "manu": "手",
    "mari": "结婚",
    "mass": "大量",
    "matur": "成熟",
    "mechan": "机械",
    "member": "成员",
    "ment": "心智",
    "mere": "仅仅",
    "messag": "消息",
    "migr": "迁移",
    "milit": "军事",
    "min": "小；矿",
    "miser": "可怜",
    "miss": "送；投",
    "mix": "混合",
    "moder": "适度",
    "monit": "警告",
    "mor": "道德",
    "most": "最",
    "motiv": "动机",
    "music": "音乐",
    "narr": "讲述",
    "narrat": "讲述",
    "navig": "航行",
    "neg": "否定",
    "neighbour": "邻居",
    "noc": "伤害",
    "nom": "法则；管理",
    "nucle": "核",
    "numer": "数",
    "nutrit": "营养",
    "occup": "占据",
    "offic": "公务；职责",
    "opportun": "机会",
    "optim": "最好",
    "ordin": "顺序",
    "organ": "器官；组织",
    "origin": "起源",
    "pack": "包装",
    "park": "公园",
    "pati": "忍受",
    "patriot": "爱国者",
    "persever": "坚持",
    "person": "人",
    "pessim": "最坏",
    "photo": "光；照片",
    "phrase": "短语",
    "physic": "身体；物理",
    "pleas": "愉快",
    "plic": "折叠；交织",
    "ploy": "折叠；利用",
    "ply": "折叠；应用",
    "point": "点；刺",
    "poison": "毒",
    "pol": "极",
    "politic": "政治",
    "pollin": "花粉",
    "posit": "放置",
    "potent": "力量",
    "pover": "贫穷",
    "practic": "实践",
    "preci": "价值",
    "precise": "精确的",
    "pri": "前；先",
    "prior": "先前的",
    "prov": "证明；进步",
    "psych": "心理；精神",
    "put": "放",
    "qual": "性质；资格",
    "quest": "寻求",
    "radi": "光线；辐射",
    "rate": "评价",
    "real": "真实；现实",
    "reason": "理性；原因",
    "regul": "规则",
    "reli": "依靠",
    "reward": "回报",
    "ridicul": "可笑",
    "romant": "浪漫",
    "roy": "王",
    "rur": "乡村",
    "sacr": "神圣",
    "satisf": "满足",
    "save": "节省；救",
    "scare": "惊吓",
    "scholar": "学者",
    "scope": "看；范围",
    "sculpt": "雕刻",
    "second": "第二",
    "sen": "年老",
    "serv": "服务；保存",
    "sess": "坐；占有",
    "set": "放；设置",
    "short": "短",
    "side": "边；侧面",
    "sight": "视觉；看见",
    "slight": "轻微",
    "social": "社会",
    "solut": "解开；溶解",
    "source": "来源；资源",
    "special": "特别的",
    "stabil": "稳定",
    "stance": "站立；立场",
    "stant": "站立",
    "state": "状态；陈述",
    "stimul": "刺激",
    "stinct": "刺；区别",
    "strateg": "战略",
    "strik": "打击",
    "stroy": "建造；破坏",
    "sult": "咨询；跳",
    "summar": "摘要",
    "sumpt": "拿取",
    "sun": "太阳",
    "surg": "外科",
    "swell": "肿胀",
    "sympath": "同情",
    "techno": "技术",
    "tegr": "完整",
    "tinct": "刺；熄灭",
    "toler": "忍受",
    "treat": "对待；治疗",
    "tribu": "给予",
    "tropic": "热带",
    "tuit": "看管",
    "typic": "典型",
    "ultimate": "最终的",
    "urg": "催促",
    "valu": "价值",
    "veget": "植物",
    "vict": "胜利；征服",
    "viol": "暴力",
    "vision": "视觉",
    "volut": "转；卷",
    "whelm": "淹没",
    "work": "工作",
    "equ": "相等；相同",
    "avi": "鸟",
    "ministr": "服务；管理",
    "optim": "最好",
    "patr": "父亲；祖国",
    "propri": "自己的；恰当",
    "quer": "寻求；询问",
    "writ": "写",
    "write": "写",

}

# Non-exact stem spellings -> canonical root key in ROOTS.
ROOT_VARIANTS: dict[str, str] = {
    "ceiv": "ceive",
    "scrib": "scribe",
    "duc": "duce",
    "vive": "viv",
    "ceed": "ced",
    "cede": "ced",
    "cess": "ced",
    "poss": "pot",
    "pres": "press",
    "generat": "gener",
    "educat": "educ",
    "populat": "popul",
    "operat": "oper",
    "petit": "pet",
    "finit": "fin",
    "prior": "pri",
    "ordinar": "ordin",
}

# Curated seeds: hand-authored breakdowns + mnemonics (reviewed tier).
# Only lemmas present in the vocabulary DB are written.
# --------------------------------------------------------------------------

CURATED_SEEDS: list[dict[str, Any]] = [
    {
        "lemma": "confidence",
        "segments": [{"part": "con", "glossZh": "共同；一起"}, {"part": "fid", "glossZh": "信任"}, {"part": "ence", "glossZh": "名词后缀：性质/状态"}],
        "gloss_zh": "con(共同)＋fid(信任)＋ence(名词后缀)",
        "mnemonic_zh": "心里共同装着信任 → 信心",
    },
    {
        "lemma": "confident",
        "segments": [{"part": "con", "glossZh": "共同；一起"}, {"part": "fid", "glossZh": "信任"}, {"part": "ent", "glossZh": "…的；名词后缀"}],
        "gloss_zh": "con(共同)＋fid(信任)＋ent(形容词后缀)",
        "mnemonic_zh": "心里有信任的状态 → 自信的",
    },
    {
        "lemma": "responsible",
        "segments": [{"part": "re", "glossZh": "回"}, {"part": "spons", "glossZh": "承诺；保证"}, {"part": "ible", "glossZh": "形容词后缀：可…的"}],
        "gloss_zh": "re(回)＋spons(承诺)＋ible(可…的)",
        "mnemonic_zh": "对承诺负责 → 负责的",
    },
    {
        "lemma": "transport",
        "segments": [{"part": "trans", "glossZh": "跨越；穿过"}, {"part": "port", "glossZh": "搬运；携带"}],
        "gloss_zh": "trans(跨越)＋port(搬运)",
        "mnemonic_zh": "把东西从一处搬到另一处 → 运输",
    },
    {
        "lemma": "respect",
        "segments": [{"part": "re", "glossZh": "回"}, {"part": "spect", "glossZh": "看"}],
        "gloss_zh": "re(回)＋spect(看)",
        "mnemonic_zh": "回头认真看对方 → 尊重",
    },
    {
        "lemma": "prefer",
        "segments": [{"part": "pre", "glossZh": "在前；提前"}, {"part": "fer", "glossZh": "拿；带"}],
        "gloss_zh": "pre(前)＋fer(拿)",
        "mnemonic_zh": "优先拿到手里 → 更喜欢",
    },
    {
        "lemma": "impress",
        "segments": [{"part": "im", "glossZh": "向内"}, {"part": "press", "glossZh": "压；按"}],
        "gloss_zh": "im(向内)＋press(压)",
        "mnemonic_zh": "把印象压进心里 → 令人印象深刻",
    },
    {
        "lemma": "reduce",
        "segments": [{"part": "re", "glossZh": "回"}, {"part": "duce", "glossZh": "引导"}],
        "gloss_zh": "re(回)＋duce(引导)",
        "mnemonic_zh": "往回引导 → 减少",
    },
    {
        "lemma": "prevent",
        "segments": [{"part": "pre", "glossZh": "在前；提前"}, {"part": "vent", "glossZh": "来；到"}],
        "gloss_zh": "pre(前)＋vent(来)",
        "mnemonic_zh": "提前把危险挡在前面 → 阻止",
    },
    {
        "lemma": "support",
        "segments": [{"part": "sup", "glossZh": "在…之下"}, {"part": "port", "glossZh": "搬运；携带"}],
        "gloss_zh": "sup(在下)＋port(托)",
        "mnemonic_zh": "在下面托着 → 支持",
    },
    {
        "lemma": "progress",
        "segments": [{"part": "pro", "glossZh": "向前"}, {"part": "gress", "glossZh": "行走；走"}],
        "gloss_zh": "pro(向前)＋gress(走)",
        "mnemonic_zh": "一直往前走 → 进步",
    },
    {
        "lemma": "protect",
        "segments": [{"part": "pro", "glossZh": "向前"}, {"part": "tect", "glossZh": "盖；护"}],
        "gloss_zh": "pro(向前)＋tect(护)",
        "mnemonic_zh": "挡在前面护住 → 保护",
    },
    {
        "lemma": "illegal",
        "segments": [{"part": "il", "glossZh": "不；无"}, {"part": "legal", "glossZh": "合法的"}],
        "gloss_zh": "il(不)＋legal(合法)",
        "mnemonic_zh": "不合法 → 非法的",
    },
    {
        "lemma": "contact",
        "segments": [{"part": "con", "glossZh": "共同；一起"}, {"part": "tact", "glossZh": "接触"}],
        "gloss_zh": "con(共同)＋tact(接触)",
        "mnemonic_zh": "彼此碰到 → 联系",
    },
    {
        "lemma": "effect",
        "segments": [{"part": "ef", "glossZh": "向外；出"}, {"part": "fect", "glossZh": "做"}],
        "gloss_zh": "ef(向外)＋fect(做)",
        "mnemonic_zh": "做出来的结果 → 效果",
    },
    {
        "lemma": "survive",
        "segments": [{"part": "sur", "glossZh": "越过；在上"}, {"part": "viv", "glossZh": "活；生命"}],
        "gloss_zh": "sur(越过)＋viv(活)",
        "mnemonic_zh": "挺过难关活下来 → 幸存",
    },
    {
        "lemma": "survivor",
        "segments": [{"part": "sur", "glossZh": "越过；在上"}, {"part": "viv", "glossZh": "活；生命"}, {"part": "or", "glossZh": "名词后缀：…的人/物"}],
        "gloss_zh": "sur(越过)＋viv(活)＋or(…的人)",
        "mnemonic_zh": "挺过来活下来的人 → 幸存者",
    },
    {
        "lemma": "impression",
        "segments": [{"part": "im", "glossZh": "向内"}, {"part": "press", "glossZh": "压；按"}, {"part": "ion", "glossZh": "名词后缀：行为/状态"}],
        "gloss_zh": "im(向内)＋press(压)＋ion(名词后缀)",
        "mnemonic_zh": "压进心里的东西 → 印象",
    },
    {
        "lemma": "exchange",
        "segments": [{"part": "ex", "glossZh": "向外；出"}, {"part": "change", "glossZh": "更换；改变"}],
        "gloss_zh": "ex(向外)＋change(更换)",
        "mnemonic_zh": "拿出来互换 → 交换",
    },
    {
        "lemma": "subway",
        "segments": [{"part": "sub", "glossZh": "在…之下"}, {"part": "way", "glossZh": "路；方式"}],
        "gloss_zh": "sub(在下)＋way(路)",
        "mnemonic_zh": "地下的路 → 地铁",
    },
    {
        "lemma": "independent",
        "segments": [{"part": "in", "glossZh": "不"}, {"part": "de", "glossZh": "向下；去除"}, {"part": "pend", "glossZh": "悬挂；支付"}, {"part": "ent", "glossZh": "…的；名词后缀"}],
        "gloss_zh": "in(不)＋de(向下)＋pend(挂)＋ent",
        "mnemonic_zh": "不挂在别人身上 → 独立的",
    },
    {
        "lemma": "average",
        "segments": [{"part": "aver", "glossZh": "中间"}, {"part": "age", "glossZh": "名词后缀"}],
        "gloss_zh": "aver(中间)＋age(名词后缀)",
        "mnemonic_zh": "取中间的值 → 平均的；平均数",
    },
    {
        "lemma": "publish",
        "segments": [{"part": "publ", "glossZh": "民众"}, {"part": "ish", "glossZh": "动词后缀：使…"}],
        "gloss_zh": "publ(民众)＋ish(使…)",
        "mnemonic_zh": "使大众知晓 → 出版；发布",
    },
    {
        "lemma": "ecology",
        "segments": [{"part": "eco", "glossZh": "生态"}, {"part": "logy", "glossZh": "学科"}],
        "gloss_zh": "eco(生态)＋logy(学科)",
        "mnemonic_zh": "研究生物与环境的学科 → 生态学",
    },
    {
        "lemma": "former",
        "segments": [{"part": "fore", "glossZh": "在前"}, {"part": "er", "glossZh": "比较级后缀"}],
        "gloss_zh": "fore(在前)＋er(比较级)",
        "mnemonic_zh": "更在前面的 → 以前的；前者",
    },
    {
        "lemma": "likely",
        "segments": [{"part": "like", "glossZh": "像"}, {"part": "ly", "glossZh": "副词后缀"}],
        "gloss_zh": "like(像)＋ly(副词后缀)",
        "mnemonic_zh": "像会发生的 → 可能的",
    },
    {
        "lemma": "stringed",
        "segments": [{"part": "string", "glossZh": "弦"}, {"part": "ed", "glossZh": "有…的"}],
        "gloss_zh": "string(弦)＋ed(有…的)",
        "mnemonic_zh": "有弦的 → 弦乐器的",
    },
    {
        "lemma": "examine",
        "segments": [{"part": "ex", "glossZh": "向外"}, {"part": "amin", "glossZh": "测试；检查"}, {"part": "e", "glossZh": "动词后缀"}],
        "gloss_zh": "ex(向外)＋amin(测试)＋e(动词后缀)",
        "mnemonic_zh": "向外检验 → 检查；审查",
    },
    {
        "lemma": "content",
        "segments": [{"part": "con", "glossZh": "共同"}, {"part": "tent", "glossZh": "容纳；内容"}],
        "gloss_zh": "con(共同)＋tent(容纳)",
        "mnemonic_zh": "容纳在一起的东西 → 内容",
    },
    {
        "lemma": "process",
        "segments": [{"part": "pro", "glossZh": "向前"}, {"part": "cess", "glossZh": "行走"}],
        "gloss_zh": "pro(向前)＋cess(行走)",
        "mnemonic_zh": "向前推进的过程 → 过程",
    },
    {
        "lemma": "appropriate",
        "segments": [{"part": "ap", "glossZh": "朝向"}, {"part": "propri", "glossZh": "自己的"}, {"part": "ate", "glossZh": "形容词后缀"}],
        "gloss_zh": "ap(朝向)＋propri(自己的)＋ate(形容词后缀)",
        "mnemonic_zh": "归为己有的、恰当的 → 适当的",
    },
    {
        "lemma": "deliver",
        "segments": [{"part": "de", "glossZh": "向下"}, {"part": "liver", "glossZh": "交；送"}],
        "gloss_zh": "de(向下)＋liver(交送)",
        "mnemonic_zh": "把东西送下去 → 递送；交付",
    },
    {
        "lemma": "forever",
        "segments": [{"part": "fore", "glossZh": "前"}, {"part": "ever", "glossZh": "永远"}],
        "gloss_zh": "fore(前)＋ever(永远)",
        "mnemonic_zh": "一直向前到永远 → 永远",
    },
    {
        "lemma": "polish",
        "segments": [{"part": "pol", "glossZh": "光；亮"}, {"part": "ish", "glossZh": "动词后缀"}],
        "gloss_zh": "pol(光亮)＋ish(使…)",
        "mnemonic_zh": "使表面光亮 → 擦亮；打磨",
    },
    {
        "lemma": "represent",
        "segments": [{"part": "re", "glossZh": "再"}, {"part": "present", "glossZh": "呈现"}],
        "gloss_zh": "re(再)＋present(呈现)",
        "mnemonic_zh": "再次呈现 → 代表；表现",
    },
]

# Lemmas that pass the affix bar but are known false-positive splits; keep them
# out of the auto tier entirely (they may still get curated seeds).
NO_SPLIT_LEMMAS: set[str] = {
    "average",      # a+ver+age is false; word has no transparent root breakdown
    "former",       # form+er is false (fore+er comparative); no good auto split
    "ecology",      # eco+log+y is semantically off; better as a curated seed
    "examine",      # ex+a+min is false; no clean root split
    "appropriate",  # ap+pro+pri+ate is false
    "deliver",      # de+liv+er is false (de+liber, not liv)
    "forever",      # fore+ver is false (for+ever)
    "polish",       # pol+ish is false (nationality/verb, not root pol)
    "represent",    # re+press+ent is false; present is not a root here
    "content",      # con+tent is ambiguous; keep out of auto tier
    "process",      # pro+ced misreads; process is a whole word
}

WORD_PATTERN = re.compile(r"[a-z]+")


def _lookup_root(part: str) -> tuple[str, str] | None:
    """Resolve a candidate root string to (canonical part, gloss)."""
    if part in ROOTS:
        return part, ROOTS[part]
    if part in ROOT_VARIANTS:
        canonical = ROOT_VARIANTS[part]
        return canonical, ROOTS.get(canonical, "")
    if part.endswith("e"):
        trimmed = part[:-1]
        if trimmed in ROOTS:
            return trimmed, ROOTS[trimmed]
        if trimmed in ROOT_VARIANTS:
            canonical = ROOT_VARIANTS[trimmed]
            return canonical, ROOTS.get(canonical, "")
    return None


def _prefix_alternatives(stem: str) -> list[tuple[list[tuple[str, str]], str]]:
    """Return every prefix-strip alternative (0..2 prefixes), alternatives sorted
    so the longest remaining stem comes first. For example 'recover' yields
    [([], 'recover'), (['re'], 'cover'), (['re','co'], 'ver')] so the caller
    can prefer 're+cover' (root 'cover') over 're+co+ver'."""
    results: list[tuple[list[tuple[str, str]], str]] = [([], stem)]
    remaining = stem
    prefixes: list[tuple[str, str]] = []
    for _ in range(2):
        hit: tuple[str, str] | None = None
        for pre, gloss in sorted(PREFIXES.items(), key=lambda item: -len(item[0])):
            if remaining.startswith(pre) and len(remaining) - len(pre) >= 3:
                hit = (pre, gloss)
                break
        if hit is None:
            break
        prefixes = [*prefixes, hit]
        remaining = remaining[len(hit[0]):]
        results.append((prefixes, remaining))
    return results


def split_lemma(lemma: str) -> list[dict[str, str | None]] | None:
    """Split a single-word lemma into morphology segments (auto tier).

    Returns a list of segments or None when the split does not meet the
    quality bar: the root must be recognized and at least one affix
    (prefix/suffix) must be recognized.

    Strategy: try every suffix candidate (longest first) plus the bare word,
    and accept the split whose resolved root is longest. Whole-stem root
    matching comes first, so coverage -> cover+age beats co+ver+age
    and version -> vers+ion beats ver+sion.
    """
    word = lemma.strip().lower()
    if not WORD_PATTERN.fullmatch(word) or len(word) < 4:
        return None
    if lemma.strip().lower() in NO_SPLIT_LEMMAS:
        return None

    # All suffix candidates, longest first.
    suffix_candidates: list[tuple[str, str]] = []
    for suf, gloss in sorted(SUFFIXES.items(), key=lambda item: -len(item[0])):
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            suffix_candidates.append((suf, gloss))

    # best = (segments, priority, root_len, segment_count)
    # priority: 2 = whole stem resolves as root, 1 = after prefix stripping.
    # Prefer higher priority, then longer root, then more segments (fuller split).
    best: tuple[list[dict[str, str | None]], int, int, int] | None = None

    def _is_better(cand: tuple[list[dict[str, str | None]], int, int, int]) -> bool:
        nonlocal best
        if best is None:
            return True
        _, prio, root_len, seg_count = cand
        _, b_prio, b_root_len, b_seg_count = best
        if prio != b_prio:
            return prio > b_prio
        if root_len != b_root_len:
            return root_len > b_root_len
        return seg_count > b_seg_count

    def try_split(stem: str, suf: tuple[str, str] | None) -> None:
        nonlocal best
        whole = _lookup_root(stem)
        if whole is not None:
            root_part, root_gloss = whole
            segs: list[dict[str, str | None]] = [{"part": root_part, "glossZh": root_gloss}]
            if suf is not None:
                segs.append({"part": suf[0], "glossZh": suf[1]})
            cand = (segs, 2, len(root_part), len(segs))
            if _is_better(cand):
                best = cand
            return
        for prefixes, remaining in _prefix_alternatives(stem):
            root = _lookup_root(remaining)
            if root is None or (not prefixes and suf is None):
                continue
            root_part, root_gloss = root
            segs = [{"part": pre, "glossZh": gloss} for pre, gloss in prefixes]
            segs.append({"part": root_part, "glossZh": root_gloss})
            if suf is not None:
                segs.append({"part": suf[0], "glossZh": suf[1]})
            cand = (segs, 1, len(root_part), len(segs))
            if _is_better(cand):
                best = cand

    # Try the bare word (no suffix) first: catches con+stant, in+stance where
    # the word itself ends in a suffix-like string but the root absorbs it.
    try_split(word, None)
    for suf in suffix_candidates:
        stem = word[: len(word) - len(suf[0])]
        try_split(stem, suf)

    if best is None:
        return None
    segments = best[0]
    if len(segments) < 2:
        return None
    return segments

def build_auto_gloss(segments: list[dict[str, str | None]]) -> str:
    parts = [f"{seg['part']}({seg['glossZh']})" if seg["glossZh"] else seg["part"] for seg in segments]
    return " + ".join(parts)


def build_auto_mnemonic(segments: list[dict[str, str | None]], definitions: list[str]) -> str:
    gloss = build_auto_gloss(segments)
    if definitions:
        return f"{gloss} → {definitions[0]}"
    return gloss


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS word_morphology (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    segments_json TEXT NOT NULL,
    gloss_zh TEXT NOT NULL DEFAULT '',
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    CHECK (length(trim(segments_json)) > 0),
    UNIQUE (entry_id)
);

CREATE TABLE IF NOT EXISTS word_mnemonics (
    id INTEGER PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES word_entries(id) ON DELETE CASCADE,
    text_zh TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(id),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('pending', 'reviewed', 'rejected')),
    CHECK (length(trim(text_zh)) > 0),
    UNIQUE (entry_id)
);

CREATE INDEX IF NOT EXISTS idx_word_morphology_entry ON word_morphology(entry_id);
CREATE INDEX IF NOT EXISTS idx_word_mnemonics_entry ON word_mnemonics(entry_id);
"""


def ensure_sources(conn: sqlite3.Connection) -> None:
    rows = [
        (
            CURATED_SOURCE_ID,
            "human-curated",
            "gaozhong_english",
            "人工编写的词根词缀拆解与中文助记种子",
            None,
            utc_now(),
            None,
            None,
            "not-applicable",
            "reviewed",
            "由项目维护者人工编写并审核；自动生成的拆解使用 source-memory-aids-auto。",
        ),
        (
            AUTO_SOURCE_ID,
            "generated-data",
            "gaozhong_english",
            "内置词根词缀词库自动拆词与助记模板",
            None,
            utc_now(),
            None,
            None,
            "not-applicable",
            "pending",
            "自动拆分，未经人工审核；展示时必须标注待复核。",
        ),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO sources
           (id, source_type, provider, title, url, retrieved_at, sha256,
            license, license_status, verification_status, note)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )


def write_curated(conn: sqlite3.Connection) -> int:
    entries = conn.execute(
        "SELECT id, lemma, normalized_lemma FROM word_entries"
    ).fetchall()
    by_lemma: dict[str, str] = {}
    for entry_id, lemma, normalized in entries:
        by_lemma.setdefault(normalized, entry_id)

    written = 0
    for seed in CURATED_SEEDS:
        entry_id = by_lemma.get(normalize(seed["lemma"]))
        if entry_id is None:
            continue
        segments_json = json.dumps(seed["segments"], ensure_ascii=False)
        with conn:
            conn.execute("DELETE FROM word_morphology WHERE entry_id = ?", (entry_id,))
            conn.execute(
                """INSERT INTO word_morphology
                   (entry_id, segments_json, gloss_zh, source_id, verification_status)
                   VALUES (?, ?, ?, ?, 'reviewed')""",
                (entry_id, segments_json, seed["gloss_zh"], CURATED_SOURCE_ID),
            )
            conn.execute("DELETE FROM word_mnemonics WHERE entry_id = ?", (entry_id,))
            conn.execute(
                """INSERT INTO word_mnemonics
                   (entry_id, text_zh, source_id, verification_status)
                   VALUES (?, ?, ?, 'reviewed')""",
                (entry_id, seed["mnemonic_zh"], CURATED_SOURCE_ID),
            )
        written += 1
    return written


def write_auto(
    conn: sqlite3.Connection,
    word_filter: str | None,
    replace_auto: bool,
) -> dict[str, int]:
    placeholders = ""
    params: list[Any] = []
    if word_filter is not None:
        placeholders = "WHERE normalized_lemma = ?"
        params = [normalize(word_filter)]

    if replace_auto:
        # Regenerate every entry's auto row. Wipe all existing auto rows first
        # (curated rows are untouched: their source id differs), so entries
        # whose split now fails lose their stale auto row too.
        conn.execute(
            "DELETE FROM word_morphology WHERE source_id = ?",
            (AUTO_SOURCE_ID,),
        )
        conn.execute(
            "DELETE FROM word_mnemonics WHERE source_id = ?",
            (AUTO_SOURCE_ID,),
        )
        rows = conn.execute(
            f"""SELECT id, lemma, normalized_lemma
                FROM word_entries
                {placeholders}""",
            params,
        ).fetchall()
    else:
        rows = conn.execute(
            f"""SELECT e.id, e.lemma, e.normalized_lemma
                FROM word_entries e
                LEFT JOIN word_morphology m ON m.entry_id = e.id
                {placeholders}
                GROUP BY e.id
                HAVING COUNT(m.id) = 0""",
            params,
        ).fetchall()

    sense_defs: dict[str, list[str]] = {}
    for entry_id, lemma, normalized in rows:
        defs = conn.execute(
            """SELECT part_of_speech, definition_zh FROM word_senses
               WHERE entry_id = ? ORDER BY id""",
            (entry_id,),
        ).fetchall()
        sense_defs[entry_id] = [
            " ".join(part for part in (pos, definition) if part).strip()
            for pos, definition in defs
        ]

    counts = {"split_failed": 0, "written": 0}
    for entry_id, lemma, normalized in rows:
        if not WORD_PATTERN.fullmatch(lemma.strip().lower()):
            counts["split_failed"] += 1
            continue
        segments = split_lemma(lemma)
        if segments is None:
            counts["split_failed"] += 1
            continue
        gloss_zh = build_auto_gloss(segments)
        mnemonic_zh = build_auto_mnemonic(segments, sense_defs.get(entry_id, []))
        segments_json = json.dumps(segments, ensure_ascii=False)
        with conn:
            if replace_auto:
                conn.execute(
                    """DELETE FROM word_morphology
                       WHERE entry_id = ? AND source_id = ?""",
                    (entry_id, AUTO_SOURCE_ID),
                )
                conn.execute(
                    """DELETE FROM word_mnemonics
                       WHERE entry_id = ? AND source_id = ?""",
                    (entry_id, AUTO_SOURCE_ID),
                )
            conn.execute(
                """INSERT OR IGNORE INTO word_morphology
                   (entry_id, segments_json, gloss_zh, source_id, verification_status)
                   VALUES (?, ?, ?, ?, 'pending')""",
                (entry_id, segments_json, gloss_zh, AUTO_SOURCE_ID),
            )
            conn.execute(
                """INSERT OR IGNORE INTO word_mnemonics
                   (entry_id, text_zh, source_id, verification_status)
                   VALUES (?, ?, ?, 'pending')""",
                (entry_id, mnemonic_zh, AUTO_SOURCE_ID),
            )
        counts["written"] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=str(DEFAULT_DB), help="vocabulary SQLite path")
    parser.add_argument("--word", default=None, help="restrict auto generation to one lemma")
    parser.add_argument(
        "--replace-auto",
        action="store_true",
        help="delete and regenerate pending auto rows (never touches reviewed rows)",
    )
    parser.add_argument("--report", default=str(DEFAULT_REPORT), help="report JSON path")
    args = parser.parse_args()

    db_path = Path(args.db)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)
    ensure_sources(conn)

    curated_written = write_curated(conn)
    auto_counts = write_auto(conn, args.word, args.replace_auto)

    total_morphology = conn.execute("SELECT COUNT(*) FROM word_morphology").fetchone()[0]
    total_mnemonics = conn.execute("SELECT COUNT(*) FROM word_mnemonics").fetchone()[0]
    reviewed_morphology = conn.execute(
        "SELECT COUNT(*) FROM word_morphology WHERE verification_status = 'reviewed'"
    ).fetchone()[0]

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "database": str(db_path),
        "curated_seeds_written": curated_written,
        "auto": auto_counts,
        "totals": {
            "morphology_rows": total_morphology,
            "mnemonics_rows": total_mnemonics,
            "reviewed_morphology_rows": reviewed_morphology,
        },
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    conn.close()

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
