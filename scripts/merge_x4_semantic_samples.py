#!/usr/bin/env python3
"""Merge curated semantic image samples for x4 (selective-compulsory book 4)
words into data/semantic-image-samples.json.

Only words that would otherwise produce poor/misleading image results from a
plain lemma query get a sample here (abstract nouns, verbs with abstract or
complex meaning, phrasal verbs and multiword expressions, adjectives/adverbs
with abstract meaning, proper nouns and place names, people, technical terms,
acronyms, and any term whose plain query would return the wrong images).
Concrete, unambiguous nouns (flour, camel, kettle, fox, ...) keep the plain
lemma query. Entries are keyed by wordId; existing entries are preserved (no
overwrite).
"""
import json
from pathlib import Path

SAMPLES_PATH = Path(__file__).resolve().parent.parent / "data" / "semantic-image-samples.json"

# wordId -> (scene, searchQuery, primaryIcon, secondaryIcon)
CURATED = {
    # ---- Unit 1 (science fiction) ----
    "pep-2019-x4-unit-1-absurd": (
        "A man wearing an absurd colourful hat at a party.", "absurd ridiculous silly funny outfit", "Sparkles", "TriangleAlert"),
    "pep-2019-x4-unit-1-alien": (
        "A green alien creature standing in a spaceship.", "alien creature spaceship extraterrestrial green", "Rocket", "Sparkles"),
    "pep-2019-x4-unit-1-appointment": (
        "A calendar showing an appointment marked at a time.", "appointment calendar schedule meeting booked", "CalendarDays", "Clock"),
    "pep-2019-x4-unit-1-backwards-name-backward": (
        "A person walking backwards along a path.", "backwards walking reverse direction", "Footprints", "CircleArrowLeft"),
    "pep-2019-x4-unit-1-blurred": (
        "A blurred photograph out of focus.", "blurred out of focus photo unclear", "Eye", "TriangleAlert"),
    "pep-2019-x4-unit-1-bonus": (
        "Hands receiving a bonus envelope with money.", "bonus extra money reward envelope", "HandHeart", "CircleCheck"),
    "pep-2019-x4-unit-1-braille-also-braille": (
        "Braille text with raised dots on paper.", "braille raised dots tactile reading", "Hand", "ScrollText"),
    "pep-2019-x4-unit-1-calculate": (
        "A person calculating numbers with a calculator.", "calculate calculator math numbers computing", "Calculator", "Brain"),
    "pep-2019-x4-unit-1-chairwoman": (
        "A woman chairwoman leading a board meeting.", "chairwoman woman leading meeting board", "Mic", "UsersRound"),
    "pep-2019-x4-unit-1-claire": (
        "A young woman named Claire smiling in a portrait.", "Claire woman portrait friendly", "User", "Sparkles"),
    "pep-2019-x4-unit-1-conflict-with": (
        "Two people in conflict disagreeing with each other.", "conflict disagreement clash argument", "TriangleAlert", "UsersRound"),
    "pep-2019-x4-unit-1-declare": (
        "A person declaring a statement at a podium.", "declare announce statement podium", "Mic", "ScrollText"),
    "pep-2019-x4-unit-1-dignity": (
        "An elderly man standing tall with dignity.", "dignity respect honour pride standing", "PersonStanding", "Shield"),
    "pep-2019-x4-unit-1-dismiss": (
        "A manager dismissing an employee with a hand gesture.", "dismiss fire release employee gesture", "CircleX", "UsersRound"),
    "pep-2019-x4-unit-1-division": (
        "Numbers being divided in a maths problem.", "division divide math equation numbers", "Calculator", "CircleDotDashed"),
    "pep-2019-x4-unit-1-explode": (
        "A building exploding in a ball of fire.", "explosion fire blast destruction", "Flame", "TriangleAlert"),
    "pep-2019-x4-unit-1-fall-away": (
        "Falling leaves dropping away from a tree.", "fall away leaves falling drop decline", "Leaf", "ArrowDown"),
    "pep-2019-x4-unit-1-fare": (
        "A bus fare ticket and coins.", "fare ticket bus price payment", "Ticket", "CircleDollarSign"),
    "pep-2019-x4-unit-1-fetch": (
        "A dog fetching a thrown stick.", "fetch dog retrieve stick throw", "PawPrint", "Footprints"),
    "pep-2019-x4-unit-1-fiction": (
        "A stack of fiction novels on a shelf.", "fiction novel books storytelling fantasy", "ScrollText", "BookOpen"),
    "pep-2019-x4-unit-1-flip": (
        "A hand flipping a coin in the air.", "flip coin tossing spinning", "CircleDotDashed", "Hand"),
    "pep-2019-x4-unit-1-gladys-claffern": (
        "A fictional lady Gladys Claffern in elegant period dress.", "Gladys Claffern lady elegant character", "Sparkles", "PersonStanding"),
    "pep-2019-x4-unit-1-gramme": (
        "A kitchen scale weighing grams of flour.", "gram gramme weight scale measurement", "Scale", "Calculator"),
    "pep-2019-x4-unit-1-grip": (
        "A hand gripping a climbing rope tightly.", "grip hold grasp tightly hand", "Hand", "Lock"),
    "pep-2019-x4-unit-1-guilty": (
        "A person with a guilty face looking down.", "guilty ashamed remorseful expression", "HeartPulse", "Moon"),
    "pep-2019-x4-unit-1-have-an-urge-to": (
        "A person with a strong urge to eat chocolate.", "urge strong desire craving impulse", "Flame", "Brain"),
    "pep-2019-x4-unit-1-hazy": (
        "A hazy mountain morning with mist.", "hazy misty foggy mountain morning", "Cloud", "Mountain"),
    "pep-2019-x4-unit-1-hugo-award": (
        "The Hugo Award trophy for science fiction.", "Hugo Award trophy science fiction", "Trophy", "Rocket"),
    "pep-2019-x4-unit-1-inaction": (
        "A person doing nothing while others act.", "inaction doing nothing inactive waiting", "Timer", "PersonStanding"),
    "pep-2019-x4-unit-1-inch": (
        "A ruler showing inches marked on it.", "inch ruler measurement scale", "Ruler", "Calculator"),
    "pep-2019-x4-unit-1-integrity": (
        "A handshake symbolising integrity and honesty.", "integrity honesty trust moral principle", "Shield", "HandHeart"),
    "pep-2019-x4-unit-1-isaac-asimov": (
        "Portrait of science fiction writer Isaac Asimov.", "Isaac Asimov writer science fiction portrait", "ScrollText", "Rocket"),
    "pep-2019-x4-unit-1-jolt": (
        "A car jolting over a bumpy road.", "jolt shake bump shock sudden", "TriangleAlert", "Car"),
    "pep-2019-x4-unit-1-labour": (
        "Labourers working hard at a construction site.", "labour workers hard work construction", "PersonStanding", "Wrench"),
    "pep-2019-x4-unit-1-larry-delmont": (
        "A fictional character Larry Belmont in a story scene.", "Larry Belmont character story man", "User", "ScrollText"),
    "pep-2019-x4-unit-1-lever": (
        "A hand pulling a lever on a machine.", "lever control machine handle pull", "Wrench", "Settings"),
    "pep-2019-x4-unit-1-maximum": (
        "A gauge needle at its maximum limit.", "maximum limit full highest scale", "Gauge", "TrendingUp"),
    "pep-2019-x4-unit-1-more-like": (
        "Two similar items compared, one more like the other.", "more like similar compare resemble", "CircleDotDashed", "Eye"),
    "pep-2019-x4-unit-1-nail": (
        "A hand showing fingernails and a hammer nail.", "nail fingernail hammer construction", "Hammer", "Hand"),
    "pep-2019-x4-unit-1-niece": (
        "A young girl niece with her family.", "niece girl young relative family", "HeartPulse", "UsersRound"),
    "pep-2019-x4-unit-1-on-a-basis": (
        "A checklist schedule built on a clear basis.", "basis foundation schedule plan", "Presentation", "Ruler"),
    "pep-2019-x4-unit-1-overstatement": (
        "A person exaggerating with big dramatic gestures.", "overstatement exaggeration exaggerate dramatic", "Megaphone", "TriangleAlert"),
    "pep-2019-x4-unit-1-pace": (
        "A runner setting a steady pace.", "pace speed step running rhythm", "Footprints", "Timer"),
    "pep-2019-x4-unit-1-panel": (
        "A control panel with buttons and dials.", "panel control board buttons dashboard", "Cpu", "Settings"),
    "pep-2019-x4-unit-1-presume": (
        "A person presuming with a thought bubble.", "presume assume suppose guess thought", "Brain", "Lightbulb"),
    "pep-2019-x4-unit-1-pros-and-cons": (
        "A list balancing pros and cons on a board.", "pros cons advantages disadvantages list", "Scale", "ScrollText"),
    "pep-2019-x4-unit-1-puff": (
        "A puff of smoke rising from a candle.", "puff smoke wisp cloud rising", "Cloud", "Flame"),
    "pep-2019-x4-unit-1-random": (
        "Colourful random numbers scattered randomly.", "random chance unpredictable scattered numbers", "CircleDashed", "Dices"),
    "pep-2019-x4-unit-1-ridiculous": (
        "A person in a ridiculous costume making people laugh.", "ridiculous silly funny absurd costume", "Sparkles", "Laugh"),
    "pep-2019-x4-unit-1-rumour": (
        "People whispering and spreading a rumour.", "rumour gossip whisper hearsay talk", "MessagesSquare", "Eye"),
    "pep-2019-x4-unit-1-salary": (
        "An envelope of salary money on a desk.", "salary paycheck money income payment", "CircleDollarSign", "Wallet"),
    "pep-2019-x4-unit-1-salesman": (
        "A salesman presenting products at a shop.", "salesman seller shop presenting products", "Store", "BriefcaseBusiness"),
    "pep-2019-x4-unit-1-saleswoman": (
        "A saleswoman helping a customer in a store.", "saleswoman seller store customer service", "Store", "BriefcaseBusiness"),
    "pep-2019-x4-unit-1-science-fiction-informal-sci-fi": (
        "A futuristic science fiction city with spaceships.", "science fiction futuristic spaceship technology", "Rocket", "Cpu"),
    "pep-2019-x4-unit-1-stun": (
        "A person stunned with shock and surprise.", "stun shocked astonished amazed surprised", "Sparkles", "Eye"),
    "pep-2019-x4-unit-1-superior": (
        "A medal awarded to the superior competitor.", "superior better best outstanding winner", "Trophy", "TrendingUp"),
    "pep-2019-x4-unit-1-superior-to": (
        "The winning team superior to its rival.", "superior to better than winning rival", "Trophy", "TriangleAlert"),
    "pep-2019-x4-unit-1-suspend": (
        "A bridge suspended over a river.", "suspend hang hanging bridge cables", "Landmark", "Building2"),
    "pep-2019-x4-unit-1-take-over": (
        "A hand passing over to take over control.", "take over takeover control succession", "Hand", "CircleDotDashed"),
    "pep-2019-x4-unit-1-test-out": (
        "A scientist testing out a new device.", "test out trial experiment device testing", "FlaskConical", "Search"),
    "pep-2019-x4-unit-1-the-three-body-problem": (
        "The science fiction novel The Three Body Problem.", "Three Body Problem novel science fiction", "Rocket", "ScrollText"),
    "pep-2019-x4-unit-1-turn-out": (
        "A light bulb turning on revealing the outcome.", "turn out result outcome reveal event", "Lightbulb", "Eye"),
    "pep-2019-x4-unit-1-urge": (
        "A person with an urge to speak raising a hand.", "urge impulse desire strong craving", "Flame", "Hand"),
    "pep-2019-x4-unit-1-venue": (
        "A concert venue hall with stage lights.", "venue concert hall event stage", "Landmark", "Mic"),
    "pep-2019-x4-unit-1-weekly": (
        "A weekly calendar showing seven days.", "weekly calendar week schedule plan", "CalendarDays", "Timer"),
    "pep-2019-x4-unit-1-whereas": (
        "Two contrasting scenes, day and night, whereas.", "whereas contrast comparison difference", "CircleDotDashed", "Eye"),

    # ---- Unit 2 (travelling through Australia / New Zealand) ----
    "pep-2019-x4-unit-2-a-flock-of": (
        "A flock of sheep grazing on a hill.", "flock sheep group herd grazing", "UsersRound", "Leaf"),
    "pep-2019-x4-unit-2-a-handful-of": (
        "A handful of seeds in an open hand.", "handful small amount handful seeds", "Hand", "Sprout"),
    "pep-2019-x4-unit-2-aborigine": (
        "Australian Aboriginal art with dot paintings.", "Aborigine Australian Aboriginal art dot painting", "Palette", "UsersRound"),
    "pep-2019-x4-unit-2-biology": (
        "A biology classroom with microscope and cells.", "biology science microscope cells study", "FlaskConical", "Atom"),
    "pep-2019-x4-unit-2-bondi-beach": (
        "The golden sand of Bondi Beach in Sydney.", "Bondi Beach Sydney Australia surf", "Sun", "Waves"),
    "pep-2019-x4-unit-2-bungee-jumping": (
        "A person bungee jumping off a bridge.", "bungee jumping bridge adventure rope", "PersonStanding", "Mountain"),
    "pep-2019-x4-unit-2-butcher": (
        "A butcher cutting meat at a shop counter.", "butcher meat shop cutting counter", "Utensils", "Store"),
    "pep-2019-x4-unit-2-capacity": (
        "A glass filled to capacity with water.", "capacity full amount container filled", "Droplets", "Gauge"),
    "pep-2019-x4-unit-2-chiang-mai": (
        "Temples of Chiang Mai in Thailand.", "Chiang Mai Thailand temple city", "Landmark", "Flag"),
    "pep-2019-x4-unit-2-didgeridoo": (
        "A musician playing a long didgeridoo.", "didgeridoo aboriginal instrument musician", "Music", "Mic"),
    "pep-2019-x4-unit-2-dim-sim": (
        "Dim sim Chinese dumplings on a plate.", "dim sim dumplings dim sum snack", "Utensils", "Coffee"),
    "pep-2019-x4-unit-2-distribution": (
        "A map showing the distribution of population.", "distribution spread map areas statistics", "Map", "CircleDotDashed"),
    "pep-2019-x4-unit-2-dive-dived-dove-dived": (
        "A diver diving into a swimming pool.", "dive diving swimming pool splash", "Droplets", "PersonStanding"),
    "pep-2019-x4-unit-2-domain": (
        "A website domain name in a browser bar.", "domain website address URL internet", "Globe", "Cpu"),
    "pep-2019-x4-unit-2-duck-billed-platypus": (
        "A duck-billed platypus swimming in a river.", "duck billed platypus animal river", "Fish", "Leaf"),
    "pep-2019-x4-unit-2-edmonds": (
        "The town Edmonds with houses and shops.", "Edmonds town suburb place", "MapPin", "Building2"),
    "pep-2019-x4-unit-2-entitle": (
        "A document entitling a person to a right.", "entitle right title authorization document", "ScrollText", "CircleCheck"),
    "pep-2019-x4-unit-2-equator": (
        "A globe showing the equator line.", "equator globe line latitude map", "Globe", "Map"),
    "pep-2019-x4-unit-2-felicity": (
        "A woman named Felicity smiling happily.", "Felicity woman happy portrait", "User", "Sparkles"),
    "pep-2019-x4-unit-2-foundation": (
        "The concrete foundation of a building under construction.", "foundation base concrete building construction", "Building2", "Landmark"),
    "pep-2019-x4-unit-2-freedom": (
        "A bird flying free symbolising freedom.", "freedom liberty free bird flying", "Bird", "Flag"),
    "pep-2019-x4-unit-2-frequency": (
        "A sound wave graph showing frequency.", "frequency sound wave radio signal graph", "AudioWaveform", "Zap"),
    "pep-2019-x4-unit-2-geothermal-park": (
        "Steaming pools at a geothermal park.", "geothermal park hot spring steam", "Flame", "Droplets"),
    "pep-2019-x4-unit-2-getaway": (
        "A beach getaway holiday destination.", "getaway vacation retreat holiday destination", "Palmtree", "Sun"),
    "pep-2019-x4-unit-2-geyser": (
        "Old Faithful geyser erupting with steam.", "geyser eruption steam water spray", "Droplets", "Flame"),
    "pep-2019-x4-unit-2-grand": (
        "A grand palace with a huge entrance.", "grand magnificent impressive palace large", "Landmark", "Building2"),
    "pep-2019-x4-unit-2-hatch": (
        "A baby chick hatching from an egg.", "hatch chick egg hatching cracking", "Egg", "Bird"),
    "pep-2019-x4-unit-2-hollow": (
        "A hollow log with an empty centre.", "hollow empty inside log opening", "CircleDotDashed", "TreeDeciduous"),
    "pep-2019-x4-unit-2-horn": (
        "A brass horn instrument on a stand.", "horn brass instrument music trumpet", "Music", "Mic"),
    "pep-2019-x4-unit-2-iconic": (
        "An iconic landmark like the Eiffel Tower.", "iconic famous landmark symbol Eiffel Tower", "Landmark", "Sparkles"),
    "pep-2019-x4-unit-2-james-cook": (
        "A statue of explorer Captain James Cook.", "James Cook explorer captain portrait", "Ship", "Landmark"),
    "pep-2019-x4-unit-2-joint": (
        "A person eating at a cheap joint diner.", "joint restaurant diner eatery place", "Utensils", "Store"),
    "pep-2019-x4-unit-2-kayaking": (
        "A person kayaking on a calm lake.", "kayaking kayak paddle lake water", "Waves", "PersonStanding"),
    "pep-2019-x4-unit-2-kiwi": (
        "A kiwi bird with a long beak in the wild.", "kiwi bird New Zealand native flightless", "Bird", "Leaf"),
    "pep-2019-x4-unit-2-liberty": (
        "The Statue of Liberty symbolising liberty.", "liberty freedom Statue of Liberty", "Landmark", "Flag"),
    "pep-2019-x4-unit-2-license": (
        "A driving license card document.", "license permit card driving document", "ScrollText", "CircleCheck"),
    "pep-2019-x4-unit-2-licensed": (
        "A licensed restaurant sign showing permission.", "licensed permit authorized approved sign", "CircleCheck", "Shield"),
    "pep-2019-x4-unit-2-located": (
        "A map pin showing where a place is located.", "located position place map pin", "MapPin", "Map"),
    "pep-2019-x4-unit-2-mammal": (
        "A mammal like a lion with its young.", "mammal animal lion warm blooded", "PawPrint", "Leaf"),
    "pep-2019-x4-unit-2-manuka-honey": (
        "A jar of manuka honey with a dipper.", "manuka honey jar New Zealand", "Coffee", "Leaf"),
    "pep-2019-x4-unit-2-minister": (
        "A government minister speaking at a podium.", "minister government official speaking", "Landmark", "Mic"),
    "pep-2019-x4-unit-2-monument": (
        "A tall historical monument in a square.", "monument statue memorial landmark", "Landmark", "Building2"),
    "pep-2019-x4-unit-2-peak-season": (
        "A crowded beach during peak season.", "peak season busy crowded tourist high", "Sun", "UsersRound"),
    "pep-2019-x4-unit-2-phase": (
        "A project timeline showing phases.", "phase stage period step timeline", "CircleDotDashed", "CalendarDays"),
    "pep-2019-x4-unit-2-pitch": (
        "A musician adjusting the pitch of a note.", "pitch note tone music high low", "Music", "AudioWaveform"),
    "pep-2019-x4-unit-2-political": (
        "A political debate with flags and microphones.", "political politics government debate election", "Landmark", "Mic"),
    "pep-2019-x4-unit-2-pouch": (
        "A kangaroo with a joey in its pouch.", "pouch kangaroo marsupial baby pouch", "PawPrint", "Package"),
    "pep-2019-x4-unit-2-premier": (
        "A premier leader addressing the nation.", "premier leader prime minister chief", "Landmark", "Mic"),
    "pep-2019-x4-unit-2-prime-minister": (
        "A prime minister at a press podium.", "prime minister leader government official", "Landmark", "Mic"),
    "pep-2019-x4-unit-2-prison": (
        "Prison cells with metal bars.", "prison jail bars cell", "Lock", "Landmark"),
    "pep-2019-x4-unit-2-sample": (
        "A scientist holding a sample tube.", "sample specimen tube laboratory", "FlaskConical", "Search"),
    "pep-2019-x4-unit-2-session": (
        "A music recording session in a studio.", "session recording meeting period studio", "Mic", "Timer"),
    "pep-2019-x4-unit-2-slogan": (
        "A protest banner with a slogan.", "slogan banner words protest", "Megaphone", "ScrollText"),
    "pep-2019-x4-unit-2-sponsor": (
        "A sponsor logo on a sports jersey.", "sponsor logo advertising support", "HandHeart", "Megaphone"),
    "pep-2019-x4-unit-2-straightforward": (
        "A straightforward arrow sign pointing directly.", "straightforward simple direct clear honest", "ArrowRight", "CircleCheck"),
    "pep-2019-x4-unit-2-strait": (
        "A strait of water between two lands.", "strait narrow sea passage water", "Waves", "MapPin"),
    "pep-2019-x4-unit-2-sulphuric-pool": (
        "A steaming yellow sulphuric pool.", "sulphuric pool sulphur hot spring yellow", "Flame", "Droplets"),
    "pep-2019-x4-unit-2-sydney": (
        "The Sydney Opera House with the harbour.", "Sydney Opera House Australia harbour", "Landmark", "Waves"),
    "pep-2019-x4-unit-2-tasmania": (
        "The wild coastline of Tasmania.", "Tasmania Australia island landscape", "Mountain", "Flag"),
    "pep-2019-x4-unit-2-tasmanian-devil": (
        "A Tasmanian devil with a loud roar.", "Tasmanian devil marsupial animal", "PawPrint", "Flame"),
    "pep-2019-x4-unit-2-temporary": (
        "A temporary road sign and cones.", "temporary short term provisional sign cones", "Timer", "TriangleAlert"),
    "pep-2019-x4-unit-2-the-bay-of-islands": (
        "The Bay of Islands coastal bays of New Zealand.", "Bay of Islands New Zealand bays", "Waves", "Mountain"),
    "pep-2019-x4-unit-2-the-haka": (
        "Maori performers doing the haka war dance.", "haka Maori war dance New Zealand", "UsersRound", "Flame"),
    "pep-2019-x4-unit-2-trunk": (
        "A tree trunk with rough bark.", "trunk tree bark log", "TreeDeciduous", "Leaf"),
    "pep-2019-x4-unit-2-vibrate": (
        "A phone vibrating on a table.", "vibrate vibration phone shake mobile", "Smartphone", "AudioWaveform"),
    "pep-2019-x4-unit-2-violence": (
        "A protest turning to violence.", "violence fight aggression attack conflict", "TriangleAlert", "Flame"),
    "pep-2019-x4-unit-2-violent": (
        "A violent storm with strong waves.", "violent fierce intense storm extreme", "CloudLightning", "TriangleAlert"),

    # ---- Unit 3 (sea exploration) ----
    "pep-2019-x4-unit-3-applaud": (
        "An audience applauding with raised hands.", "applaud clapping applause hands audience", "Hand", "UsersRound"),
    "pep-2019-x4-unit-3-arrest": (
        "Police officers making an arrest.", "arrest police handcuffs officer", "Shield", "Lock"),
    "pep-2019-x4-unit-3-behold-beheld-beheld": (
        "A person beholding a beautiful landscape in awe.", "behold see look witness view", "Eye", "Mountain"),
    "pep-2019-x4-unit-3-bond": (
        "A mother and child sharing a strong bond.", "bond connection relationship tie family", "HeartPulse", "UsersRound"),
    "pep-2019-x4-unit-3-ceylon": (
        "A vintage map of Ceylon tea plantation.", "Ceylon Sri Lanka tea old name", "Leaf", "Map"),
    "pep-2019-x4-unit-3-channel": (
        "A ship sailing through a channel.", "channel waterway passage sea route", "Waves", "Ship"),
    "pep-2019-x4-unit-3-churchill": (
        "Portrait of Winston Churchill with his signature.", "Winston Churchill portrait prime minister", "Landmark", "ScrollText"),
    "pep-2019-x4-unit-3-columbus": (
        "A statue of Christopher Columbus with ships.", "Christopher Columbus explorer ship discovery", "Ship", "Landmark"),
    "pep-2019-x4-unit-3-coral": (
        "A colourful coral reef underwater.", "coral reef underwater colorful ocean", "Fish", "Waves"),
    "pep-2019-x4-unit-3-coverage-kvard3": (
        "A news reporter covering a story on camera.", "coverage news report media broadcast", "Mic", "Camera"),
    "pep-2019-x4-unit-3-directory": (
        "A phone directory book listing contacts.", "directory phone book listings contacts", "ScrollText", "BookOpen"),
    "pep-2019-x4-unit-3-exploit": (
        "Workers being exploited in a factory.", "exploit take advantage workers labour", "TriangleAlert", "UsersRound"),
    "pep-2019-x4-unit-3-extend": (
        "A hand extending a bridge to span a river.", "extend lengthen stretch expand bridge", "Maximize", "Building2"),
    "pep-2019-x4-unit-3-ferdinand-magellan": (
        "A portrait of explorer Ferdinand Magellan.", "Ferdinand Magellan explorer voyage portrait", "Ship", "Compass"),
    "pep-2019-x4-unit-3-fleet": (
        "A fleet of ships sailing on the sea.", "fleet ships navy group armada", "Ship", "Waves"),
    "pep-2019-x4-unit-3-gallon": (
        "A gallon milk jug container.", "gallon jug milk measurement volume", "Package", "Droplets"),
    "pep-2019-x4-unit-3-in-a-league-of-one-s-own": (
        "A champion standing alone above the rest.", "league own best champion unbeatable", "Trophy", "PersonStanding"),
    "pep-2019-x4-unit-3-in-hand": (
        "Money held in hand ready to use.", "in hand available held cash hand", "Hand", "CircleCheck"),
    "pep-2019-x4-unit-3-league": (
        "A football league trophy and teams.", "league competition championship sports", "Trophy", "UsersRound"),
    "pep-2019-x4-unit-3-log": (
        "A captain writing in a ship log book.", "log record journal ship diary", "ScrollText", "PenLine"),
    "pep-2019-x4-unit-3-manned": (
        "A manned spacecraft with astronauts.", "manned spacecraft astronaut crewed", "Rocket", "UsersRound"),
    "pep-2019-x4-unit-3-marco-polo": (
        "A portrait of explorer Marco Polo.", "Marco Polo explorer merchant traveller", "Compass", "Ship"),
    "pep-2019-x4-unit-3-marine": (
        "Marine life underwater with fish and coral.", "marine sea ocean underwater life", "Fish", "Waves"),
    "pep-2019-x4-unit-3-maritime": (
        "Maritime ships at a busy port.", "maritime sea shipping port boats", "Ship", "Anchor"),
    "pep-2019-x4-unit-3-meanwhile": (
        "Two scenes happening meanwhile at the same time.", "meanwhile at the same time parallel", "CircleDotDashed", "Timer"),
    "pep-2019-x4-unit-3-merchant": (
        "A merchant selling goods at a market.", "merchant trader seller market goods", "Store", "CircleDollarSign"),
    "pep-2019-x4-unit-3-mercy": (
        "A person showing mercy helping a fallen stranger.", "mercy compassion kindness forgiveness", "HandHeart", "HeartPulse"),
    "pep-2019-x4-unit-3-migration": (
        "Birds in migration flying in formation.", "migration birds flying journey travel", "Bird", "Plane"),
    "pep-2019-x4-unit-3-mixture": (
        "A mixture of ingredients in a bowl.", "mixture blend mix combined ingredients", "Utensils", "CircleDotDashed"),
    "pep-2019-x4-unit-3-murder": (
        "Police investigating a murder crime scene.", "murder crime investigation police scene", "TriangleAlert", "Shield"),
    "pep-2019-x4-unit-3-negotiate": (
        "Two people negotiating over a table.", "negotiate agreement discuss bargain meeting", "MessagesSquare", "Handshake"),
    "pep-2019-x4-unit-3-opponent": (
        "Two boxers facing their opponents in a ring.", "opponent rival competitor boxing", "UsersRound", "TriangleAlert"),
    "pep-2019-x4-unit-3-politics": (
        "A political rally with flags.", "politics government election rally", "Landmark", "Flag"),
    "pep-2019-x4-unit-3-possession": (
        "Personal possessions packed in boxes.", "possessions belongings property personal items", "Package", "House"),
    "pep-2019-x4-unit-3-press-conference": (
        "A press conference with journalists and microphones.", "press conference journalists media microphones", "Mic", "Camera"),
    "pep-2019-x4-unit-3-profession": (
        "A doctor representing a profession in uniform.", "profession career job occupation work", "BriefcaseMedical", "PersonStanding"),
    "pep-2019-x4-unit-3-robin-lee-graham": (
        "A young sailor Robin Lee Graham on a boat.", "Robin Lee Graham sailor young voyager", "Ship", "Compass"),
    "pep-2019-x4-unit-3-royal": (
        "A royal crown on a cushion.", "royal crown monarchy king queen", "Crown", "Sparkles"),
    "pep-2019-x4-unit-3-set-sail": (
        "A sailing ship setting sail on the ocean.", "set sail sailing ship leaving harbour", "Ship", "Waves"),
    "pep-2019-x4-unit-3-spice": (
        "Colourful spice powders in small bowls.", "spice spices seasoning herbs cooking", "Flame", "Leaf"),
    "pep-2019-x4-unit-3-submersible": (
        "A submersible underwater vehicle in the ocean.", "submersible underwater vehicle deep sea", "Ship", "Droplets"),
    "pep-2019-x4-unit-3-tale": (
        "A storyteller telling a tale by a fire.", "tale story narrative legend telling", "ScrollText", "Flame"),
    "pep-2019-x4-unit-3-tax": (
        "A tax form with a calculator and money.", "tax form money payment government", "Calculator", "Landmark"),
    "pep-2019-x4-unit-3-tournament": (
        "A sports tournament trophy with players.", "tournament championship competition trophy", "Trophy", "UsersRound"),
    "pep-2019-x4-unit-3-underwater": (
        "A diver exploring underwater with fish.", "underwater sea diving ocean fish", "Droplets", "Fish"),
    "pep-2019-x4-unit-3-withdraw-withdrew-withdrawn": (
        "A hand withdrawing money from an ATM.", "withdraw take out money ATM", "Hand", "CircleDollarSign"),
    "pep-2019-x4-unit-3-withdraw-from": (
        "A player withdrawing from a match walking away.", "withdraw from quit leave walk away", "CircleX", "Footprints"),
    "pep-2019-x4-unit-3-zac-sunderland": (
        "Teenage sailor Zac Sunderland with his boat.", "Zac Sunderland young sailor round world", "Ship", "Compass"),

    # ---- Unit 4 (meeting the muse / sharing the world) ----
    "pep-2019-x4-unit-4-capsule": (
        "A space capsule landing with parachutes.", "capsule space spacecraft pod", "Rocket", "Package"),
    "pep-2019-x4-unit-4-a-chorus-of": (
        "A chorus of singers performing together.", "chorus group singing together voices", "Mic", "UsersRound"),
    "pep-2019-x4-unit-4-bubble": (
        "Soap bubbles floating in the air.", "bubble soap floating air", "CircleDotDashed", "Sparkles"),
    "pep-2019-x4-unit-4-cardiac": (
        "A cardiac monitor showing a heartbeat.", "cardiac heart medical monitor beat", "HeartPulse", "Activity"),
    "pep-2019-x4-unit-4-chemist": (
        "A chemist working with chemicals in a pharmacy.", "chemist pharmacist chemicals laboratory", "FlaskConical", "Pill"),
    "pep-2019-x4-unit-4-chorus": (
        "A choir chorus singing on stage.", "chorus choir singing stage", "Mic", "UsersRound"),
    "pep-2019-x4-unit-4-circuit": (
        "An electrical circuit with wires and bulb.", "circuit electric wiring board electronics", "Zap", "Cpu"),
    "pep-2019-x4-unit-4-circus": (
        "A circus tent with a big top.", "circus tent big top performance", "Tent", "Sparkles"),
    "pep-2019-x4-unit-4-congo": (
        "The Congo river rainforest landscape.", "Congo river country Africa rainforest", "Waves", "Leaf"),
    "pep-2019-x4-unit-4-consultation": (
        "A patient in consultation with a doctor.", "consultation doctor patient meeting advice", "MessagesSquare", "Stethoscope"),
    "pep-2019-x4-unit-4-contract": (
        "A signed legal contract document.", "contract legal document signed agreement", "ScrollText", "PenLine"),
    "pep-2019-x4-unit-4-criterion-pl-criteria-ri": (
        "A checklist showing evaluation criteria.", "criterion standard criteria checklist evaluation", "Ruler", "CircleCheck"),
    "pep-2019-x4-unit-4-deserve": (
        "A trophy that a hard worker deserves.", "deserve worthy earn merit reward", "Trophy", "CircleCheck"),
    "pep-2019-x4-unit-4-disability": (
        "A wheelchair ramp for people with disability.", "disability wheelchair accessibility support", "Accessibility", "HandHeart"),
    "pep-2019-x4-unit-4-disabled": (
        "A disabled person using a wheelchair.", "disabled wheelchair person accessibility", "Accessibility", "PersonStanding"),
    "pep-2019-x4-unit-4-drag": (
        "A person dragging a heavy suitcase.", "drag pull haul heavy luggage", "Footprints", "Package"),
    "pep-2019-x4-unit-4-dusty": (
        "A dusty room with dust in the air.", "dusty dust old room dirty", "Wind", "Cloud"),
    "pep-2019-x4-unit-4-ghana": (
        "The flag of Ghana with its colours.", "Ghana flag country Africa", "Flag", "Landmark"),
    "pep-2019-x4-unit-4-grant": (
        "A hand granting approval stamping a document.", "grant approval permission award funding", "CircleCheck", "HandHeart"),
    "pep-2019-x4-unit-4-handshake": (
        "Two business people sharing a handshake.", "handshake greeting business agreement", "Handshake", "CircleCheck"),
    "pep-2019-x4-unit-4-housing": (
        "Rows of housing homes in a neighbourhood.", "housing homes houses residential neighbourhood", "House", "Building2"),
    "pep-2019-x4-unit-4-hypothetical": (
        "A thought bubble with a hypothetical question.", "hypothetical imagined theoretical suppose", "Brain", "CircleDotDashed"),
    "pep-2019-x4-unit-4-input": (
        "A person inputting data on a keyboard.", "input data enter keyboard typing", "Keyboard", "Cpu"),
    "pep-2019-x4-unit-4-jam": (
        "A strawberry jam jar and toast.", "jam strawberry toast spread jar", "Coffee", "Package"),
    "pep-2019-x4-unit-4-lately": (
        "A calendar showing the recent days lately.", "lately recently recent time days", "CalendarDays", "Timer"),
    "pep-2019-x4-unit-4-leftover": (
        "Leftover food in containers in a fridge.", "leftover leftovers remaining food containers", "Utensils", "Package"),
    "pep-2019-x4-unit-4-not-to-mention": (
        "A list with additional items not to mention.", "not to mention besides moreover additional", "CirclePlus", "ScrollText"),
    "pep-2019-x4-unit-4-panama": (
        "The Panama Canal with ships passing.", "Panama Canal ships lock", "Ship", "Waves"),
    "pep-2019-x4-unit-4-papua-new-guinea": (
        "A map of Papua New Guinea.", "Papua New Guinea country map", "Map", "Flag"),
    "pep-2019-x4-unit-4-platform": (
        "A train platform with passengers waiting.", "platform train station railway", "TrainFront", "Landmark"),
    "pep-2019-x4-unit-4-plug": (
        "An electric plug with cord and socket.", "plug electric socket power cord", "Zap", "Plug"),
    "pep-2019-x4-unit-4-pray": (
        "A person praying with hands together.", "pray prayer praying hands worship", "HandHeart", "Sparkles"),
    "pep-2019-x4-unit-4-pray-that": (
        "A person hoping and praying that something happens.", "pray that hope wish prayer", "Sparkles", "HandHeart"),
    "pep-2019-x4-unit-4-privilege": (
        "A VIP pass showing privilege.", "privilege advantage right benefit VIP", "Medal", "CircleCheck"),
    "pep-2019-x4-unit-4-relay": (
        "Runners passing a baton in a relay race.", "relay race baton runners passing", "Footprints", "Zap"),
    "pep-2019-x4-unit-4-relay-to": (
        "A message relayed to another person.", "relay to pass forward message hand", "MessagesSquare", "ArrowRight"),
    "pep-2019-x4-unit-4-resign": (
        "A person resigning with a resignation letter.", "resign quit letter job leave", "CircleX", "ScrollText"),
    "pep-2019-x4-unit-4-rigid-rd3yd": (
        "A rigid stiff metal rod that will not bend.", "rigid stiff inflexible unbending", "Ruler", "Shield"),
    "pep-2019-x4-unit-4-ripe": (
        "Ripe red tomatoes ready to pick.", "ripe mature ready harvest tomatoes", "Apple", "Leaf"),
    "pep-2019-x4-unit-4-rubber": (
        "A rubber eraser on a pencil.", "rubber eraser pencil stationery", "Eraser", "Package"),
    "pep-2019-x4-unit-4-secondary": (
        "A secondary school building.", "secondary middle school education", "GraduationCap", "Building2"),
    "pep-2019-x4-unit-4-shade": (
        "Cool shade under a tree on a sunny day.", "shade shadow tree cool sunlight", "Sun", "Leaf"),
    "pep-2019-x4-unit-4-stability": (
        "A tower of blocks showing stability.", "stability balance steady stable blocks", "Scale", "Shield"),
    "pep-2019-x4-unit-4-tablet": (
        "A tablet computer on a desk.", "tablet computer device screen", "Tablet", "Cpu"),
    "pep-2019-x4-unit-4-take-for-granted": (
        "A person taking clean water for granted.", "take for granted assume unappreciated water", "Droplets", "Lightbulb"),
    "pep-2019-x4-unit-4-tube": (
        "A metal tube pipe cylinder.", "tube pipe cylinder hollow", "Wrench", "CircleDotDashed"),
    "pep-2019-x4-unit-4-tune": (
        "A sheet of music with a tune.", "tune melody song music notes", "Music", "ScrollText"),
    "pep-2019-x4-unit-4-uniform": (
        "School students wearing uniforms.", "uniform school clothing students", "Shirt", "UsersRound"),
    "pep-2019-x4-unit-4-weed": (
        "Weeds growing among garden plants.", "weed weeds garden unwanted plant", "Leaf", "Sprout"),
    "pep-2019-x4-unit-4-wrinkle": (
        "Wrinkles on an elderly person's face.", "wrinkle wrinkles face aging skin", "PersonStanding", "Eye"),

    # ---- Unit 5 (launching your career) ----
    "pep-2019-x4-unit-5-a-chest-of-drawers": (
        "A wooden chest of drawers with many drawers.", "chest of drawers furniture dresser", "Package", "Building2"),
    "pep-2019-x4-unit-5-accountant": (
        "An accountant working with numbers at a desk.", "accountant finance numbers calculator office", "Calculator", "ScrollText"),
    "pep-2019-x4-unit-5-accuse": (
        "A person accusing another with a pointing finger.", "accuse blame point charge guilt", "TriangleAlert", "MessagesSquare"),
    "pep-2019-x4-unit-5-acquire": (
        "A hand acquiring a new certificate.", "acquire gain obtain achieve certificate", "HandHeart", "Trophy"),
    "pep-2019-x4-unit-5-aptitude": (
        "A student showing aptitude at a chess game.", "aptitude talent ability skill natural", "Brain", "Trophy"),
    "pep-2019-x4-unit-5-assemble": (
        "A person assembling furniture with tools.", "assemble build construct furniture tools", "Wrench", "Package"),
    "pep-2019-x4-unit-5-attend-to": (
        "A nurse attending to a patient.", "attend to care tend look patient", "HandHeart", "Stethoscope"),
    "pep-2019-x4-unit-5-bounce": (
        "A ball bouncing on the ground.", "bounce ball bouncing rebound", "CircleDotDashed", "Activity"),
    "pep-2019-x4-unit-5-bounce-around": (
        "A child bouncing around jumping with joy.", "bounce around jumping energetic playful", "Activity", "Sparkles"),
    "pep-2019-x4-unit-5-breast": (
        "A doctor examining a patient during breast cancer screening.", "breast health medical examination cancer", "HeartPulse", "Stethoscope"),
    "pep-2019-x4-unit-5-categorise": (
        "Colourful items categorised into labelled boxes.", "categorise classify group sort categories", "Folder", "CircleDotDashed"),
    "pep-2019-x4-unit-5-code": (
        "Computer code on a screen with brackets.", "code programming computer developer screen", "Code", "Cpu"),
    "pep-2019-x4-unit-5-collar": (
        "A dog wearing a collar with a tag.", "collar dog neck pet tag", "PawPrint", "Shield"),
    "pep-2019-x4-unit-5-come-to-a-conclusion": (
        "A team coming to a conclusion at a meeting.", "conclusion decision deduce whiteboard meeting", "CircleCheck", "Brain"),
    "pep-2019-x4-unit-5-communist": (
        "A communist flag with a hammer and sickle.", "communist communism flag hammer sickle", "Flag", "Landmark"),
    "pep-2019-x4-unit-5-council": (
        "A city council meeting in a hall.", "council meeting government committee hall", "Landmark", "UsersRound"),
    "pep-2019-x4-unit-5-cv-bre": (
        "A CV resume document with a photo.", "CV resume curriculum vitae document job", "ScrollText", "BriefcaseBusiness"),
    "pep-2019-x4-unit-5-debt": (
        "A pile of unpaid debt bills.", "debt owe money bills unpaid", "CircleDollarSign", "TriangleAlert"),
    "pep-2019-x4-unit-5-dedicate": (
        "A person dedicating a book to someone.", "dedicate devote commit honour present", "HandHeart", "HeartPulse"),
    "pep-2019-x4-unit-5-desert": (
        "A sandy desert with dunes.", "desert sand dunes arid landscape", "Sun", "Mountain"),
    "pep-2019-x4-unit-5-detective": (
        "A detective examining clues with a magnifying glass.", "detective investigator clues magnifying glass", "Search", "Eye"),
    "pep-2019-x4-unit-5-disk": (
        "A computer disk disc in a drive.", "disk disc storage computer optical", "Disc", "Cpu"),
    "pep-2019-x4-unit-5-employer": (
        "An employer hiring a new worker.", "employer boss manager company hiring", "BriefcaseBusiness", "UsersRound"),
    "pep-2019-x4-unit-5-entrepreneur": (
        "An entrepreneur in a startup office.", "entrepreneur startup business founder", "Lightbulb", "TrendingUp"),
    "pep-2019-x4-unit-5-estate": (
        "A large country estate with gardens.", "estate property mansion land country", "House", "Landmark"),
    "pep-2019-x4-unit-5-real-estate-agent": (
        "An estate agent showing a house.", "estate agent realtor property house selling", "House", "Store"),
    "pep-2019-x4-unit-5-finance": (
        "Finance charts with rising stock market.", "finance money investment stocks banking", "TrendingUp", "CircleDollarSign"),
    "pep-2019-x4-unit-5-flea-collar": (
        "A dog wearing a flea collar.", "flea collar dog parasite prevention", "PawPrint", "Shield"),
    "pep-2019-x4-unit-5-fry": (
        "A chef frying food in a pan.", "fry frying pan oil cooking", "Flame", "Utensils"),
    "pep-2019-x4-unit-5-geometry": (
        "Geometry shapes and tools on a desk.", "geometry shapes math ruler compass", "Ruler", "CircleDotDashed"),
    "pep-2019-x4-unit-5-graphic": (
        "A graphic design on a computer screen.", "graphic design illustration digital art", "Palette", "Presentation"),
    "pep-2019-x4-unit-5-greedy": (
        "A greedy person holding too much money.", "greedy selfish avarice money hoarding", "CircleDollarSign", "TriangleAlert"),
    "pep-2019-x4-unit-5-head-start": (
        "A runner at a head start at the starting line.", "head start advantage beginning ahead", "Flag", "Footprints"),
    "pep-2019-x4-unit-5-hydrogen": (
        "The periodic table element hydrogen.", "hydrogen element gas periodic table H", "Atom", "FlaskConical"),
    "pep-2019-x4-unit-5-intermediate": (
        "An intermediate level English class.", "intermediate level middle course learning", "GraduationCap", "TrendingUp"),
    "pep-2019-x4-unit-5-justice": (
        "Lady Justice statue with scales.", "justice law scales fairness court", "Scale", "Landmark"),
    "pep-2019-x4-unit-5-knit": (
        "Hands knitting with wool needles.", "knit knitting wool needles craft", "Activity", "Scissors"),
    "pep-2019-x4-unit-5-lawyer": (
        "A lawyer in a courtroom with files.", "lawyer attorney court law legal", "Landmark", "ScrollText"),
    "pep-2019-x4-unit-5-marie-curie": (
        "Portrait of scientist Marie Curie.", "Marie Curie scientist physicist portrait", "Atom", "FlaskConical"),
    "pep-2019-x4-unit-5-olivia": (
        "A woman named Olivia in a portrait.", "Olivia woman young portrait", "User", "Sparkles"),
    "pep-2019-x4-unit-5-orient": (
        "A compass orienting a map to find direction.", "orient direction orientate navigate compass", "Compass", "Map"),
    "pep-2019-x4-unit-5-participant": (
        "A participant raising a hand at an event.", "participant attendee involved member event", "UsersRound", "Hand"),
    "pep-2019-x4-unit-5-pets-public-english-test-system": (
        "An English test certificate in an exam hall.", "PETS English exam certificate test", "GraduationCap", "ScrollText"),
    "pep-2019-x4-unit-5-priority": (
        "A priority list with the top item marked.", "priority importance first urgent order", "Flag", "TrendingUp"),
    "pep-2019-x4-unit-5-proficiency": (
        "A certificate showing language proficiency.", "proficiency skill mastery competence certificate", "Medal", "ScrollText"),
    "pep-2019-x4-unit-5-profile": (
        "A personal profile page with a photo.", "profile biography portrait personal summary", "User", "ScrollText"),
    "pep-2019-x4-unit-5-radium": (
        "Glowing radium radioactive element sample.", "radium element radioactive glow chemistry", "Atom", "FlaskConical"),
    "pep-2019-x4-unit-5-resume-bre-cv": (
        "A resume document listing work experience.", "resume CV work experience document", "ScrollText", "BriefcaseBusiness"),
    "pep-2019-x4-unit-5-scenario": (
        "A person planning a scenario with sticky notes.", "scenario situation plan projection case", "Brain", "Lightbulb"),
    "pep-2019-x4-unit-5-sew-sewed-sewn-sewed": (
        "A person sewing fabric with a needle.", "sew sewing needle thread fabric", "Scissors", "Activity"),
    "pep-2019-x4-unit-5-socialist": (
        "A socialist rally with red flags.", "socialist socialism rally red flag", "Flag", "UsersRound"),
    "pep-2019-x4-unit-5-spy": (
        "A spy in a coat with a hidden camera.", "spy secret agent covert intelligence", "Eye", "Shield"),
    "pep-2019-x4-unit-5-supervise": (
        "A manager supervising workers on site.", "supervise oversee monitor manage workers", "Eye", "UsersRound"),
    "pep-2019-x4-unit-5-the-communist-manifesto": (
        "The Communist Manifesto book cover.", "Communist Manifesto book Marx political", "ScrollText", "BookOpen"),
    "pep-2019-x4-unit-5-wool": (
        "A ball of wool with knitting needles.", "wool yarn knitting sheep fleece", "Activity", "Leaf"),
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
