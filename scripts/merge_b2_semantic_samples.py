#!/usr/bin/env python3
"""Merge curated semantic image samples for remaining b2 words into
data/semantic-image-samples.json.

Only words that would otherwise produce poor/misleading image results from a
plain lemma query get a sample here (abstract nouns, phrasal verbs, ambiguous
terms). Concrete nouns (kangaroo, piano, beer, ...) keep the plain lemma query.
Entries are keyed by wordId; existing entries are preserved (no overwrite).
"""
import json
from pathlib import Path

SAMPLES_PATH = Path(__file__).resolve().parent.parent / "data" / "semantic-image-samples.json"

# wordId -> (scene, searchQuery, primaryIcon, secondaryIcon)
CURATED = {
    # ---- Unit 1 stragglers ----
    "pep-2019-b2-unit-1-image": (
        "A digital image of a landscape being edited on a monitor.", "photo editing software monitor image", "Smartphone", "Image"),
    "pep-2019-b2-unit-1-within": (
        "An arrow pointing to a spot inside a marked circle boundary.", "inside boundary circle marker arrow", "CircleDotDashed", "MapPin"),
    "pep-2019-b2-unit-1-worthwhile": (
        "A hiker at a summit feeling the climb was worth the effort.", "rewarding accomplishment summit sunrise hiker", "Medal", "MountainSnow"),

    # ---- Unit 2 (wildlife & environment) ----
    "pep-2019-b2-unit-2-adapt": (
        "A chameleon blending into its surroundings.", "chameleon camouflage blending nature", "Rabbit", "Leaf"),
    "pep-2019-b2-unit-2-adapt-to": (
        "A lizard changing colour to match its environment.", "chameleon changing color environment adaptation", "Rabbit", "Leaf"),
    "pep-2019-b2-unit-2-aware": (
        "A person noticing a change with an alert expression.", "person noticing paying attention aware", "Eye", "Lightbulb"),
    "pep-2019-b2-unit-2-aware-of": (
        "A person becoming conscious of a sign they walk past.", "noticing sign walking paying attention", "Eye", "TriangleAlert"),
    "pep-2019-b2-unit-2-authority": (
        "A police officer standing with authority on a street.", "police officer authority uniform", "Shield", "Building2"),
    "pep-2019-b2-unit-2-average": (
        "A bar chart with a highlighted mean line.", "average mean bar chart statistics", "Presentation", "Ruler"),
    "pep-2019-b2-unit-2-beauty": (
        "A scenic mountain lake reflecting a golden sunset.", "beautiful mountain lake sunset scenic", "MountainSnow", "Sparkles"),
    "pep-2019-b2-unit-2-bird-field-guide": (
        "An open bird field guide showing colourful bird illustrations.", "bird field guide book illustrations", "Book", "TreePine"),
    "pep-2019-b2-unit-2-concern": (
        "A person looking worried while reading bad news on a phone.", "worried person phone bad news concern", "TriangleAlert", "MessagesSquare"),
    "pep-2019-b2-unit-2-concerned": (
        "A worried face looking at an alarming report.", "worried expression concern alarm", "TriangleAlert", "UsersRound"),
    "pep-2019-b2-unit-2-concerned-about": (
        "People discussing an environmental problem with worry.", "worried discussion environment problem", "MessagesSquare", "Leaf"),
    "pep-2019-b2-unit-2-creature": (
        "A small woodland creature peeking from a burrow.", "small woodland animal creature burrow", "Rabbit", "Trees"),
    "pep-2019-b2-unit-2-day-and-night": (
        "The same landmark photographed at noon and at night.", "day and night cycle landscape sun moon", "Cloud", "Moon"),
    "pep-2019-b2-unit-2-die-out": (
        "A dodo skeleton in a museum showing a species gone extinct.", "extinct dodo museum species disappeared", "Shield", "Landmark"),
    "pep-2019-b2-unit-2-due": (
        "A calendar date circled as a deadline approaching.", "deadline calendar date due", "CalendarDays", "Timer"),
    "pep-2019-b2-unit-2-due-to": (
        "An arrow pointing from a cause to its effect.", "cause and effect arrow reason", "CircleDotDashed", "Lightbulb"),
    "pep-2019-b2-unit-2-effective": (
        "A team celebrating a goal that achieved the desired result.", "effective result success teamwork goal", "Trophy", "UsersRound"),
    "pep-2019-b2-unit-2-emotion": (
        "A set of faces showing surprise, joy, anger and sadness.", "facial expressions emotions surprise joy", "UsersRound", "HeartPulse"),
    "pep-2019-b2-unit-2-endanger": (
        "An animal in a shrinking wild area with a warning sign.", "endangered animal warning habitat shrinking", "TriangleAlert", "Rabbit"),
    "pep-2019-b2-unit-2-exist": (
        "A planet floating in space, proving life can exist.", "planet space existence earth", "Globe2", "Sparkles"),
    "pep-2019-b2-unit-2-extinct": (
        "A woolly mammoth skeleton displayed in a natural history museum.", "extinct woolly mammoth museum skeleton", "Shield", "Landmark"),
    "pep-2019-b2-unit-2-goods": (
        "Shelves stocked with goods for sale in a market.", "goods market shelves products for sale", "Package", "Building2"),
    "pep-2019-b2-unit-2-harmony": (
        "A musician playing in harmony with a choir.", "harmony musicians choir singing together", "Music", "UsersRound"),
    "pep-2019-b2-unit-2-herd": (
        "A herd of wild animals grazing across a plain.", "herd wild animals grazing plain", "Rabbit", "Trees"),
    "pep-2019-b2-unit-2-hunt": (
        "A hunter tracking an animal through tall grass with binoculars.", "hunter tracking wildlife binoculars", "Binoculars", "Trees"),
    "pep-2019-b2-unit-2-hunter": (
        "A hunter walking through the forest at dawn.", "hunter forest dawn walking", "Binoculars", "Trees"),
    "pep-2019-b2-unit-2-illegal": (
        "A hand placing a red no-entry sign over a forbidden act.", "illegal forbidden no entry sign", "TriangleAlert", "Shield"),
    "pep-2019-b2-unit-2-illegally": (
        "A masked figure breaking a rule under cover of darkness.", "illegal activity mask darkness rule breaking", "TriangleAlert", "Shield"),
    "pep-2019-b2-unit-2-immediately": (
        "A hand pressing a button that lights up instantly.", "immediate instant button press now", "Timer", "Lightbulb"),
    "pep-2019-b2-unit-2-insect": (
        "A close-up of a beetle on a green leaf.", "insect beetle closeup leaf", "Rabbit", "Leaf"),
    "pep-2019-b2-unit-2-intend": (
        "A person writing a plan of goals they intend to do.", "intention plan goals notebook writing", "NotebookPen", "Lightbulb"),
    "pep-2019-b2-unit-2-living": (
        "A thriving green tree showing signs of life.", "living tree green life thriving", "TreePine", "Leaf"),
    "pep-2019-b2-unit-2-make-out": (
        "A person squinting to make out a distant figure in fog.", "seeing through fog distant figure squinting", "Eye", "Cloud"),
    "pep-2019-b2-unit-2-make-progress": (
        "A hiker advancing up a path, leaving earlier steps behind.", "progress forward advancement path climbing", "Footprints", "Mountain"),
    "pep-2019-b2-unit-2-mass": (
        "A large crowd forming a dense mass in a square.", "large crowd mass of people", "UsersRound", "Building2"),
    "pep-2019-b2-unit-2-measure": (
        "Hands using a tape measure on a wooden plank.", "tape measure measuring ruler", "Ruler", "Wrench"),
    "pep-2019-b2-unit-2-neighbourhood": (
        "A friendly residential neighbourhood street with houses.", "neighbourhood residential street houses", "House", "Trees"),
    "pep-2019-b2-unit-2-net": (
        "A fishing net drying on a dock.", "fishing net dock", "LifeBuoy", "Droplets"),
    "pep-2019-b2-unit-2-observe": (
        "A scientist observing animals through binoculars in the field.", "scientist observing binoculars field research", "Binoculars", "Search"),
    "pep-2019-b2-unit-2-on-average": (
        "A ruler showing the middle point of a line of data.", "average middle point statistics", "Ruler", "Presentation"),
    "pep-2019-b2-unit-2-on-earth": (
        "The planet Earth seen from space.", "planet earth from space", "Globe2", "Sparkles"),
    "pep-2019-b2-unit-2-plain": (
        "A vast flat grassland plain stretching to the horizon.", "flat grassland plain horizon", "Trees", "Mountain"),
    "pep-2019-b2-unit-2-poster": (
        "A wall of colourful event posters.", "posters wall event advertising", "PenLine", "Building2"),
    "pep-2019-b2-unit-2-pressure": (
        "A stressed person holding their head under pressure at a desk.", "stress pressure overwhelmed desk", "HeartPulse", "Timer"),
    "pep-2019-b2-unit-2-prince": (
        "A young prince in royal robes at a palace.", "prince royal palace crown", "Crown", "Landmark"),
    "pep-2019-b2-unit-2-profit": (
        "A rising graph showing growing profit.", "profit growth rising graph money", "CircleDollarSign", "TrendingUp"),
    "pep-2019-b2-unit-2-rate": (
        "A gauge showing a measured rate on a dial.", "rate gauge dial speed measurement", "Ruler", "Timer"),
    "pep-2019-b2-unit-2-rating": (
        "A five-star rating being filled in on a review form.", "star rating review five stars", "Trophy", "Sparkles"),
    "pep-2019-b2-unit-2-recover": (
        "A person recovering from illness resting in bed.", "recovering illness rest bed recovery", "HeartPulse", "BriefcaseMedical"),
    "pep-2019-b2-unit-2-reduce": (
        "A downward arrow showing a decrease in waste.", "reduce decrease downward arrow waste", "TrendingDown", "Leaf"),
    "pep-2019-b2-unit-2-remind": (
        "A sticky note on a fridge reminding someone to do a task.", "reminder sticky note memory task", "NotebookPen", "Lightbulb"),
    "pep-2019-b2-unit-2-remind-sb-of-sb-sth": (
        "An old photograph triggering a nostalgic memory.", "memory nostalgia old photograph reminiscent", "Brain", "Sparkles"),
    "pep-2019-b2-unit-2-remove": (
        "A hand erasing a mark from a whiteboard.", "erasing removing whiteboard", "PenTool", "TriangleAlert"),
    "pep-2019-b2-unit-2-sacred": (
        "A sacred temple glowing with morning light.", "sacred temple religious holy", "Landmark", "Sparkles"),
    "pep-2019-b2-unit-2-search-for": (
        "A magnifying glass scanning a map for a location.", "searching magnifying glass map find", "Search", "Map"),
    "pep-2019-b2-unit-2-shoot": (
        "A photographer raising a camera to shoot a photo.", "photographer shooting camera photo", "Camera", "Eye"),
    "pep-2019-b2-unit-2-skin": (
        "A close-up of skin texture under warm light.", "skin texture closeup", "Droplets", "Sparkles"),
    "pep-2019-b2-unit-2-species": (
        "A field guide page showing many species of birds.", "species bird guide variety", "TreePine", "Rabbit"),
    "pep-2019-b2-unit-2-stir": (
        "A wooden spoon stirring soup in a pot.", "stirring soup pot wooden spoon", "Flame", "Coffee"),
    "pep-2019-b2-unit-2-stir-up": (
        "A stick stirring up dust and leaves.", "stirring up dust wind leaves", "Flame", "Cloud"),
    "pep-2019-b2-unit-2-threat": (
        "Dark storm clouds gathering as a threat on the horizon.", "threat storm clouds danger", "TriangleAlert", "CloudLightning"),
    "pep-2019-b2-unit-2-threaten": (
        "A snarling animal threatening an intruder.", "threatening snarl animal danger", "TriangleAlert", "Rabbit"),
    "pep-2019-b2-unit-2-tibet": (
        "The high plateau of Tibet with prayer flags.", "Tibet plateau prayer flags mountains", "MountainSnow", "Landmark"),
    "pep-2019-b2-unit-2-tibetan": (
        "A Tibetan antelope on the high plateau.", "Tibetan antelope plateau", "Rabbit", "MountainSnow"),
    "pep-2019-b2-unit-2-under-pressure": (
        "A diver working under the pressure of deep water.", "under pressure diver deep water", "HeartPulse", "LifeBuoy"),
    "pep-2019-b2-unit-2-unusual": (
        "A strangely shaped building that stands out as unusual.", "unusual strange building design", "Building2", "Sparkles"),
    "pep-2019-b2-unit-2-watch-over": (
        "A shepherd watching over a flock of sheep.", "shepherd watching sheep flock", "UsersRound", "Trees"),
    "pep-2019-b2-unit-2-yangtze-river-dolphin": (
        "The baiji, a Yangtze River dolphin, in murky water.", "Yangtze River dolphin baiji", "LifeBuoy", "Droplets"),
    "pep-2019-b2-unit-2-alarm": (
        "An alarm clock ringing loudly on a bedside table.", "alarm clock ringing", "Timer", "Smartphone"),
    "pep-2019-b2-unit-2-alarming": (
        "A red warning alarm flashing an alarming alert.", "alarming warning alert red flashing", "TriangleAlert", "Timer"),
    "pep-2019-b2-unit-2-attack": (
        "An animal lunging in a sudden attack.", "animal attack lunge danger", "TriangleAlert", "Shield"),
    "pep-2019-b2-unit-5-performer": (
        "A performer bowing on stage after a show.", "performer stage bow show", "Mic", "Sparkles"),

    # ---- Unit 3 (the Internet) ----
    "pep-2019-b2-unit-3-access": (
        "A hand unlocking access to a digital door on a screen.", "access unlock digital gate", "KeyRound", "Smartphone"),
    "pep-2019-b2-unit-3-account": (
        "A user profile account page on a phone.", "account user profile login", "UsersRound", "Smartphone"),
    "pep-2019-b2-unit-3-author": (
        "An author signing books at a desk.", "author writer signing books", "PenLine", "NotebookPen"),
    "pep-2019-b2-unit-3-benefit": (
        "Two people gaining mutual benefit from a handshake.", "mutual benefit advantage handshake", "HandHeart", "UsersRound"),
    "pep-2019-b2-unit-3-blog-post": (
        "A laptop showing a blog post being written.", "blog post laptop writing article", "PenLine", "Smartphone"),
    "pep-2019-b2-unit-3-blogger": (
        "A blogger recording a video at a desk.", "blogger vlogger recording desk", "Mic", "Smartphone"),
    "pep-2019-b2-unit-3-button": (
        "A finger pressing a button on a keyboard.", "button press keyboard", "Smartphone", "CircleDotDashed"),
    "pep-2019-b2-unit-3-case": (
        "A briefcase sitting on an office desk.", "briefcase case office", "Package", "Building2"),
    "pep-2019-b2-unit-3-cash": (
        "A hand holding a stack of cash bills.", "cash money bills stack", "CircleDollarSign", "CreditCard"),
    "pep-2019-b2-unit-3-charity": (
        "People donating to a charity collection box.", "charity donation volunteer collection", "HandHeart", "UsersRound"),
    "pep-2019-b2-unit-3-chat": (
        "Two friends chatting over coffee at a cafe.", "chatting friends conversation cafe", "MessagesSquare", "Coffee"),
    "pep-2019-b2-unit-3-click": (
        "A cursor arrow clicking on a web page.", "click cursor mouse webpage", "Smartphone", "CircleDotDashed"),
    "pep-2019-b2-unit-3-conference": (
        "People attending a technology conference on stage.", "conference presentation audience stage", "Presentation", "UsersRound"),
    "pep-2019-b2-unit-3-confirm": (
        "A green checkmark confirming an action on a form.", "confirm checkmark approval done", "CircleCheck", "Smartphone"),
    "pep-2019-b2-unit-3-cyberbully": (
        "A teenager looking upset at cruel messages on a phone.", "cyberbullying cruel messages phone upset", "TriangleAlert", "MessagesSquare"),
    "pep-2019-b2-unit-3-define": (
        "A dictionary entry defining the meaning of a word.", "dictionary definition meaning word", "ScrollText", "Search"),
    "pep-2019-b2-unit-3-discount": (
        "A red discount tag on a product in a store.", "discount sale price tag shopping", "CircleDollarSign", "CreditCard"),
    "pep-2019-b2-unit-3-distance": (
        "A long road stretching into the distance.", "distance road horizon far", "Map", "Mountain"),
    "pep-2019-b2-unit-3-embarrassing": (
        "A person covering their face in an embarrassing moment.", "embarrassing awkward facepalm", "UsersRound", "HeartPulse"),
    "pep-2019-b2-unit-3-engine": (
        "A car engine with its hood open.", "car engine under hood", "Flame", "Building2"),
    "pep-2019-b2-unit-3-false": (
        "A red X marking an answer as false.", "false wrong cross mark", "CircleX", "TriangleAlert"),
    "pep-2019-b2-unit-3-familiar": (
        "A person recognising a familiar face and waving hello.", "familiar recognisable greeting waving", "UsersRound", "Sparkles"),
    "pep-2019-b2-unit-3-file": (
        "A stack of files in labelled folders.", "files folders documents organized", "ScrollText", "Package"),
    "pep-2019-b2-unit-3-function": (
        "A calculator performing a mathematical function.", "function calculator math formula", "CircleDashed", "Presentation"),
    "pep-2019-b2-unit-3-go-through": (
        "A person going through a pile of paperwork.", "going through paperwork documents review", "ScrollText", "PenLine"),
    "pep-2019-b2-unit-3-guideline": (
        "A list of guidelines on an instruction sheet.", "guidelines rules instructions list", "ScrollText", "Lightbulb"),
    "pep-2019-b2-unit-3-identity": (
        "An identity badge with a photo and name.", "identity badge photo name", "UsersRound", "Smartphone"),
    "pep-2019-b2-unit-3-identity-card": (
        "A person showing their identity card.", "identity card ID photo", "CreditCard", "UsersRound"),
    "pep-2019-b2-unit-3-in-shape": (
        "An athlete working out to stay in shape.", "fitness workout in shape athlete", "Dumbbell", "HeartPulse"),
    "pep-2019-b2-unit-3-inspire": (
        "A person inspired by a sunrise, arms open on a mountaintop.", "inspired motivation sunrise mountaintop", "Lightbulb", "Sparkles"),
    "pep-2019-b2-unit-3-keep-in-mind": (
        "A brain with a reminder note, keeping a fact in mind.", "keep in mind memory reminder brain", "Brain", "NotebookPen"),
    "pep-2019-b2-unit-3-keep-sb-company": (
        "Two friends sitting together keeping each other company.", "companionship friends together company", "UsersRound", "HandHeart"),
    "pep-2019-b2-unit-3-keep-track-of": (
        "A checklist and chart used to keep track of progress.", "keep track progress checklist chart", "Presentation", "NotebookPen"),
    "pep-2019-b2-unit-3-make-fun-of": (
        "A group laughing and teasing one embarrassed friend.", "teasing making fun laughing group", "MessagesSquare", "UsersRound"),
    "pep-2019-b2-unit-3-network": (
        "A network diagram connecting nodes across the globe.", "network connection nodes global", "Globe2", "CircleDotDashed"),
    "pep-2019-b2-unit-3-now-that": (
        "A clock at the present moment as time moves on.", "now present moment clock time", "Timer", "CircleDotDashed"),
    "pep-2019-b2-unit-3-particular": (
        "One particular item highlighted among many on a shelf.", "particular specific one highlighted", "CircleDotDashed", "Search"),
    "pep-2019-b2-unit-3-plus": (
        "A plus sign joining two numbers together.", "plus sign math addition", "CircleDashed", "Sparkles"),
    "pep-2019-b2-unit-3-press": (
        "Journalists with cameras at a press conference.", "press conference journalists cameras", "Mic", "Camera"),
    "pep-2019-b2-unit-3-privacy": (
        "A lock protecting a phone screen for privacy.", "privacy lock security phone", "Shield", "Smartphone"),
    "pep-2019-b2-unit-3-province": (
        "A map highlighting one province of a country.", "province map region highlighted", "Map", "Landmark"),
    "pep-2019-b2-unit-3-resident": (
        "A resident watering plants outside their home.", "resident homeowner neighbourhood garden", "House", "Trees"),
    "pep-2019-b2-unit-3-rude": (
        "A person rudely cutting ahead in a queue.", "rude impolite cutting queue", "TriangleAlert", "UsersRound"),
    "pep-2019-b2-unit-3-search-engine": (
        "A search engine results page on a laptop.", "search engine results page", "Search", "Smartphone"),
    "pep-2019-b2-unit-3-software": (
        "A developer writing software code on a screen.", "software code programming screen", "Smartphone", "PenTool"),
    "pep-2019-b2-unit-3-stream": (
        "A laptop showing a live streaming broadcast.", "live streaming broadcast video", "Play", "Smartphone"),
    "pep-2019-b2-unit-3-stuck": (
        "A car stuck in mud with wheels spinning.", "stuck car mud wheels", "TriangleAlert", "Flame"),
    "pep-2019-b2-unit-3-surf": (
        "A surfer riding a wave at the beach.", "surfer surfing wave beach", "LifeBuoy", "Droplets"),
    "pep-2019-b2-unit-3-target": (
        "An archery target with an arrow in the centre.", "target archery bullseye arrow", "CircleDotDashed", "Search"),
    "pep-2019-b2-unit-3-the-world-wide-web": (
        "A globe covered with network lines representing the web.", "world wide web global network", "Globe2", "CircleDotDashed"),
    "pep-2019-b2-unit-3-theft": (
        "A thief slipping away with a stolen bag.", "theft stealing thief", "Shield", "TriangleAlert"),
    "pep-2019-b2-unit-3-tip": (
        "A helpful tip note with a lightbulb icon.", "tip advice helpful lightbulb", "Lightbulb", "NotebookPen"),
    "pep-2019-b2-unit-3-tough": (
        "A climber facing a tough rocky ascent.", "tough difficult climb rock", "Mountain", "Flame"),
    "pep-2019-b2-unit-3-troll": (
        "An online troll hiding behind a screen posting hateful comments.", "online troll hateful comments screen", "MessagesSquare", "Shield"),
    "pep-2019-b2-unit-3-update": (
        "A phone screen showing a software update being installed.", "software update phone progress", "Smartphone", "CircleDashed"),
    "pep-2019-b2-unit-3-upset": (
        "A person looking upset after a disappointing message.", "upset disappointed sad person", "HeartPulse", "TriangleAlert"),
    "pep-2019-b2-unit-3-wi-fi": (
        "A wi-fi signal icon on a device connecting to the internet.", "wi-fi signal internet connection", "Smartphone", "Globe2"),

    # ---- Unit 4 (history & culture) ----
    "pep-2019-b2-unit-4-achievement": (
        "A graduate raising a certificate in triumph.", "achievement success certificate graduate", "Trophy", "GraduationCap"),
    "pep-2019-b2-unit-4-achilles-heel": (
        "An arrow pointing at a vulnerable weak spot in a shield.", "weak spot vulnerability achilles heel", "Shield", "TriangleAlert"),
    "pep-2019-b2-unit-4-amount": (
        "A measuring cup showing an exact amount of flour.", "amount quantity measuring cup", "Ruler", "Package"),
    "pep-2019-b2-unit-4-ancestor": (
        "A family tree portrait of ancestors in an old album.", "ancestors family tree old portrait", "UsersRound", "ScrollText"),
    "pep-2019-b2-unit-4-announce": (
        "A mayor making an announcement at a podium.", "announcing announcement podium speaker", "Mic", "UsersRound"),
    "pep-2019-b2-unit-4-approach": (
        "A road winding closer as one approaches a city.", "approaching city road closer", "Map", "Building2"),
    "pep-2019-b2-unit-4-as-well-as": (
        "Two items joined together as well as each other.", "and together as well as both", "CircleDashed", "Sparkles"),
    "pep-2019-b2-unit-4-belong": (
        "A key that belongs to its own lock.", "belonging key lock match", "CircleDotDashed", "House"),
    "pep-2019-b2-unit-4-belong-to": (
        "A flag belonging to its country on a pole.", "belong to flag country ownership", "Landmark", "Globe2"),
    "pep-2019-b2-unit-4-break-away-from-sb-sth": (
        "A person breaking free from a chain, breaking away.", "breaking free chains freedom escape", "Footprints", "Shield"),
    "pep-2019-b2-unit-4-charge": (
        "A phone plugged in and charging.", "charging phone battery cable", "Smartphone", "Flame"),
    "pep-2019-b2-unit-4-chief": (
        "A tribal chief wearing a ceremonial headdress.", "chief tribal leader ceremonial", "Crown", "UsersRound"),
    "pep-2019-b2-unit-4-confucius": (
        "A statue of Confucius in a temple courtyard.", "Confucius statue temple", "Landmark", "ScrollText"),
    "pep-2019-b2-unit-4-conquer": (
        "A soldier planting a flag on a conquered peak.", "conquer victory flag summit", "Mountain", "Flag"),
    "pep-2019-b2-unit-4-county": (
        "A map of a county with its boundary marked.", "county map boundary region", "Map", "Landmark"),
    "pep-2019-b2-unit-4-crowd": (
        "A large crowd gathered at a festival.", "crowd festival people gathered", "UsersRound", "Sparkles"),
    "pep-2019-b2-unit-4-currency": (
        "Notes and coins of different currencies.", "currency money banknotes coins", "CircleDollarSign", "CreditCard"),
    "pep-2019-b2-unit-4-custom": (
        "People celebrating a traditional local custom.", "custom tradition celebration cultural", "UsersRound", "Sparkles"),
    "pep-2019-b2-unit-4-defence": (
        "A castle wall built for defence against attack.", "defence castle wall protection", "Shield", "Castle"),
    "pep-2019-b2-unit-4-descendant": (
        "A child standing beside a portrait of their ancestor.", "descendant child ancestor family line", "UsersRound", "House"),
    "pep-2019-b2-unit-4-dot": (
        "A single dot standing on a blank page.", "dot point small mark", "CircleDotDashed", "Search"),
    "pep-2019-b2-unit-4-eager": (
        "A student raising a hand eagerly to answer.", "eager student raising hand", "GraduationCap", "Lightbulb"),
    "pep-2019-b2-unit-4-ensure": (
        "A person double-checking a list to ensure nothing is missed.", "ensure check verify list", "CircleCheck", "NotebookPen"),
    "pep-2019-b2-unit-4-evidence": (
        "A detective holding evidence in a labelled bag.", "evidence detective investigation bag", "Search", "Shield"),
    "pep-2019-b2-unit-4-fascinating": (
        "A person gazing in fascination at a glowing crystal.", "fascinating amazing wonder crystal", "Sparkles", "Eye"),
    "pep-2019-b2-unit-4-feast": (
        "A banquet table filled with a feast of dishes.", "feast banquet food table", "Flame", "UsersRound"),
    "pep-2019-b2-unit-4-gallery": (
        "Visitors walking through an art gallery.", "art gallery paintings museum", "Landmark", "Palette"),
    "pep-2019-b2-unit-4-generous": (
        "A generous person giving food to someone in need.", "generous giving charity kindness", "HandHeart", "UsersRound"),
    "pep-2019-b2-unit-4-greet": (
        "Two people greeting each other with a handshake.", "greeting handshake hello welcome", "UsersRound", "HandHeart"),
    "pep-2019-b2-unit-4-heel": (
        "A foot with its heel lifting off the ground mid-step.", "heel foot walking", "Footprints", "PersonStanding"),
    "pep-2019-b2-unit-4-honey": (
        "A jar of golden honey with a honey dipper.", "honey jar golden dipper", "Flame", "Droplets"),
    "pep-2019-b2-unit-4-individual": (
        "A single individual standing apart from a crowd.", "individual single person alone", "PersonStanding", "UsersRound"),
    "pep-2019-b2-unit-4-keep-your-eyes-open-for": (
        "A lookout scanning the horizon with sharp eyes.", "watchful lookout scanning horizon eyes", "Eye", "Binoculars"),
    "pep-2019-b2-unit-4-landscape": (
        "A wide natural landscape with mountains and a river.", "landscape nature mountains river view", "MountainSnow", "Trees"),
    "pep-2019-b2-unit-4-legal": (
        "A judge's gavel resting on legal documents.", "legal law gavel documents", "Landmark", "Shield"),
    "pep-2019-b2-unit-4-location": (
        "A map pin marking the location of a place.", "location map pin place", "MapPin", "Map"),
    "pep-2019-b2-unit-4-mansion": (
        "A grand mansion with tall columns and gardens.", "mansion grand house estate", "House", "Landmark"),
    "pep-2019-b2-unit-4-military": (
        "Soldiers marching in a military formation.", "military soldiers marching", "Shield", "Landmark"),
    "pep-2019-b2-unit-4-nearby": (
        "A nearby shop visible just across the street.", "nearby close distance street shop", "MapPin", "Building2"),
    "pep-2019-b2-unit-4-ocean": (
        "The wide blue ocean stretching to the horizon.", "ocean sea waves horizon", "LifeBuoy", "Droplets"),
    "pep-2019-b2-unit-4-philosophy": (
        "A marble statue of a philosopher deep in thought.", "philosophy philosopher statue thinking", "Brain", "Landmark"),
    "pep-2019-b2-unit-4-poet": (
        "A poet writing verses at a candlelit desk.", "poet writing poetry candle desk", "PenLine", "ScrollText"),
    "pep-2019-b2-unit-4-port": (
        "A busy port with ships docked at the harbour.", "port harbour ships docked", "LifeBuoy", "Building2"),
    "pep-2019-b2-unit-4-position": (
        "A chess piece being placed into position on the board.", "position chess piece board", "CircleDotDashed", "Ruler"),
    "pep-2019-b2-unit-4-pub": (
        "A traditional English pub with a hanging sign.", "pub traditional english tavern sign", "Coffee", "Building2"),
    "pep-2019-b2-unit-4-puzzle": (
        "Hands assembling pieces of a jigsaw puzzle.", "jigsaw puzzle pieces assembling", "CircleDotDashed", "Brain"),
    "pep-2019-b2-unit-4-roar": (
        "A lion roaring with an open mouth.", "lion roaring open mouth", "TriangleAlert", "Rabbit"),
    "pep-2019-b2-unit-4-roll": (
        "A ball rolling along the ground.", "ball rolling motion", "CircleDotDashed", "Footprints"),
    "pep-2019-b2-unit-4-scent": (
        "A flower releasing a sweet scent on the breeze.", "flower scent fragrance blossom", "Leaf", "Sparkles"),
    "pep-2019-b2-unit-4-sensory": (
        "A hand touching a texture, engaging the senses.", "senses touch sensory texture hand", "Eye", "HandHeart"),
    "pep-2019-b2-unit-4-snack": (
        "A plate of healthy snacks on a table.", "snack food plate healthy", "Flame", "Coffee"),
    "pep-2019-b2-unit-4-stew": (
        "A warm bowl of meat and vegetable stew.", "stew meat vegetable bowl", "Flame", "Coffee"),
    "pep-2019-b2-unit-4-striking": (
        "A striking red building standing out against grey.", "striking vivid standout colourful building", "Sparkles", "Building2"),
    "pep-2019-b2-unit-4-surround": (
        "A house surrounded by forest on all sides.", "surrounded forest house around", "House", "Trees"),
    "pep-2019-b2-unit-4-transition": (
        "A bridge marking a transition between two landscapes.", "transition change bridge between", "Footprints", "CircleDashed"),
    "pep-2019-b2-unit-4-wine": (
        "A glass of red wine beside a bottle.", "red wine glass bottle", "Droplets", "Flame"),

    # ---- Unit 5 (music & the arts) ----
    "pep-2019-b2-unit-5-absorbed-in-sth-sb": (
        "A person completely absorbed in reading a book.", "absorbed focused reading book engrossed", "Brain", "NotebookPen"),
    "pep-2019-b2-unit-5-ache": (
        "A person holding their head in pain with a headache.", "ache headache pain holding head", "HeartPulse", "Bandage"),
    "pep-2019-b2-unit-5-addition": (
        "A plus sign adding two numbers on a blackboard.", "addition math plus numbers blackboard", "CircleDashed", "Presentation"),
    "pep-2019-b2-unit-5-aim": (
        "An archer taking aim at a target.", "aim archery target arrow", "CircleDotDashed", "Search"),
    "pep-2019-b2-unit-5-altogether": (
        "A family altogether in a group photo.", "altogether together family group photo", "UsersRound", "House"),
    "pep-2019-b2-unit-5-assume": (
        "A person making an assumption with a thought bubble.", "assume assumption thought thinking", "Brain", "Lightbulb"),
    "pep-2019-b2-unit-5-award": (
        "A golden award trophy on a stage.", "award trophy golden ceremony", "Trophy", "Medal"),
    "pep-2019-b2-unit-5-being": (
        "A human being standing silhouetted against the sun.", "human being person silhouette", "PersonStanding", "Sparkles"),
    "pep-2019-b2-unit-5-capable": (
        "A skilled craftsman proving himself capable at work.", "capable skilled competent craftsmanship", "Medal", "PenTool"),
    "pep-2019-b2-unit-5-classical": (
        "A classical music concert with an orchestra.", "classical music orchestra concert", "Music", "Piano"),
    "pep-2019-b2-unit-5-composition": (
        "A sheet of musical composition with notes.", "composition sheet music notes", "ScrollText", "Music"),
    "pep-2019-b2-unit-5-conductor": (
        "An orchestra conductor leading with a baton.", "conductor orchestra baton leading", "Music", "UsersRound"),
    "pep-2019-b2-unit-5-cure": (
        "Medicine and a stethoscope offering a cure.", "cure medicine treatment healing", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-b2-unit-5-disease": (
        "A microscope view of cells under disease.", "disease cells microscope virus", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-b2-unit-5-enable": (
        "A wheelchair ramp enabling access for everyone.", "enable access ramp accessibility", "PersonStanding", "Lightbulb"),
    "pep-2019-b2-unit-5-energy": (
        "A bolt of electric energy crackling.", "energy electric lightning spark", "Flame", "CloudLightning"),
    "pep-2019-b2-unit-5-equipment": (
        "Sports equipment laid out on a gym floor.", "sports equipment gym gear", "Dumbbell", "Medal"),
    "pep-2019-b2-unit-5-fall-in-love-with": (
        "A couple walking hand in hand, falling in love.", "fall in love couple romantic hand in hand", "HeartPulse", "UsersRound"),
    "pep-2019-b2-unit-5-from-then-on": (
        "A timeline with an arrow pointing from one point onward.", "from then on timeline onward arrow", "Footprints", "Timer"),
    "pep-2019-b2-unit-5-get-through": (
        "A person getting through a difficult obstacle course.", "get through overcome obstacle course", "Footprints", "Mountain"),
    "pep-2019-b2-unit-5-gradual": (
        "A plant growing gradually through visible stages.", "gradual growth plant stages progress", "TreePine", "Footprints"),
    "pep-2019-b2-unit-5-hip-hop": (
        "A hip-hop dancer performing with urban style.", "hip hop dancer urban music", "Music", "PersonStanding"),
    "pep-2019-b2-unit-5-impact": (
        "A meteor impact creating a crater in the ground.", "impact meteor crater collision", "CircleDotDashed", "Flame"),
    "pep-2019-b2-unit-5-in-addition-to-sb-sth": (
        "An extra item added on top of what already exists.", "in addition extra add on", "CircleDashed", "Package"),
    "pep-2019-b2-unit-5-lean": (
        "A person leaning against a wall casually.", "lean against wall posture", "PersonStanding", "House"),
    "pep-2019-b2-unit-5-metaphor": (
        "An open book with words transforming into a picture.", "metaphor language figure of speech book", "ScrollText", "Sparkles"),
    "pep-2019-b2-unit-5-moreover": (
        "An arrow adding one more point to a list.", "moreover furthermore addition list", "CircleDashed", "NotebookPen"),
    "pep-2019-b2-unit-5-nowadays": (
        "A modern city street scene of today.", "nowadays modern city today street", "Building2", "Timer"),
    "pep-2019-b2-unit-5-onto": (
        "A foot stepping onto the first rung of a ladder.", "step onto ladder rung climbing", "Footprints", "PersonStanding"),
    "pep-2019-b2-unit-5-opportunity": (
        "An open door with light shining as an opportunity.", "opportunity open door light chance", "Lightbulb", "Sparkles"),
    "pep-2019-b2-unit-5-ordinary": (
        "An ordinary everyday street scene with no special features.", "ordinary everyday normal street", "Building2", "PersonStanding"),
    "pep-2019-b2-unit-5-original": (
        "The original handwritten manuscript of a work.", "original manuscript handwritten first", "ScrollText", "PenLine"),
    "pep-2019-b2-unit-5-outline": (
        "An outline drawing of a face sketched in pencil.", "outline sketch drawing pencil lines", "PenTool", "ScrollText"),
    "pep-2019-b2-unit-5-perform": (
        "A performer performing on a brightly lit stage.", "perform performer stage lights", "Mic", "Sparkles"),
    "pep-2019-b2-unit-5-performance": (
        "A live theatre performance with actors on stage.", "performance theatre stage actors", "Mic", "UsersRound"),
    "pep-2019-b2-unit-5-personification": (
        "A clock with a human face, personifying time.", "personification giving human traits object", "Sparkles", "Brain"),
    "pep-2019-b2-unit-5-phenomenon": (
        "A natural phenomenon like an aurora in the sky.", "natural phenomenon aurora northern lights", "Sparkles", "CloudLightning"),
    "pep-2019-b2-unit-5-previous": (
        "A back arrow pointing to the previous page.", "previous back arrow page before", "Footprints", "CircleDashed"),
    "pep-2019-b2-unit-5-prove": (
        "A scientist proving a theory with an experiment.", "prove evidence experiment science", "Lightbulb", "Search"),
    "pep-2019-b2-unit-5-rap": (
        "A rapper performing with a microphone.", "rap rapper microphone music", "Mic", "Music"),
    "pep-2019-b2-unit-5-reaction": (
        "A person's surprised reaction to a result.", "reaction surprised expression result", "HeartPulse", "UsersRound"),
    "pep-2019-b2-unit-5-relief": (
        "A person sighing in relief after finishing a task.", "relief sigh relaxed finished", "HeartPulse", "Sparkles"),
    "pep-2019-b2-unit-5-repetition": (
        "A repeating pattern of identical shapes in a row.", "repetition repeat pattern shapes", "CircleDotDashed", "Ruler"),
    "pep-2019-b2-unit-5-rhetorical": (
        "A speaker making a powerful rhetorical point to a crowd.", "rhetorical speech orator crowd", "Mic", "UsersRound"),
    "pep-2019-b2-unit-5-romantic": (
        "A romantic couple watching a sunset together.", "romantic couple sunset love", "HeartPulse", "Sparkles"),
    "pep-2019-b2-unit-5-satisfaction": (
        "A person smiling with satisfaction at a completed project.", "satisfaction satisfied smile completed", "HeartPulse", "Trophy"),
    "pep-2019-b2-unit-5-set-sth-up": (
        "Hands setting up a tent on a campsite.", "set up tent camping assemble", "PenTool", "Building2"),
    "pep-2019-b2-unit-5-simile": (
        "A child comparing a cloud to a lion, a simile.", "simile comparison like cloud lion", "Sparkles", "Brain"),
    "pep-2019-b2-unit-5-somehow": (
        "A winding mysterious path leading somewhere unknown.", "somehow mysterious path unknown", "Footprints", "Sparkles"),
    "pep-2019-b2-unit-5-soul": (
        "A figure of light rising, symbolising the soul.", "soul spirit light essence", "Sparkles", "PersonStanding"),
    "pep-2019-b2-unit-5-stage": (
        "A theatre stage with red curtains and lights.", "theatre stage curtains lights", "Mic", "Sparkles"),
    "pep-2019-b2-unit-5-stringed": (
        "A violin showing its strings up close.", "strings violin stringed instrument", "Music", "Piano"),
    "pep-2019-b2-unit-5-stringed-instrument": (
        "A guitar with its strings visible.", "stringed instrument guitar strings", "Music", "Piano"),
    "pep-2019-b2-unit-5-studio": (
        "A recording studio with a microphone and mixing desk.", "recording studio microphone mixing desk", "Mic", "AudioLines"),
    "pep-2019-b2-unit-5-talent": (
        "A talented singer performing on a talent show stage.", "talent singer stage show", "Trophy", "Mic"),
    "pep-2019-b2-unit-5-techno": (
        "A techno DJ performing with flashing lights.", "techno music DJ lights club", "AudioLines", "Flame"),
    "pep-2019-b2-unit-5-thus": (
        "An arrow showing the conclusion reached thus.", "thus therefore conclusion arrow", "CircleDotDashed", "Lightbulb"),
    "pep-2019-b2-unit-5-treatment": (
        "A doctor discussing a treatment plan with a patient.", "treatment medical doctor patient plan", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-b2-unit-5-try-out": (
        "A person trying out new equipment for the first time.", "try out test trying new equipment", "CircleDotDashed", "Medal"),
    "pep-2019-b2-unit-5-unemployed": (
        "A person looking at job ads, currently unemployed.", "unemployed job search looking work", "PersonStanding", "BriefcaseMedical"),
    "pep-2019-b2-unit-5-various": (
        "A collection of various different items on a table.", "various different assorted items", "CircleDashed", "Package"),
    "pep-2019-b2-unit-5-virtual": (
        "A person wearing a virtual reality headset.", "virtual reality headset VR", "Smartphone", "Sparkles"),
    "pep-2019-b2-unit-5-virtual-choir": (
        "Singers appearing in a grid on screens in a virtual choir.", "virtual choir singers screens online", "UsersRound", "AudioLines"),
}

def main() -> None:
    samples = json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))
    existing = {s["wordId"] for s in samples}
    added, skipped = 0, 0
    for word_id, (scene, search_query, primary, secondary) in CURATED.items():
        if word_id in existing:
            skipped += 1
            continue
        samples.append({
            "wordId": word_id,
            "scene": scene,
            "searchQuery": search_query,
            "primaryIcon": primary,
            "secondaryIcon": secondary,
        })
        added += 1
    SAMPLES_PATH.write_text(f"{json.dumps(samples, ensure_ascii=False, indent=2)}\n", encoding="utf-8")
    print(f"added={added} skipped={skipped} total={len(samples)}")

if __name__ == "__main__":
    main()
