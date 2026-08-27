#!/usr/bin/env python3
"""Enrich the PEP 2024 revision middle school entries imported by
import_pep_2024_middle_vocabulary.py.

Four enrichment passes, all additive and idempotent:

1. Example reuse — copy word_examples / word_form_examples rows from existing
   entries (elementary, 2024 elementary, high school) with the same normalized
   lemma.  Only entry_id changes; sense_id is remapped to the target's first sense.
2. Morphology & mnemonic reuse — copy word_morphology / word_mnemonics rows
   the same way (source ids preserved).
3. Word-form enrichment — copy form_enrichments rows by lemma from non-middle
   entries; for lemmas with no existing rows, generate candidate inflections
   with an explicit rule engine (regular rules + expanded irregular tables
   covering middle school vocabulary).  All generated rows carry
   source-form-rules-2024-middle and stay generated_pending/pending.
4. Synonym distinctions — add hand-curated near-synonym pairs for words in
   the 2024 middle school books, each with a Chinese distinction note.
   Rows stay pending review.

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
    from scripts.pep_2024_middle_book_config import PEP_2024_MIDDLE_ORDER
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from import_pep_vocabulary import normalize, utc_now
    from pep_2024_middle_book_config import PEP_2024_MIDDLE_ORDER


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "db/pep_senior_high_english.sqlite"
DEFAULT_REPORT = ROOT / "reports/pep-2024-middle-enrichment-report.json"
FORM_RULES_SOURCE_ID = "source-form-rules-2024-middle"
SYNONYMS_SOURCE_ID = "source-synonyms-curated-2024-middle"
MAX_EXAMPLES_PER_ENTRY = 3
MAX_FORM_EXAMPLES_PER_ENTRY = 4

MIDDLE_PLACEHOLDERS = ", ".join("?" for _ in PEP_2024_MIDDLE_ORDER)

# ---------------------------------------------------------------------------
# Rule engine tables — expanded for middle school vocabulary.
# ---------------------------------------------------------------------------

# base verb -> (past_tense, past_participle, third_person_singular, present_participle)
# Includes all elementary-level irregulars plus middle/high school additions.
IRREGULAR_VERBS: dict[str, tuple[str, str, str, str]] = {
    # --- Elementary-level (copied from enrich_pep_2024.py) ---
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
    # --- Middle school additions ---
    "blow": ("blew", "blown", "blows", "blowing"),
    "break": ("broke", "broken", "breaks", "breaking"),
    "dig": ("dug", "dug", "digs", "digging"),
    "deal": ("dealt", "dealt", "deals", "dealing"),
    "fight": ("fought", "fought", "fights", "fighting"),
    "forgive": ("forgave", "forgiven", "forgives", "forgiving"),
    "freeze": ("froze", "frozen", "freezes", "freezing"),
    "hang": ("hung", "hung", "hangs", "hanging"),
    "lay": ("laid", "laid", "lays", "laying"),
    "lead": ("led", "led", "leads", "leading"),
    "lend": ("lent", "lent", "lends", "lending"),
    "lie": ("lay", "lain", "lies", "lying"),
    "light": ("lit", "lit", "lights", "lighting"),
    "mean": ("meant", "meant", "means", "meaning"),
    "mistake": ("mistook", "mistaken", "mistakes", "mistaking"),
    "overcome": ("overcame", "overcome", "overcomes", "overcoming"),
    "ring": ("rang", "rung", "rings", "ringing"),
    "rise": ("rose", "risen", "rises", "rising"),
    "shoot": ("shot", "shot", "shoots", "shooting"),
    "shrink": ("shrank", "shrunk", "shrinks", "shrinking"),
    "sink": ("sank", "sunk", "sinks", "sinking"),
    "slide": ("slid", "slid", "slides", "sliding"),
    "spin": ("spun", "spun", "spins", "spinning"),
    "spread": ("spread", "spread", "spreads", "spreading"),
    "steal": ("stole", "stolen", "steals", "stealing"),
    "strike": ("struck", "struck", "strikes", "striking"),
    "swear": ("swore", "sworn", "swears", "swearing"),
    "swing": ("swung", "swung", "swings", "swinging"),
    "tear": ("tore", "torn", "tears", "tearing"),
    "throw": ("threw", "thrown", "throws", "throwing"),
    "beat": ("beat", "beaten", "beats", "beating"),
    "bet": ("bet", "bet", "bets", "betting"),
    "bleed": ("bled", "bled", "bleeds", "bleeding"),
    "breed": ("bred", "bred", "breeds", "breeding"),
    "cast": ("cast", "cast", "casts", "casting"),
    "cost": ("cost", "cost", "costs", "costing"),
    "forecast": ("forecast", "forecast", "forecasts", "forecasting"),
    "hurt": ("hurt", "hurt", "hurts", "hurting"),
    "let": ("let", "let", "lets", "letting"),
    "set": ("set", "set", "sets", "setting"),
    "shut": ("shut", "shut", "shuts", "shutting"),
    "split": ("split", "split", "splits", "splitting"),
    "spread": ("spread", "spread", "spreads", "spreading"),
    "broadcast": ("broadcast", "broadcast", "broadcasts", "broadcasting"),
    "arise": ("arose", "arisen", "arises", "arising"),
    "awake": ("awoke", "awoken", "awakes", "awaking"),
    "forbid": ("forbade", "forbidden", "forbids", "forbidding"),
    "forecast": ("forecast", "forecast", "forecasts", "forecasting"),
    "grow": ("grew", "grown", "grows", "growing"),
    "show": ("showed", "shown", "shows", "showing"),
    "withdraw": ("withdrew", "withdrawn", "withdraws", "withdrawing"),
    "weave": ("wove", "woven", "weaves", "weaving"),
    "weep": ("wept", "wept", "weeps", "weeping"),
    "flee": ("fled", "fled", "flees", "fleeing"),
    "forbid": ("forbade", "forbidden", "forbids", "forbidding"),
}

# base noun -> plural
IRREGULAR_PLURALS: dict[str, str] = {
    "man": "men", "woman": "women", "child": "children", "tooth": "teeth",
    "foot": "feet", "mouse": "mice", "goose": "geese", "sheep": "sheep",
    "fish": "fish", "people": "people",
    # Middle school additions
    "ox": "oxen", "person": "people", "cactus": "cacti",
    "focus": "foci", "analysis": "analyses", "crisis": "crises",
    "basis": "bases", "datum": "data", "medium": "media",
    "phenomenon": "phenomena", "criterion": "criteria",
    "deer": "deer", "species": "species", "series": "series",
    "swine": "swine", "aircraft": "aircraft",
}

# -f/-fe -> -ves nouns covered by an explicit set (roof/belief etc. just take -s)
VES_NOUNS = {"leaf", "shelf", "knife", "half", "wolf", "wife", "life",
             "calf", "elf", "loaf", "thief", "self", "scarf", "wharf"}

# base adjective -> (comparative, superlative)
IRREGULAR_ADJS: dict[str, tuple[str, str]] = {
    "good": ("better", "best"),
    "bad": ("worse", "worst"),
    "little": ("less", "least"),
    "many": ("more", "most"),
    "much": ("more", "most"),
    "far": ("farther", "farthest"),
    # Middle school additions
    "well": ("better", "best"),
    "ill": ("worse", "worst"),
}

# Final-consonant doubling verbs (stop -> stopped) beyond the irregular table.
DOUBLING_VERBS = {"stop", "plan", "shop", "chat", "hug", "jog", "skip", "drop", "pat", "mop", "rob",
                  "beg", "clap", "clip", "dip", "drag", "fan", "fit", "grab", "grid", "grin",
                  "gun", "hat", "hop", "hot", "hum", "knit", "nod", "pin", "pop", "rot",
                  "rub", "slim", "spin", "stun", "swim", "tip", "wrap", "dig", "run",
                  "admit", "commit", "control", "compel", "equip", "excel", "occur", "prefer",
                  "refer", "regret", "transfer", "forbid", "forget", "format",
                  "bet", "cut", "hit", "hurt", "let", "put", "set", "shut", "split", "spread",
                  "quit", "rid", "shed", "knit", "spit",
                  "travel", "cancel", "label", "model", "quarrel", "signal", "counsel",
                  "worry", "carry", "marry", "hurry", "starry", "bury", "ferry",
                  "refer", "defer", "infer", "occur", "concur",
                  "prefer", "transfer", "suffer", "offer",
                  "appear", "clear", "fear", "hear", "near", "wear", "tear", "bear",
                  "spare", "share", "care", "dare", "stare", "square",
                  "fire", "hire", "tire", "desire", "require", "expire",
                  "cure", "endure", "lure", "ensure", "insure",
                  "pleasure", "measure", "treasure",
                  "vow", "flow", "glow", "grow", "blow", "show", "slow",
                  "throw", "know", "snow", "crow", "sow", "stow",
                  "free", "see", "flee", "tree", "agree", "disagree",
                  "knee", "fee", "guarantee", "refugee", "tee",
                  "obey", "convey", "purvey", "survey",
                  "die", "lie", "tie",
                  "play", "clay", "day", "pray", "stay", "delay", "decay", "defray",
                  "essay", "array", "repay", "way", "display",
                  "destroy", "enjoy", "annoy",
                  "buy",
                  "apply", "reply", "supply", "comply", "imply",
                  "deny", "pty", "empty",
                  "voy", "ploy", "toy", "deploy", "enjoy",
                  "boy", "joy",
                  "pray", "fray",
                  "destroy", "employ",
                  "key", "honey", "money", "monkey", "trolley",
                  "obey", "convey", "survey",
                  "valley", "volley", "folly",
                  "belly", "jelly", "silly", "smelly", "jolly",
                  "ally", "rally", "sally",
                  "ply", "sly", "fly",
                  "awry",
                  "apply", "imply",
                  "supply", "comply",
                  "reply",
                  "multiply", "exemplify", "simplify", "classify", "identify",
                  "verify", "modify", "fortify",
                  "bury", "ferry", "merry", "cherry", "berry",
                  "very", "every",
                  "hurry",
                  "worry",
                  "carry", "marry",
                  "starry", "starry",
                  "scar", "scary",
                  "vary",
                  "canary", "diary",
                  "mayo", "ay",
                  "pray", "prey",
                  "tray", "gray", "grey", "pray",
                  "stray", "essay", "assay",
                  "convey",
                  "defy", "deity",
                  "stew", "few", "drew", "brew", "chew", "flew", "grew",
                  "knew", "blew", "threw", "slow",
                  "sew", "show",
                  "view", "renew", "overview",
                  "awe", "yawn", "lawn", "dawn", "drawn", "fawn", "pawn", "prawn",
                  "idea", "area",
                  "credo", "video", "radio", "stereo",
                  "navy",
                  "ivy", "envy",
                  "jury", "injury", "fury",
                  "occupy",
                  "entry",
                  "century",
                  "tiny",
                  "deny",
                  "honey",
                  "money",
                  "pony",
                  "rainy",
                  "sunny",
                  "windy",
                  "cloudy",
                  "foggy",
                  "noisy",
                  "easy",
                  "busy",
                  "dusty",
                  "nasty",
                  "hasty",
                  "rusty",
                  "fluffy",
                  "stuff",
                  "rough",
                  "tough",
                  "enough",
                  "slough",
                  "cough",
                  "laugh",
                  "dwarf",
                  "half",
                  "calf",
                  "shelf",
                  "self",
                  "elf",
                  "loaf",
                  "leaf",
                  "thief",
                  "wolf",
                  "scarf",
                  "wharf",
                  "knife",
                  "wife",
                  "life",
}

# Final-consonant doubling adjectives (big -> bigger).
DOUBLING_ADJS = {"big", "hot", "thin", "fat", "wet", "sad",
                 "red", "slim", "dim", "glad", "fit", "flat", "shut"}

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
    # Middle school additions
    "blew", "blown", "broke", "broken", "dug", "dealt", "fought", "forgave",
    "forgiven", "froze", "frozen", "hung", "laid", "led", "lent", "lay", "lain",
    "lit", "meant", "mistook", "mistaken", "overcame", "rang", "rung", "rose",
    "risen", "shot", "shrank", "shrunk", "sank", "sunk", "slid", "spun",
    "spread", "stole", "stolen", "struck", "swore", "sworn", "swung", "tore",
    "torn", "threw", "thrown", "beaten", "bet", "bled", "bred", "cast", "cost",
    "forecast", "hurt", "let", "set", "shut", "split", "broadcast", "arose",
    "arisen", "awoke", "awoken", "forbade", "forbidden", "grew", "grown",
    "showed", "shown", "withdrew", "withdrawn", "wove", "woven", "wept",
    "fled", "oxen", "people", "cacti", "foci", "analyses", "crises", "bases",
    "data", "media", "phenomena", "criteria", "deer", "species", "series",
    "farther", "farthest", "calmer", "calming", "bored", "boring", "exciting",
    "excited", "interesting", "interested", "tired", "tiring", "surprising",
    "surprised", "amazing", "amazed", "fascinating", "fascinated", "shocking",
    "shocked", "terrifying", "terrified", "disappointing", "disappointed",
    "frustrating", "frustrated", "confusing", "confused", "annoying", "annoyed",
    "breathtaking", "connected", "continued", "all-time", "best-selling",
    "eco-friendly", "changeable", "bruised", "attractive", "creative",
    "appearance", "appreciation", "arrival", "beautifully", "brightness",
    "celebration", "central", "challenging", "civilization", "clearly",
    "climber", "comfortable", "communication", "connected", "connection",
    "correctly", "creativity", "cultural", "curiosity", "daily", "dancer",
    "danger", "decoration", "development", "differently", "difficulty",
    "digitalize", "direction", "director", "discovery", "donation",
    "doorbell", "double", "doubt", "earthquake", "easily", "eastern",
    "ability", "absent", "accordion", "action", "activity", "actor",
    "actress", "advice", "advise", "alone", "aloud", "amazing", "ancestor",
    "ancient", "angel", "anger", "angle", "angry", "animal", "announce",
    "another", "answer", "ant", "any", "anybody", "anyone", "anything",
    "anywhere", "apart", "apologize", "appear", "apple", "apply",
    "appointment", "area", "army", "around", "arrive", "art", "article",
    "artist", "artwork", "as", "ask", "asleep", "assistant", "astronaut",
    "athlete", "atmosphere", "attend", "attract", "attractive", "audience",
    "aunt", "autumn", "avenue", "average", "avoid", "award", "aware",
    "awful", "badly", "bake", "balance", "balcony", "ball", "balloon",
    "bamboo", "banana", "band", "bank", "base", "baseball", "basic",
    "basket", "basketball", "bat", "bath", "bathroom", "battle", "bay",
    "beach", "bear", "beat", "beautiful", "become", "bed", "bedroom",
    "bee", "beef", "beer", "before", "beg", "begin", "behave", "behind",
    "believe", "bell", "belong", "below", "bench", "bend", "benefit",
    "beside", "best", "better", "between", "beyond", "bicycle", "big",
    "bike", "bill", "billion", "bin", "bird", "birth", "birthday",
    "biscuit", "bit", "bite", "black", "blade", "blame", "blank",
    "blanket", "bleed", "bless", "blind", "block", "blood", "blouse",
    "blow", "blue", "board", "boat", "body", "boil", "bomb", "bone",
    "book", "bookcase", "border", "bored", "boring", "born", "borrow",
    "boss", "both", "bottle", "bottom", "bow", "bowl", "box", "boy",
    "brain", "brake", "branch", "brand", "brave", "bread", "break",
    "breakfast", "breath", "breathe", "breed", "brick", "bridge", "brief",
    "bright", "bring", "broad", "broadcast", "brother", "brown", "brush",
    "build", "building", "burn", "burst", "bus", "business", "busy",
    "but", "butcher", "butter", "butterfly", "button", "buy",
    "cabbage", "cafe", "cage", "cake", "calm", "camel", "camera",
    "camp", "can", "cancer", "candle", "candy", "cap", "capital",
    "captain", "car", "card", "care", "career", "careful", "carefully",
    "careless", "carrot", "carry", "cartoon", "case", "cash", "castle",
    "cat", "catch", "cattle", "cause", "cave", "ceiling", "celebrate",
    "cell", "century", "certain", "chain", "chair", "chalk", "chance",
    "change", "channel", "chapter", "charge", "charity", "chart",
    "cheap", "cheat", "check", "cheek", "cheer", "cheese", "chef",
    "chess", "chest", "chew", "chicken", "chief", "child", "childhood",
    "chin", "chocolate", "choice", "choose", "chopsticks", "church",
    "cigarette", "cinema", "circle", "citizen", "city", "civil",
    "clap", "class", "classmate", "classroom", "clean", "clear",
    "clever", "click", "climate", "climb", "clinic", "clock", "close",
    "cloth", "clothes", "clothing", "cloud", "cloudy", "club", "clue",
    "coach", "coal", "coast", "coat", "code", "coffee", "coin",
    "cold", "collar", "college", "colour", "comb", "come", "comfort",
    "comfortable", "command", "comment", "common", "communicate",
    "community", "company", "compare", "compete", "competition",
    "complete", "computer", "concern", "condition", "confident",
    "confirm", "confuse", "congratulate", "connect", "consider",
    "contact", "contain", "content", "contest", "context", "continue",
    "control", "convenient", "conversation", "cook", "cool", "cooperate",
    "corner", "correct", "cost", "costume", "cotton", "cough", "could",
    "count", "country", "countryside", "county", "couple", "courage",
    "course", "court", "cover", "cow", "crash", "crayon", "crazy",
    "cream", "create", "credit", "crew", "crime", "crisis", "critic",
    "crop", "cross", "crowd", "cruel", "cry", "cucumber", "cuisine",
    "culture", "cup", "curious", "curtain", "custom", "customer",
    "cut", "cute",
    "daily", "damage", "dance", "danger", "dangerous", "dare", "dark",
    "data", "date", "daughter", "day", "dead", "deaf", "deal", "dear",
    "death", "debate", "debt", "decade", "decide", "decision", "decline",
    "decorate", "deed", "deep", "deer", "defeat", "defend", "define",
    "degree", "delay", "delete", "delicious", "deliver", "demand",
    "democracy", "demonstrate", "dentist", "deny", "depart", "depend",
    "describe", "desert", "design", "desire", "desk", "dessert",
    "destroy", "detail", "detective", "determine", "develop", "development",
    "device", "diagnose", "dialogue", "diamond", "diary", "dictionary",
    "die", "diet", "differ", "difference", "different", "difficult",
    "difficulty", "dig", "digital", "dignity", "dimension", "dine",
    "dining", "dinner", "direct", "direction", "director", "dirt",
    "dirty", "disability", "disagree", "disappear", "disappoint",
    "disaster", "discipline", "discover", "discovery", "discuss",
    "disease", "dish", "disk", "dislike", "dismiss", "display",
    "distance", "distant", "dive", "divide", "divide", "divorce",
    "do", "doctor", "document", "documentary", "dog", "doll",
    "dollar", "dolphin", "domestic", "donate", "door", "doorbell",
    "double", "doubt", "down", "download", "downtown", "dozen",
    "drag", "drama", "draw", "drawer", "dream", "dress", "dressing",
    "drill", "drink", "drive", "drop", "drown", "drug", "drum",
    "dry", "duck", "duckling", "due", "dull", "dumpling", "during",
    "dust", "duty", "dye",
    "each", "ear", "early", "earn", "earth", "earthquake", "east",
    "eastern", "easy", "eat", "edge", "edit", "education", "effect",
    "effort", "egg", "either", "elder", "elect", "electric",
    "electronic", "elegant", "element", "elephant", "elevator",
    "else", "email", "embarrass", "embrace", "emerge", "emotion",
    "emperor", "employ", "empty", "enable", "encourage", "end",
    "enemy", "energy", "engine", "engineer", "enjoy", "enjoyable",
    "enough", "ensure", "enter", "entire", "entrance", "envelope",
    "environment", "envy", "equal", "equipment", "era", "error",
    "escape", "especially", "evening", "event", "ever", "every",
    "everybody", "everyone", "everything", "everywhere", "evidence",
    "evil", "exact", "examine", "example", "excellent", "except",
    "exchange", "excite", "excited", "exciting", "exclude", "excuse",
    "execute", "exercise", "exhaust", "exhibit", "exist", "exit",
    "expand", "expect", "expensive", "experience", "experiment",
    "expert", "explain", "explode", "explore", "export", "expose",
    "express", "extend", "extra", "extraordinary", "eye",
    "face", "fact", "factor", "factory", "fail", "failure", "fair",
    "fairly", "faith", "fall", "false", "fame", "familiar", "family",
    "famous", "fan", "fancy", "fantastic", "far", "fare", "farm",
    "farmer", "fashion", "fast", "fat", "fate", "father", "fault",
    "favour", "favourite", "fax", "fear", "feast", "feature", "fee",
    "feed", "feel", "feeling", "fellow", "female", "fence", "festival",
    "fetch", "fever", "few", "field", "fight", "figure", "file", "fill",
    "film", "final", "find", "fine", "finger", "finish", "fire",
    "firefighter", "firm", "first", "fish", "fit", "fix", "flag",
    "flame", "flash", "flashlight", "flat", "flee", "flesh", "flexible",
    "flight", "float", "flood", "floor", "flour", "flow", "flower",
    "flu", "fly", "focus", "fog", "fold", "folk", "follow", "fond",
    "food", "fool", "foot", "football", "for", "forbid", "force",
    "forecast", "forehead", "foreign", "forest", "forever", "forget",
    "forgive", "fork", "form", "former", "fort", "fortunate", "fortune",
    "forward", "found", "foundation", "fountain", "fox", "fragile",
    "free", "freedom", "freeze", "frequent", "fresh", "friend",
    "friendly", "friendship", "frighten", "frog", "from", "front",
    "frost", "frozen", "fruit", "fry", "fuel", "full", "fun", "function",
    "fund", "funny", "fur", "furniture", "further", "future",
}

# ---------------------------------------------------------------------------
# Hand-curated synonym / near-synonym pairs with Chinese distinction notes.
# Only pairs whose both sides exist in the PEP 2024 middle school word lists
# are included.
# ---------------------------------------------------------------------------

SYNONYM_PAIRS: list[tuple[str, str, str]] = [
    # --- Reuse elementary-level pairs that also appear in middle school ---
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
    ("sad", "unhappy", "sad 语义较强，指悲伤难过；unhappy 语气较轻，指不快乐、不满意。"),
    ("excited", "exciting", "excited 形容人（感到兴奋的）；exciting 形容事物（令人兴奋的）。"),
    ("study", "learn", "study 强调学习的过程（用功、钻研）；learn 强调学会、掌握的结果（learn to swim）。"),
    ("job", "work", "job 是可数名词，指一份工作、职业；work 不可数，指工作、劳动本身。"),
    ("house", "home", "house 指房屋建筑本身；home 指家，带有居住和情感归属的含义。"),
    ("begin", "start", "begin 与 start 都表示开始，常可互换；start 更口语化，还可表示“出发、启动”。"),
    ("choose", "pick", "choose 指从多个中挑选、做出选择；pick 指采摘、拾起，口语中也可表示挑选。"),
    ("spend", "pay", "spend 指花费时间或金钱（spend money/time on sth）；pay 指支付、付款（pay for sth）。"),
    ("bring", "take", "bring 指带来（朝说话人方向）；take 指带走（离开说话人方向）。"),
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
    ("usually", "sometimes", "usually 指通常、经常（频率高）；sometimes 指有时（频率低）。"),
    ("market", "supermarket", "market 指集市、市场；supermarket 指自选购物的大型超市。"),
    ("subject", "lesson", "subject 指学科、科目（如数学）；lesson 指一节课、课程内容。"),
    ("evening", "night", "evening 指傍晚到睡觉前的一段时间；night 指夜里，范围更晚。"),

    # --- Middle school level pairs ---
    ("accept", "receive", "accept 指主动地接受、收下（含同意、认可之意）；receive 指被动地收到、接到（未必接受）。"),
    ("achieve", "reach", "achieve 强调通过努力达成目标、获得成就；reach 指到达某处或达到某水平，更中性。"),
    ("advise", "suggest", "advise 指建议、劝告（较正式，可接 sb to do）；suggest 指提议、暗示（接 doing 或 that 从句）。"),
    ("alone", "lonely", "alone 指独自一人（客观状态，未必不快）；lonely 指孤独寂寞（主观感受，带有忧伤）。"),
    ("appear", "seem", "appear 指看起来（侧重外观给人以某种印象）；seem 指似乎、看来（侧重主观判断）。"),
    ("arrive", "reach", "arrive 后接 at/in（到达某地）；reach 是及物动词，直接接宾语（reach the station）。"),
    ("borrow", "lend", "borrow 指借入（borrow sth from sb）；lend 指借出（lend sth to sb）。"),
    ("bored", "boring", "bored 形容人（感到厌倦的）；boring 形容事物（令人厌倦的）。"),
    ("bright", "clever", "bright 指聪明的、反应快的（口语常用）；clever 指聪明的、灵巧的，也可指巧妙。"),
    ("carry", "take", "carry 指搬运、携带（carry a box）；take 指拿走、带去（take it away）。"),
    ("celebrate", "congratulate", "celebrate 指庆祝（节日、事件）；congratulate 指祝贺某人（congratulate sb on sth）。"),
    ("chance", "opportunity", "chance 偏偶然的、碰运气的（by chance）；opportunity 偏好的、可以利用的机会。"),
    ("clear", "clean", "clear 指清晰的、明白的；clean 指干净的、无污垢的。"),
    ("collect", "gather", "collect 指有计划地收集（collect stamps）；gather 指聚集、收集到一起，更随意。"),
    ("college", "university", "college 指学院、专科学校（可独立或属 university）；university 指综合性大学。"),
    ("communicate", "connect", "communicate 指交流、沟通信息；connect 指连接、相连（connect A to B）。"),
    ("compare", "contrast", "compare 指比较相似之处（compare with）；contrast 指对比差异之处。"),
    ("continue", "last", "continue 指继续、延续（动作）；last 指持续、维持（last for two hours）。"),
    ("create", "invent", "create 指创造（从无到有，偏艺术）；invent 指发明（偏科技、前所未有）。"),
    ("danger", "risk", "danger 指危险（in danger）；risk 指风险（含主动承担之意，take a risk）。"),
    ("decide", "determine", "decide 指决定（经过考虑后做出选择）；determine 指确定、决心（含坚定之意）。"),
    ("describe", "explain", "describe 指描述、描绘（describe sth to sb）；explain 指解释、说明原因。"),
    ("develop", "grow", "develop 指发展、开发（含渐进过程）；grow 指生长、增大（可指生物或抽象）。"),
    ("die", "kill", "die 指死亡（不及物，die of/from）；kill 指杀死、弄死（及物，kill sb）。"),
    ("discover", "invent", "discover 指发现（已存在但不为人知的事物）；invent 指发明（前所未有的事物）。"),
    ("dislike", "hate", "dislike 指不喜欢、厌恶（语气较轻）；hate 指憎恨、仇恨（语气更重）。"),
    ("doubt", "suspect", "doubt 指怀疑（倾向于否定）；suspect 指怀疑（倾向于肯定，猜想是）。"),
    ("drop", "fall", "drop 指丢下、使掉落（及物或不及物）；fall 指落下、跌倒（不及物，fall down）。"),
    ("enjoy", "like", "enjoy 指享受…的乐趣（enjoy doing）；like 指喜欢（like to do/doing）。"),
    ("environment", "surrounding", "environment 指环境（总称，含生态之意）；surrounding 指周围的事物（常用复数 surroundings）。"),
    ("especial", "special", "especially 尤其、特别（用于强调）；specially 专门地（表示目的）。"),
    ("famous", "well-known", "famous 指著名的（语气较强，广为人知）；well-known 指出名的、熟知的（语气较轻）。"),
    ("fear", "afraid", "fear 指恐惧（可作名词或动词）；afraid 指害怕的（表语形容词，be afraid of）。"),
    ("fight", "beat", "fight 指与…战斗、打架（fight against/with）；beat 指打败、战胜（beat sb）。"),
    ("final", "last", "final 指最终的、决定性的（final exam）；last 指最后的、上一个（last week）。"),
    ("find", "discover", "find 指找到（已存在之物）；discover 指发现（不为人知的事物）。"),
    ("fit", "suit", "fit 指大小合身（fit sb）；suit 指款式、颜色适合（suit sb）。"),
    ("funny", "interesting", "funny 指好笑的、滑稽的；interesting 指有趣的、引起兴趣的。"),
    ("gift", "present", "gift 指礼物（较正式）；present 指礼物（口语常用，birthday present）。"),
    ("happen", "occur", "happen 指发生（口语常用，happen to sb）；occur 指发生（较正式，occur to sb 想起）。"),
    ("hate", "dislike", "hate 指憎恨、仇恨（语气更重）；dislike 指不喜欢、厌恶（语气较轻）。"),
    ("healthy", "fit", "healthy 指健康的（无疾病）；fit 指健壮的（身体状态好，keep fit）。"),
    ("hear", "listen", "hear 强调听到的结果（听见）；listen 强调主动地听（倾听），常接 to。"),
    ("hill", "mountain", "hill 指小山、丘陵（较低）；mountain 指高山、山脉（较高）。"),
    ("hope", "wish", "hope 指希望（可实现，hope to do/that）；wish 指愿望（未必实现，wish to do/sb sth）。"),
    ("information", "news", "information 指信息（不可数，泛指资料）；news 指新闻、消息（不可数，新近发生）。"),
    ("injury", "wound", "injury 指伤害（日常通用，可指身体或感情）；wound 指伤口（尤指刀枪伤）。"),
    ("lay", "lie", "lay 指放置、产卵（及物，lay-laid-laid）；lie 指躺下、位于（不及物，lie-lay-lain）。"),
    ("lift", "raise", "lift 指举起（较重的物体，用力向上）；raise 指抬起、举起（长期或比喻义，raise prices）。"),
    ("look", "see", "look 指看（动作，look at）；see 指看见（结果，see a bird）。"),
    ("lose", "miss", "lose 指失去（无法找回，lose keys）；miss 指错过、发现丢了（miss the bus）。"),
    ("mean", "meaning", "mean 指意思是、意味着（动词）；meaning 指意思、含义（名词，the meaning of）。"),
    ("meet", "see", "meet 指遇见、会面（meet sb）；see 指看见、会见（see a doctor）。"),
    ("offer", "provide", "offer 指主动提供（offer sb sth，对方可拒绝）；provide 指供给（provide sb with sth）。"),
    ("ordinary", "common", "ordinary 指普通的、平凡的（不出众）；common 指常见的、共同的（common sense）。"),
    ("pleased", "pleasant", "pleased 形容人（感到高兴的，be pleased with）；pleasant 形容事物（令人愉快的）。"),
    ("prevent", "stop", "prevent 指预防、阻止（prevent sb from doing）；stop 指停止、阻止（stop doing/to do）。"),
    ("problem", "question", "problem 指问题、难题（需要解决）；question 指疑问（需要回答）。"),
    ("protect", "defend", "protect 指保护（日常通用，protect from）；defend 指防御、捍卫（较正式，defend against）。"),
    ("realize", "understand", "realize 指意识到、认识到（突然明白）；understand 指理解、明白（理性认知）。"),
    ("receive", "accept", "receive 指被动地收到、接到（未必接受）；accept 指主动地接受、收下（含同意、认可之意）。"),
    ("remember", "remind", "remember 指记得、记住（remember to do/doing）；remind 指提醒（remind sb to do/of sth）。"),
    ("repair", "fix", "repair 指修理（较正式，repair a car）；fix 指修理、固定（口语常用，fix the TV）。"),
    ("reply", "answer", "reply 指回答（较正式，reply to sb）；answer 指回答（通用，answer a question）。"),
    ("rob", "steal", "rob 指抢劫（rob sb of sth，抢人）；steal 指偷窃（steal sth from sb，偷物）。"),
    ("save", "keep", "save 指拯救、节省（save money/time）；keep 指保持、保留（keep doing sth）。"),
    ("search", "find", "search 指搜索、搜寻（search for sth）；find 指找到、发现（find sth）。"),
    ("share", "divide", "share 指分享、共用（share with sb）；divide 指划分、分配（divide into/among）。"),
    ("sick", "ill", "sick 指生病的（美式常用，可作定语）；ill 指生病的（英式常用，通常只作表语）。"),
    ("silent", "quiet", "silent 指沉默的、无声的（silent movie）；quiet 指安静的（quiet street）。"),
    ("smart", "clever", "smart 指聪明的、时髦的（美式口语）；clever 指聪明的、灵巧的（可指手段巧妙）。"),
    ("solve", "settle", "solve 指解决（问题、难题，solve a problem）；settle 指解决、安顿（settle a dispute/down）。"),
    ("sound", "voice", "sound 指声音（泛指任何声响）；voice 指嗓音（人或动物发出的声音）。"),
    ("spend", "cost", "spend 主语是人（spend money/time on sth）；cost 主语是物（cost sb $100）。"),
    ("steal", "rob", "steal 指偷窃（steal sth from sb，偷物）；rob 指抢劫（rob sb of sth，抢人）。"),
    ("stop", "pause", "stop 指停止（彻底终止，stop doing）；pause 指暂停（暂时的，pause for a moment）。"),
    ("suit", "fit", "suit 指款式、颜色适合（suit sb）；fit 指大小合身（fit sb）。"),
    ("sure", "certain", "sure 指确信的（主观判断，be sure of）；certain 指确定的（客观依据，be certain of）。"),
    ("terrified", "afraid", "terrified 指极度恐惧的（语气最强）；afraid 指害怕的（语气较轻，be afraid of）。"),
    ("trip", "journey", "trip 指短途旅行（往返，business trip）；journey 指长途旅行（单程，可指人生旅程）。"),
    ("trust", "believe", "trust 指信任（trust sb with sth）；believe 指相信（believe sb/sth）。"),
    ("try", "manage", "try 指尝试、努力（未必成功，try to do）；manage 指设法做到（成功，manage to do）。"),
    ("use", "used", "use 指使用（动词，use sth to do）；used 指习惯的（used to do 过去常常）。"),
    ("vacation", "holiday", "vacation 指假期（美式，summer vacation）；holiday 指假期、假日（英式，on holiday）。"),
    ("valuable", "precious", "valuable 指有价值的（valuable information）；precious 指珍贵的（precious time/memories）。"),
    ("wake", "awake", "wake 指醒来、唤醒（wake up）；awake 指醒着的（表语，be awake）。"),
    ("wonder", "wander", "wonder 指想知道、惊奇（I wonder why）；wander 指漫步、游荡（wander around）。"),
    ("worth", "valuable", "worth 指值得（表语，worth $10/doing）；valuable 指有价值的（valuable advice）。"),
    ("wound", "injury", "wound 指伤口（尤指刀枪伤）；injury 指伤害（日常通用，可指身体或感情）。"),
]


# ---------------------------------------------------------------------------
# Inflection rule engine — identical to enrich_pep_2024.py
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

def middle_entries(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Select all middle school word entries."""
    placeholders = ", ".join("?" for _ in PEP_2024_MIDDLE_ORDER)
    return conn.execute(
        f"SELECT id, lemma, normalized_lemma FROM word_entries "
        f"WHERE textbook_id IN ({placeholders}) ORDER BY id",
        list(PEP_2024_MIDDLE_ORDER),
    ).fetchall()


