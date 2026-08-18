#!/usr/bin/env python3
"""Merge curated semantic image samples for x1 (selective-compulsory book 1)
words into data/semantic-image-samples.json.

Only words that would otherwise produce poor/misleading image results from a
plain lemma query get a sample here (abstract nouns, verbs with abstract or
complex meaning, phrasal verbs and multiword expressions, adjectives/adverbs
with abstract meaning, proper nouns and place names, acronyms such as LED/SARS/
DDT, and any term whose plain query would return the wrong images). Concrete,
unambiguous nouns (aquarium, glacier, valley, wheat, ...) keep the plain lemma
query. Entries are keyed by wordId; existing entries are preserved (no
overwrite).
"""
import json
from pathlib import Path

SAMPLES_PATH = Path(__file__).resolve().parent.parent / "data" / "semantic-image-samples.json"

# wordId -> (scene, searchQuery, primaryIcon, secondaryIcon)
CURATED = {
    # ---- Unit 1 (people of achievement) ----
    "pep-2019-x1-unit-1-academic": (
        "A university student studying among academic books.", "academic study university books student", "GraduationCap", "ScrollText"),
    "pep-2019-x1-unit-1-academy": (
        "A classical academy building with a grand entrance.", "academy institution school building classical", "Landmark", "Building2"),
    "pep-2019-x1-unit-1-acknowledge": (
        "A person nodding to acknowledge a colleague's greeting.", "acknowledge greeting nod recognize thanks", "HandHeart", "MessagesSquare"),
    "pep-2019-x1-unit-1-albert-einstein": (
        "Portrait of physicist Albert Einstein with his iconic white hair.", "Albert Einstein portrait physicist", "Brain", "Atom"),
    "pep-2019-x1-unit-1-alexander-fleming": (
        "Portrait of scientist Alexander Fleming in a laboratory.", "Alexander Fleming scientist penicillin laboratory", "FlaskConical", "Atom"),
    "pep-2019-x1-unit-1-analyse-name-ze": (
        "A scientist analysing data on a computer screen.", "analyse data scientist chart screen", "Search", "Presentation"),
    "pep-2019-x1-unit-1-apparently": (
        "A person raising an eyebrow, apparently surprised.", "apparently seemingly surprised expression eyebrow", "Eye", "Lightbulb"),
    "pep-2019-x1-unit-1-artemisinin": (
        "Artemisinin antimalarial medicine in capsule form.", "artemisinin antimalarial drug capsule", "FlaskConical", "Pill"),
    "pep-2019-x1-unit-1-boil": (
        "Water boiling vigorously in a pot with steam rising.", "boiling water pot steam bubbles", "Flame", "Coffee"),
    "pep-2019-x1-unit-1-botanical-adi": (
        "A lush botanical garden greenhouse full of exotic plants.", "botanical garden greenhouse exotic plants", "Leaf", "Trees"),
    "pep-2019-x1-unit-1-brilliant": (
        "A glowing light bulb shining with a brilliant idea.", "brilliant light bulb idea glowing", "Lightbulb", "Sparkles"),
    "pep-2019-x1-unit-1-chart": (
        "A bar chart with rising statistics on a screen.", "bar chart statistics graph data", "Presentation", "TrendingUp"),
    "pep-2019-x1-unit-1-circumstance": (
        "A person facing a difficult circumstance in a storm.", "circumstance difficult situation adversity", "CloudLightning", "Footprints"),
    "pep-2019-x1-unit-1-come-to-power": (
        "A political leader addressing parliament after coming to power.", "come to power leader taking office", "Landmark", "Mic"),
    "pep-2019-x1-unit-1-commit": (
        "A hand signing a document to commit to an agreement.", "commit sign promise agreement document", "PenLine", "HeartPulse"),
    "pep-2019-x1-unit-1-commit-oneself-to-do": (
        "An athlete committing herself to rigorous daily training.", "commit oneself dedication training athlete", "HeartPulse", "PersonStanding"),
    "pep-2019-x1-unit-1-committed": (
        "A dedicated student studying late, fully committed.", "committed dedicated determined focused", "Flame", "Brain"),
    "pep-2019-x1-unit-1-conclusion": (
        "A team reaching a conclusion written on a whiteboard.", "conclusion discussion decision whiteboard", "CircleCheck", "Presentation"),
    "pep-2019-x1-unit-1-consequence": (
        "A falling domino chain showing the consequence of an action.", "consequence cause effect domino chain", "CircleDotDashed", "TriangleAlert"),
    "pep-2019-x1-unit-1-crucial": (
        "A moment marked as crucial on a timeline.", "crucial critical important key moment", "KeyRound", "Trophy"),
    "pep-2019-x1-unit-1-defeat": (
        "A chess player facing defeat with toppled pieces.", "defeat chess loss checkmate toppled", "TriangleAlert", "Flag"),
    "pep-2019-x1-unit-1-device": (
        "A modern electronic device, a tablet on a desk.", "electronic device tablet gadget modern", "Smartphone", "Cpu"),
    "pep-2019-x1-unit-1-distinct": (
        "Two distinctly different leaves, one green and one red.", "distinct different clearly separate leaves", "CircleDotDashed", "Eye"),
    "pep-2019-x1-unit-1-doctorate": (
        "A graduate in cap and gown receiving a doctorate degree.", "doctorate PhD graduation cap gown", "GraduationCap", "Medal"),
    "pep-2019-x1-unit-1-draft": (
        "A writer revising a draft with handwritten edits.", "draft document handwritten edits revising", "PenLine", "ScrollText"),
    "pep-2019-x1-unit-1-elon-musk": (
        "Portrait of entrepreneur Elon Musk.", "Elon Musk entrepreneur portrait", "Rocket", "Cpu"),
    "pep-2019-x1-unit-1-encounter": (
        "Two friends having an unexpected encounter on a street.", "encounter unexpected meeting street friends", "UsersRound", "Footprints"),
    "pep-2019-x1-unit-1-evaluate": (
        "A teacher evaluating a student's work with a checklist.", "evaluate assess review checklist grading", "Search", "Ruler"),
    "pep-2019-x1-unit-1-extract": (
        "A scientist extracting liquid with a pipette in a lab.", "extract pipette liquid laboratory scientist", "FlaskConical", "Droplets"),
    "pep-2019-x1-unit-1-extraordinary": (
        "An extraordinary mountain vista that amazes onlookers.", "extraordinary amazing spectacular mountain view", "Sparkles", "Mountain"),
    "pep-2019-x1-unit-1-flee-fled-fled": (
        "People fleeing from a building fire.", "flee running escape fire people", "Footprints", "Flame"),
    "pep-2019-x1-unit-1-florence-nightingale": (
        "Portrait of Florence Nightingale the nurse carrying a lamp.", "Florence Nightingale nurse lamp portrait", "BriefcaseMedical", "Lamp"),
    "pep-2019-x1-unit-1-flow": (
        "Water flowing down a rocky mountain stream.", "flowing water stream river rocks", "Droplets", "Waves"),
    "pep-2019-x1-unit-1-flow-chart": (
        "A flowchart diagram of boxes connected by arrows.", "flowchart diagram boxes arrows process", "Presentation", "CircleDotDashed"),
    "pep-2019-x1-unit-1-formula": (
        "A blackboard covered with a scientific formula.", "formula equation blackboard science", "Atom", "Presentation"),
    "pep-2019-x1-unit-1-found": (
        "A child who found a lost puppy in a cardboard box.", "find found discovered puppy box", "Search", "HeartPulse"),
    "pep-2019-x1-unit-1-genius-pl-geniuses": (
        "A portrait of a genius with a glowing brain above.", "genius brilliant intellect brain", "Brain", "Lightbulb"),
    "pep-2019-x1-unit-1-gentle": (
        "A gentle hand softly stroking a cat.", "gentle tender soft stroking cat", "HandHeart", "HeartPulse"),
    "pep-2019-x1-unit-1-gradually": (
        "A sunrise gradually brightening the sky.", "gradually slowly sunrise brightening dawn", "Sun", "CircleDotDashed"),
    "pep-2019-x1-unit-1-hitler": (
        "A historical photograph of Adolf Hitler.", "Adolf Hitler historical portrait", "Landmark", "ScrollText"),
    "pep-2019-x1-unit-1-infer": (
        "A detective inferring an answer from scattered clues.", "infer deduce evidence clues detective", "Brain", "Search"),
    "pep-2019-x1-unit-1-insist": (
        "A person insisting firmly with a raised finger.", "insist firmly demand point", "MessagesSquare", "TriangleAlert"),
    "pep-2019-x1-unit-1-insist-on": (
        "A person insisting on their opinion in a debate.", "insist on stand firm opinion debate", "MessagesSquare", "Shield"),
    "pep-2019-x1-unit-1-institute": (
        "A research institute building with a name sign.", "institute research building sign", "Landmark", "Building2"),
    "pep-2019-x1-unit-1-institution": (
        "A bank institution building with grand columns.", "institution bank organization building columns", "Landmark", "Building2"),
    "pep-2019-x1-unit-1-isaac-newton": (
        "Portrait of Isaac Newton with an apple nearby.", "Isaac Newton scientist apple portrait", "Atom", "CircleDotDashed"),
    "pep-2019-x1-unit-1-jewish": (
        "A menorah and the Star of David, symbols of the Jewish faith.", "Jewish menorah Star of David synagogue", "Sparkles", "Landmark"),
    "pep-2019-x1-unit-1-malaria": (
        "A mosquito on skin, the vector of malaria.", "malaria mosquito disease transmission", "FlaskConical", "TriangleAlert"),
    "pep-2019-x1-unit-1-mostly": (
        "A plate of pizza mostly eaten, only crust left.", "mostly almost all majority plate pizza", "CircleDotDashed", "Package"),
    "pep-2019-x1-unit-1-mourn": (
        "People mourning at a candlelight memorial vigil.", "mourn grief candles memorial vigil", "Moon", "HeartPulse"),
    "pep-2019-x1-unit-1-nobel-prize": (
        "The Nobel Prize medal with a laureate.", "Nobel Prize medal award laureate", "Medal", "Trophy"),
    "pep-2019-x1-unit-1-novel": (
        "A stack of novels on a bookshelf.", "novel books fiction stack shelf", "ScrollText", "BookOpen"),
    "pep-2019-x1-unit-1-novelist": (
        "A novelist writing at a typewriter by a window.", "novelist author writing typewriter", "PenLine", "ScrollText"),
    "pep-2019-x1-unit-1-numerous": (
        "Numerous birds filling the sky in a large flock.", "numerous many flock birds sky", "UsersRound", "CircleDashed"),
    "pep-2019-x1-unit-1-objective": (
        "A clear list of objectives with targets on a board.", "objective goal target aim list", "Target", "Lightbulb"),
    "pep-2019-x1-unit-1-obtain": (
        "A hand receiving a certificate to obtain a qualification.", "obtain receive gain certificate award", "HandHeart", "CircleCheck"),
    "pep-2019-x1-unit-1-passion": (
        "A musician performing with passion on a stage.", "passion intense emotion performing stage", "Flame", "HeartPulse"),
    "pep-2019-x1-unit-1-patent": (
        "A patent certificate document with an official seal.", "patent certificate invention document seal", "ScrollText", "Lightbulb"),
    "pep-2019-x1-unit-1-peculiarity": (
        "An unusual peculiar object standing out in a crowd.", "peculiarity unusual odd quirk stand out", "Sparkles", "Eye"),
    "pep-2019-x1-unit-1-penicillin": (
        "Penicillin antibiotic pills in a medicine bottle.", "penicillin antibiotic medicine pills bottle", "Pill", "FlaskConical"),
    "pep-2019-x1-unit-1-photoelectric": (
        "Solar cells converting light through the photoelectric effect.", "photoelectric effect solar panel light energy", "Sun", "Zap"),
    "pep-2019-x1-unit-1-physiology": (
        "A diagram of human body physiology systems.", "physiology human body anatomy diagram", "HeartPulse", "Presentation"),
    "pep-2019-x1-unit-1-politician": (
        "A politician addressing a podium with microphones.", "politician speaking podium microphone speech", "Mic", "Landmark"),
    "pep-2019-x1-unit-1-princeton": (
        "Princeton University campus with its iconic Nassau Hall.", "Princeton University campus Nassau Hall", "Landmark", "GraduationCap"),
    "pep-2019-x1-unit-1-professor": (
        "A professor teaching in a university lecture hall.", "professor lecture university teaching", "GraduationCap", "Presentation"),
    "pep-2019-x1-unit-1-property": (
        "A house and its land as a piece of property.", "property real estate house land home", "House", "Landmark"),
    "pep-2019-x1-unit-1-relativity": (
        "An illustration of Einstein's relativity with curved spacetime.", "relativity spacetime curved Einstein illustration", "Atom", "CircleDotDashed"),
    "pep-2019-x1-unit-1-remarkable": (
        "A remarkable golden sunrise over a mountain peak.", "remarkable amazing extraordinary sunrise peak", "Sparkles", "Mountain"),
    "pep-2019-x1-unit-1-sars-abbr": (
        "A coronavirus viewed under a microscope.", "SARS coronavirus microscope virus", "TriangleAlert", "FlaskConical"),
    "pep-2019-x1-unit-1-scientific": (
        "A scientist with laboratory equipment doing research.", "scientific research laboratory scientist", "FlaskConical", "Atom"),
    "pep-2019-x1-unit-1-substance": (
        "A white powdery substance in a laboratory dish.", "substance powder chemical material dish", "FlaskConical", "Package"),
    "pep-2019-x1-unit-1-sum": (
        "A simple addition sum written on paper.", "sum addition math equation numbers", "Presentation", "Calculator"),
    "pep-2019-x1-unit-1-sum-up": (
        "A speaker summing up key points at the end of a talk.", "sum up summarize conclusion recap speaker", "CircleCheck", "ScrollText"),
    "pep-2019-x1-unit-1-swiss": (
        "The Swiss flag with a white cross on red.", "Swiss flag white cross", "Flag", "Mountain"),
    "pep-2019-x1-unit-1-switzerland": (
        "The Swiss Alps landscape of Switzerland.", "Switzerland Swiss Alps landscape", "Mountain", "Flag"),
    "pep-2019-x1-unit-1-take-up-a-position": (
        "An athlete taking up a starting position at the line.", "take up position stance ready start", "PersonStanding", "Footprints"),
    "pep-2019-x1-unit-1-theory": (
        "A scientist writing a theory equation on a blackboard.", "theory science hypothesis blackboard equation", "Brain", "Atom"),
    "pep-2019-x1-unit-1-vital": (
        "A vital heartbeat line on a hospital monitor.", "vital essential heartbeat monitor critical", "HeartPulse", "TriangleAlert"),
    "pep-2019-x1-unit-1-wear-and-tear": (
        "Worn shoes showing the wear and tear of use.", "wear and tear worn shoes scuffs", "Footprints", "TriangleAlert"),
    "pep-2019-x1-unit-1-wormwood": (
        "Green wormwood herb plant with feathery leaves.", "wormwood herb artemisia plant green", "Leaf", "Sprout"),

    # ---- Unit 2 (looking into the future / technology) ----
    "pep-2019-x1-unit-2-abnormal": (
        "An abnormal shape standing out from the normal ones.", "abnormal unusual irregular strange different", "TriangleAlert", "Eye"),
    "pep-2019-x1-unit-2-absence": (
        "An empty chair marking someone's absence at a table.", "absence empty missing chair vacant", "CircleX", "UsersRound"),
    "pep-2019-x1-unit-2-accurate": (
        "An arrow hitting the bullseye accurately.", "accurate precise target bullseye arrow", "Target", "CircleCheck"),
    "pep-2019-x1-unit-2-advocate": (
        "An advocate speaking passionately at a rally with a megaphone.", "advocate support campaign rally megaphone", "Megaphone", "UsersRound"),
    "pep-2019-x1-unit-2-appliance": (
        "A row of modern kitchen appliances.", "home appliance kitchen machine modern", "Cpu", "House"),
    "pep-2019-x1-unit-2-artificial": (
        "Artificial flowers in a vase that look real.", "artificial fake synthetic flowers vase", "Sparkles", "Leaf"),
    "pep-2019-x1-unit-2-artificial-intelligence-ai": (
        "A glowing robot head representing artificial intelligence.", "artificial intelligence AI robot brain", "Bot", "Cpu"),
    "pep-2019-x1-unit-2-automatic": (
        "An automatic sliding door opening for a person.", "automatic door sensor sliding opening", "Zap", "DoorOpen"),
    "pep-2019-x1-unit-2-available": (
        "A product on a shelf marked available in a shop.", "available in stock product ready shop", "CircleCheck", "Package"),
    "pep-2019-x1-unit-2-cancer": (
        "A pink ribbon symbolising cancer awareness.", "cancer awareness pink ribbon", "HeartPulse", "TriangleAlert"),
    "pep-2019-x1-unit-2-career": (
        "A professional climbing a career ladder to success.", "career success professional ladder growth", "TrendingUp", "PersonStanding"),
    "pep-2019-x1-unit-2-catch-fire": (
        "A piece of paper catching fire with rising flames.", "catch fire ignite flames burning paper", "Flame", "TriangleAlert"),
    "pep-2019-x1-unit-2-cease": (
        "A wall clock with its hands stopped, time ceasing.", "cease stop halt end clock stopped", "Timer", "CircleX"),
    "pep-2019-x1-unit-2-christian": (
        "A Christian cross on a church steeple.", "Christian cross church faith", "Landmark", "Sparkles"),
    "pep-2019-x1-unit-2-clone": (
        "Identical cloned sheep in a field, like Dolly.", "clone sheep identical copy Dolly", "Copy", "UsersRound"),
    "pep-2019-x1-unit-2-combine": (
        "Hands combining ingredients into a mixing bowl.", "combine mix blend ingredients bowl", "CircleDotDashed", "Utensils"),
    "pep-2019-x1-unit-2-command": (
        "A military officer giving a command to soldiers.", "command order military officer soldiers", "Mic", "Shield"),
    "pep-2019-x1-unit-2-constant": (
        "A metronome keeping a constant steady beat.", "constant steady continuous rhythm metronome", "Timer", "CircleDashed"),
    "pep-2019-x1-unit-2-crime": (
        "Police tape at a crime scene.", "crime police investigation scene tape", "Shield", "TriangleAlert"),
    "pep-2019-x1-unit-2-critical": (
        "A doctor making a critical decision in an emergency.", "critical crucial urgent emergency doctor", "TriangleAlert", "HeartPulse"),
    "pep-2019-x1-unit-2-daily-routine": (
        "A morning routine with toothbrush and coffee on a table.", "daily routine morning habit toothbrush coffee", "CalendarDays", "Coffee"),
    "pep-2019-x1-unit-2-deceased": (
        "A black mourning ribbon symbolising the deceased.", "deceased mourning remembrance black ribbon", "Moon", "TriangleAlert"),
    "pep-2019-x1-unit-2-detect": (
        "A metal detector detecting a coin in the sand.", "detect metal detector find coin sand", "Radar", "Search"),
    "pep-2019-x1-unit-2-distant": (
        "A distant mountain range on the horizon.", "distant far away mountain horizon", "Mountain", "Eye"),
    "pep-2019-x1-unit-2-early-on": (
        "A sunrise marking early on in the day.", "early on morning beginning dawn", "Sun", "Timer"),
    "pep-2019-x1-unit-2-efficient": (
        "An efficient worker completing tasks quickly at a desk.", "efficient productive fast organized worker", "Zap", "TrendingUp"),
    "pep-2019-x1-unit-2-electrical": (
        "Colourful electrical wires and circuits with a plug.", "electrical wiring circuit plug wires", "Zap", "Cpu"),
    "pep-2019-x1-unit-2-emphasis": (
        "A key word underlined in red for emphasis.", "emphasis underline highlight important word", "TriangleAlert", "PenLine"),
    "pep-2019-x1-unit-2-essay": (
        "A student writing an essay at a desk.", "essay writing student paper assignment", "PenLine", "ScrollText"),
    "pep-2019-x1-unit-2-fantasy": (
        "A magical fantasy castle in a dreamy landscape.", "fantasy castle magic dream illustration", "Sparkles", "Castle"),
    "pep-2019-x1-unit-2-forecast": (
        "A weather forecast map showing sun and rain on a screen.", "weather forecast map sunny rain", "Cloud", "Sun"),
    "pep-2019-x1-unit-2-hence": (
        "An arrow leading hence from cause to effect.", "hence therefore consequently thus arrow", "CircleDotDashed", "Lightbulb"),
    "pep-2019-x1-unit-2-innovation": (
        "A glowing light bulb symbolising innovation and invention.", "innovation invention new idea light bulb", "Lightbulb", "Rocket"),
    "pep-2019-x1-unit-2-instant": (
        "Instant noodles in a cup ready in minutes.", "instant noodles quick fast cup", "Timer", "Coffee"),
    "pep-2019-x1-unit-2-integrate": (
        "Puzzle pieces integrating into a complete picture.", "integrate combine merge pieces together", "CircleDotDashed", "Package"),
    "pep-2019-x1-unit-2-integrated": (
        "An integrated circuit chip on a circuit board.", "integrated circuit chip electronics board", "Cpu", "Zap"),
    "pep-2019-x1-unit-2-in-this-sense-in-sense": (
        "A magnifying glass examining the sense of a word.", "in this sense meaning context interpretation", "Search", "ScrollText"),
    "pep-2019-x1-unit-2-keep-in-touch-with": (
        "Two friends keeping in touch on their phones.", "keep in touch contact friends phones", "Smartphone", "MessagesSquare"),
    "pep-2019-x1-unit-2-leak": (
        "A dripping tap leaking water into a sink.", "leak dripping tap water sink", "Droplets", "Wrench"),
    "pep-2019-x1-unit-2-librarian-ni": (
        "A librarian shelving books in a library.", "librarian library books shelving shelves", "BookOpen", "ScrollText"),
    "pep-2019-x1-unit-2-luxury": (
        "A luxury car with a plush elegant interior.", "luxury premium elegant car interior", "Sparkles", "Trophy"),
    "pep-2019-x1-unit-2-melbourne": (
        "The skyline of Melbourne with the Yarra River.", "Melbourne Australia skyline city Yarra", "Building2", "Landmark"),
    "pep-2019-x1-unit-2-mode": (
        "A settings menu showing modes on a device screen.", "mode setting option device menu screen", "Settings", "Smartphone"),
    "pep-2019-x1-unit-2-nanobot": (
        "A tiny nanobot robot at microscopic scale.", "nanobot nanorobot microscopic robot tiny", "Bot", "Cpu"),
    "pep-2019-x1-unit-2-nevertheless": (
        "A person continuing along a rainy path nevertheless.", "nevertheless despite still continue walking", "CircleDotDashed", "PersonStanding"),
    "pep-2019-x1-unit-2-obey": (
        "A person obeying a red stop sign.", "obey follow instruction stop sign", "CircleCheck", "Shield"),
    "pep-2019-x1-unit-2-occupation": (
        "A person at work representing their occupation.", "occupation profession job work career", "BriefcaseMedical", "PersonStanding"),
    "pep-2019-x1-unit-2-oppose": (
        "Protesters opposing a policy with placards.", "oppose protest against rally placards", "TriangleAlert", "UsersRound"),
    "pep-2019-x1-unit-2-paragraph": (
        "A page with a clearly indented paragraph of text.", "paragraph writing indentation text page", "ScrollText", "PenLine"),
    "pep-2019-x1-unit-2-persuade": (
        "A person persuading a friend with a confident gesture.", "persuade convince argue talk gesture", "MessagesSquare", "HeartPulse"),
    "pep-2019-x1-unit-2-phrase": (
        "A highlighted phrase in a dictionary entry.", "phrase words expression dictionary highlighted", "ScrollText", "MessagesSquare"),
    "pep-2019-x1-unit-2-potential": (
        "A small seedling showing its potential to grow tall.", "potential promise growth seedling future", "Sprout", "Lightbulb"),
    "pep-2019-x1-unit-2-potentially": (
        "A warning sign at a potentially dangerous cliff edge.", "potentially possible danger warning cliff", "TriangleAlert", "Eye"),
    "pep-2019-x1-unit-2-predict": (
        "A fortune teller predicting the future with a crystal ball.", "predict forecast future crystal ball", "Sparkles", "Eye"),
    "pep-2019-x1-unit-2-prediction": (
        "A weather forecast making a prediction of rain.", "prediction forecast rain weather", "Cloud", "Lightbulb"),
    "pep-2019-x1-unit-2-preference": (
        "A hand pointing at the preferred option among two.", "preference choice favourite choose finger", "HeartPulse", "CircleDotDashed"),
    "pep-2019-x1-unit-2-prospect": (
        "A hopeful view of a bright prospect from a hilltop.", "prospect future possibility outlook view", "Eye", "Mountain"),
    "pep-2019-x1-unit-2-relevant": (
        "A highlighted relevant section in a document.", "relevant related pertinent highlighted document", "CircleCheck", "ScrollText"),
    "pep-2019-x1-unit-2-remote": (
        "A remote village isolated in a distant valley.", "remote isolated faraway village valley", "MapPin", "Mountain"),
    "pep-2019-x1-unit-2-resist": (
        "A person resisting a strong push backwards.", "resist withstand oppose push force", "Shield", "PersonStanding"),
    "pep-2019-x1-unit-2-resistance": (
        "A raised fist in resistance against oppression.", "resistance oppose struggle protest fist", "Shield", "Flame"),
    "pep-2019-x1-unit-2-routine": (
        "A daily routine schedule on a wall calendar.", "routine habit schedule daily plan", "CalendarDays", "Timer"),
    "pep-2019-x1-unit-2-rural": (
        "A rural countryside landscape with green fields.", "rural countryside village fields landscape", "Trees", "Leaf"),
    "pep-2019-x1-unit-2-secure": (
        "A padlock securing a metal gate.", "secure lock safety padlock protect", "Lock", "Shield"),
    "pep-2019-x1-unit-2-security": (
        "A security guard at a building checkpoint.", "security guard protection surveillance building", "Shield", "Eye"),
    "pep-2019-x1-unit-2-sensor": (
        "A motion sensor on a wall emitting a beam.", "sensor device detection motion beam", "Radar", "Cpu"),
    "pep-2019-x1-unit-2-structure": (
        "The steel structure of a building under construction.", "structure framework building steel construction", "Building2", "Landmark"),
    "pep-2019-x1-unit-2-switch": (
        "A light switch on a wall.", "light switch button toggle wall", "Zap", "ToggleLeft"),
    "pep-2019-x1-unit-2-switch-off-on": (
        "A hand switching on a lamp with a switch.", "switch on off lamp light", "Zap", "Lightbulb"),
    "pep-2019-x1-unit-2-the-amish": (
        "An Amish horse-drawn buggy on a country road.", "Amish community horse buggy countryside", "UsersRound", "Leaf"),
    "pep-2019-x1-unit-2-warning": (
        "A yellow warning triangle danger sign.", "warning sign caution alert triangle", "TriangleAlert", "Shield"),

    # ---- Unit 3 (fascinating parks / Sarek) ----
    "pep-2019-x1-unit-3-accompany": (
        "A person accompanying an elderly relative on a walk.", "accompany walk alongside together elderly", "UsersRound", "Footprints"),
    "pep-2019-x1-unit-3-adopt": (
        "A family adopting a shelter dog with joy.", "adopt rescue dog shelter family", "HeartPulse", "UsersRound"),
    "pep-2019-x1-unit-3-adorable": (
        "An adorable fluffy puppy with big eyes.", "adorable cute fluffy puppy", "HeartPulse", "Sparkles"),
    "pep-2019-x1-unit-3-ahead": (
        "A runner looking ahead down the open road.", "ahead forward front road runner", "Eye", "Footprints"),
    "pep-2019-x1-unit-3-amuse": (
        "A clown amusing children at a party.", "amuse entertain funny clown children", "Sparkles", "Mic"),
    "pep-2019-x1-unit-3-amusement": (
        "An amusement park with a giant ferris wheel.", "amusement park ferris wheel rides fun", "FerrisWheel", "Sparkles"),
    "pep-2019-x1-unit-3-appeal": (
        "A colourful poster appealing to visitors.", "appeal attraction attract advertise poster", "Sparkles", "Eye"),
    "pep-2019-x1-unit-3-appeal-to": (
        "A colourful poster appealing to visitors at a theme park.", "appeal to attract visitors theme park", "Sparkles", "Eye"),
    "pep-2019-x1-unit-3-appetite": (
        "A delicious meal that works up an appetite.", "appetite hungry delicious food meal", "Utensils", "Flame"),
    "pep-2019-x1-unit-3-ban": (
        "A red no entry sign banning access.", "ban forbid prohibition no entry sign", "TriangleAlert", "CircleX"),
    "pep-2019-x1-unit-3-bless": (
        "A priest blessing a congregation with raised hands.", "bless blessing priest church prayer", "Sparkles", "Landmark"),
    "pep-2019-x1-unit-3-boundary": (
        "A stone wall marking the boundary between two fields.", "boundary border fence divide fields wall", "MapPin", "Landmark"),
    "pep-2019-x1-unit-3-column": (
        "Classical stone columns of an ancient temple.", "column pillar architecture stone temple", "Landmark", "Building2"),
    "pep-2019-x1-unit-3-cycle": (
        "A person cycling on a bicycle along a path.", "cycle bicycle ride cycling path", "Bike", "Footprints"),
    "pep-2019-x1-unit-3-display": (
        "An exhibition display in a museum.", "display exhibit showcase museum", "Eye", "Presentation"),
    "pep-2019-x1-unit-3-dollywood": (
        "The entrance of Dollywood theme park in Tennessee.", "Dollywood theme park Tennessee entrance", "FerrisWheel", "Landmark"),
    "pep-2019-x1-unit-3-edge": (
        "The edge of a cliff overlooking the sea.", "edge cliff rim brink overlook sea", "TriangleAlert", "Mountain"),
    "pep-2019-x1-unit-3-enormous": (
        "An enormous elephant towering over the trees.", "enormous huge giant massive elephant", "Building2", "Eye"),
    "pep-2019-x1-unit-3-entertainment": (
        "A bright stage show providing entertainment.", "entertainment show performance stage fun", "Mic", "Sparkles"),
    "pep-2019-x1-unit-3-fashion": (
        "A fashion runway with models in stylish clothes.", "fashion runway models style clothes", "Palette", "PersonStanding"),
    "pep-2019-x1-unit-3-incredible": (
        "An incredible panoramic view from a summit.", "incredible amazing stunning view summit", "Sparkles", "Mountain"),
    "pep-2019-x1-unit-3-iron": (
        "Molten iron pouring in a steel foundry.", "iron metal steel foundry molten", "Wrench", "Flame"),
    "pep-2019-x1-unit-3-journalist": (
        "A journalist with a notepad and microphone at an event.", "journalist reporter notepad microphone interview", "Mic", "NotebookPen"),
    "pep-2019-x1-unit-3-tive-off": (
        "A fisherman living off the catch from the sea.", "live off livelihood fishing fisherman catch", "Fish", "LifeBuoy"),
    "pep-2019-x1-unit-3-melt": (
        "Ice cream melting in the summer sun.", "melt melting ice cream sun", "Sun", "Droplets"),
    "pep-2019-x1-unit-3-on-the-move": (
        "A traveller on the move with a backpack.", "on the move travelling journey backpack", "Footprints", "MapPin"),
    "pep-2019-x1-unit-3-polar": (
        "A polar bear on Arctic sea ice.", "polar Arctic bear ice", "Snowflake", "Mountain"),
    "pep-2019-x1-unit-3-prohibit": (
        "A red circle prohibiting entry sign.", "prohibit ban forbidden no entry symbol", "TriangleAlert", "CircleX"),
    "pep-2019-x1-unit-3-prohibition": (
        "A no smoking prohibition sign on a wall.", "prohibition ban forbid no smoking sign", "TriangleAlert", "CircleX"),
    "pep-2019-x1-unit-3-rapa-river": (
        "The Rapa River valley in Sarek National Park.", "Rapa River Sarek Sweden valley", "Waves", "Mountain"),
    "pep-2019-x1-unit-3-rare": (
        "A rare white tiger, seldom seen.", "rare uncommon scarce white tiger", "Sparkles", "Eye"),
    "pep-2019-x1-unit-3-rewarding": (
        "A climber enjoying a rewarding view from the summit.", "rewarding satisfying achievement summit view", "Trophy", "Mountain"),
    "pep-2019-x1-unit-3-route": (
        "A hiking route marked on a trail map.", "route map trail path hiking", "Map", "Footprints"),
    "pep-2019-x1-unit-3-sami": (
        "Sami reindeer herders in traditional clothing.", "Sami people reindeer herders Lapland", "UsersRound", "Mountain"),
    "pep-2019-x1-unit-3-sarek-national-park": (
        "The rugged mountains of Sarek National Park.", "Sarek National Park Sweden mountains", "Mountain", "Trees"),
    "pep-2019-x1-unit-3-set-out": (
        "A hiker setting out at dawn on a trail.", "set out begin journey hiking dawn", "Footprints", "Mountain"),
    "pep-2019-x1-unit-3-siberian": (
        "A Siberian husky dog in the snow.", "Siberian husky snow winter dog", "Snowflake", "PawPrint"),
    "pep-2019-x1-unit-3-sneeze": (
        "A person sneezing into a tissue.", "sneeze sneezing allergy tissue", "Droplets", "HeartPulse"),
    "pep-2019-x1-unit-3-sour": (
        "A sour lemon wedge with a puckered face.", "sour lemon tart taste", "Citrus", "HeartPulse"),
    "pep-2019-x1-unit-3-splendid": (
        "A splendid palace glowing in golden light.", "splendid magnificent grand palace", "Sparkles", "Landmark"),
    "pep-2019-x1-unit-3-steam": (
        "Steam rising from a cup of hot tea.", "steam rising hot tea cup", "Cloud", "Coffee"),
    "pep-2019-x1-unit-3-stretch": (
        "A person stretching their arms before exercise.", "stretch stretching exercise arms", "PersonStanding", "Footprints"),
    "pep-2019-x1-unit-3-superb": (
        "A superb sunset over the ocean.", "superb excellent outstanding sunset ocean", "Sparkles", "Sun"),
    "pep-2019-x1-unit-3-sweden": (
        "The lakes and forests landscape of Sweden.", "Sweden landscape lakes forest", "Mountain", "Trees"),
    "pep-2019-x1-unit-3-swing-swung-swung": (
        "A child swinging high on a playground swing.", "swing swinging playground child", "PersonStanding", "Sparkles"),
    "pep-2019-x1-unit-3-territory": (
        "A map showing a marked territory boundary.", "territory region area boundary map", "Map", "Landmark"),
    "pep-2019-x1-unit-3-the-arctic-a-ktrk-circle": (
        "A map showing the Arctic Circle latitude line.", "Arctic Circle map latitude north", "Mountain", "Snowflake"),
    "pep-2019-x1-unit-3-theme": (
        "A film poster showing the theme of adventure.", "theme main idea topic film poster", "ScrollText", "Sparkles"),
    "pep-2019-x1-unit-3-up-to": (
        "A stack of boxes piled up to the ceiling.", "up to piled stacked maximum boxes", "Building2", "Package"),
    "pep-2019-x1-unit-3-upside-down": (
        "A person doing a headstand upside down.", "upside down inverted headstand", "PersonStanding", "TriangleAlert"),
    "pep-2019-x1-unit-3-vast": (
        "A vast desert stretching to the horizon.", "vast huge immense desert expanse", "Mountain", "Eye"),
    "pep-2019-x1-unit-3-visible": (
        "A distant peak visible above the clouds.", "visible seen clear view mountain clouds", "Eye", "Mountain"),
    "pep-2019-x1-unit-3-wander": (
        "A traveller wandering along a forest path.", "wander roam stroll forest path", "Footprints", "MapPin"),

    # ---- Unit 4 (body language) ----
    "pep-2019-x1-unit-4-adjust": (
        "A hand adjusting the volume knob on a radio.", "adjust tune volume knob radio", "Settings", "Wrench"),
    "pep-2019-x1-unit-4-albania": (
        "The coastline of Albania along the Adriatic Sea.", "Albania coastline Adriatic sea country", "Flag", "Waves"),
    "pep-2019-x1-unit-4-anger": (
        "A person clenching fists in anger.", "anger furious rage clenched fist", "Flame", "TriangleAlert"),
    "pep-2019-x1-unit-4-anxiety": (
        "A person biting their nails with anxiety.", "anxiety worried nervous stress nail biting", "HeartPulse", "TriangleAlert"),
    "pep-2019-x1-unit-4-appropriate": (
        "An appropriate formal outfit for an interview.", "appropriate suitable proper formal outfit", "CircleCheck", "PersonStanding"),
    "pep-2019-x1-unit-4-approve": (
        "A manager nodding to approve a plan.", "approve agree accept nod yes", "CircleCheck", "ThumbsUp"),
    "pep-2019-x1-unit-4-ashamed": (
        "A child with a lowered head feeling ashamed.", "ashamed embarrassed guilty head down", "HeartPulse", "Moon"),
    "pep-2019-x1-unit-4-assess": (
        "A teacher assessing a test paper with a pen.", "assess evaluate grade test paper", "Ruler", "Search"),
    "pep-2019-x1-unit-4-assessment": (
        "A student receiving an assessment with a grade.", "assessment evaluation report grade", "Presentation", "Ruler"),
    "pep-2019-x1-unit-4-at-work": (
        "A person at work at an office desk.", "at work working office desk job", "BriefcaseMedical", "PersonStanding"),
    "pep-2019-x1-unit-4-barely": (
        "A candle barely flickering in the wind.", "barely hardly scarcely faint candle", "Flame", "Moon"),
    "pep-2019-x1-unit-4-barrier": (
        "A road barrier blocking the way.", "barrier blockade fence obstacle road", "TriangleAlert", "Shield"),
    "pep-2019-x1-unit-4-bend-bend-bent-bent": (
        "A person bending forward to touch their toes.", "bend bending flexible stretch forward", "PersonStanding", "Footprints"),
    "pep-2019-x1-unit-4-bother": (
        "A person bothered by a buzzing fly.", "bother annoy disturb irritate fly", "TriangleAlert", "Eye"),
    "pep-2019-x1-unit-4-bow": (
        "A person bowing respectfully in greeting.", "bow greeting respectful bending", "PersonStanding", "HandHeart"),
    "pep-2019-x1-unit-4-brazil": (
        "The Christ the Redeemer statue in Rio de Janeiro, Brazil.", "Brazil Rio de Janeiro Christ statue", "Flag", "Landmark"),
    "pep-2019-x1-unit-4-break-down": (
        "A broken down car with a warning triangle on the roadside.", "break down breakdown car road warning", "TriangleAlert", "Wrench"),
    "pep-2019-x1-unit-4-bulgaria": (
        "The Alexander Nevsky Cathedral in Sofia, Bulgaria.", "Bulgaria Sofia Alexander Nevsky cathedral", "Flag", "Landmark"),
    "pep-2019-x1-unit-4-by-comparison": (
        "Two objects placed side by side for comparison.", "by comparison compare side by side", "CircleDotDashed", "Ruler"),
    "pep-2019-x1-unit-4-by-contrast": (
        "Black and white shapes in sharp contrast side by side.", "by contrast contrast different opposite", "CircleDotDashed", "Eye"),
    "pep-2019-x1-unit-4-call-on": (
        "A teacher calling on a student to answer.", "call on invite student answer class", "Mic", "MessagesSquare"),
    "pep-2019-x1-unit-4-clarify": (
        "A hand drawing a clearer diagram to clarify a point.", "clarify explain make clear simplify diagram", "Lightbulb", "MessagesSquare"),
    "pep-2019-x1-unit-4-component": (
        "Computer components laid out on a desk.", "components parts pieces hardware computer", "Cpu", "Package"),
    "pep-2019-x1-unit-4-conflict": (
        "Two people in conflict facing each other.", "conflict disagreement clash argument", "TriangleAlert", "UsersRound"),
    "pep-2019-x1-unit-4-demonstrate": (
        "A teacher demonstrating an experiment in class.", "demonstrate show explain experiment class", "Presentation", "Lightbulb"),
    "pep-2019-x1-unit-4-differ": (
        "Two coins of different sizes and values.", "differ different difference vary coins", "CircleDotDashed", "Eye"),
    "pep-2019-x1-unit-4-distinguish": (
        "A person distinguishing two similar butterflies.", "distinguish tell apart compare identify", "Eye", "Search"),
    "pep-2019-x1-unit-4-distract": (
        "A student distracted by their phone during class.", "distract distracted attention phone student", "Eye", "Smartphone"),
    "pep-2019-x1-unit-4-educator": (
        "An educator teaching a class of students.", "educator teacher teaching classroom", "GraduationCap", "Presentation"),
    "pep-2019-x1-unit-4-employ": (
        "A manager employing a new staff member with a handshake.", "employ hire staff handshake job", "UsersRound", "BriefcaseMedical"),
    "pep-2019-x1-unit-4-embarrassed": (
        "An embarrassed person blushing with a hand on their face.", "embarrassed blushing awkward ashamed", "HeartPulse", "Moon"),
    "pep-2019-x1-unit-4-fake": (
        "A fake designer handbag with a counterfeit label.", "fake counterfeit imitation replica handbag", "TriangleAlert", "Eye"),
    "pep-2019-x1-unit-4-favour": (
        "A friend doing a favour by carrying a heavy box.", "favour kindness help support friend", "HandHeart", "UsersRound"),
    "pep-2019-x1-unit-4-gesture": (
        "A hand making a thumbs up gesture.", "gesture hand sign thumbs up", "Hand", "ThumbsUp"),
    "pep-2019-x1-unit-4-identical": (
        "Identical twins wearing matching outfits.", "identical same twins matching", "Copy", "UsersRound"),
    "pep-2019-x1-unit-4-imply": (
        "A subtle smile implying a hidden meaning.", "imply suggest hint meaning subtle smile", "MessagesSquare", "Lightbulb"),
    "pep-2019-x1-unit-4-in-other-words": (
        "Two arrows rephrasing the same idea in other words.", "in other words paraphrase explain differently", "MessagesSquare", "CircleDotDashed"),
    "pep-2019-x1-unit-4-incident": (
        "Police vehicles at the scene of an incident.", "incident event occurrence police scene", "TriangleAlert", "Eye"),
    "pep-2019-x1-unit-4-inference": (
        "A detective drawing an inference from clues.", "inference deduction conclusion clue evidence", "Brain", "Search"),
    "pep-2019-x1-unit-4-inquire-enquire": (
        "A person inquiring at a reception desk.", "inquire ask question enquire information", "MessagesSquare", "Search"),
    "pep-2019-x1-unit-4-interaction": (
        "Two people having a friendly interaction.", "interaction communication between people", "UsersRound", "MessagesSquare"),
    "pep-2019-x1-unit-4-internal": (
        "A diagram of the internal organs of the body.", "internal inside inner organs body diagram", "Brain", "HeartPulse"),
    "pep-2019-x1-unit-4-interpret": (
        "A translator interpreting between two speakers.", "interpret translate language meaning explain", "MessagesSquare", "Languages"),
    "pep-2019-x1-unit-4-intervene": (
        "A referee intervening to separate two players.", "intervene step in referee stop players", "Hand", "TriangleAlert"),
    "pep-2019-x1-unit-4-iower": (
        "A hand lowering a flag down a pole.", "lower down reduce drop flag", "ArrowDown", "CircleDotDashed"),
    "pep-2019-x1-unit-4-make-inferences": (
        "A student making inferences from a text with sticky notes.", "make inferences reading comprehension clues", "Brain", "Search"),
    "pep-2019-x1-unit-4-merely": (
        "A single star, merely one in a vast sky.", "merely only just simply single star", "CircleDotDashed", "Sparkles"),
    "pep-2019-x1-unit-4-nonverbal": (
        "People communicating with hand signs, nonverbal.", "nonverbal communication gestures hand signs", "Hand", "Eye"),
    "pep-2019-x1-unit-4-occupy": (
        "A person occupying a seat on a bus.", "occupy take up seat space bus", "PersonStanding", "Building2"),
    "pep-2019-x1-unit-4-perceive": (
        "A person perceiving a shape emerging in the dark.", "perceive notice sense observe detect", "Eye", "Brain"),
    "pep-2019-x1-unit-4-pose": (
        "A model posing for a camera.", "pose position modelling camera", "Camera", "PersonStanding"),
    "pep-2019-x1-unit-4-react": (
        "A person reacting with surprise to a gift.", "react response surprise reaction gift", "Sparkles", "Eye"),
    "pep-2019-x1-unit-4-reliable": (
        "A sturdy reliable bridge crossing a river.", "reliable dependable trustworthy strong bridge", "Shield", "CircleCheck"),
    "pep-2019-x1-unit-4-reveal": (
        "A curtain being pulled to reveal a surprise.", "reveal uncover show unveil curtain", "Eye", "Sparkles"),
    "pep-2019-x1-unit-4-slight": (
        "A slight crack barely visible in a wall.", "slight small subtle tiny crack", "CircleDotDashed", "Eye"),
    "pep-2019-x1-unit-4-slightly": (
        "A slightly tilted picture frame on a wall.", "slightly a little bit tilted frame", "CircleDotDashed", "Ruler"),
    "pep-2019-x1-unit-4-slump": (
        "A person slumped forward on a desk in exhaustion.", "slump collapse tired droop sink", "PersonStanding", "Moon"),
    "pep-2019-x1-unit-4-stare": (
        "A person staring intently at an object.", "stare gaze fixed look intently", "Eye", "PersonStanding"),
    "pep-2019-x1-unit-4-straighten-up": (
        "A person straightening up to full height.", "straighten up stand tall upright posture", "PersonStanding", "Footprints"),
    "pep-2019-x1-unit-4-tendency": (
        "A line trending upward showing a tendency.", "tendency trend pattern habit direction", "TrendingUp", "CircleDotDashed"),
    "pep-2019-x1-unit-4-tick": (
        "A hand ticking a checkbox with a mark.", "tick check mark checkbox correct", "CircleCheck", "PenLine"),
    "pep-2019-x1-unit-4-tone": (
        "Warm and cool colour tones in a palette.", "tone colour shade mood palette", "Palette", "CircleDotDashed"),
    "pep-2019-x1-unit-4-trial": (
        "A judge presiding in a courtroom during a trial.", "trial court judge law hearing courtroom", "Landmark", "Shield"),
    "pep-2019-x1-unit-4-ultimately": (
        "A summit reached ultimately at the end of a climb.", "ultimately finally eventually summit climb", "Mountain", "Flag"),
    "pep-2019-x1-unit-4-vary": (
        "Colourful crayons of varying shades in a row.", "vary different range variety shades crayons", "Palette", "CircleDotDashed"),
    "pep-2019-x1-unit-4-weep": (
        "A person weeping with tears on their face.", "weep cry tears sorrow grief", "Droplets", "HeartPulse"),
    "pep-2019-x1-unit-4-witness": (
        "A witness giving testimony in court.", "witness court evidence testimony", "Eye", "Landmark"),

    # ---- Unit 5 (working the land / agriculture & technology) ----
    "pep-2019-x1-unit-5-alleviate": (
        "A cool glass of water alleviating thirst in the heat.", "alleviate relieve ease thirst water", "HeartPulse", "Droplets"),
    "pep-2019-x1-unit-5-alternative": (
        "Two alternative routes shown on a map.", "alternative choice option different route map", "CircleDotDashed", "Map"),
    "pep-2019-x1-unit-5-aspect": (
        "Different aspects of a building seen from several angles.", "aspect feature part side view building", "Eye", "Building2"),
    "pep-2019-x1-unit-5-assumption": (
        "A person making an assumption with a question bubble.", "assumption guess belief suppose thought bubble", "Brain", "CircleDotDashed"),
    "pep-2019-x1-unit-5-attain": (
        "A climber attaining the mountain summit.", "attain achieve reach summit goal", "Mountain", "Flag"),
    "pep-2019-x1-unit-5-batch": (
        "A batch of freshly baked bread in a tray.", "batch group set collection bread baking", "Package", "Coffee"),
    "pep-2019-x1-unit-5-be-comprised-of": (
        "A pie chart showing what a whole is comprised of.", "comprised of consist made up parts", "Presentation", "CircleDotDashed"),
    "pep-2019-x1-unit-5-bomb": (
        "A military bomb with fins on a display.", "bomb explosive military ordnance", "TriangleAlert", "Flame"),
    "pep-2019-x1-unit-5-boost": (
        "A rocket booster boosting upward with flames.", "boost increase power lift rocket", "TrendingUp", "Rocket"),
    "pep-2019-x1-unit-5-celebrity": (
        "A celebrity on a red carpet with flashing cameras.", "celebrity star famous red carpet cameras", "Sparkles", "Camera"),
    "pep-2019-x1-unit-5-characteristic": (
        "A fingerprint as a characteristic unique feature.", "characteristic feature trait fingerprint", "Fingerprint", "Eye"),
    "pep-2019-x1-unit-5-chemical": (
        "Colourful chemical liquids in laboratory flasks.", "chemical laboratory flask liquid science", "FlaskConical", "Atom"),
    "pep-2019-x1-unit-5-comprise": (
        "A whole made up of comprising parts.", "comprise consist include make up parts", "CircleDotDashed", "Package"),
    "pep-2019-x1-unit-5-consumption": (
        "A person consuming food at a meal.", "consumption eating use food meal", "Utensils", "Flame"),
    "pep-2019-x1-unit-5-conventional": (
        "A conventional farm with traditional tractors.", "conventional traditional ordinary farm tractor", "Tractor", "Leaf"),
    "pep-2019-x1-unit-5-convince": (
        "A person convincing a friend with a persuasive gesture.", "convince persuade talk into believe", "MessagesSquare", "HeartPulse"),
    "pep-2019-x1-unit-5-crisis-pl-crises": (
        "A red alert dashboard showing a crisis.", "crisis emergency problem danger alert", "TriangleAlert", "CloudLightning"),
    "pep-2019-x1-unit-5-ddt": (
        "An old DDT pesticide spray canister.", "DDT pesticide chemical spray canister", "FlaskConical", "TriangleAlert"),
    "pep-2019-x1-unit-5-deep-down": (
        "A diver going deep down into the ocean.", "deep down underwater depth ocean diver", "Droplets", "Mountain"),
    "pep-2019-x1-unit-5-depth": (
        "A deep blue ocean showing great depth.", "depth deep ocean underwater", "Droplets", "Mountain"),
    "pep-2019-x1-unit-5-devote": (
        "A scientist devoting time to research in a lab.", "devote dedicate commit time research", "HeartPulse", "FlaskConical"),
    "pep-2019-x1-unit-5-devote-to": (
        "A teacher devoting her years to her students.", "devote to dedicate give commitment teacher", "HeartPulse", "UsersRound"),
    "pep-2019-x1-unit-5-digest": (
        "A diagram of the digestive system digesting food.", "digest digestion stomach digestive system", "Utensils", "HeartPulse"),
    "pep-2019-x1-unit-5-domestic": (
        "A domestic farmyard with hens and a farmhouse.", "domestic home household farm hens", "House", "Leaf"),
    "pep-2019-x1-unit-5-entirely": (
        "A field entirely covered in snow.", "entirely completely fully snow field", "CircleCheck", "Mountain"),
    "pep-2019-x1-unit-5-envision": (
        "A person envisioning a future city in a thought bubble.", "envision imagine future dream city thought", "Brain", "Lightbulb"),
    "pep-2019-x1-unit-5-essential": (
        "Essential vitamins on a healthy plate.", "essential necessary vital vitamins healthy", "HeartPulse", "Leaf"),
    "pep-2019-x1-unit-5-estimate": (
        "An architect estimating measurements on a blueprint.", "estimate approximate calculate blueprint", "Ruler", "Calculator"),
    "pep-2019-x1-unit-5-expand": (
        "A balloon expanding as it is inflated.", "expand grow enlarge increase balloon", "Maximize", "CircleDotDashed"),
    "pep-2019-x1-unit-5-extension": (
        "A house extension being added to a home.", "extension addition expansion building construction", "Building2", "Wrench"),
    "pep-2019-x1-unit-5-fertiliser-name-izer": (
        "Fertiliser granules spread on farmland soil.", "fertiliser farming soil nutrients granules", "Sprout", "Leaf"),
    "pep-2019-x1-unit-5-flavour": (
        "Ice cream cones in different flavours.", "flavour taste ice cream cones", "Citrus", "Coffee"),
    "pep-2019-x1-unit-5-for-instance": (
        "A list with an example item highlighted for instance.", "for instance for example example list", "CircleDotDashed", "ScrollText"),
    "pep-2019-x1-unit-5-generate": (
        "Wind turbines generating electricity.", "generate produce create power wind turbine", "Zap", "Wind"),
    "pep-2019-x1-unit-5-grain": (
        "Golden grain wheat kernels in a hand.", "grain wheat cereal kernels harvest", "Wheat", "Leaf"),
    "pep-2019-x1-unit-5-grocery": (
        "A grocery store aisle with shelves of food.", "grocery store supermarket aisle food", "ShoppingCart", "Package"),
    "pep-2019-x1-unit-5-hybrid": (
        "A hybrid electric car at a charging station.", "hybrid electric car charging station", "Car", "Zap"),
    "pep-2019-x1-unit-5-in-turn": (
        "People taking turns one after another in a circle.", "in turn one after another order", "CircleDashed", "UsersRound"),
    "pep-2019-x1-unit-5-instance": (
        "A single instance of a repeating pattern.", "instance example case occurrence single", "CircleDotDashed", "CircleCheck"),
    "pep-2019-x1-unit-5-intense": (
        "An intense workout with effort and sweat.", "intense strong powerful extreme effort workout", "Flame", "PersonStanding"),
    "pep-2019-x1-unit-5-leisure": (
        "People relaxing in their leisure time in a park.", "leisure free time relaxing park", "Palmtree", "Sun"),
    "pep-2019-x1-unit-5-led-abbr-light-emitting-diode": (
        "Bright LED bulbs glowing in a row.", "LED light emitting diode bulbs", "Lightbulb", "Zap"),
    "pep-2019-x1-unit-5-mineral": (
        "Mineral crystals embedded in rock.", "mineral crystals rocks natural", "Gem", "Mountain"),
    "pep-2019-x1-unit-5-nutrition": (
        "A balanced plate of nutritious food.", "nutrition healthy food balanced diet", "Leaf", "Apple"),
    "pep-2019-x1-unit-5-nutritional": (
        "A food label showing nutritional information.", "nutritional nutrition facts label healthy", "Leaf", "ScrollText"),
    "pep-2019-x1-unit-5-nutritious": (
        "A bowl of nutritious colourful vegetables.", "nutritious healthy nourishing vegetables", "Leaf", "Sprout"),
    "pep-2019-x1-unit-5-organic": (
        "Organic vegetables in a market basket.", "organic natural chemical free vegetables", "Leaf", "Sprout"),
    "pep-2019-x1-unit-5-output": (
        "Products moving along a factory output conveyor.", "output production produce factory conveyor", "Package", "TrendingUp"),
    "pep-2019-x1-unit-5-overcome-overcame-overcome": (
        "A runner overcoming a hurdle on a track.", "overcome conquer beat obstacle hurdle", "Footprints", "Flag"),
    "pep-2019-x1-unit-5-pesticide": (
        "A sprayer applying pesticide to crops.", "pesticide spraying crops farming spray", "FlaskConical", "TriangleAlert"),
    "pep-2019-x1-unit-5-pollinate": (
        "A bee pollinating a flower.", "pollinate bee flower pollination", "Flower", "Leaf"),
    "pep-2019-x1-unit-5-poverty": (
        "A person living in poverty in a shanty area.", "poverty poor hardship deprived slum", "HeartPulse", "House"),
    "pep-2019-x1-unit-5-reality": (
        "A real landscape contrasting with a virtual scene.", "reality real actual world truth", "Eye", "Globe2"),
    "pep-2019-x1-unit-5-root": (
        "Tree roots growing above the soil.", "tree roots soil underground plant", "Sprout", "Leaf"),
    "pep-2019-x1-unit-5-salty": (
        "Salty potato chips in a bowl.", "salty salt chips taste savoury", "Utensils", "Coffee"),
    "pep-2019-x1-unit-5-shortage": (
        "An empty water tank showing a shortage.", "shortage scarcity lack deficit empty tank", "TriangleAlert", "Droplets"),
    "pep-2019-x1-unit-5-strain": (
        "A person straining to lift a heavy weight.", "strain effort tension stress struggle lift", "PersonStanding", "TriangleAlert"),
    "pep-2019-x1-unit-5-tackle": (
        "A footballer tackling an opponent for the ball.", "tackle football challenge stop tackle", "PersonStanding", "Footprints"),
    "pep-2019-x1-unit-5-urban": (
        "An urban cityscape with tall modern buildings.", "urban city skyline buildings modern", "Building2", "Landmark"),
    "pep-2019-x1-unit-5-vietnam": (
        "Green rice terraces in Vietnam.", "Vietnam rice terraces landscape", "Flag", "Leaf"),
    "pep-2019-x1-unit-5-vision": (
        "An eye reflecting a vision of the future.", "vision sight dream future goal", "Eye", "Lightbulb"),
    "pep-2019-x1-unit-5-widespread": (
        "A widespread field of sunflowers covering the land.", "widespread extensive broad sunflowers field", "Sun", "Eye"),
    "pep-2019-x1-unit-5-yield": (
        "A farmer weighing a high yield harvest of grain.", "yield harvest crop production amount grain", "Wheat", "Package"),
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
