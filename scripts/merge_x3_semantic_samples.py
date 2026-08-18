#!/usr/bin/env python3
"""Merge curated semantic image samples for x3 (selective-compulsory book 3)
words into data/semantic-image-samples.json.

Only words that would otherwise produce poor/misleading image results from a
plain lemma query get a sample here (abstract nouns, verbs with abstract or
complex meaning, phrasal verbs and multiword expressions, adjectives/adverbs
with abstract meaning, proper nouns and place names, technical or specialised
terms, and any term whose plain query would return the wrong images).
Concrete, unambiguous nouns (pond, vase, beard, stove, lawn, ...) keep the
plain lemma query. Entries are keyed by wordId; existing entries are preserved
(no overwrite).
"""
import json
from pathlib import Path

SAMPLES_PATH = Path(__file__).resolve().parent.parent / "data" / "semantic-image-samples.json"

# wordId -> (scene, searchQuery, primaryIcon, secondaryIcon)
CURATED = {
    # ---- Unit 1 (art / a short history of Western painting) ----
    "pep-2019-x3-unit-1-animation": (
        "A colourful animated cartoon film scene on a screen.", "animation cartoon film animated movie", "Clapperboard", "MonitorPlay"),
    "pep-2019-x3-unit-1-arch": (
        "A stone archway forming a curved opening in a wall.", "arch curved doorway stone architecture", "Landmark", "CircleDotDashed"),
    "pep-2019-x3-unit-1-arched": (
        "An arched stone bridge spanning a river.", "arched bridge curved stone span", "Landmark", "Waves"),
    "pep-2019-x3-unit-1-artistic": (
        "A painter working on a canvas with brushes.", "artistic creative art painting studio", "Palette", "Brush"),
    "pep-2019-x3-unit-1-be-fond-of": (
        "A person smiling while stroking a beloved pet.", "be fond of love caring pet", "HandHeart", "HeartPulse"),
    "pep-2019-x3-unit-1-be-worthy-of": (
        "A champion receiving a gold medal, worthy of the honour.", "be worthy of deserve honour medal", "Trophy", "Medal"),
    "pep-2019-x3-unit-1-breakthrough": (
        "A scientist celebrating a major breakthrough in a lab.", "breakthrough discovery milestone science success", "Lightbulb", "Rocket"),
    "pep-2019-x3-unit-1-bring-to-life": (
        "An animated character appearing to come alive on screen.", "bring to life animate character vivid", "Sparkles", "Clapperboard"),
    "pep-2019-x3-unit-1-bronze": (
        "A bronze statue sculpture with a greenish patina.", "bronze metal statue sculpture patina", "Gem", "Landmark"),
    "pep-2019-x3-unit-1-buddhism": (
        "A golden Buddhist statue in a temple.", "Buddhism Buddha temple statue religion", "Landmark", "Sparkles"),
    "pep-2019-x3-unit-1-buddhist": (
        "Buddhist monks in orange robes at a monastery.", "Buddhist monk temple monastery robes", "UsersRound", "Landmark"),
    "pep-2019-x3-unit-1-ceramic": (
        "Handmade ceramic pottery vases with glazed surfaces.", "ceramic pottery vase glazed handmade", "Package", "Palette"),
    "pep-2019-x3-unit-1-christianity": (
        "A Christian church with a tall cross on the spire.", "Christianity church cross cathedral faith", "Landmark", "Sparkles"),
    "pep-2019-x3-unit-1-civil": (
        "A courthouse symbolising civil society and law.", "civil civic society law courthouse", "Landmark", "Scale"),
    "pep-2019-x3-unit-1-claude-monet": (
        "Painting of water lilies by Claude Monet.", "Claude Monet painting water lilies impressionist", "Palette", "Sun"),
    "pep-2019-x3-unit-1-clearing-after-snow-on-a-mountain-pass": (
        "A traditional Chinese ink painting of snowy mountains.", "Chinese ink painting mountain snow traditional", "Mountain", "ScrollText"),
    "pep-2019-x3-unit-1-client": (
        "A consultant meeting a client across a desk.", "client customer business meeting consultation", "UsersRound", "HandHeart"),
    "pep-2019-x3-unit-1-contemporary": (
        "A modern contemporary art gallery with abstract works.", "contemporary modern current art gallery", "Building2", "Sparkles"),
    "pep-2019-x3-unit-1-convey": (
        "A speaker conveying a message to an audience.", "convey communicate message express speech", "MessagesSquare", "Megaphone"),
    "pep-2019-x3-unit-1-criticise": (
        "A critic pointing out faults in a review.", "criticise criticise fault review critic", "MessagesSquare", "TriangleAlert"),
    "pep-2019-x3-unit-1-criticism": (
        "A newspaper review with critical commentary.", "criticism review comment critique newspaper", "ScrollText", "MessagesSquare"),
    "pep-2019-x3-unit-1-cubism": (
        "A Cubist painting with fragmented geometric shapes.", "Cubism Picasso geometric abstract painting", "Palette", "Shapes"),
    "pep-2019-x3-unit-1-decline": (
        "A declining line graph pointing downwards.", "decline decrease fall drop graph", "TrendingDown", "TriangleAlert"),
    "pep-2019-x3-unit-1-dimension": (
        "A 3D cube showing three dimensions of space.", "dimension 3D cube space measurement", "Box", "Ruler"),
    "pep-2019-x3-unit-1-emerge": (
        "The sun emerging from behind dark clouds.", "emerge appear rise sun clouds", "Sun", "Sparkles"),
    "pep-2019-x3-unit-1-entry": (
        "A person entering through a doorway into a hall.", "entry enter doorway admission gate", "DoorOpen", "Footprints"),
    "pep-2019-x3-unit-1-exhibition": (
        "An art exhibition hall with paintings on display.", "exhibition art gallery display paintings", "Presentation", "Eye"),
    "pep-2019-x3-unit-1-expansion": (
        "A city spreading outward in aerial view.", "expansion growth spread extend city", "Maximize", "TrendingUp"),
    "pep-2019-x3-unit-1-feeling-from-mountain-and-water": (
        "A Chinese animation film frame of mountain scenery.", "Feeling from Mountain and Water animation", "Mountain", "Clapperboard"),
    "pep-2019-x3-unit-1-fine-art-also-fine-arts": (
        "Fine art paintings and sculptures in a museum.", "fine art painting sculpture museum", "Palette", "Landmark"),
    "pep-2019-x3-unit-1-fond": (
        "A grandmother looking fondly at a child.", "fond affectionate loving tender look", "HeartPulse", "HandHeart"),
    "pep-2019-x3-unit-1-frame": (
        "A wooden picture frame holding a painting.", "frame picture frame border painting", "Frame", "Square"),
    "pep-2019-x3-unit-1-giotto-di-bondone": (
        "Renaissance fresco painting attributed to Giotto.", "Giotto di Bondone fresco Renaissance painting", "Palette", "Landmark"),
    "pep-2019-x3-unit-1-giverny": (
        "The water lily garden of Giverny in France.", "Giverny Monet garden France water lilies", "Leaf", "Sun"),
    "pep-2019-x3-unit-1-guarantee": (
        "A hand signing a written guarantee document.", "guarantee ensure promise warranty document", "PenLine", "CircleCheck"),
    "pep-2019-x3-unit-1-humanistic": (
        "Renaissance humanist ideals shown by classical sculptures.", "humanistic humanist Renaissance classical art", "PersonStanding", "Landmark"),
    "pep-2019-x3-unit-1-humanity": (
        "Diverse people together symbolising all of humanity.", "humanity mankind people together diversity", "UsersRound", "Globe2"),
    "pep-2019-x3-unit-1-humble": (
        "A modest humble person bowing their head.", "humble modest modest unassuming person", "PersonStanding", "HandHeart"),
    "pep-2019-x3-unit-1-impressionism": (
        "An Impressionist painting with visible brushstrokes.", "Impressionism painting brushstrokes light Monet", "Palette", "Sun"),
    "pep-2019-x3-unit-1-in-particular": (
        "One item singled out among many, in particular.", "in particular especially particular singled out", "Target", "Eye"),
    "pep-2019-x3-unit-1-influential": (
        "An influential leader addressing a large crowd.", "influential powerful important leader", "Megaphone", "TrendingUp"),
    "pep-2019-x3-unit-1-investment": (
        "Money being invested as coins into a growing plant.", "investment money growth finance capital", "TrendingUp", "Coins"),
    "pep-2019-x3-unit-1-leonardo-da-vinci": (
        "The Mona Lisa painting by Leonardo da Vinci.", "Leonardo da Vinci Mona Lisa painting", "Palette", "Brain"),
    "pep-2019-x3-unit-1-masaccio": (
        "A Renaissance fresco by Masaccio with realistic figures.", "Masaccio Renaissance fresco painting", "Palette", "Landmark"),
    "pep-2019-x3-unit-1-memorial": (
        "A war memorial monument with engraved names.", "memorial monument remembrance statue", "Landmark", "Moon"),
    "pep-2019-x3-unit-1-michelangelo": (
        "The statue of David sculpted by Michelangelo.", "Michelangelo sculpture David statue", "PersonStanding", "Landmark"),
    "pep-2019-x3-unit-1-mythology": (
        "Ancient Greek mythology figures on a vase.", "mythology myth gods ancient Greek legend", "ScrollText", "Sparkles"),
    "pep-2019-x3-unit-1-noble": (
        "A nobleman in aristocratic clothing of the past.", "noble aristocrat nobility royal class", "PersonStanding", "Crown"),
    "pep-2019-x3-unit-1-outer": (
        "The outer shell of a building's exterior wall.", "outer exterior outside external shell", "Building2", "CircleDotDashed"),
    "pep-2019-x3-unit-1-permanent": (
        "A permanent tattoo inked on a person's arm.", "permanent lasting forever enduring ink", "CircleCheck", "Lock"),
    "pep-2019-x3-unit-1-picasso": (
        "Cubist artwork by Pablo Picasso.", "Picasso painting Cubism portrait artist", "Palette", "Shapes"),
    "pep-2019-x3-unit-1-precise": (
        "A hand adjusting a precise measuring instrument.", "precise exact accurate measurement instrument", "Target", "Ruler"),
    "pep-2019-x3-unit-1-precisely": (
        "A clock hand pointing precisely at the hour.", "precisely exactly accurately clock time", "Target", "Timer"),
    "pep-2019-x3-unit-1-primitive": (
        "Primitive cave paintings on ancient rock walls.", "primitive ancient prehistoric cave painting", "Landmark", "Flame"),
    "pep-2019-x3-unit-1-purchase": (
        "A person purchasing goods at a checkout counter.", "purchase buy shopping checkout transaction", "ShoppingCart", "Banknote"),
    "pep-2019-x3-unit-1-rank": (
        "Military officers wearing rank insignia on uniforms.", "rank military insignia position level", "Shield", "TrendingUp"),
    "pep-2019-x3-unit-1-raphael": (
        "Renaissance painting of the Madonna by Raphael.", "Raphael Renaissance Madonna painting", "Palette", "Landmark"),
    "pep-2019-x3-unit-1-realism": (
        "A hyperrealistic painting of a bowl of fruit.", "realism realistic art lifelike painting", "Eye", "Palette"),
    "pep-2019-x3-unit-1-realist": (
        "A realist painter copying a scene accurately.", "realist artist realistic painter studio", "Palette", "Eye"),
    "pep-2019-x3-unit-1-realistic": (
        "A realistic wax figure of a famous person.", "realistic lifelike realistic true to life", "Eye", "PersonStanding"),
    "pep-2019-x3-unit-1-recognition": (
        "A person receiving recognition with an award on stage.", "recognition acknowledge praise award honour", "Trophy", "Medal"),
    "pep-2019-x3-unit-1-rembrandt": (
        "A chiaroscuro portrait painting by Rembrandt.", "Rembrandt painting portrait chiaroscuro", "Palette", "Moon"),
    "pep-2019-x3-unit-1-renoir": (
        "An Impressionist painting by Renoir of a dance scene.", "Renoir Impressionism painting dance", "Palette", "Sun"),
    "pep-2019-x3-unit-1-representative": (
        "A representative sample showing the typical pattern.", "representative typical characteristic example", "UsersRound", "Eye"),
    "pep-2019-x3-unit-1-reputation": (
        "A star rating reflecting a good reputation.", "reputation fame prestige star rating", "Medal", "Trophy"),
    "pep-2019-x3-unit-1-sculptor": (
        "A sculptor carving a block of marble.", "sculptor carving marble chisel statue", "PersonStanding", "Hammer"),
    "pep-2019-x3-unit-1-sculpture": (
        "A marble sculpture displayed in a gallery.", "sculpture statue carved marble art", "Landmark", "Palette"),
    "pep-2019-x3-unit-1-set-apart-from": (
        "One red flower standing out apart from white ones.", "set apart stand out different distinguished", "Sparkles", "Eye"),
    "pep-2019-x3-unit-1-subjective": (
        "A person judging art from a personal subjective view.", "subjective personal opinion individual viewpoint", "Brain", "Eye"),
    "pep-2019-x3-unit-1-subsequent": (
        "The next page following the first, subsequent.", "subsequent following next later after", "ArrowRight", "CircleDotDashed"),
    "pep-2019-x3-unit-1-symphony": (
        "A symphony orchestra performing in a concert hall.", "symphony orchestra concert classical music", "Music", "Mic"),
    "pep-2019-x3-unit-1-tadpoles-searching-for-mother": (
        "An animated frog mother with tadpoles in a pond.", "Tadpoles Searching for Mother Chinese animation", "Fish", "Clapperboard"),
    "pep-2019-x3-unit-1-the-cowboy-s-flute": (
        "An animated scene of a cowboy playing a flute.", "cowboy flute Chinese animation", "Music", "Clapperboard"),
    "pep-2019-x3-unit-1-the-middle-ages": (
        "A medieval castle and knights of the Middle Ages.", "Middle Ages medieval castle knights", "Castle", "Landmark"),
    "pep-2019-x3-unit-1-the-renaissance": (
        "Renaissance art with classical Greek and Roman style.", "Renaissance art classical painting period", "Landmark", "Palette"),
    "pep-2019-x3-unit-1-two-dimensional": (
        "A flat two-dimensional drawing on paper.", "two dimensional 2D flat plane drawing", "Square", "Presentation"),
    "pep-2019-x3-unit-1-visual": (
        "An eye focusing on colourful visual art.", "visual sight vision eye perception", "Eye", "Palette"),
    "pep-2019-x3-unit-1-water-lily-m": (
        "A pink water lily floating on a pond surface.", "water lily lotus pond flower", "Flower", "Droplets"),
    "pep-2019-x3-unit-1-worthy": (
        "A handshake showing a worthy and deserving person.", "worthy deserving valuable praise honour", "Trophy", "Medal"),

    # ---- Unit 2 (healthy lifestyle / philosophy) ----
    "pep-2019-x3-unit-2-absorb": (
        "A sponge absorbing water into its pores.", "absorb soak sponge water take in", "Droplets", "Package"),
    "pep-2019-x3-unit-2-abuse": (
        "A broken object showing signs of abuse.", "abuse mistreatment misuse damage harm", "TriangleAlert", "HeartPulse"),
    "pep-2019-x3-unit-2-alcohol": (
        "Bottles of alcohol on a bar shelf.", "alcohol drinks bottles bar liquor", "GlassWater", "TriangleAlert"),
    "pep-2019-x3-unit-2-aristotle": (
        "A classical marble bust of the philosopher Aristotle.", "Aristotle philosopher bust ancient Greece", "Brain", "Landmark"),
    "pep-2019-x3-unit-2-be-composed-of": (
        "A pie chart showing what a whole is composed of.", "be composed of consist parts", "Presentation", "CircleDotDashed"),
    "pep-2019-x3-unit-2-comedy": (
        "Comedians performing on a comedy stage.", "comedy humour laugh comedian show", "Mic", "Smile"),
    "pep-2019-x3-unit-2-compose": (
        "A composer writing sheet music at a piano.", "compose music write sheet piano", "Music", "PenLine"),
    "pep-2019-x3-unit-2-cue": (
        "A stage director giving a cue to an actor.", "cue signal prompt sign theatre", "Lightbulb", "Mic"),
    "pep-2019-x3-unit-2-decide-on": (
        "A person choosing one option on a decision board.", "decide on choose select decision option", "CircleCheck", "Target"),
    "pep-2019-x3-unit-2-delete": (
        "A finger pressing the delete key on a keyboard.", "delete remove erase keyboard key", "Trash2", "CircleX"),
    "pep-2019-x3-unit-2-discipline": (
        "An athlete training with strict discipline.", "discipline self control training strict", "PersonStanding", "Target"),
    "pep-2019-x3-unit-2-disturb": (
        "A person being disturbed by a ringing phone.", "disturb interrupt bother disrupt noise", "BellRing", "TriangleAlert"),
    "pep-2019-x3-unit-2-dizzy": (
        "A person feeling dizzy with swirling stars around.", "dizzy dizzy lightheaded spinning stars", "Sparkles", "TriangleAlert"),
    "pep-2019-x3-unit-2-dominate": (
        "A chess king dominating the centre of the board.", "dominate control overpower command rule", "Crown", "Shield"),
    "pep-2019-x3-unit-2-drug": (
        "Medicine pills and capsules as pharmaceutical drugs.", "drug medicine pills capsules pharmacy", "Pill", "FlaskConical"),
    "pep-2019-x3-unit-2-dynamic": (
        "An energetic dancer in a dynamic moving pose.", "dynamic energetic lively active motion", "Zap", "PersonStanding"),
    "pep-2019-x3-unit-2-enhance": (
        "A bright filter enhancing the colours of a photo.", "enhance improve boost strengthen upgrade", "TrendingUp", "Sparkles"),
    "pep-2019-x3-unit-2-examine": (
        "A doctor examining a patient with a stethoscope.", "examine check inspect study investigate", "Search", "HeartPulse"),
    "pep-2019-x3-unit-2-facilitate": (
        "A smooth pathway making travel easier, facilitating movement.", "facilitate ease help enable smooth", "CircleCheck", "Zap"),
    "pep-2019-x3-unit-2-flu": (
        "A sick person in bed with a thermometer for flu.", "flu influenza fever sick cold", "Thermometer", "HeartPulse"),
    "pep-2019-x3-unit-2-in-response-to": (
        "A person replying in response to a question.", "in response to answer reply respond", "MessagesSquare", "CircleCheck"),
    "pep-2019-x3-unit-2-lao-zi": (
        "A statue of the ancient philosopher Lao Zi.", "Lao Zi Taoism philosopher statue", "Brain", "ScrollText"),
    "pep-2019-x3-unit-2-liberation": (
        "A freed bird flying out of an open cage.", "liberation freedom release escape", "Bird", "DoorOpen"),
    "pep-2019-x3-unit-2-make-up-one-s-mind": (
        "A determined person making a firm decision.", "make up mind decide determined resolve", "Brain", "Target"),
    "pep-2019-x3-unit-2-monthly": (
        "A wall calendar showing the monthly view.", "monthly calendar month schedule plan", "CalendarDays", "Timer"),
    "pep-2019-x3-unit-2-negative": (
        "A red cross mark symbolising a negative answer.", "negative bad harmful pessimistic cross", "CircleX", "TriangleAlert"),
    "pep-2019-x3-unit-2-people-s-liberation-army-pla": (
        "Soldiers of the Chinese People's Liberation Army marching.", "PLA People Liberation Army soldiers China", "Shield", "Flag"),
    "pep-2019-x3-unit-2-pessimistic": (
        "A gloomy person looking at a half empty glass.", "pessimistic gloomy negative doubtful glass", "Cloud", "TriangleAlert"),
    "pep-2019-x3-unit-2-physical": (
        "People exercising doing physical activity.", "physical exercise body health activity", "Dumbbell", "PersonStanding"),
    "pep-2019-x3-unit-2-psychology": (
        "A diagram of the human mind for psychology.", "psychology mind brain mental science", "Brain", "HeartPulse"),
    "pep-2019-x3-unit-2-refresh": (
        "A cool drink refreshing a hot runner.", "refresh revitalise cool energise drink", "Droplets", "Sparkles"),
    "pep-2019-x3-unit-2-rely": (
        "A person relying on a walking stick for support.", "rely depend trust lean support", "PersonStanding", "HandHeart"),
    "pep-2019-x3-unit-2-rely-on": (
        "A child holding an adult's hand, relying on them.", "rely on depend trust count", "HandHeart", "UsersRound"),
    "pep-2019-x3-unit-2-repeatedly": (
        "Repeated loops of the same action again and again.", "repeatedly again often repeat loop", "RefreshCw", "Repeat"),
    "pep-2019-x3-unit-2-reward": (
        "A hand receiving a reward of gold coins.", "reward prize award bonus gift", "Medal", "Trophy"),
    "pep-2019-x3-unit-2-shave": (
        "A man shaving his face with a razor.", "shave razor shaving face grooming", "Scissors", "Sparkles"),
    "pep-2019-x3-unit-2-shave-off": (
        "A barber shaving off a beard with a razor.", "shave off remove razor beard barber", "Scissors", "Sparkles"),
    "pep-2019-x3-unit-2-skip": (
        "A child skipping rope on the playground.", "skip jump rope hopping playground", "PersonStanding", "Footprints"),
    "pep-2019-x3-unit-2-stimulate": (
        "A jolt of electricity stimulating a muscle.", "stimulate excite encourage provoke spark", "Zap", "Lightbulb"),
    "pep-2019-x3-unit-2-straight-away": (
        "A sprinter starting immediately at the gun.", "straight away immediately instantly now", "Zap", "Timer"),
    "pep-2019-x3-unit-2-stress-out": (
        "A stressed person holding their head in their hands.", "stressed out anxiety overwhelmed exhausted", "TriangleAlert", "Brain"),
    "pep-2019-x3-unit-2-sugary": (
        "Colourful sugary sweets and candy.", "sugary sweet sugar candy desserts", "Candy", "Sparkles"),
    "pep-2019-x3-unit-2-surgery": (
        "Surgeons performing an operation in an operating room.", "surgery operation operating room surgeon", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-x3-unit-2-virus": (
        "A virus particle magnified under a microscope.", "virus microscopic germ infection cell", "TriangleAlert", "FlaskConical"),
    "pep-2019-x3-unit-2-worn-out": (
        "An exhausted worker slumped over a desk, worn out.", "worn out exhausted tired fatigued drained", "Moon", "TriangleAlert"),

    # ---- Unit 3 (environmental protection) ----
    "pep-2019-x3-unit-3-agenda": (
        "A meeting agenda list written on a whiteboard.", "agenda schedule meeting list plan", "ClipboardList", "CalendarDays"),
    "pep-2019-x3-unit-3-annual": (
        "An annual report cover marked with the year.", "annual yearly every year report", "CalendarDays", "ScrollText"),
    "pep-2019-x3-unit-3-basin": (
        "A river basin seen from above with tributaries.", "basin river valley landform drainage", "Map", "Waves"),
    "pep-2019-x3-unit-3-broadcast": (
        "A radio host broadcasting live from a studio.", "broadcast radio television transmission studio", "Radio", "Mic"),
    "pep-2019-x3-unit-3-campaign": (
        "Protesters holding placards in an awareness campaign.", "campaign movement protest advocacy drive", "Megaphone", "Flag"),
    "pep-2019-x3-unit-3-carbon": (
        "Black carbon charcoal powder in a dish.", "carbon element charcoal black chemical", "Atom", "FlaskConical"),
    "pep-2019-x3-unit-3-carbon-dioxide": (
        "Factory smoke emitting carbon dioxide into the air.", "carbon dioxide CO2 emissions smoke factory", "Cloud", "FlaskConical"),
    "pep-2019-x3-unit-3-chaos": (
        "A messy chaotic room with scattered objects.", "chaos disorder mess confusion clutter", "TriangleAlert", "Package"),
    "pep-2019-x3-unit-3-comprehensive": (
        "A comprehensive guidebook covering every topic.", "comprehensive complete thorough all inclusive", "ScrollText", "CircleCheck"),
    "pep-2019-x3-unit-3-conservation": (
        "A ranger protecting wildlife in a conservation area.", "conservation protection preserve wildlife park", "Leaf", "Shield"),
    "pep-2019-x3-unit-3-dioxide": (
        "A molecule model of carbon dioxide, a dioxide.", "dioxide molecule chemical CO2 oxygen", "Atom", "FlaskConical"),
    "pep-2019-x3-unit-3-disposal": (
        "Waste being disposed of into a rubbish bin.", "disposal waste removal dumping bin", "Trash2", "TriangleAlert"),
    "pep-2019-x3-unit-3-dozen": (
        "A dozen eggs in a cardboard carton.", "dozen twelve eggs carton", "Package", "CircleDotDashed"),
    "pep-2019-x3-unit-3-dozens-of": (
        "Dozens of balloons filling the sky.", "dozens of many numerous crowd balloons", "CircleDashed", "UsersRound"),
    "pep-2019-x3-unit-3-ecology": (
        "A lush ecosystem showing plants animals and water.", "ecology ecosystem environment nature balance", "Leaf", "Globe2"),
    "pep-2019-x3-unit-3-emission": (
        "Car exhaust pipe emitting smoke into the air.", "emission exhaust smoke pollution discharge", "Cloud", "TriangleAlert"),
    "pep-2019-x3-unit-3-enterprise": (
        "A modern enterprise office building with glass windows.", "enterprise company business corporation firm", "Building2", "Landmark"),
    "pep-2019-x3-unit-3-fine": (
        "A police officer handing out a traffic fine.", "fine penalty ticket fine traffic law", "Banknote", "Scale"),
    "pep-2019-x3-unit-3-footprint": (
        "A muddy footprint on a clean floor.", "footprint foot print carbon mark", "Footprints", "PawPrint"),
    "pep-2019-x3-unit-3-fossil-fuel": (
        "Coal and oil as fossil fuels being burned.", "fossil fuel coal oil petroleum energy", "Flame", "Factory"),
    "pep-2019-x3-unit-3-frequently": (
        "A train arriving frequently at a busy station.", "frequently often repeatedly regularly", "RefreshCw", "Timer"),
    "pep-2019-x3-unit-3-graph": (
        "A line graph showing rising statistics.", "graph chart diagram data plot", "Presentation", "TrendingUp"),
    "pep-2019-x3-unit-3-habitable": (
        "A welcoming house that is habitable and liveable.", "habitable liveable suitable home house", "House", "CircleCheck"),
    "pep-2019-x3-unit-3-harmonious": (
        "People dancing in harmony at a festival.", "harmonious harmony balance peace together", "HeartPulse", "UsersRound"),
    "pep-2019-x3-unit-3-hurricane-katrina": (
        "Satellite image of Hurricane Katrina.", "Hurricane Katrina storm satellite hurricane", "CloudLightning", "Waves"),
    "pep-2019-x3-unit-3-implement": (
        "A manager implementing a new plan with a team.", "implement carry out execute apply plan", "Settings", "CircleCheck"),
    "pep-2019-x3-unit-3-inspection": (
        "An inspector checking quality in a factory.", "inspection checking examining inspector audit", "Search", "Shield"),
    "pep-2019-x3-unit-3-melt": (
        "An ice cube melting into water.", "melt melting ice water liquid", "Droplets", "Sun"),
    "pep-2019-x3-unit-3-methane": (
        "Flames of methane gas burning at a flame.", "methane gas flame CH4 natural gas", "Flame", "FlaskConical"),
    "pep-2019-x3-unit-3-moderate": (
        "A moderate temperature on a comfortable thermometer.", "moderate moderate medium temperate balanced", "Thermometer", "CircleDotDashed"),
    "pep-2019-x3-unit-3-norway": (
        "Fjords and mountains of Norway's coastline.", "Norway fjord mountains landscape country", "Mountain", "Flag"),
    "pep-2019-x3-unit-3-nuclear": (
        "A nuclear power plant with cooling towers.", "nuclear power plant energy reactor", "Atom", "Factory"),
    "pep-2019-x3-unit-3-on-behalf-of": (
        "A representative speaking on behalf of a group.", "on behalf of represent delegate", "Megaphone", "UsersRound"),
    "pep-2019-x3-unit-3-originate": (
        "A river originating from a mountain spring.", "originate begin source start river spring", "MapPin", "Droplets"),
    "pep-2019-x3-unit-3-policy": (
        "An official policy document with a seal.", "policy rules document government guidelines", "ScrollText", "Landmark"),
    "pep-2019-x3-unit-3-reform": (
        "A reform movement changing old structures.", "reform change improve amendment revolution", "RefreshCw", "Landmark"),
    "pep-2019-x3-unit-3-regulation": (
        "Official regulation rules written in a manual.", "regulation rule law requirement standard", "ScrollText", "Shield"),
    "pep-2019-x3-unit-3-release": (
        "A bird being released into the open sky.", "release set free let go discharge", "Bird", "DoorOpen"),
    "pep-2019-x3-unit-3-restore": (
        "An art restorer restoring an old painting.", "restore repair renovate fix restore", "Wrench", "HeartPulse"),
    "pep-2019-x3-unit-3-restrict": (
        "A barrier restricting entry to an area.", "restrict limit confine restrict barrier", "Lock", "TriangleAlert"),
    "pep-2019-x3-unit-3-restriction": (
        "A no entry sign imposing a restriction.", "restriction limitation rule constraint sign", "TriangleAlert", "Lock"),
    "pep-2019-x3-unit-3-seal": (
        "A seal swimming in the icy ocean.", "seal animal sea mammal ice", "Fish", "Snowflake"),
    "pep-2019-x3-unit-3-seize": (
        "A hand seizing a golden opportunity object.", "seize grab grasp capture take hold", "Hand", "Zap"),
    "pep-2019-x3-unit-3-sensitive": (
        "A sensitive plant closing its leaves when touched.", "sensitive delicate responsive touch plant", "Leaf", "Eye"),
    "pep-2019-x3-unit-3-smog": (
        "A city skyline covered in thick smog.", "smog pollution haze air city", "Cloud", "TriangleAlert"),
    "pep-2019-x3-unit-3-starve": (
        "A hungry bird starving on bare ground.", "starve hungry starvation food lack", "Utensils", "TriangleAlert"),
    "pep-2019-x3-unit-3-submit-l": (
        "A hand submitting a completed form into a tray.", "submit hand in deliver form application", "PenLine", "Send"),
    "pep-2019-x3-unit-3-sustain": (
        "Hands supporting a heavy weight to sustain it.", "sustain support maintain uphold endure", "HandHeart", "Shield"),
    "pep-2019-x3-unit-3-sustainable": (
        "Wind turbines providing sustainable green energy.", "sustainable renewable green energy environment", "Leaf", "Wind"),
    "pep-2019-x3-unit-3-svalbard": (
        "Snowy Arctic landscape of Svalbard archipelago.", "Svalbard Arctic archipelago Norway snow", "Snowflake", "Mountain"),
    "pep-2019-x3-unit-3-tolerate": (
        "A person calmly tolerating noise with headphones.", "tolerate endure bear accept", "PersonStanding", "Shield"),
    "pep-2019-x3-unit-3-trend": (
        "A rising line graph showing an upward trend.", "trend tendency direction pattern movement", "TrendingUp", "LineChart"),
    "pep-2019-x3-unit-3-tropical": (
        "A tropical beach with palm trees.", "tropical beach palm trees rainforest", "Palmtree", "Sun"),
    "pep-2019-x3-unit-3-undergo-underwent-undergone": (
        "A patient undergoing surgery in a hospital.", "undergo experience go through surgery patient", "HeartPulse", "BriefcaseMedical"),
    "pep-2019-x3-unit-3-volume": (
        "A measuring cup showing the volume of liquid.", "volume amount quantity measure liquid", "Ruler", "FlaskConical"),
    "pep-2019-x3-unit-3-waterway": (
        "A canal waterway with boats passing through.", "waterway canal river channel shipping", "Waves", "Ship"),
    "pep-2019-x3-unit-3-worldwide": (
        "A world globe surrounded by connecting lines.", "worldwide global globe world earth", "Globe2", "CircleDashed"),

    # ---- Unit 4 (adversity and courage / Shackleton) ----
    "pep-2019-x3-unit-4-abandon": (
        "A deserted ship abandoned on the shore.", "abandon leave desert forsake shipwreck", "TriangleAlert", "Ship"),
    "pep-2019-x3-unit-4-aboard": (
        "Passengers climbing aboard a ship.", "aboard on board ship boarding passengers", "Ship", "Footprints"),
    "pep-2019-x3-unit-4-adversity": (
        "A climber facing adversity in a fierce storm.", "adversity hardship difficulty struggle misfortune", "CloudLightning", "Mountain"),
    "pep-2019-x3-unit-4-advertise": (
        "A billboard advertising a product on a street.", "advertise promote advertise poster billboard", "Megaphone", "Eye"),
    "pep-2019-x3-unit-4-advertising": (
        "Colourful advertising posters on a city wall.", "advertising ads commercials marketing billboard", "Megaphone", "Presentation"),
    "pep-2019-x3-unit-4-antarctica": (
        "Frozen ice landscape of Antarctica.", "Antarctica continent ice snow south", "Snowflake", "Mountain"),
    "pep-2019-x3-unit-4-application": (
        "A person filling in a job application form.", "application form request apply document", "PenLine", "ScrollText"),
    "pep-2019-x3-unit-4-assign": (
        "A teacher assigning tasks to students.", "assign allocate task give distribute", "ClipboardList", "UsersRound"),
    "pep-2019-x3-unit-4-bark": (
        "A dog barking loudly.", "bark dog barking mouth sound", "PawPrint", "Megaphone"),
    "pep-2019-x3-unit-4-bat": (
        "A bat flying in the night sky.", "bat animal mammal flying night", "Moon", "PawPrint"),
    "pep-2019-x3-unit-4-belongings": (
        "Packed bags of personal belongings on a bed.", "belongings possessions luggage personal things", "Package", "Suitcase"),
    "pep-2019-x3-unit-4-bitter": (
        "A bitter cold frozen landscape.", "bitter cold freezing harsh winter", "Snowflake", "TriangleAlert"),
    "pep-2019-x3-unit-4-candidate": (
        "A job candidate waiting for an interview.", "candidate applicant interviewee job seeker", "UsersRound", "ScrollText"),
    "pep-2019-x3-unit-4-commitment": (
        "A handshake sealing a commitment.", "commitment promise dedication pledge agreement", "HandHeart", "CircleCheck"),
    "pep-2019-x3-unit-4-confucianism": (
        "A statue of Confucius representing Confucianism.", "Confucianism Confucius philosophy Chinese", "Brain", "ScrollText"),
    "pep-2019-x3-unit-4-corporate": (
        "Corporate office workers in a modern tower.", "corporate company business office headquarters", "Building2", "BriefcaseMedical"),
    "pep-2019-x3-unit-4-cosy": (
        "A cosy warm living room with a fireplace.", "cosy warm comfortable snug home", "Flame", "House"),
    "pep-2019-x3-unit-4-crew": (
        "The ship crew working together on deck.", "crew team sailors ship members", "UsersRound", "Ship"),
    "pep-2019-x3-unit-4-cruel": (
        "A harsh cruel winter storm scene.", "cruel harsh merciless severe winter", "TriangleAlert", "Snowflake"),
    "pep-2019-x3-unit-4-crush": (
        "A can being crushed under pressure.", "crush squash flatten press destroy", "Hammer", "TriangleAlert"),
    "pep-2019-x3-unit-4-damp": (
        "A damp wall with moisture and water stains.", "damp moist wet humid moisture", "Droplets", "Cloud"),
    "pep-2019-x3-unit-4-decent": (
        "A decent neat and respectable home.", "decent proper respectable acceptable neat", "House", "CircleCheck"),
    "pep-2019-x3-unit-4-endurance": (
        "A long distance runner showing endurance.", "endurance stamina perseverance marathon runner", "PersonStanding", "Footprints"),
    "pep-2019-x3-unit-4-enthusiastic": (
        "An enthusiastic fan cheering with excitement.", "enthusiastic eager excited passionate fan", "Flame", "Mic"),
    "pep-2019-x3-unit-4-envy": (
        "A person looking enviously at another's trophy.", "envy jealous covet admire green", "Eye", "HeartPulse"),
    "pep-2019-x3-unit-4-episode": (
        "A TV episode playing on a screen.", "episode chapter part TV series segment", "MonitorPlay", "ScrollText"),
    "pep-2019-x3-unit-4-ernest-shacklton": (
        "Historic photo of explorer Ernest Shackleton.", "Ernest Shackleton explorer Antarctica expedition", "Compass", "Snowflake"),
    "pep-2019-x3-unit-4-expedition": (
        "An expedition team trekking with sledges in the snow.", "expedition journey exploration team polar", "Compass", "Footprints"),
    "pep-2019-x3-unit-4-fortunately": (
        "A person relieved after good luck, fortunately.", "fortunately luckily thankfully lucky relief", "Sparkles", "HandHeart"),
    "pep-2019-x3-unit-4-frank-wild": (
        "Historic portrait of explorer Frank Wild.", "Frank Wild Shackleton explorer portrait", "PersonStanding", "Compass"),
    "pep-2019-x3-unit-4-frank-worsley": (
        "Historic portrait of navigator Frank Worsley.", "Frank Worsley navigator Shackleton portrait", "PersonStanding", "Compass"),
    "pep-2019-x3-unit-4-genuine": (
        "A genuine leather product with real quality.", "genuine authentic real true sincere", "CircleCheck", "HandHeart"),
    "pep-2019-x3-unit-4-give-off": (
        "A lamp giving off warm light.", "give off emit release light heat", "Lightbulb", "Flame"),
    "pep-2019-x3-unit-4-good-bad-tempered": (
        "A calm good tempered person smiling vs angry person.", "good tempered calm even tempered friendly", "Smile", "HeartPulse"),
    "pep-2019-x3-unit-4-guidance": (
        "A guide leading hikers with guidance.", "guidance guidance direction leadership guide", "Compass", "HandHeart"),
    "pep-2019-x3-unit-4-hubert-hudson": (
        "Historic portrait of explorer Hubert Hudson.", "Hubert Hudson Shackleton expedition member", "PersonStanding", "Compass"),
    "pep-2019-x3-unit-4-lionel-greenstreet": (
        "Historic portrait of explorer Lionel Greenstreet.", "Lionel Greenstreet Shackleton expedition member", "PersonStanding", "Compass"),
    "pep-2019-x3-unit-4-loyal": (
        "A loyal dog staying faithfully by its owner.", "loyal faithful devoted trustworthy dog", "HeartPulse", "PawPrint"),
    "pep-2019-x3-unit-4-make-fire": (
        "Hands building a campfire to make fire.", "make fire build campfire ignite flames", "Flame", "Campfire"),
    "pep-2019-x3-unit-4-miserable": (
        "A miserable person sitting alone in the rain.", "miserable unhappy depressed miserable sorrow", "Cloud", "TriangleAlert"),
    "pep-2019-x3-unit-4-motive": (
        "A detective searching for the motive of a crime.", "motive reason purpose intention motivation", "Brain", "Search"),
    "pep-2019-x3-unit-4-navy": (
        "A navy warship sailing on the ocean.", "navy military warship fleet sea", "Ship", "Shield"),
    "pep-2019-x3-unit-4-perce-blackborow": (
        "Historic portrait of steward Perce Blackborow.", "Perce Blackborow Shackleton steward portrait", "PersonStanding", "Compass"),
    "pep-2019-x3-unit-4-perseverance": (
        "A climber pushing on with perseverance to the top.", "perseverance persistence determination endurance climb", "Mountain", "PersonStanding"),
    "pep-2019-x3-unit-4-persevere": (
        "A student persevering through late night study.", "persevere persist continue keep going", "PersonStanding", "Flame"),
    "pep-2019-x3-unit-4-qualified": (
        "A qualified doctor holding a certificate.", "qualified certified skilled competent certificate", "GraduationCap", "Medal"),
    "pep-2019-x3-unit-4-recreation": (
        "People enjoying recreation playing games outdoors.", "recreation leisure fun activity play", "Palmtree", "Sparkles"),
    "pep-2019-x3-unit-4-resolution": (
        "A resolution document passed at a meeting.", "resolution decision agreement solution determination", "ScrollText", "CircleCheck"),
    "pep-2019-x3-unit-4-resolve": (
        "A person with a determined resolve facing a challenge.", "resolve determination decide settle solve", "Brain", "Target"),
    "pep-2019-x3-unit-4-rough": (
        "Rough stormy waves on the open sea.", "rough stormy turbulent waves sea", "Waves", "CloudLightning"),
    "pep-2019-x3-unit-4-selfish": (
        "A selfish person keeping everything for themselves.", "selfish greedy self centred mean", "TriangleAlert", "PersonStanding"),
    "pep-2019-x3-unit-4-sink-sank-or-sunk-sunk": (
        "A ship sinking bow first into the ocean.", "sink sinking ship drown below water", "Ship", "Waves"),
    "pep-2019-x3-unit-4-south-georgia-island": (
        "The mountainous icy island of South Georgia.", "South Georgia Island Antarctic island mountains", "Mountain", "Snowflake"),
    "pep-2019-x3-unit-4-the-antarctic": (
        "Vast ice sheets of the Antarctic region.", "Antarctic south polar ice region", "Snowflake", "Mountain"),
    "pep-2019-x3-unit-4-the-south-pole": (
        "A marker pole at the geographic South Pole.", "South Pole Antarctica geographic marker", "MapPin", "Snowflake"),
    "pep-2019-x3-unit-4-thomas-orde-lees": (
        "Historic portrait of explorer Thomas Orde-Lees.", "Thomas Orde-Lees Shackleton expedition member", "PersonStanding", "Compass"),
    "pep-2019-x3-unit-4-thorough": (
        "A thorough detailed inspection with a checklist.", "thorough detailed careful complete meticulous", "Search", "ClipboardList"),
    "pep-2019-x3-unit-4-tom-crean": (
        "Historic portrait of explorer Tom Crean.", "Tom Crean Shackleton explorer portrait", "PersonStanding", "Compass"),
    "pep-2019-x3-unit-4-turn-sb-down": (
        "A person being turned down and refused a handshake.", "turn down refuse reject deny decline", "CircleX", "HandHeart"),
    "pep-2019-x3-unit-4-unfortunately": (
        "A rainy day spoiling plans, unfortunately.", "unfortunately sadly regrettably unluckily rain", "Cloud", "TriangleAlert"),
    "pep-2019-x3-unit-4-vigour-name-vigor": (
        "An athlete full of vigour and energy leaping.", "vigour energy vitality strength enthusiasm", "Zap", "PersonStanding"),
    "pep-2019-x3-unit-4-voyage": (
        "A sailing ship on a long ocean voyage.", "voyage journey sail sea travel", "Ship", "Compass"),
    "pep-2019-x3-unit-4-wage": (
        "Wage money being paid into a worker's hand.", "wage salary pay income payment", "Banknote", "Coins"),

    # ---- Unit 5 (poems / poetry) ----
    "pep-2019-x3-unit-5-amateur": (
        "An amateur photographer with a camera hobby.", "amateur hobby beginner enthusiast non professional", "Camera", "Sparkles"),
    "pep-2019-x3-unit-5-await": (
        "A person awaiting the train at a station.", "await wait expect anticipate station", "Timer", "PersonStanding"),
    "pep-2019-x3-unit-5-barren": (
        "A barren dry desert land with no plants.", "barren bare infertile desert lifeless", "Mountain", "TriangleAlert"),
    "pep-2019-x3-unit-5-be-made-up-of": (
        "A jigsaw puzzle made up of many pieces.", "be made up of consist parts", "Package", "CircleDotDashed"),
    "pep-2019-x3-unit-5-blank": (
        "A blank empty white page with nothing written.", "blank empty white page plain", "Square", "CircleDotDashed"),
    "pep-2019-x3-unit-5-brass": (
        "Brass musical instruments gleaming in a band.", "brass instruments trumpet horn metal", "Music", "Mic"),
    "pep-2019-x3-unit-5-cherry-blossom": (
        "Pink cherry blossom trees in full bloom.", "cherry blossom sakura pink bloom tree", "Flower", "Leaf"),
    "pep-2019-x3-unit-5-cinquain": (
        "A short five line cinquain poem written on paper.", "cinquain poem five line verse writing", "ScrollText", "PenLine"),
    "pep-2019-x3-unit-5-civilian": (
        "Civilians walking in a peaceful town street.", "civilian ordinary people public citizen", "UsersRound", "PersonStanding"),
    "pep-2019-x3-unit-5-complicated": (
        "A complicated tangled web of wires.", "complicated complex difficult intricate tangled", "CircleDotDashed", "TriangleAlert"),
    "pep-2019-x3-unit-5-comprehension": (
        "A student reading a passage for comprehension.", "comprehension understanding reading grasp text", "Brain", "BookOpen"),
    "pep-2019-x3-unit-5-contest": (
        "A singing contest on stage with a judge.", "contest competition competition event stage", "Trophy", "Mic"),
    "pep-2019-x3-unit-5-core": (
        "The apple core left after eating.", "core centre heart middle apple", "CircleDotDashed", "Apple"),
    "pep-2019-x3-unit-5-correspond": (
        "Letters corresponding between two pen friends.", "correspond match agree write letters", "Mail", "MessagesSquare"),
    "pep-2019-x3-unit-5-correspondence": (
        "A stack of correspondence letters tied with string.", "correspondence letters mail communication", "Mail", "ScrollText"),
    "pep-2019-x3-unit-5-deadline": (
        "A calendar marked with a pressing deadline.", "deadline due date time limit urgency", "Timer", "TriangleAlert"),
    "pep-2019-x3-unit-5-delicate": (
        "A delicate fragile glass ornament.", "delicate fragile fine exquisite ornate", "Sparkles", "TriangleAlert"),
    "pep-2019-x3-unit-5-diamond": (
        "A sparkling cut diamond gemstone.", "diamond gem jewel precious stone", "Gem", "Sparkles"),
    "pep-2019-x3-unit-5-dominant": (
        "A tall dominant tree towering over the forest.", "dominant leading main prevailing prominent", "TrendingUp", "Eye"),
    "pep-2019-x3-unit-5-domination": (
        "A ruler dominating with power and control.", "domination control power rule supremacy", "Crown", "Shield"),
    "pep-2019-x3-unit-5-drama": (
        "Actors performing drama on a theatre stage.", "drama theatre play performance stage", "Mic", "Clapperboard"),
    "pep-2019-x3-unit-5-elizabeth-barrett-browning": (
        "Portrait of the poet Elizabeth Barrett Browning.", "Elizabeth Barrett Browning poet portrait", "PenLine", "BookOpen"),
    "pep-2019-x3-unit-5-era": (
        "A timeline marking a historical era.", "era age period time epoch", "CalendarDays", "ScrollText"),
    "pep-2019-x3-unit-5-folk": (
        "Folk dancers in traditional costumes at a festival.", "folk traditional culture people costume", "UsersRound", "Music"),
    "pep-2019-x3-unit-5-format": (
        "A document formatted with headings and margins.", "format layout style structure design", "Presentation", "Ruler"),
    "pep-2019-x3-unit-5-grief": (
        "A person in grief with head bowed at a grave.", "grief sorrow mourning sadness loss", "Moon", "HeartPulse"),
    "pep-2019-x3-unit-5-haiku": (
        "A haiku poem written in traditional Japanese style.", "haiku Japanese poem verse three line", "ScrollText", "Leaf"),
    "pep-2019-x3-unit-5-imagery": (
        "Vivid visual imagery of a misty mountain landscape.", "imagery imagery vivid mental image poetry", "Eye", "Mountain"),
    "pep-2019-x3-unit-5-innocence": (
        "A child's innocent face with a pure expression.", "innocence pure naive childlike simple", "Sparkles", "HeartPulse"),
    "pep-2019-x3-unit-5-innocent": (
        "An innocent young child smiling trustingly.", "innocent naive pure harmless child", "Sparkles", "Eye"),
    "pep-2019-x3-unit-5-langston-hughes": (
        "Portrait of the poet Langston Hughes.", "Langston Hughes poet Harlem writer", "PenLine", "BookOpen"),
    "pep-2019-x3-unit-5-literary": (
        "A literary book collection in a library.", "literary literature books writing classic", "BookOpen", "ScrollText"),
    "pep-2019-x3-unit-5-mood": (
        "A misty scene setting a calm mood.", "mood atmosphere feeling tone emotion", "Cloud", "HeartPulse"),
    "pep-2019-x3-unit-5-nursery": (
        "A bright nursery room for young children.", "nursery childcare kindergarten children room", "Baby", "House"),
    "pep-2019-x3-unit-5-nursery-rhyme": (
        "A children's nursery rhyme book with pictures.", "nursery rhyme children song book", "BookOpen", "Music"),
    "pep-2019-x3-unit-5-polish": (
        "A person polishing shoes until they shine.", "polish shine buff improve refine", "Sparkles", "Wrench"),
    "pep-2019-x3-unit-5-prejudice": (
        "People divided by prejudice with barriers between.", "prejudice bias discrimination unfairness", "TriangleAlert", "UsersRound"),
    "pep-2019-x3-unit-5-prose": (
        "A page of prose prose text writing.", "prose writing text paragraph non verse", "ScrollText", "BookOpen"),
    "pep-2019-x3-unit-5-race": (
        "Runners racing on a running track.", "race running competition runners track", "Footprints", "Flag"),
    "pep-2019-x3-unit-5-racial": (
        "Diverse hands together symbolising racial unity.", "racial race ethnic diverse equality unity", "UsersRound", "HandHeart"),
    "pep-2019-x3-unit-5-recite": (
        "A student reciting a poem from memory.", "recite recite speak aloud poem memory", "Mic", "BookOpen"),
    "pep-2019-x3-unit-5-respective": (
        "Each person in their respective place.", "respective individual separate each own", "UsersRound", "CircleDotDashed"),
    "pep-2019-x3-unit-5-respectively": (
        "Three items matched to three labels respectively.", "respectively each in order corresponding", "CircleDotDashed", "Ruler"),
    "pep-2019-x3-unit-5-revolve": (
        "Planets revolving around the sun.", "revolve orbit rotate circle around sun", "Orbit", "Atom"),
    "pep-2019-x3-unit-5-rhyme": (
        "Two words that rhyme written on a chalkboard.", "rhyme poem words sound matching", "ScrollText", "MessagesSquare"),
    "pep-2019-x3-unit-5-rhythm": (
        "A drummer playing a steady rhythm on drums.", "rhythm beat drum pattern music", "Music", "Zap"),
    "pep-2019-x3-unit-5-robert-browning": (
        "Portrait of the poet Robert Browning.", "Robert Browning poet Victorian portrait", "PenLine", "BookOpen"),
    "pep-2019-x3-unit-5-shakespeare": (
        "Portrait of William Shakespeare with a quill.", "Shakespeare playwright portrait Globe theatre", "PenLine", "Landmark"),
    "pep-2019-x3-unit-5-shelf-pl-shelves": (
        "A wooden bookshelf filled with books.", "shelf bookshelf books storage wooden", "Library", "Package"),
    "pep-2019-x3-unit-5-sonnet": (
        "A sonnet poem in a leather bound book.", "sonnet poem fourteen lines Shakespeare verse", "ScrollText", "PenLine"),
    "pep-2019-x3-unit-5-sonnets-from-the-portuguese": (
        "A vintage poetry book cover, Sonnets from the Portuguese.", "Sonnets from the Portuguese Barrett Browning", "BookOpen", "HeartPulse"),
    "pep-2019-x3-unit-5-sorrow": (
        "A sorrowful person crying with tears.", "sorrow sadness grief mourning tears", "Droplets", "Moon"),
    "pep-2019-x3-unit-5-sow-sowed-sown-sowed": (
        "A farmer sowing seeds into the soil.", "sow plant seeds farming field", "Sprout", "Wheat"),
    "pep-2019-x3-unit-5-string": (
        "A ball of string twine on a table.", "string cord twine rope binding", "CircleDotDashed", "Package"),
    "pep-2019-x3-unit-5-syllable": (
        "Syllables broken into parts written on a board.", "syllable sound unit word phonics", "ScrollText", "MessagesSquare"),
    "pep-2019-x3-unit-5-sympathetic": (
        "A sympathetic friend comforting another.", "sympathetic compassionate caring understanding", "HandHeart", "HeartPulse"),
    "pep-2019-x3-unit-5-sympathetically": (
        "A listener nodding sympathetically to a friend.", "sympathetically compassionately kindly listening", "HandHeart", "UsersRound"),
    "pep-2019-x3-unit-5-sympathy": (
        "A hug offering sympathy to a grieving friend.", "sympathy compassion pity understanding comfort", "HandHeart", "HeartPulse"),
    "pep-2019-x3-unit-5-tagore": (
        "Portrait of the poet Rabindranath Tagore.", "Tagore Rabindranath poet Nobel India", "PenLine", "BookOpen"),
    "pep-2019-x3-unit-5-tease": (
        "A child playfully teasing a friend.", "tease mock tease joke playfully", "Smile", "MessagesSquare"),
    "pep-2019-x3-unit-5-the-crescent-moon": (
        "The Crescent Moon poetry book by Tagore.", "The Crescent Moon Tagore poetry book", "Moon", "BookOpen"),
    "pep-2019-x3-unit-5-the-victorian-era": (
        "Victorian era architecture and street lamps.", "Victorian era London 19th century style", "Landmark", "ScrollText"),
    "pep-2019-x3-unit-5-utter": (
        "A person uttering words aloud, speaking.", "utter say speak voice pronounce aloud", "Mic", "MessagesSquare"),
    "pep-2019-x3-unit-5-variation": (
        "Colour variations of the same butterfly species.", "variation difference variant change version", "Palette", "CircleDotDashed"),
    "pep-2019-x3-unit-5-verse": (
        "A page of verse poetry stanzas.", "verse poem stanza poetry lines", "ScrollText", "BookOpen"),
    "pep-2019-x3-unit-5-version": (
        "Different versions of the same book on a shelf.", "version edition variant form copy", "Copy", "Package"),
    "pep-2019-x3-unit-5-wherever": (
        "A map showing a traveller who goes wherever they like.", "wherever anywhere everywhere any place", "MapPin", "Globe2"),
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