def is_middle(textbook_id: str) -> bool:
    return textbook_id in PEP_2024_MIDDLE_ORDER


def copy_rows_by_lemma(
    conn: sqlite3.Connection,
    table: str,
    columns: list[str],
    entries: list[sqlite3.Row],
    limit: int | None = None,
) -> int:
    """Copy rows from non-middle-school entries sharing the normalized lemma.

    Copies from elementary (old + 2024) and high school entries — a broader
    pool than enrich_pep_2024.py which excludes all pep-2024-* textbooks.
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
            f"WHERE e.normalized_lemma = ? AND e.textbook_id NOT IN ({MIDDLE_PLACEHOLDERS}) "
            f"ORDER BY t.id LIMIT {limit or -1}",
            [entry["normalized_lemma"], *PEP_2024_MIDDLE_ORDER],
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
    entries = middle_entries(conn)
    if not entries:
        raise SystemExit("no middle school entries found; run import_pep_2024_middle_vocabulary.py first")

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
        "form_generation_skipped_count": 0,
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
            "scripts/enrich_pep_2024_middle.py",
            "Rule-engine inflection candidates for PEP 2024 middle school entries",
            None,
            utc_now(),
            None,
            None,
            "unavailable",
            "pending",
            "lemminflect (and its numpy dependency) could not be installed in this environment; inflections for PEP 2024 middle school lemmas without existing form_enrichments rows are generated by the explicit regular-rule + irregular-table engine in scripts/enrich_pep_2024_middle.py. The irregular verb/noun/adjective tables are expanded with middle school vocabulary. All rows stay generated_pending and must be verified.",
        ),
    )
    for entry in entries:
        # reuse rows from any non-middle-school entry with the same lemma
        rows = conn.execute(
            f"SELECT f.part_of_speech, f.form_type, f.form, f.source_id, f.status, f.review_status, f.reason "
            "FROM form_enrichments f JOIN word_entries e ON e.id = f.entry_id "
            f"WHERE e.normalized_lemma = ? AND e.textbook_id NOT IN ({MIDDLE_PLACEHOLDERS}) "
            "ORDER BY f.id",
            [entry["normalized_lemma"], *PEP_2024_MIDDLE_ORDER],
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
            report["form_generation_skipped_count"] += 1
            continue
        for form_type, form, part_of_speech in generated:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO form_enrichments(entry_id, source_id, part_of_speech, form_type, form, status, review_status, reason) "
                "VALUES (?, ?, ?, ?, ?, 'generated_pending', 'pending', ?)",
                (entry["id"], FORM_RULES_SOURCE_ID, part_of_speech, form_type, form,
                 "Generated by the explicit rule engine in scripts/enrich_pep_2024_middle.py; verify against textbook context."),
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
            "scripts/enrich_pep_2024_middle.py",
            "Hand-curated synonym distinctions for PEP 2024 middle school entries",
            None,
            utc_now(),
            None,
            None,
            "unavailable",
            "pending",
            "Near-synonym pairs with Chinese usage distinctions, hand-curated for words in the PEP 2024 revision middle school books. "
            "Includes both elementary-level pairs (reused for continuity) and middle-school-level pairs. "
            "Rows stay pending until reviewed by a teacher.",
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
        f"Enriched {report['entries']} PEP 2024 middle school entries: "
        f"examples {report['examples_copied']}, form examples {report['form_examples_copied']}, "
        f"morphology {report['morphology_copied']}, mnemonics {report['mnemonics_copied']}, "
        f"forms copied {report['form_enrichments_copied']} / generated {report['form_enrichments_generated']}, "
        f"synonym rows {report['synonym_rows_inserted']}."
    )


if __name__ == "__main__":
    main()
