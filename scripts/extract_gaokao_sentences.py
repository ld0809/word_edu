#!/usr/bin/env python3
"""Extract example sentences from Gaokao English exam data (RainPPR/gaokao-dataset).

Adapts the primary-school extraction logic to the Gaokao JSONL format:
- 阅读理解: split question field into passage vs questions, sentence-split passage
- 选择题: fill single-blank MCQs with the correct option text
- 完形填空: sentence-split, filter sentences with numeric blanks
- 填空题: same as 选择题

Text cleanup: Gaokao text has many double-spaces (PDF artefact) → normalize to single.
Word-form matching: regular_forms + IRREGULAR_FORMS (same as primary).
"""
import json, os, re, glob, collections

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'high-school-enrichment')
RAW_DIR = os.path.join(DATA_DIR, 'gaokao-raw')
LEMMAS_FILE = os.path.join(DATA_DIR, 'word-lemmas.txt')
OUTPUT_FILE = os.path.join(DATA_DIR, 'gaokao-exam-sentences.json')

PER_LEMMA_LIMIT = 3

# ---- irregular forms ----
IRREGULAR_FORMS = {
    'be': ['am','is','are','was','were','been','being'],
    'have': ['has','had'],
    'do': ['does','did','done'],
    'go': ['went','gone'],
    'make': ['made'],
    'take': ['took','taken'],
    'come': ['came'],
    'see': ['saw','seen'],
    'give': ['gave','given'],
    'find': ['found'],
    'get': ['got','gotten'],
    'become': ['became'],
    'begin': ['began','begun'],
    'drink': ['drank','drunk'],
    'drive': ['drove','driven'],
    'eat': ['ate','eaten'],
    'fall': ['fell','fallen'],
    'feel': ['felt'],
    'fly': ['flew','flown'],
    'forget': ['forgot','forgotten'],
    'freeze': ['froze','frozen'],
    'grow': ['grew','grown'],
    'know': ['knew','known'],
    'lay': ['laid'],
    'lead': ['led'],
    'leave': ['left'],
    'lie': ['lay','lain'],
    'lose': ['lost'],
    'ride': ['rode','ridden'],
    'ring': ['rang','rung'],
    'rise': ['rose','risen'],
    'run': ['ran'],
    'say': ['said'],
    'sing': ['sang','sung'],
    'sit': ['sat'],
    'speak': ['spoke','spoken'],
    'spend': ['spent'],
    'stand': ['stood'],
    'steal': ['stole','stolen'],
    'swim': ['swam','swum'],
    'teach': ['taught'],
    'tear': ['tore','torn'],
    'tell': ['told'],
    'think': ['thought'],
    'throw': ['threw','thrown'],
    'wake': ['woke','woken'],
    'wear': ['wore','worn'],
    'win': ['won'],
    'write': ['wrote','written'],
    'bear': ['bore','borne'],
    'choose': ['chose','chosen'],
    'deal': ['dealt'],
    'feed': ['fed'],
    'fight': ['fought'],
    'hold': ['held'],
    'hurt': ['hurt'],
    'keep': ['kept'],
    'lay': ['laid'],
    'lend': ['lent'],
    'mean': ['meant'],
    'meet': ['met'],
    'pay': ['paid'],
    'sell': ['sold'],
    'send': ['sent'],
    'shoot': ['shot'],
    'shut': ['shut'],
    'strike': ['struck','stricken'],
    'understand': ['understood'],
    'withdraw': ['withdrew','withdrawn'],
    'arise': ['arose','arisen'],
    'bear': ['bore','born'],
    'bid': ['bade','bidden'],
    'bind': ['bound'],
    'burst': ['burst'],
    'cast': ['cast'],
    'creep': ['crept'],
    'dig': ['dug'],
    'flee': ['fled'],
    'fling': ['flung'],
    'grind': ['ground'],
    'hang': ['hung'],
    'kneel': ['knelt'],
    'lean': ['leant','leaned'],
    'leap': ['leapt','leaped'],
    'light': ['lit','lighted'],
    'prove': ['proved','proven'],
    'sew': ['sewed','sewn'],
    'shed': ['shed'],
    'slide': ['slid'],
    'sling': ['slung'],
    'slit': ['slit'],
    'speed': ['sped'],
    'spin': ['span','spun'],
    'spread': ['spread'],
    'sting': ['stung'],
    'string': ['strung'],
    'strive': ['strove','striven'],
    'sweep': ['swept'],
    'swing': ['swung'],
    'tread': ['trod','trodden'],
    'weave': ['wove','woven'],
    'wind': ['wound'],
    'wrinkle': ['wrinkled'],
    'flee': ['fled'],
    'shrink': ['shrank','shrunk'],
    'stink': ['stank','stunk'],
    'swell': ['swelled','swollen'],
    'melt': ['melted','molten'],
    'seethe': ['sodden'],
    'behold': ['beheld'],
    'forbid': ['forbad','forbidden'],
    'forecast': ['forecast','forecasted'],
    'foresee': ['foresaw','foreseen'],
    'foretell': ['foretold'],
    'misunderstand': ['misunderstood'],
    'outgrow': ['outgrew','outgrown'],
    'overcome': ['overcame'],
    'overdo': ['overdid','overdone'],
    'overeat': ['overate','overeaten'],
    'overfeed': ['overfed'],
    'overhang': ['overhung'],
    'overhear': ['overheard'],
    'overpay': ['overpaid'],
    'override': ['overrode','overridden'],
    'overrun': ['overran'],
    'oversee': ['oversaw','overseen'],
    'overshoot': ['overshot'],
    'oversleep': ['overslept'],
    'overtake': ['overtook','overtaken'],
    'overthrow': ['overthrew','overthrown'],
    'overwind': ['overwound'],
    'overwrite': ['overwrote','overwritten'],
    'rebuild': ['rebuilt'],
    'redo': ['redid','redone'],
    'remake': ['remade'],
    'rerun': ['reran'],
    'resell': ['resold'],
    'reset': ['reset'],
    'retake': ['retook','retaken'],
    'reteach': ['retaught'],
    'rewrite': ['rewrote','rewritten'],
    'undergo': ['underwent','undergone'],
    'underpay': ['underpaid'],
    'undersell': ['undersold'],
    'undertake': ['undertook','undertaken'],
    'withhold': ['withheld'],
    'withstand': ['withstood'],
}

