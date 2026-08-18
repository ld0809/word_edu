#!/usr/bin/env python3
"""Merge curated semantic image samples for b3 words into
data/semantic-image-samples.json.

Only words that would otherwise produce poor/misleading image results from a
plain lemma query get a sample here (abstract nouns, phrasal verbs, ambiguous
terms, proper nouns). Concrete nouns (lantern, pumpkin, eagle, church, ...)
keep the plain lemma query. Entries are keyed by wordId; existing entries are
preserved (no overwrite).
"""
import json
from pathlib import Path

SAMPLES_PATH = Path(__file__).resolve().parent.parent / "data" / "semantic-image-samples.json"

# wordId -> (scene, searchQuery, primaryIcon, secondaryIcon)
CURATED = {
    # ---- Unit 1 (festivals & celebrations) ----
    "pep-2019-b3-unit-1-after-all": (
        "A person shrugging after reconsidering a decision.", "after all anyway reconsider", "PersonStanding", "Lightbulb"),
    "pep-2019-b3-unit-1-atmosphere": (
        "A lively festival square glowing with warm light and lanterns.", "festive lively atmosphere celebration lights", "Sparkles", "Building2"),
    "pep-2019-b3-unit-1-autonomous": (
        "A self-driving vehicle moving on its own.", "autonomous self driving vehicle", "CircleDotDashed", "Smartphone"),
    "pep-2019-b3-unit-1-belief": (
        "A person holding their heart with faith and belief.", "belief faith conviction heart", "HeartPulse", "Sparkles"),
    "pep-2019-b3-unit-1-ceremony": (
        "A formal award ceremony with a podium and audience.", "ceremony formal award stage", "Landmark", "Mic"),
    "pep-2019-b3-unit-1-christmas-carol": (
        "Carollers singing Christmas carols by candlelight.", "Christmas carol singers carolling", "Music", "Sparkles"),
    "pep-2019-b3-unit-1-clap": (
        "Hands clapping together in applause.", "clapping applause hands", "UsersRound", "Sparkles"),
    "pep-2019-b3-unit-1-congratulate": (
        "Friends congratulating a graduate with hugs and smiles.", "congratulate celebration congratulations", "HandHeart", "UsersRound"),
    "pep-2019-b3-unit-1-congratulation": (
        "A card reading congratulations with celebratory confetti.", "congratulations card confetti", "Trophy", "Sparkles"),
    "pep-2019-b3-unit-1-decorate": (
        "Hands hanging colourful decorations on a wall.", "decorating decorations festive hanging", "Sparkles", "PenLine"),
    "pep-2019-b3-unit-1-dress-sb-up": (
        "A child dressing up in a colourful costume.", "dress up costume fancy", "UsersRound", "Sparkles"),
    "pep-2019-b3-unit-1-eve": (
        "A quiet street on the evening before a holiday.", "eve evening before festival", "Moon", "Building2"),
    "pep-2019-b3-unit-1-evil": (
        "A dark shadowy figure representing evil.", "evil dark shadow menace", "TriangleAlert", "Shield"),
    "pep-2019-b3-unit-1-except-for": (
        "A group of items with one item left out.", "except for excluding one left out", "CircleDotDashed", "CircleX"),
    "pep-2019-b3-unit-1-fade": (
        "An old photograph slowly fading with time.", "fading old photograph washed out", "CircleDashed", "Image"),
    "pep-2019-b3-unit-1-fade-away": (
        "A sunset fading away into darkness.", "fading away sunset dusk", "Moon", "Cloud"),
    "pep-2019-b3-unit-1-faith": (
        "A person praying with hands clasped in faith.", "faith prayer devotion belief", "HeartPulse", "Sparkles"),
    "pep-2019-b3-unit-1-fancy": (
        "A person imagining a dream with a thought bubble.", "imagination fancy dreaming thought", "Brain", "Sparkles"),
    "pep-2019-b3-unit-1-feature": (
        "A spotlight highlighting a featured film at a cinema.", "feature film cinema spotlight", "Film", "Camera"),
    "pep-2019-b3-unit-1-figure": (
        "A silhouette figure standing in the light.", "figure silhouette person", "PersonStanding", "Eye"),
    "pep-2019-b3-unit-1-go-off": (
        "Fireworks exploding as they go off in the sky.", "fireworks exploding night sky", "Sparkles", "Flame"),
    "pep-2019-b3-unit-1-grace": (
        "A ballerina moving with grace on stage.", "grace elegance ballerina dance", "Sparkles", "PersonStanding"),
    "pep-2019-b3-unit-1-grateful": (
        "A person clasping hands in gratitude and thanks.", "grateful thankful thanks gratitude", "HandHeart", "HeartPulse"),
    "pep-2019-b3-unit-1-gratitude": (
        "A thank you note surrounded by flowers.", "gratitude thank you note flowers", "HandHeart", "HeartPulse"),
    "pep-2019-b3-unit-1-have-sth-in-common": (
        "Two people discovering a shared hobby together.", "common shared interest together", "UsersRound", "Lightbulb"),
    "pep-2019-b3-unit-1-horrible": (
        "A frightening scene causing horror and fear.", "horrible frightening scary", "TriangleAlert", "CloudLightning"),
    "pep-2019-b3-unit-1-in-spite-of": (
        "A person braving rain to keep going in spite of it.", "despite in spite of persevere rain", "PersonStanding", "CloudLightning"),
    "pep-2019-b3-unit-1-inner": (
        "A person in quiet reflection on their inner self.", "inner inner self reflection", "Brain", "HeartPulse"),
    "pep-2019-b3-unit-1-inner-mongolia-autonomous-region": (
        "Grasslands of Inner Mongolia with grazing horses.", "Inner Mongolia grassland horses", "Trees", "Mountain"),
    "pep-2019-b3-unit-1-joy": (
        "A child leaping with joy in a field.", "joy happiness leaping child", "Sparkles", "HeartPulse"),
    "pep-2019-b3-unit-1-joyful": (
        "People dancing joyfully at a celebration.", "joyful celebration dancing happy", "Sparkles", "UsersRound"),
    "pep-2019-b3-unit-1-la-tomatina": (
        "People throwing tomatoes at the La Tomatina festival.", "La Tomatina tomato festival Spain", "Flame", "UsersRound"),
    "pep-2019-b3-unit-1-lunar": (
        "The bright lunar moon in a clear night sky.", "lunar moon night sky", "Moon", "Sparkles"),
    "pep-2019-b3-unit-1-make-up": (
        "A makeup kit with brushes and cosmetics.", "makeup cosmetics brushes kit", "Sparkles", "Palette"),
    "pep-2019-b3-unit-1-march": (
        "A crowd marching together in a parade.", "marching parade crowd walking", "Footprints", "UsersRound"),
    "pep-2019-b3-unit-1-medium": (
        "An artist mixing colours as a creative medium.", "artist painting creative medium", "Palette", "PenLine"),
    "pep-2019-b3-unit-1-moment": (
        "A couple frozen in a beautiful sunset moment.", "moment special sunset together", "Timer", "Sparkles"),
    "pep-2019-b3-unit-1-occasion": (
        "A festive dinner table set for a special occasion.", "occasion special celebration dinner", "Sparkles", "Flame"),
    "pep-2019-b3-unit-1-origin": (
        "A river beginning at its origin in the mountains.", "origin source beginning spring", "MountainSnow", "Droplets"),
    "pep-2019-b3-unit-1-pleased": (
        "A smiling person pleased with a gift.", "pleased happy satisfied smile", "HeartPulse", "Sparkles"),
    "pep-2019-b3-unit-1-reflect": (
        "A mountain reflected in a still lake.", "reflection lake mirror mountain", "MountainSnow", "Droplets"),
    "pep-2019-b3-unit-1-represent": (
        "A delegate raising a flag to represent their nation.", "represent delegate flag nation", "Landmark", "UsersRound"),
    "pep-2019-b3-unit-1-respect": (
        "A person bowing to show respect.", "respect bowing honour", "HandHeart", "UsersRound"),
    "pep-2019-b3-unit-1-riddle": (
        "A child puzzling over a riddle with a question mark.", "riddle puzzle question brain", "Brain", "Search"),
    "pep-2019-b3-unit-1-roast": (
        "A roast chicken browning in a roasting pan.", "roast chicken oven browning", "Flame", "Coffee"),
    "pep-2019-b3-unit-1-samba": (
        "Samba dancers in colourful carnival costumes.", "samba dancer carnival costume", "Music", "PersonStanding"),
    "pep-2019-b3-unit-1-set-off": (
        "A rocket setting off with a burst of flame.", "set off launch blast off rocket", "Flame", "CircleDotDashed"),
    "pep-2019-b3-unit-1-significant": (
        "A milestone moment marked as significant.", "significant important milestone", "Trophy", "Sparkles"),
    "pep-2019-b3-unit-1-take-advantage-of": (
        "A climber seizing a rope to take advantage of it.", "take advantage seize opportunity", "Footprints", "Lightbulb"),
    "pep-2019-b3-unit-1-the-media": (
        "Journalists with cameras and microphones covering news.", "news media journalists press", "Mic", "Camera"),
    "pep-2019-b3-unit-1-to-be-frank": (
        "Two friends speaking openly and frankly.", "frank honest open talk", "MessagesSquare", "HeartPulse"),
    "pep-2019-b3-unit-1-typical": (
        "A typical street scene of a town.", "typical ordinary everyday street", "Building2", "PersonStanding"),
    "pep-2019-b3-unit-1-wedding": (
        "A couple exchanging rings at a wedding ceremony.", "wedding bride groom ceremony", "HandHeart", "UsersRound"),
    "pep-2019-b3-unit-1-wrestle": (
        "Two wrestlers grappling in a match.", "wrestling wrestlers match", "PersonStanding", "UsersRound"),
    "pep-2019-b3-unit-2-a-great-deal-of": (
        "A large amount of gold coins piled together.", "great deal large amount plenty", "CircleDollarSign", "Package"),
    "pep-2019-b3-unit-2-accident": (
        "Two cars in a collision after an accident.", "car accident collision damage", "TriangleAlert", "Shield"),
    "pep-2019-b3-unit-2-appoint": (
        "A handshake formally appointing someone to a role.", "appoint assign role handshake", "UsersRound", "Landmark"),
    "pep-2019-b3-unit-2-assist": (
        "A person helping an elderly person up the stairs.", "assist helping aid support", "HandHeart", "UsersRound"),
    "pep-2019-b3-unit-2-carry-sb-through-sth": (
        "A coach supporting a runner through a hard race.", "support through difficulty endurance", "UsersRound", "Footprints"),
    "pep-2019-b3-unit-2-complain": (
        "A person complaining with an annoyed expression.", "complaining frustrated annoyed", "TriangleAlert", "MessagesSquare"),
    "pep-2019-b3-unit-2-despair": (
        "A person sitting with head in hands in despair.", "despair hopeless overwhelmed sad", "HeartPulse", "CloudLightning"),
    "pep-2019-b3-unit-2-dilemma": (
        "A person at a fork in the road facing a dilemma.", "dilemma choice crossroads decision", "Footprints", "CircleDotDashed"),
    "pep-2019-b3-unit-2-disguise": (
        "A spy in disguise with a hat and glasses.", "disguise mask costume identity", "Eye", "Shield"),
    "pep-2019-b3-unit-2-bite": (
        "An apple with a bite taken out of it.", "apple bite taken", "Flame", "Coffee"),

    # ---- Unit 2 (moral dilemmas / medicine & compassion) ----
    "pep-2019-b3-unit-2-elect": (
        "A voter casting a ballot in an election.", "elect voting ballot box", "Landmark", "UsersRound"),
    "pep-2019-b3-unit-2-election": (
        "An election campaign poster on a wall.", "election campaign voting poster", "Landmark", "UsersRound"),
    "pep-2019-b3-unit-2-elsewhere": (
        "A sign pointing to another place elsewhere.", "elsewhere other place direction", "MapPin", "Map"),
    "pep-2019-b3-unit-2-energetic": (
        "An energetic athlete sprinting with full energy.", "energetic full of energy sprint", "Flame", "PersonStanding"),
    "pep-2019-b3-unit-2-entrust": (
        "A hand passing keys to someone to entrust them.", "entrust hand over trust keys", "HandHeart", "KeyRound"),
    "pep-2019-b3-unit-2-export": (
        "A cargo ship leaving port with exports.", "export cargo ship trade", "LifeBuoy", "Package"),
    "pep-2019-b3-unit-2-fable": (
        "An open storybook with a moral fable illustration.", "fable story moral illustrated book", "ScrollText", "Sparkles"),
    "pep-2019-b3-unit-2-faint": (
        "A person fainting and being caught by another.", "fainting collapse passing out", "HeartPulse", "TriangleAlert"),
    "pep-2019-b3-unit-2-faraway": (
        "A distant faraway mountain on the horizon.", "faraway distant far horizon", "MountainSnow", "Map"),
    "pep-2019-b3-unit-2-fee": (
        "A doctor's consultation fee on a bill.", "fee charge payment bill", "CircleDollarSign", "CreditCard"),
    "pep-2019-b3-unit-2-first-aid": (
        "A first aid kit with a red cross.", "first aid kit bandage", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-b3-unit-2-flexible": (
        "A gymnast bending flexibly into a stretch.", "flexible bendy stretching gymnast", "PersonStanding", "Footprints"),
    "pep-2019-b3-unit-2-harm": (
        "A broken glass shard causing potential harm.", "harm damage danger shard", "TriangleAlert", "Shield"),
    "pep-2019-b3-unit-2-hire": (
        "A manager hiring a new employee with a handshake.", "hire employment handshake job", "UsersRound", "BriefcaseMedical"),
    "pep-2019-b3-unit-2-illustrate": (
        "An open book with colourful illustrations.", "illustrate illustrations book art", "Palette", "ScrollText"),
    "pep-2019-b3-unit-2-import": (
        "Containers being unloaded as imports arrive.", "import cargo containers unload", "Package", "LifeBuoy"),
    "pep-2019-b3-unit-2-in-despair": (
        "A person with head bowed in deep despair.", "despair hopeless grief downcast", "HeartPulse", "CloudLightning"),
    "pep-2019-b3-unit-2-in-memory-of": (
        "Candles lit in memory of a loved one.", "in memory of remembrance candles", "Sparkles", "HeartPulse"),
    "pep-2019-b3-unit-2-in-tears": (
        "A person wiping tears from their eyes.", "tears crying crying eyes", "HeartPulse", "Droplets"),
    "pep-2019-b3-unit-2-insurance": (
        "A hand holding an insurance policy document.", "insurance policy document protection", "Shield", "ScrollText"),
    "pep-2019-b3-unit-2-lap": (
        "A child sitting on a parent's lap.", "lap sitting lap child", "PersonStanding", "UsersRound"),
    "pep-2019-b3-unit-2-limp": (
        "A man limping with a walking stick.", "limping injury walking stick", "Footprints", "BriefcaseMedical"),
    "pep-2019-b3-unit-2-majority": (
        "A pie chart showing the majority share.", "majority most pie chart", "Presentation", "CircleDotDashed"),
    "pep-2019-b3-unit-2-marriage": (
        "A newly married couple walking with confetti.", "marriage wedding couple", "HeartPulse", "UsersRound"),
    "pep-2019-b3-unit-2-memory": (
        "An old photo album evoking warm memories.", "memories old photos nostalgia", "Brain", "Sparkles"),
    "pep-2019-b3-unit-2-might": (
        "A strong arm showing physical might.", "might strength power strong", "Flame", "PersonStanding"),
    "pep-2019-b3-unit-2-moral": (
        "A judge holding scales of moral justice.", "moral justice scales ethics", "Landmark", "Shield"),
    "pep-2019-b3-unit-2-moral-dilemma": (
        "A person weighing two choices on a moral scale.", "moral dilemma choice ethics scale", "CircleDotDashed", "Brain"),
    "pep-2019-b3-unit-2-operation": (
        "Surgeons performing an operation in theatre.", "operation surgery operating theatre", "BriefcaseMedical", "UsersRound"),
    "pep-2019-b3-unit-2-pass-away": (
        "A candle flame gently extinguishing, symbolising passing away.", "pass away candle extinguish remembrance", "Sparkles", "Moon"),
    "pep-2019-b3-unit-2-passive": (
        "A person sitting passively watching others act.", "passive inactive watching idle", "PersonStanding", "Timer"),
    "pep-2019-b3-unit-2-physician": (
        "A physician in a white coat with a stethoscope.", "physician doctor stethoscope", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-b3-unit-2-pole": (
        "The North Pole with icy landscape and aurora.", "North Pole ice aurora", "MountainSnow", "Moon"),
    "pep-2019-b3-unit-2-precious": (
        "A glittering precious gemstone.", "precious gemstone jewel valuable", "Sparkles", "CircleDollarSign"),
    "pep-2019-b3-unit-2-pregnant": (
        "A pregnant woman gently holding her belly.", "pregnant expecting mother", "HeartPulse", "UsersRound"),
    "pep-2019-b3-unit-2-principle": (
        "A compass pointing true, guided by principle.", "principle ethics compass guidance", "Shield", "Landmark"),
    "pep-2019-b3-unit-2-publish": (
        "A stack of newly published books.", "publish published books printing", "ScrollText", "PenLine"),
    "pep-2019-b3-unit-2-reject": (
        "A red rejection stamp on a document.", "reject rejection stamp denied", "CircleX", "TriangleAlert"),
    "pep-2019-b3-unit-2-rejection": (
        "A crumpled rejection letter in a bin.", "rejection letter refused crumpled", "CircleX", "TriangleAlert"),
    "pep-2019-b3-unit-2-replace": (
        "An old battery being replaced with a new one.", "replace swap new old", "CircleDashed", "Wrench"),
    "pep-2019-b3-unit-2-respond": (
        "A person replying to a message on a phone.", "respond reply answer message", "MessagesSquare", "Smartphone"),
    "pep-2019-b3-unit-2-response": (
        "A reply bubble appearing in response to a question.", "response reply answer bubble", "MessagesSquare", "Smartphone"),
    "pep-2019-b3-unit-2-retire": (
        "A person retiring from work with a farewell party.", "retire retirement farewell party", "Trophy", "UsersRound"),
    "pep-2019-b3-unit-2-saving": (
        "Coins being dropped into a saving jar.", "savings saving money jar coins", "CircleDollarSign", "PiggyBank"),
    "pep-2019-b3-unit-2-scare": (
        "A sudden startling scare jumping a person.", "scare fright startled jump", "TriangleAlert", "HeartPulse"),
    "pep-2019-b3-unit-2-scared": (
        "A frightened person with wide eyes.", "scared frightened afraid wide eyes", "HeartPulse", "TriangleAlert"),
    "pep-2019-b3-unit-2-scholarship": (
        "A certificate and medal awarded as a scholarship.", "scholarship award certificate medal", "GraduationCap", "Medal"),
    "pep-2019-b3-unit-2-sharp": (
        "A sharp knife edge glinting.", "sharp knife blade edge", "TriangleAlert", "Wrench"),
    "pep-2019-b3-unit-2-spill": (
        "Milk spilling over the rim of a glass.", "spill overflow pouring milk", "Droplets", "Flame"),
    "pep-2019-b3-unit-2-staff": (
        "A team of staff in an office meeting.", "staff team office colleagues", "UsersRound", "Building2"),
    "pep-2019-b3-unit-2-tear": (
        "A single tear rolling down a cheek.", "tear crying droplet eye", "Droplets", "HeartPulse"),
    "pep-2019-b3-unit-2-tend": (
        "A nurse tending to a patient in bed.", "tend care nurse patient", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-b3-unit-2-tend-to-to-sth": (
        "A recurring habit shown as a person repeating an action.", "tend habit usually recurring", "CircleDashed", "Timer"),
    "pep-2019-b3-unit-2-tension": (
        "Two people facing off with visible tension.", "tension strained conflict atmosphere", "TriangleAlert", "UsersRound"),
    "pep-2019-b3-unit-2-the-national-people-s-congress": (
        "The Great Hall of the People hosting a session.", "Great Hall of the People NPC", "Landmark", "Flag"),
    "pep-2019-b3-unit-2-the-ob-gyn-department": (
        "A maternity hospital ward entrance.", "obstetrics gynaecology maternity hospital", "BriefcaseMedical", "HeartPulse"),
    "pep-2019-b3-unit-2-trip-over": (
        "A person tripping over a step.", "trip over stumble step", "Footprints", "TriangleAlert"),
    "pep-2019-b3-unit-2-tuition": (
        "A classroom lecture where tuition is given.", "tuition teaching lesson class", "GraduationCap", "Presentation"),
    "pep-2019-b3-unit-2-tuition-fees": (
        "A payment receipt for tuition fees.", "tuition fees payment college", "CircleDollarSign", "CreditCard"),
    "pep-2019-b3-unit-2-union": (
        "Workers holding hands in union solidarity.", "union workers solidarity strike", "UsersRound", "Landmark"),
    "pep-2019-b3-unit-2-virtue": (
        "A laurel wreath symbolising virtue and honour.", "virtue honour laurel wreath", "Medal", "Sparkles"),
    "pep-2019-b3-unit-2-whisper": (
        "Two people whispering a secret.", "whisper secret whispering", "MessagesSquare", "Eye"),
    "pep-2019-b3-unit-2-lip": (
        "A close-up of lips.", "lips closeup", "HeartPulse", "Sparkles"),

    # ---- Unit 3 (diverse cultures / San Francisco) ----
    "pep-2019-b3-unit-3-at-first-hand": (
        "A witness seeing an event with their own eyes, at first hand.", "first hand direct witness experience", "Eye", "PersonStanding"),
    "pep-2019-b3-unit-3-accessory": (
        "Fashion accessories laid out on a table.", "accessories fashion jewellery handbag", "Sparkles", "Package"),
    "pep-2019-b3-unit-3-admit": (
        "A gate opening to admit visitors.", "admit allow enter gate entrance", "KeyRound", "Building2"),
    "pep-2019-b3-unit-3-apart-from": (
        "A group of items with one set apart from the rest.", "apart from besides separated", "CircleDotDashed", "CircleX"),
    "pep-2019-b3-unit-3-bring-about": (
        "A domino effect bringing about a chain reaction.", "bring about cause chain reaction domino", "CircleDotDashed", "Flame"),
    "pep-2019-b3-unit-5-by-accident": (
        "A dropped glass shattering by accident.", "accident accidental dropping shatter", "TriangleAlert", "Flame"),
    "pep-2019-b3-unit-3-claim": (
        "A hand staking a claim on a piece of land.", "claim stake territory assert", "Landmark", "Shield"),
    "pep-2019-b3-unit-3-climate": (
        "A landscape showing different climate zones.", "climate weather zones landscape", "Cloud", "Mountain"),
    "pep-2019-b3-unit-3-collection": (
        "A stamp collection album with colourful stamps.", "collection stamps album collect", "Package", "ScrollText"),
    "pep-2019-b3-unit-3-comic": (
        "An open comic book with colourful panels.", "comic book panels superhero", "ScrollText", "Palette"),
    "pep-2019-b3-unit-3-construction": (
        "A construction site with cranes and scaffolding.", "construction site cranes building", "Building2", "Wrench"),
    "pep-2019-b3-unit-3-contain": (
        "A glass jar containing colourful marbles.", "contain jar marbles inside", "Package", "CircleDotDashed"),
    "pep-2019-b3-unit-3-definitely": (
        "A firm handshake confirming something definitely.", "definitely certainly absolutely confirm", "CircleCheck", "Shield"),
    "pep-2019-b3-unit-3-diagram": (
        "A labelled diagram on a whiteboard.", "diagram chart labelled drawing", "Presentation", "Ruler"),
    "pep-2019-b3-unit-3-diverse": (
        "A diverse group of people of different cultures together.", "diverse different cultures people group", "UsersRound", "Globe2"),
    "pep-2019-b3-unit-3-diversity": (
        "A mosaic of diverse people and cultures.", "diversity variety cultures mosaic", "UsersRound", "Palette"),
    "pep-2019-b3-unit-3-downtown": (
        "A busy downtown skyline with skyscrapers.", "downtown city skyscrapers centre", "Building2", "MapPin"),
    "pep-2019-b3-unit-3-earn": (
        "A person earning coins for their work.", "earn salary income work money", "CircleDollarSign", "Medal"),
    "pep-2019-b3-unit-3-earn-a-living": (
        "A street vendor working to earn a living.", "earn a living work street vendor", "CircleDollarSign", "PersonStanding"),
    "pep-2019-b3-unit-3-escape": (
        "A person escaping through an open window.", "escape flee freedom window", "Footprints", "Shield"),
    "pep-2019-b3-unit-3-ethnic": (
        "People wearing traditional ethnic clothing.", "ethnic traditional culture clothing", "UsersRound", "Palette"),
    "pep-2019-b3-unit-3-financial": (
        "A rising financial chart in a business office.", "financial finance money chart", "TrendingUp", "CircleDollarSign"),
    "pep-2019-b3-unit-3-fold": (
        "Hands folding a piece of paper in half.", "fold paper crease bending", "PenTool", "ScrollText"),
    "pep-2019-b3-unit-3-fortune": (
        "A four leaf clover symbolising good fortune.", "fortune luck clover good", "Sparkles", "Leaf"),
    "pep-2019-b3-unit-3-fortune-cookie": (
        "A fortune cookie with a paper slip inside.", "fortune cookie Chinese restaurant", "Flame", "ScrollText"),
    "pep-2019-b3-unit-3-graffiti": (
        "Colourful graffiti art on a brick wall.", "graffiti street art wall", "Palette", "Building2"),
    "pep-2019-b3-unit-3-gumbo": (
        "A warm bowl of gumbo soup with okra.", "gumbo soup Louisiana okra", "Flame", "Coffee"),
    "pep-2019-b3-unit-3-head-to": (
        "A person heading toward a distant city.", "heading to going toward direction", "Footprints", "MapPin"),
    "pep-2019-b3-unit-3-herbal": (
        "Dried herbal tea leaves in a bowl.", "herbal herbs tea dried leaves", "Leaf", "Coffee"),
    "pep-2019-b3-unit-3-historical": (
        "An old historical building from the past.", "historical heritage old building", "Landmark", "ScrollText"),
    "pep-2019-b3-unit-3-immigrant": (
        "An immigrant arriving with luggage at a new land.", "immigrant arriving luggage new country", "UsersRound", "Footprints"),
    "pep-2019-b3-unit-3-item": (
        "A single item in a shopping basket.", "item product single thing", "Package", "CircleDotDashed"),
    "pep-2019-b3-unit-3-journal": (
        "An open journal with handwritten entries.", "journal diary notebook writing", "NotebookPen", "ScrollText"),
    "pep-2019-b3-unit-3-material": (
        "Rolls of fabric material in a shop.", "material fabric cloth rolls", "Package", "Palette"),
    "pep-2019-b3-unit-3-mild": (
        "A mild gentle spring day with soft light.", "mild gentle temperate weather", "Cloud", "Leaf"),
    "pep-2019-b3-unit-3-minority": (
        "A small minority group standing apart from the majority.", "minority few small group", "UsersRound", "CircleDotDashed"),
    "pep-2019-b3-unit-3-mission": (
        "A mission control room monitoring a launch.", "mission space control room", "Landmark", "Smartphone"),
    "pep-2019-b3-unit-3-napa-valley": (
        "Vineyards of Napa Valley in golden light.", "Napa Valley vineyards wine", "Leaf", "Mountain"),
    "pep-2019-b3-unit-3-neat": (
        "A neat tidy desk with organised papers.", "neat tidy organised desk", "ScrollText", "Ruler"),
    "pep-2019-b3-unit-3-occur": (
        "A lightning strike occurring in a storm.", "occur happen strike lightning", "CloudLightning", "TriangleAlert"),
    "pep-2019-b3-unit-3-percentage": (
        "A percentage shown on a large chart.", "percentage percent chart statistics", "Presentation", "CircleDotDashed"),
    "pep-2019-b3-unit-3-poetry": (
        "A poetry book with elegant verse.", "poetry poems verse book", "ScrollText", "PenLine"),
    "pep-2019-b3-unit-3-poison": (
        "A bottle labelled with a poison skull symbol.", "poison toxic danger skull", "TriangleAlert", "Flame"),
    "pep-2019-b3-unit-3-poisonous": (
        "A poisonous mushroom with warning colours.", "poisonous toxic mushroom warning", "TriangleAlert", "Flame"),
    "pep-2019-b3-unit-3-seek": (
        "A person searching for something with a lantern.", "seek search look find lantern", "Search", "Lightbulb"),
    "pep-2019-b3-unit-3-seek-one-s-fortune": (
        "A person setting out on a journey to seek fortune.", "seek fortune journey adventure", "Footprints", "Map"),
    "pep-2019-b3-unit-3-select": (
        "A hand selecting one item from many options.", "select choose pick one", "CircleDotDashed", "Search"),
    "pep-2019-b3-unit-3-series": (
        "A series of books lined up in sequence.", "series sequence set books", "ScrollText", "CircleDashed"),
    "pep-2019-b3-unit-3-series-of": (
        "A chain of connected events in a series.", "series of sequence chain events", "CircleDashed", "Footprints"),
    "pep-2019-b3-unit-3-settle": (
        "A family settling into a new home.", "settle move in new home", "House", "UsersRound"),
    "pep-2019-b3-unit-3-spicy": (
        "A bowl of spicy red chilli food.", "spicy chilli hot food", "Flame", "Coffee"),
    "pep-2019-b3-unit-3-suit": (
        "A well-tailored business suit on a rack.", "suit jacket formal business", "Package", "PersonStanding"),
    "pep-2019-b3-unit-3-super": (
        "A superhero soaring through the sky.", "super great amazing hero", "Sparkles", "PersonStanding"),
    "pep-2019-b3-unit-3-tai-chi": (
        "People practising tai chi in a park at dawn.", "tai chi morning park exercise", "PersonStanding", "Leaf"),
    "pep-2019-b3-unit-3-to-name-but-a-few": (
        "A list with a few items and a 'and more' tail.", "examples list and more few", "ScrollText", "CircleDotDashed"),

    # ---- Unit 4 (space exploration) ----
    "pep-2019-b3-unit-4-agency": (
        "A government agency building with a flag.", "agency government office institution", "Landmark", "Building2"),
    "pep-2019-b3-unit-4-analysis": (
        "A scientist analysing data on a screen.", "analysis data examining science", "Search", "Presentation"),
    "pep-2019-b3-unit-4-argue": (
        "Two people arguing with animated gestures.", "argue argument dispute debate", "MessagesSquare", "TriangleAlert"),
    "pep-2019-b3-unit-4-argument": (
        "Two people in a heated argument.", "argument quarrel debate heated", "TriangleAlert", "MessagesSquare"),
    "pep-2019-b3-unit-4-as-a-result": (
        "An arrow showing the outcome as a result of an event.", "as a result consequence outcome", "CircleDotDashed", "Lightbulb"),
    "pep-2019-b3-unit-4-attach": (
        "A paperclip attaching papers together.", "attach paperclip join papers", "CircleDotDashed", "ScrollText"),
    "pep-2019-b3-unit-4-beyond": (
        "A horizon reaching beyond into the distance.", "beyond further distance horizon", "Mountain", "Map"),
    "pep-2019-b3-unit-4-carry-on": (
        "A hiker continuing to carry on along the trail.", "carry on continue keep going", "Footprints", "Mountain"),
    "pep-2019-b3-unit-4-current": (
        "An electric current flowing through wires.", "current electricity flow wires", "Flame", "Smartphone"),
    "pep-2019-b3-unit-4-data": (
        "A screen filled with data charts and numbers.", "data information charts numbers", "Presentation", "Smartphone"),
    "pep-2019-b3-unit-4-desire": (
        "A person reaching toward a glowing goal with desire.", "desire longing reach dream", "HeartPulse", "Sparkles"),
    "pep-2019-b3-unit-4-determine": (
        "A detective examining clues to determine a fact.", "determine find out investigate clues", "Search", "Brain"),
    "pep-2019-b3-unit-4-determined": (
        "A climber with a determined expression reaching the top.", "determined resolute climber summit", "Flame", "Mountain"),
    "pep-2019-b3-unit-4-disappointed": (
        "A disappointed person with downcast eyes.", "disappointed let down sad", "HeartPulse", "TriangleAlert"),
    "pep-2019-b3-unit-4-dock": (
        "A spacecraft docking with a space station.", "spacecraft docking station", "CircleDotDashed", "Rocket"),
    "pep-2019-b3-unit-4-facility": (
        "A modern science facility building.", "facility building research centre", "Building2", "Landmark"),
    "pep-2019-b3-unit-4-fatal": (
        "A warning sign marking a fatal hazard.", "fatal deadly dangerous warning", "TriangleAlert", "Shield"),
    "pep-2019-b3-unit-4-figure-out": (
        "A person solving a puzzle to figure it out.", "figure out solve puzzle understand", "Brain", "Search"),
    "pep-2019-b3-unit-4-float": (
        "An astronaut floating in zero gravity.", "floating zero gravity astronaut", "Sparkles", "PersonStanding"),
    "pep-2019-b3-unit-4-foam": (
        "White foam forming on a surface.", "foam bubbles froth", "Droplets", "Sparkles"),
    "pep-2019-b3-unit-4-frontier": (
        "The frontier between space and the atmosphere.", "frontier boundary space edge", "Mountain", "Globe2"),
    "pep-2019-b3-unit-4-giant": (
        "A giant rocket towering over a launch pad.", "giant huge enormous rocket", "Building2", "Rocket"),
    "pep-2019-b3-unit-4-globe": (
        "The globe showing planet Earth from space.", "globe Earth planet world", "Globe2", "Sparkles"),
    "pep-2019-b3-unit-4-gravity": (
        "An apple falling to the ground by gravity.", "gravity falling apple Newton", "CircleDotDashed", "Mountain"),
    "pep-2019-b3-unit-4-high-end": (
        "A luxury high-end product with elegant design.", "high end luxury premium product", "Trophy", "Sparkles"),
    "pep-2019-b3-unit-4-in-closing": (
        "A speaker making final remarks in closing.", "in closing finally conclusion speech", "Mic", "CircleDotDashed"),
    "pep-2019-b3-unit-4-in-the-hope-of-doing-sth": (
        "A person looking hopefully at a bright horizon.", "hope hopeful bright future", "Sparkles", "Lightbulb"),
    "pep-2019-b3-unit-4-independent": (
        "A bird taking its first independent flight.", "independent self reliant alone flight", "PersonStanding", "Footprints"),
    "pep-2019-b3-unit-4-independently": (
        "A student studying independently at a desk.", "independently alone self study", "PersonStanding", "NotebookPen"),
    "pep-2019-b3-unit-4-intelligent": (
        "A brain glowing with intelligent thought.", "intelligent smart bright brain", "Brain", "Lightbulb"),
    "pep-2019-b3-unit-4-jade": (
        "A polished piece of green jade.", "jade green stone polished", "Sparkles", "Package"),
    "pep-2019-b3-unit-4-jupiter": (
        "The planet Jupiter with its bands and Great Red Spot.", "Jupiter planet gas giant", "Globe2", "Sparkles"),
    "pep-2019-b3-unit-4-keen": (
        "A person leaning in keenly, eager to participate.", "keen eager enthusiastic interest", "Eye", "Lightbulb"),
    "pep-2019-b3-unit-4-lack": (
        "An empty container showing a lack of water.", "lack shortage empty water", "CircleX", "TriangleAlert"),
    "pep-2019-b3-unit-4-launch": (
        "A rocket launching into the sky with flames.", "launch rocket liftoff flames", "Rocket", "Flame"),
    "pep-2019-b3-unit-4-leap": (
        "A person leaping across a gap.", "leap jump spring across", "Footprints", "PersonStanding"),
    "pep-2019-b3-unit-4-limited": (
        "A limited supply of items nearly gone.", "limited restricted few supply", "CircleDotDashed", "TriangleAlert"),
    "pep-2019-b3-unit-4-mankind": (
        "A hand reaching up, representing all mankind.", "mankind humanity people world", "Globe2", "UsersRound"),
    "pep-2019-b3-unit-4-mars": (
        "The red planet Mars in space.", "Mars planet red", "Globe2", "Sparkles"),
    "pep-2019-b3-unit-4-mental": (
        "A silhouette head with a glowing mind.", "mental mind thinking psychology", "Brain", "Lightbulb"),
    "pep-2019-b3-unit-4-monitor": (
        "A person monitoring screens in a control room.", "monitor screens control room watch", "Smartphone", "Eye"),
    "pep-2019-b3-unit-4-muscle": (
        "A close-up of tensed arm muscle.", "muscle bicep strength arm", "Flame", "PersonStanding"),
    "pep-2019-b3-unit-4-mystery": (
        "A foggy landscape holding a mystery.", "mystery enigmatic fog unknown", "Cloud", "Search"),
    "pep-2019-b3-unit-4-on-board": (
        "Astronauts on board a spacecraft waving.", "on board spacecraft astronauts", "Rocket", "UsersRound"),
    "pep-2019-b3-unit-4-ongoing": (
        "A construction project ongoing and in progress.", "ongoing in progress continuing", "Timer", "Building2"),
    "pep-2019-b3-unit-4-orbit": (
        "A satellite in orbit around the Earth.", "orbit satellite around Earth", "CircleDotDashed", "Globe2"),
    "pep-2019-b3-unit-4-otherwise": (
        "A fork in the road with a different path otherwise.", "otherwise different alternative choice", "Footprints", "CircleDotDashed"),
    "pep-2019-b3-unit-4-pattern": (
        "A repeating geometric pattern on fabric.", "pattern repeating design geometric", "Ruler", "Palette"),
    "pep-2019-b3-unit-4-procedure": (
        "A step-by-step procedure checklist.", "procedure steps checklist process", "ScrollText", "CircleDotDashed"),
    "pep-2019-b3-unit-4-provide-for-sb": (
        "A parent providing food for the family.", "provide for support family care", "HandHeart", "UsersRound"),
    "pep-2019-b3-unit-4-recycle": (
        "Items in a recycling bin with the recycle symbol.", "recycle recycling bin symbol", "Leaf", "Package"),
    "pep-2019-b3-unit-4-regular": (
        "A regular repeating daily routine calendar.", "regular routine recurring daily", "CalendarDays", "Timer"),
    "pep-2019-b3-unit-4-regularly": (
        "A person exercising regularly on a schedule.", "regularly routine exercise schedule", "CalendarDays", "Dumbbell"),
    "pep-2019-b3-unit-4-resource": (
        "Natural resources like water and forest.", "resources natural water forest", "Leaf", "Droplets"),
    "pep-2019-b3-unit-4-result-in": (
        "A chain reaction resulting in an outcome.", "result in lead to cause effect", "CircleDotDashed", "Flame"),
    "pep-2019-b3-unit-4-run-out": (
        "An empty fuel gauge showing supplies run out.", "run out empty depleted fuel gauge", "CircleX", "Timer"),
    "pep-2019-b3-unit-4-satellite": (
        "A satellite orbiting high above the Earth.", "satellite space orbit antenna", "Rocket", "Globe2"),
    "pep-2019-b3-unit-4-shallow": (
        "Shallow water at the edge of a lake.", "shallow water low depth lake", "Droplets", "Mountain"),
    "pep-2019-b3-unit-4-signal": (
        "A hand waving to signal across a distance.", "signal wave communicate sign", "Smartphone", "Eye"),
    "pep-2019-b3-unit-4-so-as-to-do-sth": (
        "An arrow showing purpose, acting so as to reach a goal.", "so as to purpose aim goal", "CircleDotDashed", "Lightbulb"),
    "pep-2019-b3-unit-4-solar": (
        "Solar panels collecting sunlight.", "solar panels sunlight energy", "Sun", "Flame"),
    "pep-2019-b3-unit-4-solar-system": (
        "The planets of the solar system in orbit.", "solar system planets sun orbit", "Globe2", "Sparkles"),
    "pep-2019-b3-unit-4-spacecraft": (
        "A spacecraft flying in space.", "spacecraft spaceship space", "Rocket", "Globe2"),
    "pep-2019-b3-unit-4-spacewalk": (
        "An astronaut on a spacewalk outside the station.", "spacewalk astronaut outside station", "PersonStanding", "Rocket"),
    "pep-2019-b3-unit-4-sufficient": (
        "A full pantry stocked sufficiently.", "sufficient enough adequate stocked", "CircleCheck", "Package"),
    "pep-2019-b3-unit-4-the-international-space-station": (
        "The International Space Station in orbit.", "International Space Station orbit", "Rocket", "Globe2"),
    "pep-2019-b3-unit-4-tissue": (
        "A box of tissues on a table.", "tissues tissue box paper", "Package", "Droplets"),
    "pep-2019-b3-unit-4-transmit": (
        "Radio waves transmitting a signal from a tower.", "transmit signal radio waves tower", "Smartphone", "CircleDotDashed"),
    "pep-2019-b3-unit-4-universe": (
        "The vast universe full of stars and galaxies.", "universe stars galaxies cosmos", "Sparkles", "Globe2"),
    "pep-2019-b3-unit-4-vehicle": (
        "A line of vehicles on a highway.", "vehicles cars traffic road", "Car", "Footprints"),

    # ---- Unit 5 (The Million Pound Bank Note / money & values) ----
    "pep-2019-b3-unit-5-ambassador": (
        "An ambassador greeting at an embassy.", "ambassador diplomat embassy official", "Landmark", "UsersRound"),
    "pep-2019-b3-unit-5-apologise": (
        "A person apologising with a bow and clasped hands.", "apologise apology sorry bow", "HeartPulse", "MessagesSquare"),
    "pep-2019-b3-unit-5-as-a-matter-of-fact": (
        "A hand showing a plain fact plainly.", "as a matter of fact actually truth", "CircleCheck", "Lightbulb"),
    "pep-2019-b3-unit-5-aside": (
        "An object set aside to one side.", "aside to the side set apart", "CircleDotDashed", "Package"),
    "pep-2019-b3-unit-5-basis": (
        "A foundation base forming the basis of a building.", "basis foundation base groundwork", "Building2", "Landmark"),
    "pep-2019-b3-unit-5-be-about-to-do-sth": (
        "A sprinter crouched at the start, about to run.", "about to start ready launch sprinter", "Timer", "Footprints"),
    "pep-2019-b3-unit-5-be-willing-to-do-sth": (
        "A hand raised eagerly, willing to volunteer.", "willing volunteer eager ready", "HandHeart", "UsersRound"),
    "pep-2019-b3-unit-5-beneath": (
        "A layer of earth visible beneath the surface.", "beneath underneath below under", "Mountain", "Droplets"),
    "pep-2019-b3-unit-5-bet": (
        "Two people shaking on a bet.", "bet wager gamble deal", "CircleDollarSign", "HandHeart"),
    "pep-2019-b3-unit-5-broad": (
        "A broad wide river stretching across the view.", "broad wide vast river", "Mountain", "Droplets"),
    "pep-2019-b3-unit-5-clerk": (
        "A clerk working at a bank counter.", "clerk bank office worker", "UsersRound", "Building2"),
    "pep-2019-b3-unit-5-consulate": (
        "A consulate building with a national flag.", "consulate embassy building flag", "Landmark", "Flag"),
    "pep-2019-b3-unit-5-dare": (
        "A person daring to step to the edge.", "dare bold courage risk", "Footprints", "Flame"),
    "pep-2019-b3-unit-5-downstairs": (
        "A person walking downstairs.", "downstairs steps going down", "Footprints", "Building2"),
    "pep-2019-b3-unit-5-duty": (
        "A soldier saluting on duty.", "duty responsibility on duty guard", "Shield", "Landmark"),
    "pep-2019-b3-unit-5-element": (
        "The periodic table elements.", "elements periodic table chemistry", "Presentation", "CircleDotDashed"),
    "pep-2019-b3-unit-5-eventually": (
        "A runner reaching the finish line eventually.", "eventually finally at last finish", "Timer", "Footprints"),
    "pep-2019-b3-unit-5-extent": (
        "A ruler measuring the extent of something.", "extent degree measure scale", "Ruler", "CircleDotDashed"),
    "pep-2019-b3-unit-5-external": (
        "The external view of a building from outside.", "external outside exterior building", "Building2", "Eye"),
    "pep-2019-b3-unit-5-frown": (
        "A close-up of a person frowning.", "frown scowl unhappy face", "HeartPulse", "TriangleAlert"),
    "pep-2019-b3-unit-5-hesitate": (
        "A person hesitating at an open door.", "hesitate pause uncertain door", "Footprints", "CircleDotDashed"),
    "pep-2019-b3-unit-5-hug": (
        "Two people sharing a warm hug.", "hug embrace warmth friends", "HandHeart", "UsersRound"),
    "pep-2019-b3-unit-5-ignore": (
        "A person ignoring a ringing phone.", "ignore disregard not paying attention", "TriangleAlert", "Smartphone"),
    "pep-2019-b3-unit-5-in-a-manner": (
        "A person behaving in a polite manner.", "manner way behaviour polite", "PersonStanding", "HeartPulse"),
    "pep-2019-b3-unit-5-in-case": (
        "An umbrella carried in case of rain.", "in case precaution umbrella rain", "Cloud", "TriangleAlert"),
    "pep-2019-b3-unit-5-in-return": (
        "Two hands exchanging a gift in return.", "in return exchange reciprocate gift", "HandHeart", "CircleDashed"),
    "pep-2019-b3-unit-5-in-that-case": (
        "A person nodding, agreeing to act in that case.", "in that case if so then", "CircleCheck", "Lightbulb"),
    "pep-2019-b3-unit-5-indeed": (
        "A strong firm nod confirming something indeed.", "indeed truly certainly confirm", "CircleCheck", "Shield"),
    "pep-2019-b3-unit-5-indicate": (
        "An arrow pointing to indicate a direction.", "indicate point show direction arrow", "MapPin", "Eye"),
    "pep-2019-b3-unit-5-intention": (
        "A person writing down their intentions and plans.", "intention plan goal intent", "NotebookPen", "Lightbulb"),
    "pep-2019-b3-unit-5-judge": (
        "A judge in a courtroom with a gavel.", "judge courtroom gavel law", "Landmark", "Shield"),
    "pep-2019-b3-unit-5-loan": (
        "A contract and money for a bank loan.", "loan bank money contract", "CircleDollarSign", "ScrollText"),
    "pep-2019-b3-unit-5-maintain": (
        "A mechanic maintaining a machine.", "maintain upkeep repair service", "Wrench", "Flame"),
    "pep-2019-b3-unit-5-make-a-bet": (
        "Two friends making a bet with a handshake.", "make a bet wager handshake", "CircleDollarSign", "HandHeart"),
    "pep-2019-b3-unit-5-manner": (
        "A person showing polite manners at a table.", "manner polite etiquette table", "PersonStanding", "HeartPulse"),
    "pep-2019-b3-unit-5-mining": (
        "A mining site with an excavator.", "mining site excavator industry", "Building2", "Wrench"),
    "pep-2019-b3-unit-5-musical": (
        "A stage show of a musical with performers.", "musical theatre show stage", "Music", "Mic"),
    "pep-2019-b3-unit-5-narration": (
        "A narrator telling a story by a fire.", "narration storytelling narrator voice", "Mic", "ScrollText"),
    "pep-2019-b3-unit-5-narrator": (
        "A narrator speaking into a microphone.", "narrator voice storytelling microphone", "Mic", "ScrollText"),
    "pep-2019-b3-unit-5-normal": (
        "An everyday normal street scene.", "normal ordinary everyday regular", "Building2", "PersonStanding"),
    "pep-2019-b3-unit-5-nowhere": (
        "A lonely road leading nowhere in the desert.", "nowhere empty desert road", "Map", "CircleX"),
    "pep-2019-b3-unit-5-obligation": (
        "A checklist of obligations and duties.", "obligation duty responsibility must", "Shield", "ScrollText"),
    "pep-2019-b3-unit-5-odd": (
        "A strangely odd-shaped object standing out.", "odd strange unusual weird", "Sparkles", "TriangleAlert"),
    "pep-2019-b3-unit-5-on-duty": (
        "A guard standing on duty at a gate.", "on duty guard shift work", "Shield", "Landmark"),
    "pep-2019-b3-unit-5-on-the-basis-of": (
        "Decisions made on the basis of data on a chart.", "on the basis of based on foundation", "Presentation", "CircleDotDashed"),
    "pep-2019-b3-unit-5-option": (
        "Several options laid out on a table to choose.", "options choices alternatives selection", "CircleDotDashed", "Search"),
    "pep-2019-b3-unit-5-ought-to": (
        "A sign advising what one ought to do.", "ought to should advice duty", "CircleCheck", "Lightbulb"),
    "pep-2019-b3-unit-5-patience": (
        "A fisherman waiting patiently at the river.", "patience waiting calm fisherman", "Timer", "Droplets"),
    "pep-2019-b3-unit-5-permission": (
        "A permit ticket granting permission.", "permission permit allowed pass", "CircleCheck", "KeyRound"),
    "pep-2019-b3-unit-5-permit": (
        "A hand stamping a permit to allow entry.", "permit allow stamp approval", "CircleCheck", "KeyRound"),
    "pep-2019-b3-unit-5-plastic": (
        "Colourful plastic objects and containers.", "plastic material containers colourful", "Package", "Palette"),
    "pep-2019-b3-unit-5-plot": (
        "A storyboard showing the plot of a story.", "plot story storyline storyboard", "ScrollText", "Sparkles"),
    "pep-2019-b3-unit-5-postpone": (
        "A calendar date crossed out and postponed.", "postpone delay calendar reschedule", "CalendarDays", "Timer"),
    "pep-2019-b3-unit-5-pursue": (
        "A runner pursuing a goal toward the horizon.", "pursue chase goal strive", "Footprints", "Lightbulb"),
    "pep-2019-b3-unit-5-sail": (
        "A sailboat sailing across the sea.", "sail sailing boat sea", "LifeBuoy", "Droplets"),
    "pep-2019-b3-unit-5-saying": (
        "A framed quote of a famous saying.", "saying proverb quote framed", "ScrollText", "Sparkles"),
    "pep-2019-b3-unit-5-scene": (
        "A theatre scene with actors on stage.", "scene theatre stage act", "Mic", "UsersRound"),
    "pep-2019-b3-unit-5-sequence": (
        "A numbered sequence of steps in order.", "sequence order steps numbered", "Ruler", "CircleDashed"),
    "pep-2019-b3-unit-5-servant": (
        "A servant in a grand household hallway.", "servant staff household butler", "UsersRound", "Landmark"),
    "pep-2019-b3-unit-5-sort": (
        "Different items sorted into categories.", "sort categories group organise", "Package", "Ruler"),
    "pep-2019-b3-unit-5-spot": (
        "A person spotting a rare bird through binoculars.", "spot notice see binoculars bird", "Eye", "Binoculars"),
    "pep-2019-b3-unit-5-tailor": (
        "A tailor measuring a suit with a tape measure.", "tailor measuring suit tape", "Ruler", "PersonStanding"),
    "pep-2019-b3-unit-5-take-out-a-loan": (
        "A hand signing a loan agreement.", "take out loan sign agreement money", "CircleDollarSign", "PenLine"),
    "pep-2019-b3-unit-5-the-upper-class": (
        "An elegant upper class drawing room with chandeliers.", "upper class elegant society drawing room", "Landmark", "Sparkles"),
    "pep-2019-b3-unit-5-to-extent": (
        "A measuring scale showing a degree or extent.", "to an extent degree measure scale", "Ruler", "CircleDotDashed"),
    "pep-2019-b3-unit-5-to-be-honest": (
        "A person speaking honestly with an open hand.", "to be honest truthfully sincere open", "HeartPulse", "MessagesSquare"),
    "pep-2019-b3-unit-5-upper": (
        "The upper floors of a tall building.", "upper top high floors building", "Building2", "Mountain"),
    "pep-2019-b3-unit-5-upper-class": (
        "A couple dressed in upper class formal attire.", "upper class elegant formal attire", "UsersRound", "Sparkles"),
    "pep-2019-b3-unit-5-willing": (
        "A person eagerly volunteering, willing to help.", "willing eager ready volunteer", "HandHeart", "UsersRound"),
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
