#!/usr/bin/env python3
"""Merge curated semantic image samples for x2 (selective-compulsory book 2)
words into data/semantic-image-samples.json.

Only words that would otherwise produce poor/misleading image results from a
plain lemma query get a sample here (abstract nouns, abstract verbs, abstract
adjectives and adverbs, phrasal verbs and multiword expressions, proper nouns,
place names and people, technical/scientific terms, and any term whose plain
query could collide with an unrelated meaning such as cast/cell/jet/firm/ray).
Concrete, unambiguous nouns (astronomer, microscope, garlic, steak, goat, ...)
keep the plain lemma query. Entries are keyed by wordId; existing entries are
preserved (no overwrite).
"""
import json
from pathlib import Path

SAMPLES_PATH = Path(__file__).resolve().parent.parent / "data" / "semantic-image-samples.json"

# wordId -> (scene, searchQuery, primaryIcon, secondaryIcon)
CURATED = {
    # ---- Unit 1 (science and scientists) ----
    "pep-2019-x2-unit-1-above-all": (
        "A golden trophy on a podium, above all others.", "above all most important priority trophy", "Trophy", "Flag"),
    "pep-2019-x2-unit-1-abstract": (
        "A colourful abstract painting of shapes and lines.", "abstract art painting shapes colours", "Palette", "Sparkles"),
    "pep-2019-x2-unit-1-aerospace": (
        "A rocket launching skyward representing the aerospace industry.", "aerospace rocket launch space industry", "Rocket", "Cpu"),
    "pep-2019-x2-unit-1-assistant": (
        "An administrative assistant working at a reception desk.", "assistant office reception worker desk", "PersonStanding", "ClipboardList"),
    "pep-2019-x2-unit-1-astronomy": (
        "A telescope pointed at a starry night sky for astronomy.", "astronomy telescope stars night sky", "Telescope", "Sparkles"),
    "pep-2019-x2-unit-1-attend-to": (
        "A nurse attending to a patient in a hospital bed.", "attend to care nurse patient hospital", "HeartPulse", "HandHeart"),
    "pep-2019-x2-unit-1-aviation": (
        "Airplanes lined up at an aviation airport.", "aviation airplane airport industry", "Plane", "Cpu"),
    "pep-2019-x2-unit-1-besides": (
        "A hand adding one more coin to a pile, meaning in addition.", "besides in addition extra more", "CirclePlus", "Hand"),
    "pep-2019-x2-unit-1-blame": (
        "A finger pointing at someone in blame.", "blame accuse pointing responsibility", "TriangleAlert", "Hand"),
    "pep-2019-x2-unit-1-break-out": (
        "Fire breaking out of a building with rising flames.", "break out fire erupt flames", "Flame", "TriangleAlert"),
    "pep-2019-x2-unit-1-brilliant": (
        "A dazzling brilliant gem sparkling in the light.", "brilliant bright sparkling diamond gem", "Sparkles", "Gem"),
    "pep-2019-x2-unit-1-cambridge": (
        "The historic Cambridge University campus in England.", "Cambridge University England colleges", "Landmark", "GraduationCap"),
    "pep-2019-x2-unit-1-cast": (
        "A tree casting a long shadow on the ground.", "cast shadow sun light ground", "Sun", "CircleDotDashed"),
    "pep-2019-x2-unit-1-cell": (
        "A biological cell viewed under a microscope.", "cell biology microscopic nucleus", "FlaskConical", "CircleDotDashed"),
    "pep-2019-x2-unit-1-cholera": (
        "A historical map of a cholera outbreak in London.", "cholera outbreak epidemic historical", "TriangleAlert", "HeartPulse"),
    "pep-2019-x2-unit-1-come-down": (
        "A person sneezing in bed sick with a cold.", "come down with sick cold flu symptoms", "Pill", "HeartPulse"),
    "pep-2019-x2-unit-1-concept": (
        "A designer sketching a concept for a new product.", "concept idea design sketch thinking", "Lightbulb", "Brain"),
    "pep-2019-x2-unit-1-concrete": (
        "Wet concrete being poured into a construction formwork.", "concrete construction cement building", "Building2", "Wrench"),
    "pep-2019-x2-unit-1-contradictory": (
        "Two arrows pointing in opposite directions showing contradiction.", "contradictory opposite conflicting arrows", "CircleDotDashed", "TriangleAlert"),
    "pep-2019-x2-unit-1-decrease": (
        "A bar chart with a downward trend showing decrease.", "decrease decline downward chart reduce", "TrendingDown", "CircleDotDashed"),
    "pep-2019-x2-unit-1-defend": (
        "A soldier defending a fortress wall.", "defend protect guard soldier fortress", "Shield", "Landmark"),
    "pep-2019-x2-unit-1-dehydration": (
        "A person drinking water in extreme heat suffering dehydration.", "dehydration thirsty drought water", "Droplets", "TriangleAlert"),
    "pep-2019-x2-unit-1-diarrhoea": (
        "A bottle of oral rehydration salts for diarrhoea treatment.", "diarrhoea stomach illness rehydration", "Pill", "HeartPulse"),
    "pep-2019-x2-unit-1-epidemiology": (
        "A scientist tracking a disease outbreak on a map.", "epidemiology disease outbreak research map", "FlaskConical", "Search"),
    "pep-2019-x2-unit-1-fault": (
        "A fault line crack in the earth's crust.", "fault line earthquake earth crack", "TriangleAlert", "Mountain"),
    "pep-2019-x2-unit-1-finding": (
        "A scientist recording findings in a research notebook.", "finding research discovery result data", "Search", "ScrollText"),
    "pep-2019-x2-unit-1-framework": (
        "The steel framework skeleton of a building under construction.", "framework structure skeleton building steel", "Building2", "LayoutGrid"),
    "pep-2019-x2-unit-1-fred-hoyle": (
        "Portrait of astronomer Fred Hoyle.", "Fred Hoyle astronomer portrait", "Atom", "Telescope"),
    "pep-2019-x2-unit-1-frustrated": (
        "A frustrated person holding their head at a desk.", "frustrated annoyed stressed frustrated", "TriangleAlert", "PersonStanding"),
    "pep-2019-x2-unit-1-furthermore": (
        "A speaker adding another point with a raised finger.", "furthermore moreover additionally point", "CirclePlus", "MessagesSquare"),
    "pep-2019-x2-unit-1-germ": (
        "Microscopic germs on a surface magnified.", "germ microbe bacteria magnified", "FlaskConical", "TriangleAlert"),
    "pep-2019-x2-unit-1-gifted": (
        "A gifted child painting with extraordinary talent.", "gifted talented skilled child painting", "Sparkles", "Brain"),
    "pep-2019-x2-unit-1-handle": (
        "A hand turning a door handle.", "handle door knob grip", "Hand", "Wrench"),
    "pep-2019-x2-unit-1-household": (
        "A happy family at home in their household.", "household family home members living", "House", "UsersRound"),
    "pep-2019-x2-unit-1-in-charge-of": (
        "A manager in charge of a team at a meeting.", "in charge of manager leader responsible", "Presentation", "UsersRound"),
    "pep-2019-x2-unit-1-infect": (
        "A scientist infecting a cell culture in a petri dish.", "infect virus bacteria laboratory petri", "FlaskConical", "TriangleAlert"),
    "pep-2019-x2-unit-1-infection": (
        "A red infected wound being treated.", "infection wound bacteria inflammation", "HeartPulse", "TriangleAlert"),
    "pep-2019-x2-unit-1-initial": (
        "The initial letter of a word highlighted at the start.", "initial beginning first letter start", "CircleDotDashed", "ScrollText"),
    "pep-2019-x2-unit-1-intervention": (
        "A doctor intervening to save a patient in surgery.", "intervention medical emergency surgery", "Hand", "HeartPulse"),
    "pep-2019-x2-unit-1-jet": (
        "A passenger jet flying high in the sky.", "jet airplane passenger flight sky", "Plane", "Rocket"),
    "pep-2019-x2-unit-1-leadership": (
        "A leader guiding a team up a mountain.", "leadership leader guiding team direction", "Flag", "UsersRound"),
    "pep-2019-x2-unit-1-link": (
        "Chain links connected together symbolising a link.", "link chain connection connected", "Link", "CircleDotDashed"),
    "pep-2019-x2-unit-1-mechanical": (
        "Mechanical gears turning inside a machine.", "mechanical gears machinery engineering", "Settings", "Cpu"),
    "pep-2019-x2-unit-1-multiple": (
        "Multiple colourful balls grouped together in a row.", "multiple many several group", "CircleDotDashed", "Package"),
    "pep-2019-x2-unit-1-non-newtonian-fluid": (
        "A hand slowly sinking into cornstarch non-Newtonian fluid.", "non newtonian fluid cornstarch oobleck experiment", "FlaskConical", "Droplets"),
    "pep-2019-x2-unit-1-once-and-for-all": (
        "A person closing a door once and for all with finality.", "once and for all finally permanently final", "CircleCheck", "Flag"),
    "pep-2019-x2-unit-1-outstanding": (
        "An outstanding athlete receiving a gold medal.", "outstanding excellent achievement medal award", "Trophy", "Medal"),
    "pep-2019-x2-unit-1-patriotic": (
        "Waving national flags at a patriotic celebration.", "patriotic national flag patriotism celebration", "Flag", "HeartPulse"),
    "pep-2019-x2-unit-1-plasma": (
        "A test tube of blood plasma separating in a centrifuge.", "plasma blood test tube centrifuge", "Droplets", "FlaskConical"),
    "pep-2019-x2-unit-1-pour": (
        "A hand pouring water from a jug into a glass.", "pour water jug glass liquid", "Droplets", "Hand"),
    "pep-2019-x2-unit-1-proof": (
        "A detective holding a magnifying glass over evidence proof.", "proof evidence verify magnifying glass", "Search", "Shield"),
    "pep-2019-x2-unit-1-protein": (
        "Protein-rich foods including eggs and meat on a plate.", "protein food eggs meat nutrition", "Egg", "Utensils"),
    "pep-2019-x2-unit-1-pump": (
        "A hand pumping a bicycle pump into a tyre.", "pump air inflate bicycle tyre", "Wrench", "Zap"),
    "pep-2019-x2-unit-1-pure": (
        "Pure clear mountain spring water.", "pure clean clear water spring", "Droplets", "Sparkles"),
    "pep-2019-x2-unit-1-queen-victoria": (
        "Portrait of Queen Victoria of Britain.", "Queen Victoria portrait British monarch", "Crown", "Landmark"),
    "pep-2019-x2-unit-1-raw": (
        "Raw uncooked meat and vegetables on a cutting board.", "raw uncooked food fresh ingredients", "Utensils", "Leaf"),
    "pep-2019-x2-unit-1-severe": (
        "A severe storm with dark clouds and lightning.", "severe harsh intense storm weather", "CloudLightning", "TriangleAlert"),
    "pep-2019-x2-unit-1-shadow": (
        "A person's long shadow cast on the ground at sunset.", "shadow silhouette sunset ground light", "Sun", "CircleDotDashed"),
    "pep-2019-x2-unit-1-shift": (
        "A nurse on a night shift at the hospital.", "shift work schedule night nurse", "Timer", "Moon"),
    "pep-2019-x2-unit-1-solid": (
        "Solid ice cubes forming a solid block.", "solid firm hard ice block", "Package", "Snowflake"),
    "pep-2019-x2-unit-1-statistic": (
        "A dashboard showing statistics in charts.", "statistic data chart graph numbers", "Presentation", "TrendingUp"),
    "pep-2019-x2-unit-1-steady": (
        "A steady hand holding a cup without spilling.", "steady stable firm balanced hand", "CircleCheck", "Hand"),
    "pep-2019-x2-unit-1-stephen-hawking": (
        "Portrait of physicist Stephen Hawking.", "Stephen Hawking physicist portrait", "Brain", "Atom"),
    "pep-2019-x2-unit-1-subscribe": (
        "A person clicking subscribe on a screen.", "subscribe follow channel button online", "Bell", "Smartphone"),
    "pep-2019-x2-unit-1-subscribe-to": (
        "A person agreeing by nodding to subscribe to an idea.", "subscribe to agree endorse support opinion", "CircleCheck", "ThumbsUp"),
    "pep-2019-x2-unit-1-substantial": (
        "A substantial pile of gold bars, large in quantity.", "substantial large considerable amount gold", "Package", "TrendingUp"),
    "pep-2019-x2-unit-1-suspect": (
        "A detective suspecting a person under investigation.", "suspect investigation detective person", "Search", "Eye"),
    "pep-2019-x2-unit-1-thanks-to": (
        "A team celebrating success thanks to their cooperation.", "thanks to because of thanks gratitude", "HandHeart", "UsersRound"),
    "pep-2019-x2-unit-1-the-big-bang-theory": (
        "An illustration of the Big Bang universe expansion.", "big bang theory universe expansion cosmos", "Atom", "Sparkles"),
    "pep-2019-x2-unit-1-the-jet-propulsion-laboratory": (
        "NASA's Jet Propulsion Laboratory in California.", "NASA Jet Propulsion Laboratory Pasadena", "Rocket", "Cpu"),
    "pep-2019-x2-unit-1-theoretical-framework": (
        "A scientist writing a theoretical framework diagram on a board.", "theoretical framework model diagram research", "Brain", "Presentation"),
    "pep-2019-x2-unit-1-thinking": (
        "A person thinking deeply with a hand on their chin.", "thinking thought reflection deep mind", "Brain", "Lightbulb"),
    "pep-2019-x2-unit-1-trace": (
        "A detective tracing a route on a map.", "trace track follow route map", "Map", "Search"),
    "pep-2019-x2-unit-1-transform": (
        "A caterpillar transforming into a butterfly.", "transform change metamorphosis butterfly", "Sparkles", "Copy"),
    "pep-2019-x2-unit-1-vaccine": (
        "A vaccine vial and syringe in a clinic.", "vaccine injection vial immunisation clinic", "Pill", "FlaskConical"),
    "pep-2019-x2-unit-1-virus": (
        "A virus particle under a microscope.", "virus microscope pathogen infection", "FlaskConical", "TriangleAlert"),
    "pep-2019-x2-unit-1-vivid": (
        "Vivid colourful flowers in bright sunshine.", "vivid bright colourful intense flowers", "Palette", "Sun"),
    "pep-2019-x2-unit-1-water-pump": (
        "A hand pump drawing water at a well.", "water pump hand pump well water", "Droplets", "Wrench"),

    # ---- Unit 2 (bridging cultures / study abroad) ----
    "pep-2019-x2-unit-2-adaptation": (
        "A film adaptation poster showing a book becoming a movie.", "adaptation movie book film version", "Clapperboard", "ScrollText"),
    "pep-2019-x2-unit-2-aisha": (
        "Portrait of a young woman named Aisha.", "Aisha woman portrait name", "PersonStanding", "Sparkles"),
    "pep-2019-x2-unit-2-ambition": (
        "A person climbing stairs towards a distant goal with ambition.", "ambition goal drive determination success", "TrendingUp", "Target"),
    "pep-2019-x2-unit-2-ambitious": (
        "An ambitious entrepreneur setting a high goal.", "ambitious driven determined goal career", "Rocket", "TrendingUp"),
    "pep-2019-x2-unit-2-angle": (
        "A geometry angle measured with a protractor.", "angle geometry degrees protractor", "Ruler", "Compass"),
    "pep-2019-x2-unit-2-as-far-as-i-am-concerned": (
        "A person speaking about their personal opinion.", "as far as I am concerned opinion personal view", "MessagesSquare", "PersonStanding"),
    "pep-2019-x2-unit-2-as-far-as-i-know": (
        "A person shrugging while sharing what they know.", "as far as I know knowledge information", "Lightbulb", "MessagesSquare"),
    "pep-2019-x2-unit-2-behave": (
        "Children behaving well in a classroom.", "behave conduct well mannered classroom", "UsersRound", "CircleCheck"),
    "pep-2019-x2-unit-2-belt": (
        "A leather belt buckled around a waist.", "belt waist buckle leather clothing", "Shirt", "CircleCheck"),
    "pep-2019-x2-unit-2-boom": (
        "A booming city skyline with rising cranes.", "boom economic growth prosper city cranes", "TrendingUp", "Building2"),
    "pep-2019-x2-unit-2-budget": (
        "A person planning a budget with a calculator and bills.", "budget finance money planning calculator", "Wallet", "Calculator"),
    "pep-2019-x2-unit-2-cite": (
        "A student citing a source in an essay with quotation marks.", "cite quote source reference academic", "ScrollText", "MessagesSquare"),
    "pep-2019-x2-unit-2-comfort": (
        "A mother comforting a crying child with a hug.", "comfort console hug soothe child", "HandHeart", "HeartPulse"),
    "pep-2019-x2-unit-2-comfort-zone": (
        "A person stepping out of a chalk circle comfort zone.", "comfort zone step out challenge growth", "CircleDotDashed", "PersonStanding"),
    "pep-2019-x2-unit-2-competence": (
        "A skilled surgeon performing surgery with competence.", "competence skill ability capability expert", "CircleCheck", "Brain"),
    "pep-2019-x2-unit-2-competent": (
        "A competent engineer confidently fixing a machine.", "competent capable skilled confident worker", "CircleCheck", "Wrench"),
    "pep-2019-x2-unit-2-complex": (
        "A complex maze puzzle with many tangled paths.", "complex complicated intricate maze puzzle", "CircleDotDashed", "Brain"),
    "pep-2019-x2-unit-2-cooperate": (
        "Two hands shaking cooperating on a project.", "cooperate collaborate teamwork handshake", "HandHeart", "UsersRound"),
    "pep-2019-x2-unit-2-cost-an-arm-and-a-leg": (
        "A price tag showing an extremely expensive item.", "cost an arm and a leg expensive price", "TriangleAlert", "Wallet"),
    "pep-2019-x2-unit-2-culture-shock": (
        "A confused traveller surrounded by a new foreign culture.", "culture shock foreign travel confusion new", "Globe", "TriangleAlert"),
    "pep-2019-x2-unit-2-deny": (
        "A person shaking their head to deny an accusation.", "deny refuse reject shake head no", "CircleX", "TriangleAlert"),
    "pep-2019-x2-unit-2-departure": (
        "A departure board at an airport showing flights.", "departure leaving airport flight board", "Plane", "MapPin"),
    "pep-2019-x2-unit-2-depress": (
        "A person feeling low and sad sitting alone.", "depress sad low mood blue", "Moon", "Cloud"),
    "pep-2019-x2-unit-2-depressed": (
        "A person sitting alone in the dark feeling depressed.", "depressed sadness lonely down", "Moon", "Cloud"),
    "pep-2019-x2-unit-2-dramatic": (
        "A dramatic sky with dramatic clouds at sunset.", "dramatic striking impressive sunset sky", "Cloud", "Sparkles"),
    "pep-2019-x2-unit-2-edition": (
        "The front page of a newspaper edition.", "edition newspaper issue print copy", "Newspaper", "ScrollText"),
    "pep-2019-x2-unit-2-engage": (
        "Students engaging actively in a class discussion.", "engage participate involved active class", "UsersRound", "MessagesSquare"),
    "pep-2019-x2-unit-2-engage-in": (
        "Volunteers engaging in community service work.", "engage in participate involved activity", "UsersRound", "HandHeart"),
    "pep-2019-x2-unit-2-envoy": (
        "A diplomatic envoy meeting officials in a formal setting.", "envoy diplomat ambassador official meeting", "Landmark", "UsersRound"),
    "pep-2019-x2-unit-2-expectation": (
        "A person looking forward with expectation at a future goal.", "expectation hope anticipate future goal", "Eye", "TrendingUp"),
    "pep-2019-x2-unit-2-expense": (
        "A pile of bills showing monthly expenses.", "expense cost spending money bills", "Receipt", "Calculator"),
    "pep-2019-x2-unit-2-expose": (
        "A photograph being exposed to light in a darkroom.", "expose reveal uncover light exposure", "Camera", "Sun"),
    "pep-2019-x2-unit-2-exposure": (
        "A sign warning of radiation exposure.", "exposure hazard warning radiation contact", "TriangleAlert", "FlaskConical"),
    "pep-2019-x2-unit-2-feel-at-home": (
        "A person relaxing comfortably in a cosy home.", "feel at home comfortable cosy relaxed", "House", "HeartPulse"),
    "pep-2019-x2-unit-2-firm": (
        "A modern corporate firm office building.", "firm company business corporation office", "Building2", "Landmark"),
    "pep-2019-x2-unit-2-gain": (
        "A hand gaining a gold medal in victory.", "gain obtain achieve earn win", "TrendingUp", "Trophy"),
    "pep-2019-x2-unit-2-generally-speaking": (
        "A speaker addressing a group in general.", "generally speaking in general broadly", "MessagesSquare", "UsersRound"),
    "pep-2019-x2-unit-2-get-involved-in": (
        "Students getting involved in a school club activity.", "get involved in join participate activity", "UsersRound", "HeartPulse"),
    "pep-2019-x2-unit-2-grasp": (
        "A hand grasping firmly around a rope.", "grasp grip hold firmly hand", "Hand", "CircleDotDashed"),
    "pep-2019-x2-unit-2-homesickness": (
        "A student looking at a family photo feeling homesick.", "homesickness missing home family nostalgic", "House", "Moon"),
    "pep-2019-x2-unit-2-in-summary": (
        "A speaker giving a summary at the end of a talk.", "in summary to conclude summarize recap", "CircleCheck", "ScrollText"),
    "pep-2019-x2-unit-2-initiative": (
        "People joining a community green initiative planting trees.", "initiative program project campaign action", "Sprout", "UsersRound"),
    "pep-2019-x2-unit-2-insight": (
        "A light bulb above a head showing a sudden insight.", "insight understanding perception light bulb", "Lightbulb", "Brain"),
    "pep-2019-x2-unit-2-involve": (
        "People involved together in a group project.", "involve include engage participate group", "UsersRound", "CircleDotDashed"),
    "pep-2019-x2-unit-2-logical": (
        "A logical sequence of steps in a flowchart.", "logical reasoning step sequence flowchart", "Brain", "Presentation"),
    "pep-2019-x2-unit-2-mature": (
        "A mature tree full of ripe fruit.", "mature ripe developed grown fruit tree", "Leaf", "Sprout"),
    "pep-2019-x2-unit-2-messenger": (
        "A messenger courier delivering a package on a bike.", "messenger courier delivery bike parcel", "Bike", "Package"),
    "pep-2019-x2-unit-2-motivate": (
        "A coach motivating athletes with encouragement.", "motivate encourage inspire coach team", "Flame", "Megaphone"),
    "pep-2019-x2-unit-2-motivated": (
        "A motivated student studying with energy and focus.", "motivated driven enthusiastic determined student", "Flame", "Brain"),
    "pep-2019-x2-unit-2-motivation": (
        "A person climbing a mountain driven by motivation.", "motivation drive determination inspiration goal", "TrendingUp", "Target"),
    "pep-2019-x2-unit-2-optimistic": (
        "A person looking at a bright sunrise with optimism.", "optimistic positive hopeful bright sunrise", "Sun", "Sparkles"),
    "pep-2019-x2-unit-2-outcome": (
        "A chess board showing the final outcome of a game.", "outcome result consequence final ending", "CircleCheck", "Target"),
    "pep-2019-x2-unit-2-outlook": (
        "A person looking out at a hopeful future outlook.", "outlook perspective future view attitude", "Eye", "Mountain"),
    "pep-2019-x2-unit-2-overwhelming": (
        "A person overwhelmed by a huge pile of work.", "overwhelming powerful intense flood", "TriangleAlert", "Cloud"),
    "pep-2019-x2-unit-2-participate": (
        "People participating in a marathon race together.", "participate take part join race", "UsersRound", "PersonStanding"),
    "pep-2019-x2-unit-2-participate-in": (
        "Children participating in a school sports day.", "participate in take part sports event", "UsersRound", "Trophy"),
    "pep-2019-x2-unit-2-participation": (
        "Students raising hands in active participation.", "participation involvement joining activity class", "UsersRound", "Hand"),
    "pep-2019-x2-unit-2-perspective": (
        "A photo showing a unique perspective from above.", "perspective viewpoint angle view point", "Eye", "Camera"),
    "pep-2019-x2-unit-2-presentation": (
        "A presenter giving a slide presentation to an audience.", "presentation slides talk meeting speaker", "Presentation", "Mic"),
    "pep-2019-x2-unit-2-qualification": (
        "A certificate showing a professional qualification.", "qualification certificate degree credential", "GraduationCap", "ScrollText"),
    "pep-2019-x2-unit-2-qualify": (
        "A student qualifying with a passing certificate.", "qualify earn qualification pass certificate", "CircleCheck", "GraduationCap"),
    "pep-2019-x2-unit-2-reasonable": (
        "A reasonable price tag with a fair discount.", "reasonable fair sensible price affordable", "Scale", "CircleCheck"),
    "pep-2019-x2-unit-2-recall": (
        "A person recalling a memory from the past.", "recall remember memory past recollection", "Brain", "History"),
    "pep-2019-x2-unit-2-rome": (
        "The Colosseum landmark in Rome, Italy.", "Rome Colosseum Italy ancient city", "Landmark", "Building2"),
    "pep-2019-x2-unit-2-setting": (
        "A mountain setting with a golden sunset.", "setting place environment scenery location", "Mountain", "Sun"),
    "pep-2019-x2-unit-2-side-with": (
        "A person standing beside a friend to side with them.", "side with support agree take sides", "UsersRound", "ThumbsUp"),
    "pep-2019-x2-unit-2-sincerely": (
        "A hand signing a letter with a sincere closing.", "sincerely genuine honestly letter signature", "HeartPulse", "PenLine"),
    "pep-2019-x2-unit-2-speak-up": (
        "A person speaking up loudly in a meeting.", "speak up speak loudly voice assert", "Mic", "Volume2"),
    "pep-2019-x2-unit-2-strengthen": (
        "Workers strengthening a bridge with steel beams.", "strengthen reinforce make stronger support", "Shield", "Building2"),
    "pep-2019-x2-unit-2-surrounding": (
        "Trees surrounding a small lake.", "surrounding around enclosing encircling trees", "Trees", "CircleDashed"),
    "pep-2019-x2-unit-2-surroundings": (
        "A scenic environment with natural surroundings.", "surroundings environment landscape", "Mountain", "Eye"),
    "pep-2019-x2-unit-2-the-belt-and-road-initiative": (
        "A map showing the Belt and Road Initiative routes.", "Belt and Road Initiative China silk road map", "Map", "Flag"),
    "pep-2019-x2-unit-2-tremendous": (
        "A tremendous waterfall with enormous power.", "tremendous huge enormous immense waterfall", "Mountain", "Sparkles"),
    "pep-2019-x2-unit-2-zone": (
        "A map showing a marked time zone region.", "zone area region district map", "MapPin", "Map"),

    # ---- Unit 3 (food and culture) ----
    "pep-2019-x2-unit-3-association": (
        "Members of an association gathered at a meeting.", "association organization society members club", "UsersRound", "Landmark"),
    "pep-2019-x2-unit-3-bold": (
        "A bold headline in thick black letters.", "bold text thick strong print headline", "Bold", "ScrollText"),
    "pep-2019-x2-unit-3-brand": (
        "A famous brand logo on a storefront sign.", "brand logo company trademark label", "Tag", "Sparkles"),
    "pep-2019-x2-unit-3-bun": (
        "A soft round bun on a bakery shelf.", "bun bread roll bakery round", "Croissant", "Coffee"),
    "pep-2019-x2-unit-3-calorie": (
        "A nutrition label showing calorie count.", "calorie food energy nutrition label", "Flame", "ScrollText"),
    "pep-2019-x2-unit-3-category": (
        "Items sorted into labelled category boxes.", "category group classify type sort", "FolderOpen", "Tags"),
    "pep-2019-x2-unit-3-chew": (
        "A person chewing food with a thoughtful mouth.", "chew eating bite mouth food", "Utensils", "Hand"),
    "pep-2019-x2-unit-3-consist": (
        "A pizza consisting of different toppings.", "consist of made up composed ingredients", "CircleDotDashed", "Package"),
    "pep-2019-x2-unit-3-consist-of": (
        "A model showing parts a whole consists of.", "consist of composed made up parts", "CircleDotDashed", "Package"),
    "pep-2019-x2-unit-3-consistent": (
        "Identical blocks stacked in a consistent pattern.", "consistent steady uniform matching pattern", "CircleCheck", "Ruler"),
    "pep-2019-x2-unit-3-consume": (
        "A person consuming a meal at a table.", "consume eat drink food meal", "Utensils", "Flame"),
    "pep-2019-x2-unit-3-cuisine": (
        "A table full of dishes from French cuisine.", "cuisine cooking style food dishes gourmet", "ChefHat", "Utensils"),
    "pep-2019-x2-unit-3-dairy": (
        "Dairy products including milk and cheese on a table.", "dairy milk cheese products cows", "Milk", "Package"),
    "pep-2019-x2-unit-3-elegant": (
        "An elegant ballroom chandelier with graceful decor.", "elegant graceful refined luxurious decor", "Sparkles", "Landmark"),
    "pep-2019-x2-unit-3-exceptional": (
        "An exceptional performer receiving a standing ovation.", "exceptional extraordinary outstanding remarkable", "Sparkles", "Trophy"),
    "pep-2019-x2-unit-3-fibre": (
        "High-fibre whole grain bread and vegetables.", "fibre dietary grain vegetables healthy", "Wheat", "Leaf"),
    "pep-2019-x2-unit-3-fundamental": (
        "The foundation blocks forming a fundamental base.", "fundamental basic essential foundation core", "Landmark", "CircleCheck"),
    "pep-2019-x2-unit-3-ideal": (
        "An ideal perfect beach scene with clear water.", "ideal perfect dream flawless beach", "Sun", "Sparkles"),
    "pep-2019-x2-unit-3-ingredient": (
        "Fresh cooking ingredients laid out on a board.", "ingredient cooking food fresh prepared", "Utensils", "Package"),
    "pep-2019-x2-unit-3-jean": (
        "Portrait of French gastronome Jean Anthelme Brillat-Savarin.", "Jean Anthelme Brillat-Savarin gourmet portrait", "ScrollText", "ChefHat"),
    "pep-2019-x2-unit-3-junk": (
        "A room cluttered with junk useless items.", "junk rubbish clutter useless waste", "Package", "TriangleAlert"),
    "pep-2019-x2-unit-3-junk-food-junk": (
        "A table piled with junk food burgers and fries.", "junk food fast food burgers fries unhealthy", "Utensils", "TriangleAlert"),
    "pep-2019-x2-unit-3-kazak": (
        "Kazak people in traditional clothing on the grassland.", "Kazak Kazakh ethnic traditional clothing", "UsersRound", "Flag"),
    "pep-2019-x2-unit-3-lamb": (
        "A cute lamb in a green pasture.", "lamb sheep young pasture", "PawPrint", "Leaf"),
    "pep-2019-x2-unit-3-lamb-kebab": (
        "Grilled lamb kebabs on skewers over a fire.", "lamb kebab skewers grilled barbecue", "Utensils", "Flame"),
    "pep-2019-x2-unit-3-madam": (
        "A waiter politely serving a lady called madam.", "madam lady formal polite address", "PersonStanding", "HandHeart"),
    "pep-2019-x2-unit-3-minimum": (
        "A gauge showing the minimum level mark.", "minimum lowest smallest level mark", "ArrowDown", "CircleDotDashed"),
    "pep-2019-x2-unit-3-moderation": (
        "A balanced scale showing moderation in eating.", "moderation balanced moderate restraint scale", "Scale", "CircleCheck"),
    "pep-2019-x2-unit-3-modest": (
        "A modest small simple cottage.", "modest humble simple small unassuming", "House", "Leaf"),
    "pep-2019-x2-unit-3-olive": (
        "A branch of green olives on an olive tree.", "olive tree fruit green branch", "Leaf", "Sprout"),
    "pep-2019-x2-unit-3-overall": (
        "An overall view of a city from above.", "overall general whole overall view", "Eye", "Globe"),
    "pep-2019-x2-unit-3-pepper": (
        "Colourful bell peppers on a kitchen counter.", "pepper bell vegetable capsicum colourful", "Citrus", "Utensils"),
    "pep-2019-x2-unit-3-prior": (
        "A calendar with a date marked prior to today.", "prior before previous earlier date", "CalendarDays", "CircleDotDashed"),
    "pep-2019-x2-unit-3-prior-to": (
        "A checklist of things to do prior to an event.", "prior to before preceding preparation", "CalendarDays", "CircleCheck"),
    "pep-2019-x2-unit-3-quantity": (
        "Measuring cups showing quantity of ingredients.", "quantity amount measure number cups", "Ruler", "Package"),
    "pep-2019-x2-unit-3-red-braised-pork": (
        "A bowl of Chinese red braised pork.", "red braised pork Chinese dish", "Utensils", "Flame"),
    "pep-2019-x2-unit-3-regardless": (
        "A person walking forward regardless of the rain.", "regardless despite anyway regardless", "PersonStanding", "Cloud"),
    "pep-2019-x2-unit-3-regardless-of": (
        "A climber continuing regardless of the storm.", "regardless of despite in spite of", "Mountain", "TriangleAlert"),
    "pep-2019-x2-unit-3-slice": (
        "A slice of bread cut from a loaf.", "slice piece cut bread thin", "Utensils", "Package"),
    "pep-2019-x2-unit-3-slice-off": (
        "A knife slicing off a piece of bread.", "slice off cut piece knife bread", "Utensils", "Hand"),
    "pep-2019-x2-unit-3-somewhat": (
        "A thermometer showing somewhat warm temperature.", "somewhat rather slightly moderate temperature", "CircleDotDashed", "Ruler"),
    "pep-2019-x2-unit-3-st-andrews": (
        "The old town of St Andrews in Scotland.", "St Andrews Scotland university town", "Landmark", "GraduationCap"),
    "pep-2019-x2-unit-3-stable": (
        "A stable horse stall in a barn.", "stable horse barn farm stall", "PawPrint", "House"),
    "pep-2019-x2-unit-3-stuff": (
        "A hand stuffing a pillow with filling.", "stuff fill pack cram pillow", "Hand", "Package"),
    "pep-2019-x2-unit-3-temper": (
        "A person losing their temper angrily.", "temper anger mood irritable tantrum", "Flame", "TriangleAlert"),
    "pep-2019-x2-unit-3-trick": (
        "A magician performing a trick with cards.", "trick magic illusion card", "Wand", "Sparkles"),
    "pep-2019-x2-unit-3-vegetarian": (
        "A plate of vegetarian vegetables and salad.", "vegetarian plant based vegetables salad meal", "Leaf", "Sprout"),

    # ---- Unit 4 (journey across a vast land / Canada) ----
    "pep-2019-x2-unit-4-a-bunch-of": (
        "A bunch of colourful flowers tied together.", "bunch of group bouquet flowers", "Flower", "Package"),
    "pep-2019-x2-unit-4-accent": (
        "A person speaking with a strong accent at a mic.", "accent pronunciation speech language voice", "Mic", "MessagesSquare"),
    "pep-2019-x2-unit-4-advertisement": (
        "A bright billboard advertisement on a street.", "advertisement advertising billboard poster promotion", "Megaphone", "Sparkles"),
    "pep-2019-x2-unit-4-alongside": (
        "A cyclist riding alongside a river.", "alongside beside next to parallel", "Bike", "Waves"),
    "pep-2019-x2-unit-4-anticipate": (
        "A person anticipating eagerly looking at a door.", "anticipate expect look forward predict", "Eye", "Timer"),
    "pep-2019-x2-unit-4-antique": (
        "An antique ornate clock in a vintage shop.", "antique old vintage clock collectible", "Clock", "Landmark"),
    "pep-2019-x2-unit-4-anyhow": (
        "A person continuing on anyhow despite obstacles.", "anyhow anyway regardless whatever", "PersonStanding", "CircleDotDashed"),
    "pep-2019-x2-unit-4-arise": (
        "The sun arising above the horizon at dawn.", "arise rise appear emerge sunrise", "Sun", "TrendingUp"),
    "pep-2019-x2-unit-4-astonish": (
        "A person astonished with a shocked expression.", "astonish amaze surprise shocked expression", "Sparkles", "Eye"),
    "pep-2019-x2-unit-4-awesome": (
        "An awesome grand canyon landscape amazing view.", "awesome amazing impressive breathtaking view", "Sparkles", "Mountain"),
    "pep-2019-x2-unit-4-bay": (
        "A calm bay with water meeting the coast.", "bay cove coastline water inlet", "Waves", "Mountain"),
    "pep-2019-x2-unit-4-border": (
        "A border crossing sign between two countries.", "border boundary country frontier sign", "MapPin", "Landmark"),
    "pep-2019-x2-unit-4-bound": (
        "A plane bound for its destination taking off.", "bound for heading destination travel plane", "Plane", "MapPin"),
    "pep-2019-x2-unit-4-breath": (
        "A person taking a deep breath in fresh air.", "breath breathing inhale fresh air", "Wind", "HeartPulse"),
    "pep-2019-x2-unit-4-bunch": (
        "A bunch of bananas hanging together.", "bunch cluster bananas group together", "Package", "Leaf"),
    "pep-2019-x2-unit-4-butchart-gardens": (
        "The colourful flower gardens of Butchart Gardens.", "Butchart Gardens Victoria flowers gardens", "Flower", "Leaf"),
    "pep-2019-x2-unit-4-coherent": (
        "A coherent well-organised outline on a board.", "coherent logical clear organised structured", "Brain", "ScrollText"),
    "pep-2019-x2-unit-4-contrary": (
        "Two arrows moving in contrary opposite directions.", "contrary opposite conflicting different", "CircleDotDashed", "TriangleAlert"),
    "pep-2019-x2-unit-4-contrary-to": (
        "A sign showing an action contrary to expectations.", "contrary to opposite against conflicting", "ArrowLeftRight", "TriangleAlert"),
    "pep-2019-x2-unit-4-craft": (
        "A craftsperson making a handcrafted wooden bowl.", "craft handmade artisan woodworking skill", "Hammer", "Wrench"),
    "pep-2019-x2-unit-4-drill": (
        "A power drill drilling a hole in a wall.", "drill power tool drilling hole", "Wrench", "Zap"),
    "pep-2019-x2-unit-4-duration": (
        "A timer showing the duration of a task.", "duration length time period timer", "Timer", "Clock"),
    "pep-2019-x2-unit-4-dusk": (
        "A city skyline at dusk with purple twilight.", "dusk twilight evening sunset sky", "Sunset", "Cloud"),
    "pep-2019-x2-unit-4-edmonton": (
        "The city skyline of Edmonton, Canada.", "Edmonton Alberta Canada city skyline", "Building2", "Landmark"),
    "pep-2019-x2-unit-4-enrol": (
        "A student enrolling in a course at a desk.", "enrol register sign up admission course", "PenLine", "GraduationCap"),
    "pep-2019-x2-unit-4-freeze": (
        "Water freezing into ice in a cold winter.", "freeze ice cold freezing water", "Snowflake", "Droplets"),
    "pep-2019-x2-unit-4-freezing": (
        "A person shivering in freezing cold weather.", "freezing very cold ice shiver winter", "Snowflake", "Cloud"),
    "pep-2019-x2-unit-4-freezing-cold": (
        "A thermometer showing freezing cold temperatures.", "freezing cold ice snow low temperature", "Snowflake", "TriangleAlert"),
    "pep-2019-x2-unit-4-frost": (
        "Frost covering a window in the morning.", "frost ice crystals window winter morning", "Snowflake", "Sparkles"),
    "pep-2019-x2-unit-4-halifax": (
        "The harbour city of Halifax, Nova Scotia.", "Halifax Nova Scotia Canada harbour city", "Landmark", "Waves"),
    "pep-2019-x2-unit-4-harbour": (
        "A busy harbour with boats and docks.", "harbour port boats marina docks", "Ship", "Waves"),
    "pep-2019-x2-unit-4-highlight": (
        "A bright highlighter marking text on a page.", "highlight marker emphasise important text", "PenLine", "TriangleAlert"),
    "pep-2019-x2-unit-4-idiom": (
        "A dictionary page showing idiom expressions.", "idiom phrase expression language words", "MessagesSquare", "ScrollText"),
    "pep-2019-x2-unit-4-jasper": (
        "The mountain town of Jasper in the Canadian Rockies.", "Jasper Alberta Canada Rocky Mountains town", "Mountain", "Trees"),
    "pep-2019-x2-unit-4-jean-philippe": (
        "Portrait of a man named Jean-Philippe.", "Jean Philippe man portrait French name", "PersonStanding", "Sparkles"),
    "pep-2019-x2-unit-4-lake-huron": (
        "The vast shoreline of Lake Huron.", "Lake Huron Great Lakes Canada shoreline", "Waves", "Mountain"),
    "pep-2019-x2-unit-4-lake-louise": (
        "The turquoise water of Lake Louise in Banff.", "Lake Louise Banff Canada turquoise lake", "Mountain", "Waves"),
    "pep-2019-x2-unit-4-literally": (
        "A word underlined meaning literally, exactly as said.", "literally exactly actually word meaning", "ScrollText", "CircleCheck"),
    "pep-2019-x2-unit-4-massive": (
        "A massive whale towering over a boat.", "massive huge enormous giant whale", "Building2", "Eye"),
    "pep-2019-x2-unit-4-mist": (
        "Morning mist rising over a calm lake.", "mist fog haze morning lake", "Cloud", "Waves"),
    "pep-2019-x2-unit-4-misty": (
        "A misty mountain landscape in the fog.", "misty foggy hazy mountain landscape", "Cloud", "Mountain"),
    "pep-2019-x2-unit-4-montreal": (
        "The skyline of Montreal with Mount Royal.", "Montreal Quebec Canada city skyline", "Building2", "Landmark"),
    "pep-2019-x2-unit-4-niagara-falls": (
        "The powerful waterfalls of Niagara Falls.", "Niagara Falls waterfalls Ontario New York", "Mountain", "Waves"),
    "pep-2019-x2-unit-4-nova-scotia": (
        "The rugged coastline of Nova Scotia, Canada.", "Nova Scotia Canada coastline province", "Mountain", "Waves"),
    "pep-2019-x2-unit-4-ontario": (
        "The skyline of Toronto in Ontario, Canada.", "Ontario Canada province Toronto skyline", "Landmark", "Building2"),
    "pep-2019-x2-unit-4-owe": (
        "A hand owing money counting coins.", "owe debt money repay borrowed", "Wallet", "Hand"),
    "pep-2019-x2-unit-4-owe-sth-to-sb": (
        "A person thanking someone who helped them, owing gratitude.", "owe to gratitude indebted thank help", "HeartPulse", "HandHeart"),
    "pep-2019-x2-unit-4-peak": (
        "A snow-capped mountain peak rising high.", "peak mountain summit top snow", "Mountain", "Flag"),
    "pep-2019-x2-unit-4-pleasant": (
        "A pleasant sunny park with a smiling person.", "pleasant nice enjoyable agreeable park", "Sun", "Smile"),
    "pep-2019-x2-unit-4-prairie": (
        "The wide open prairie grassland of North America.", "prairie grassland plains North America", "Wheat", "Mountain"),
    "pep-2019-x2-unit-4-proceed": (
        "A person proceeding forward along a path.", "proceed continue move forward ahead", "Footprints", "ArrowRight"),
    "pep-2019-x2-unit-4-proceed-to-sth": (
        "A graduate proceeding to the next stage of studies.", "proceed to advance next step stage", "TrendingUp", "GraduationCap"),
    "pep-2019-x2-unit-4-quarry": (
        "A stone quarry with cut rock cliffs.", "quarry stone mining rock excavation", "Mountain", "Wrench"),
    "pep-2019-x2-unit-4-quebec-city": (
        "The old town of Quebec City with the Chateau Frontenac.", "Quebec City old town Chateau Frontenac Canada", "Landmark", "Building2"),
    "pep-2019-x2-unit-4-scenery": (
        "Beautiful natural scenery of mountains and lakes.", "scenery landscape view nature beautiful", "Mountain", "Eye"),
    "pep-2019-x2-unit-4-spectacular": (
        "A spectacular aurora borealis in the night sky.", "spectacular stunning breathtaking aurora", "Sparkles", "Moon"),
    "pep-2019-x2-unit-4-st-lawrence-river": (
        "The wide St Lawrence River flowing through Quebec.", "St Lawrence River Quebec Canada river", "Waves", "Landmark"),
    "pep-2019-x2-unit-4-take-one-s-breath-away": (
        "A breathtaking mountain view that takes your breath away.", "breathtaking view amazing stunning scenery", "Eye", "Sparkles"),
    "pep-2019-x2-unit-4-thunder": (
        "A thunderstorm with lightning and dark clouds.", "thunder storm lightning clouds rain", "CloudLightning", "Cloud"),
    "pep-2019-x2-unit-4-toast": (
        "A slice of golden toasted bread for breakfast.", "toast bread toasted breakfast golden", "Coffee", "Flame"),
    "pep-2019-x2-unit-4-toronto": (
        "The CN Tower skyline of Toronto.", "Toronto CN Tower Canada skyline", "Building2", "Landmark"),
    "pep-2019-x2-unit-4-vancouver": (
        "The harbour and mountains of Vancouver.", "Vancouver Canada city harbour mountains", "Mountain", "Building2"),
    "pep-2019-x2-unit-4-winnipeg": (
        "The skyline of Winnipeg, Manitoba.", "Winnipeg Manitoba Canada city skyline", "Building2", "Landmark"),

    # ---- Unit 5 (first aid) ----
    "pep-2019-x2-unit-5-acid": (
        "Laboratory flasks of acid with warning labels.", "acid chemical laboratory warning corrosive", "FlaskConical", "TriangleAlert"),
    "pep-2019-x2-unit-5-bath": (
        "A relaxing bath in a bathtub with bubbles.", "bath bathtub bubbles relax soak", "Droplets", "Sparkles"),
    "pep-2019-x2-unit-5-bleed": (
        "A finger bleeding with a drop of blood.", "bleed blood injury wound drop", "Droplets", "HeartPulse"),
    "pep-2019-x2-unit-5-bleeding": (
        "A bandaged wound that was bleeding.", "bleeding blood wound bandage injury", "HeartPulse", "TriangleAlert"),
    "pep-2019-x2-unit-5-blister": (
        "A blister on a foot from walking.", "blister foot skin injury friction", "Footprints", "HeartPulse"),
    "pep-2019-x2-unit-5-choke": (
        "A person choking coughing at a table.", "choke choking cough throat emergency", "TriangleAlert", "HeartPulse"),
    "pep-2019-x2-unit-5-collapse": (
        "A building collapsing into rubble.", "collapse building fall down ruin", "TriangleAlert", "Building2"),
    "pep-2019-x2-unit-5-cpr": (
        "A rescuer performing CPR chest compressions.", "CPR first aid chest compressions resuscitation", "HeartPulse", "HandHeart"),
    "pep-2019-x2-unit-5-delay": (
        "A clock showing a delayed schedule.", "delay postpone late wait schedule", "Timer", "TriangleAlert"),
    "pep-2019-x2-unit-5-desperate": (
        "A desperate person with an anxious expression.", "desperate hopeless urgent anxious plea", "TriangleAlert", "HeartPulse"),
    "pep-2019-x2-unit-5-dinner": (
        "A diner eating a meal in a restaurant.", "diner person eating restaurant customer", "Utensils", "PersonStanding"),
    "pep-2019-x2-unit-5-drown": (
        "A person struggling drowning in water.", "drown water swimming danger sinking", "Droplets", "TriangleAlert"),
    "pep-2019-x2-unit-5-ease": (
        "A massage easing tension in a person's shoulder.", "ease relieve relax soothe massage", "HandHeart", "HeartPulse"),
    "pep-2019-x2-unit-5-elderly": (
        "An elderly person walking slowly with a cane.", "elderly old senior walking cane", "PersonStanding", "HeartPulse"),
    "pep-2019-x2-unit-5-electric": (
        "An electric plug and socket on a wall.", "electric electricity power plug socket", "Zap", "Plug"),
    "pep-2019-x2-unit-5-electric-shock": (
        "A warning sign of electric shock hazard.", "electric shock hazard danger electricity sign", "Zap", "TriangleAlert"),
    "pep-2019-x2-unit-5-face-up-down": (
        "A person lying face up on a stretcher.", "face up position lying supine stretcher", "PersonStanding", "TriangleAlert"),
    "pep-2019-x2-unit-5-fellow": (
        "Two fellow colleagues working together.", "fellow colleague companion peer coworker", "UsersRound", "BriefcaseMedical"),
    "pep-2019-x2-unit-5-foggy": (
        "A foggy street with low visibility in the mist.", "foggy fog mist low visibility street", "Cloud", "Eye"),
    "pep-2019-x2-unit-5-grab": (
        "A hand grabbing a rope quickly.", "grab seize snatch grip quickly", "Hand", "Zap"),
    "pep-2019-x2-unit-5-heimlich-manoeuvre": (
        "A rescuer performing the Heimlich manoeuvre on a choking person.", "Heimlich manoeuvre first aid choking rescue", "HandHeart", "HeartPulse"),
    "pep-2019-x2-unit-5-help-sb-to-one-s-feet": (
        "A helper helping a fallen person to their feet.", "help up stand assist injured person", "HandHeart", "PersonStanding"),
    "pep-2019-x2-unit-5-interrupt": (
        "A person interrupting a conversation with a raised hand.", "interrupt break in cut off conversation", "Hand", "MessagesSquare"),
    "pep-2019-x2-unit-5-iv-needle": (
        "An IV needle drip in a hospital.", "IV needle intravenous drip hospital", "HeartPulse", "Droplets"),
    "pep-2019-x2-unit-5-justify": (
        "A hand holding a scale of justice to justify an action.", "justify defend explain reason scale", "Scale", "Shield"),
    "pep-2019-x2-unit-5-layer": (
        "Layers of rock strata visible in a cliff.", "layer strata rock sediment layers", "Layers", "Mountain"),
    "pep-2019-x2-unit-5-leaflet": (
        "A person handing out information leaflets on a street.", "leaflet brochure flyer handout information", "ScrollText", "Hand"),
    "pep-2019-x2-unit-5-loose": (
        "Loose clothing hanging loosely on a hanger.", "loose baggy slack hanging clothing", "Shirt", "CircleDotDashed"),
    "pep-2019-x2-unit-5-manual": (
        "An open user manual instruction book.", "manual instruction book guide handbook", "BookOpen", "ScrollText"),
    "pep-2019-x2-unit-5-membership": (
        "A membership card showing a member ID.", "membership card member club identity", "CreditCard", "UsersRound"),
    "pep-2019-x2-unit-5-millimetre": (
        "A ruler showing millimetre measurements.", "millimetre ruler measurement tiny scale", "Ruler", "Calculator"),
    "pep-2019-x2-unit-5-minor": (
        "A minor scratch barely visible on a surface.", "minor slight small unimportant scratch", "CircleDotDashed", "Eye"),
    "pep-2019-x2-unit-5-motion": (
        "A person in motion running captured in action.", "motion movement moving action run", "Footprints", "Zap"),
    "pep-2019-x2-unit-5-mouth-to-mouth-rescue-breathing": (
        "A rescuer giving mouth-to-mouth rescue breathing.", "mouth to mouth rescue breathing first aid", "HeartPulse", "HandHeart"),
    "pep-2019-x2-unit-5-needle": (
        "A sewing needle threaded with cotton.", "needle sewing thread stitch fabric", "Scissors", "Hand"),
    "pep-2019-x2-unit-5-nerve": (
        "A diagram of nerves in the human body.", "nerve anatomy nervous system diagram", "Brain", "HeartPulse"),
    "pep-2019-x2-unit-5-obstruction": (
        "A road obstruction with barriers blocking the way.", "obstruction block obstacle barrier blocked", "TriangleAlert", "Shield"),
    "pep-2019-x2-unit-5-operator": (
        "An operator working at a control panel.", "operator worker control panel technician", "Cpu", "PersonStanding"),
    "pep-2019-x2-unit-5-organ": (
        "A diagram of human body organs.", "organ human body anatomy internal diagram", "HeartPulse", "Brain"),
    "pep-2019-x2-unit-5-out-of-shape": (
        "A person out of shape panting after exercise.", "out of shape unfit unhealthy tired exercise", "PersonStanding", "HeartPulse"),
    "pep-2019-x2-unit-5-panic": (
        "A person panicking with a worried expression.", "panic fear alarm scared distressed", "TriangleAlert", "Cloud"),
    "pep-2019-x2-unit-5-practical": (
        "A practical toolkit with useful tools.", "practical useful hands on toolkit tools", "Wrench", "CircleCheck"),
    "pep-2019-x2-unit-5-radiation": (
        "A radiation hazard warning trefoil symbol.", "radiation hazard warning trefoil symbol", "TriangleAlert", "FlaskConical"),
    "pep-2019-x2-unit-5-ray": (
        "Sun rays shining through clouds.", "ray beam light sun rays clouds", "Sun", "Sparkles"),
    "pep-2019-x2-unit-5-scream": (
        "A person screaming with an open mouth in fear.", "scream shout yell fear loud", "Volume2", "TriangleAlert"),
    "pep-2019-x2-unit-5-sense-of-touch": (
        "A hand touching a textured surface to feel it.", "sense of touch feel hand texture skin", "Hand", "Sparkles"),
    "pep-2019-x2-unit-5-slap": (
        "A hand slapping a table surface.", "slap hit strike hand palm", "Hand", "Zap"),
    "pep-2019-x2-unit-5-sleep-in": (
        "A person sleeping in late in bed in the morning.", "sleep in lie in late morning bed", "Moon", "AlarmClock"),
    "pep-2019-x2-unit-5-slip": (
        "A person slipping on a wet floor.", "slip fall slippery wet accident", "PersonStanding", "TriangleAlert"),
    "pep-2019-x2-unit-5-sprain": (
        "A person holding a sprained ankle.", "sprain twisted ankle injury pain", "Footprints", "HeartPulse"),
    "pep-2019-x2-unit-5-swallow": (
        "A person swallowing a pill with water.", "swallow pill water throat drink", "Pill", "Droplets"),
    "pep-2019-x2-unit-5-swell": (
        "A sponge swelling as it absorbs water.", "swell expand enlarge grow water sponge", "Maximize", "Droplets"),
    "pep-2019-x2-unit-5-swollen": (
        "A swollen ankle after an injury.", "swollen swelling inflamed injury ankle", "TriangleAlert", "HeartPulse"),
    "pep-2019-x2-unit-5-taylor": (
        "Portrait of a person named Taylor.", "Taylor portrait person name", "PersonStanding", "Sparkles"),
    "pep-2019-x2-unit-5-technique": (
        "A painter demonstrating a brush technique.", "technique method skill craft painting", "Palette", "Lightbulb"),
    "pep-2019-x2-unit-5-tight": (
        "A tight rope pulled taut and stretched.", "tight taut stretched firm rope", "Link", "CircleDotDashed"),
    "pep-2019-x2-unit-5-tightly": (
        "Hands held tightly together.", "tightly firmly clenched held hands", "Hand", "CircleCheck"),
    "pep-2019-x2-unit-5-toxin": (
        "A laboratory bottle labelled with a toxin skull symbol.", "toxin poison dangerous chemical label", "FlaskConical", "TriangleAlert"),
    "pep-2019-x2-unit-5-underneath": (
        "A cat hiding underneath a table.", "underneath below under beneath table", "ArrowDown", "Eye"),
    "pep-2019-x2-unit-5-urgent": (
        "A red urgent warning flashing alert.", "urgent emergency pressing immediate alert", "TriangleAlert", "AlarmClock"),
    "pep-2019-x2-unit-5-electric-shock-victim": (
        "A rescuer helping an electric shock victim.", "victim injured person accident rescue", "HandHeart", "HeartPulse"),
    "pep-2019-x2-unit-5-vital-sign": (
        "A hospital monitor showing vital signs.", "vital signs monitor heartbeat hospital pulse", "HeartPulse", "Activity"),
    "pep-2019-x2-unit-5-ward": (
        "A hospital ward with beds in a row.", "ward hospital room beds medical", "Hospital", "Bed"),
    "pep-2019-x2-unit-5-welfare": (
        "A social worker supporting a family's welfare.", "welfare wellbeing care support social", "HeartPulse", "HandHeart"),
    "pep-2019-x2-unit-5-wrap": (
        "Hands wrapping a present in gift paper.", "wrap gift present paper ribbon wrapping", "Package", "Ribbon"),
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