def regular_forms(lemma):
    """Generate common inflected forms for a lemma."""
    forms = {lemma}
    # plurals / 3rd person singular
    if lemma.endswith('s') or lemma.endswith('x') or lemma.endswith('ch') or lemma.endswith('sh'):
        forms.add(lemma + 'es')
    elif lemma.endswith('y') and len(lemma) > 1 and lemma[-2] not in 'aeiou':
        forms.add(lemma[:-1] + 'ies')
    elif lemma.endswith('f'):
        forms.add(lemma[:-1] + 'ves')
    elif lemma.endswith('fe'):
        forms.add(lemma[:-2] + 'ves')
    else:
        forms.add(lemma + 's')
    # past tense / past participle
    if lemma.endswith('e'):
        forms.add(lemma + 'd')
        forms.add(lemma + 'd')  # past participle same as past for regular
    elif lemma.endswith('y') and len(lemma) > 1 and lemma[-2] not in 'aeiou':
        forms.add(lemma[:-1] + 'ied')
    elif lemma.endswith('c'):
        forms.add(lemma + 'ked')
    else:
        forms.add(lemma + 'ed')
        forms.add(lemma + 'ing')
    # -ing form
    if lemma.endswith('e'):
        forms.add(lemma[:-1] + 'ing')
    elif lemma.endswith('ie'):
        forms.add(lemma[:-2] + 'ying')
    else:
        forms.add(lemma + 'ing')
    # comparative / superlative for short adjectives
    if len(lemma) <= 5 and lemma.endswith(('a','e','i','o','u')) is False:
        if not lemma.endswith('e'):
            forms.add(lemma + 'er')
            forms.add(lemma + 'est')
    # adverbs
    if lemma.endswith('ic'):
        forms.add(lemma + 'ally')
    else:
        forms.add(lemma + 'ly')
    return forms

def build_form_index(lemmas):
    """Build word -> lemma mapping."""
    index = {}
    for lemma in lemmas:
        forms = set(regular_forms(lemma.lower()))
        if lemma.lower() in IRREGULAR_FORMS:
            forms.update(f.lower() for f in IRREGULAR_FORMS[lemma.lower()])
        for f in forms:
            # longest lemma wins (handle eat/ate etc.)
            if f not in index or len(lemma) > len(index[f]):
                index[f] = lemma
    return index

SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])\s+(?=[A-Z"\'])')

def is_acceptable(sentence):
    """Check if a sentence is suitable as an example."""
    words = sentence.split()
    if len(words) < 4 or len(words) > 25:
        return False
    # no blank markers
    if '<blank>' in sentence or '___' in sentence:
        return False
    # no question numbers like "56." at start
    if re.match(r'^\d+\.', sentence.strip()):
        return False
    # must be mostly ASCII letters
    letters = sum(1 for c in sentence if c.isalpha())
    if letters < len(sentence) * 0.6:
        return False
    # first char should be uppercase or quote
    stripped = sentence.strip()
    if not stripped:
        return False
    if not (stripped[0].isupper() or stripped[0] in '"\'(‘“'):
        return False
    # reject sentences with option markers like "A. ... B. ..."
    if re.search(r'\b[A-D]\.\s', sentence) and re.search(r'\b[A-D]\.\s.*\b[A-D]\.\s', sentence):
        return False
    return True

def clean_text(text):
    """Normalize double-spaces and line breaks in Gaokao text."""
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = re.sub(r' {2,}', ' ', text)
    text = re.sub(r'\n+', '\n', text)
    return text

def extract_passage_from_reading(question_text):
    """Extract the passage from a reading comprehension question.

    The question field contains passage text followed by numbered questions.
    We split at the first numbered question (e.g., '56. ...').
    """
    text = clean_text(question_text)
    # Find the first numbered question
    match = re.search(r'\n\d{1,2}\.\s', text)
    if match:
        passage = text[:match.start()]
    else:
        passage = text
    return passage

def extract_sentences_from_passage(passage):
    """Split a passage into sentences."""
    passage = passage.strip()
    if not passage:
        return []
    raw_sentences = SENTENCE_SPLIT_RE.split(passage)
    return [s.strip() for s in raw_sentences if s.strip()]

def fill_single_blank(question_text, choices_text, answer):
    """Fill in the blank in a single-blank MCQ with the correct option."""
    text = clean_text(question_text)
    # Parse choices: "A. xxx B. yyy C. zzz D. www"
    choice_map = {}
    parts = re.split(r'([A-D])\.\s', choices_text)
    for i in range(1, len(parts) - 1, 2):
        letter = parts[i]
        # text is the next part, up to the next letter marker
        val = parts[i + 1].strip()
        choice_map[letter] = val

    # Get correct answer text
    answer_clean = answer.strip('[]"\'')
    if answer_clean not in choice_map:
        return None
    correct_text = choice_map[answer_clean]

    # Replace blank (multiple spaces or underscores) with the correct text
    filled = re.sub(r' {3,}|_{2,}', ' ' + correct_text + ' ', text, count=1)
    # If no blank found, skip
    if filled == text:
        return None
    # Clean up
    filled = re.sub(r'\s+', ' ', filled).strip()
    # Remove choice options at the end
    filled = re.sub(r'\s+[A-D]\.\s.*$', '', filled)
    # Remove question number at start
    filled = re.sub(r'^\d+\.\s*', '', filled)
    return filled

def parse_mcq_question(question_text):
    """Parse a MCQ question into stem and choices."""
    text = clean_text(question_text)
    # Remove leading question number
    text = re.sub(r'^\d+\.\s*', '', text)
    # Find where choices start (A. ... B. ...)
    # Choices are usually on the last line or after the stem
    match = re.search(r'(A[\.\)．]\s.*)', text, re.DOTALL)
    if not match:
        return None, None
    stem = text[:match.start()].strip()
    choices = match.group(1).strip()
    return stem, choices

def main():
    # Load lemmas
    lemmas = [l.strip().lower() for l in open(LEMMAS_FILE) if l.strip()]
    print(f'Loaded {len(lemmas)} word lemmas')
    form_index = build_form_index(lemmas)

    # Collect all exam files
    files = glob.glob(os.path.join(RAW_DIR, '**', '*.jsonl'), recursive=True)
    print(f'Found {len(files)} exam files')

    # Per-lemma sentence collector: {lemma: [(sentence, year, question_type)]}
    lemma_sentences = collections.defaultdict(list)

    for filepath in sorted(files):
        qtype = os.path.basename(filepath).replace('.jsonl', '')
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            continue

        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue

            year = item.get('year', '?')
            question = item.get('question', '')
            answer = item.get('answer', '')
            if not question:
                continue

            sentences = []

            if qtype == '阅读理解':
                passage = extract_passage_from_reading(question)
                sentences = extract_sentences_from_passage(passage)
            elif qtype == '选择题':
                stem, choices = parse_mcq_question(question)
                if stem and choices:
                    filled = fill_single_blank(stem, choices, answer)
                    if filled:
                        sentences = [filled]
            elif qtype == '完形填空':
                # Split passage, filter sentences with numeric blanks
                text = clean_text(question)
                raw = extract_sentences_from_passage(text)
                sentences = [s for s in raw if not re.search(r'\b\d{1,2}\b\s*$', s.strip())]
            elif qtype == '填空题':
                stem, choices = parse_mcq_question(question)
                if stem and choices:
                    filled = fill_single_blank(stem, choices, answer)
                    if filled:
                        sentences = [filled]

            for sent in sentences:
                if not is_acceptable(sent):
                    continue
                # Match words to lemmas
                words = set(re.findall(r"[a-zA-Z']+", sent.lower()))
                matched = set()
                for w in words:
                    if w in form_index:
                        matched.add(form_index[w])
                for lemma in matched:
                    if len(lemma_sentences[lemma]) < PER_LEMMA_LIMIT:
                        lemma_sentences[lemma].append({
                            'sentence': sent,
                            'year': year,
                            'questionType': qtype,
                        })

    # Sort: by year ascending, then by word count ascending (shorter = simpler)
    for lemma in lemma_sentences:
        lemma_sentences[lemma].sort(key=lambda x: (int(x['year']) if x['year'].isdigit() else 9999, len(x['sentence'].split())))
        lemma_sentences[lemma] = lemma_sentences[lemma][:PER_LEMMA_LIMIT]

    # Write output
    output = dict(sorted(lemma_sentences.items()))
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=1)

    # Stats
    total_sentences = sum(len(v) for v in output.values())
    print(f'\n=== Extraction Results ===')
    print(f'Lemmas covered: {len(output)} / {len(lemmas)} ({len(output)/len(lemmas)*100:.1f}%)')
    print(f'Total sentences: {total_sentences}')
    # Year distribution
    year_dist = collections.Counter()
    for sents in output.values():
        for s in sents:
            year_dist[s['year']] += 1
    print(f'Year distribution: {dict(sorted(year_dist.items()))}')
    # Question type distribution
    qt_dist = collections.Counter()
    for sents in output.values():
        for s in sents:
            qt_dist[s['questionType']] += 1
    print(f'Question type distribution: {dict(qt_dist.most_common())}')

if __name__ == '__main__':
    main()
