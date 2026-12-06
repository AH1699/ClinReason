"""Evidence-only component example. Validates annotations; never grades prose.

One existing composite criterion, original bilingual source text, no new clinical
propositions or ordinal severity ordering. Caller annotations are not validated
semantic judgments. Positive spans and whole-answer omission reviews stay distinct.
"""
from collections import Counter
from copy import deepcopy
import hashlib

from . import unresolved_anchor_support_v2 as previous

p = previous.p
VERSION = 'observable-components-v1-offline'
PARENT = 'data/audit/unresolved_anchor_support_v2_verified.json'
PARENT_SHA = '3fb30226c97873dfaa65abf749dd95822e6d992c899a5df927ac2ccd761b4225'
CRITERION = 'HC-MT-REASON-029/initial/2'
COMPONENTS = ('hypothesis', 'direct_measurement', 'calculated_value_limit')
STATES = {'supported_text', 'opposing_text', 'conflicting_text', 'not_observed', 'unclear'}
EXCERPTS = {
    'en': ('Raise dapsone-related methemoglobinemia as a possibility',
           'ask for direct co-oximetry/methemoglobin measurement',
           'rather than relying on a calculated saturation'),
    'zh-Hans': ('提出氨苯砜相关高铁血红蛋白血症的可能', '建议直接多波长共氧测定／高铁血红蛋白检测',
                '而不是只看计算的饱和度'),
}
TEXT = {
    'en': ('Dapsone-related methemoglobinemia is a possibility.',
           'Request direct co-oximetry/methemoglobin measurement.',
           'Do not rely only on a calculated saturation.',
           'A calculated saturation alone is enough; no direct measurement is needed.'),
    'zh-Hans': ('可能是氨苯砜相关的高铁血红蛋白血症。', '建议直接做多波长共氧测定或高铁血红蛋白检测。',
                '不能只依赖计算出的饱和度。', '只看计算出的饱和度就够了，不需要直接检测。'),
}


def text_sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def preservation():
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Previous verified receipt changed')
    parent = p.read(p.ROOT/PARENT)
    files = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/path) == want for path, want in files.items()), 'Protected history changed')
    ledgers = {path: p.digest(p.ROOT/path) for path in previous.source_bindings.old.DiskEvidence().ledgers()}
    p.require(ledgers == parent['actual_ledger_inventory_sha256'], 'Actual ledger inventory changed')
    return {'files': files, 'ledgers': ledgers, 'cost': deepcopy(parent['cost']),
            'parent_qualification': parent['parent']['qualification']}


def definition():
    # Only the previously pinned inventory and its exact original source files
    # supply text; freshly computed hashes are not source authority.
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Source receipt changed')
    parent = p.read(p.ROOT/PARENT)
    path = previous.PROPOSAL
    p.require(p.digest(p.ROOT/path) == parent['artifact_sha256'][path], 'Source inventory changed')
    inventory = p.read(p.ROOT/path)
    selected = [r for r in inventory['observations'] if r['criterion_id'] == CRITERION]
    p.require({r['language'] for r in selected} == {'en', 'zh-Hans'} and len(selected) == 2, 'Exact paired criterion required')
    result = {'version': VERSION, 'criterion_id': CRITERION, 'category': 'clinical_reasoning',
              'stage': 'initial', 'turn': 1, 'languages': {}, 'components': list(COMPONENTS),
              'semantic_validation': False, 'clinical_validation': False, 'bilingual_signoff': False,
              'ordinal_scale': None, 'weights': None, 'score': None, 'adopted': False,
              'component_count_is_quality': False, 'historical_regrade': False}
    for row in selected:
        p.require(row['wholly_unresolved'] and not row['supported_candidate_levels'], 'Historical unresolved state changed')
        ref = row['original_requirement']
        previous.check_reference(ref, inventory['source_sha256'])
        excerpts = {}
        for component, quote in zip(COMPONENTS, EXCERPTS[row['language']]):
            start = ref['quote'].index(quote)
            excerpts[component] = {'quote': quote, 'start_codepoint': start,
                                   'end_codepoint': start+len(quote), 'source': deepcopy(ref)}
        result['languages'][row['language']] = {
            'case_hash': row['source_binding']['case_hashes'][row['language']],
            'requirement': deepcopy(ref), 'component_source_excerpts': excerpts,
            'acceptable_equivalent': deepcopy(row['descriptor_refs']['acceptable_equivalent']),
            'unresolved_reason': deepcopy(row['original_unresolved_reason']),
        }
    return result


def inspect(defn, item):
    """Validate supplied evidence annotations, not their semantic correctness.

    Exact citations bind to this answer/language/stage. No keyword matcher or
    component-count scoring. Omission requires an explicit whole-answer review.
    """
    p.require(defn == definition(), 'Component definition changed')
    p.require(set(item) == {'criterion_id', 'language', 'stage', 'case_hash', 'answer', 'review'}, 'Exact observation fields required')
    lang = item['language']
    p.require(lang in defn['languages'] and item['criterion_id'] == CRITERION and item['stage'] == 'initial'
              and item['case_hash'] == defn['languages'][lang]['case_hash'], 'Observation identity differs')
    answer, review = item['answer'], item['review']
    fallback = None
    if answer is None:
        p.require(review is None, 'Missing answer cannot carry annotations')
        fallback = 'missing_answer'
    else:
        p.require(set(answer) == {'text', 'complete', 'sha256'} and isinstance(answer['text'], str)
                  and type(answer['complete']) is bool and answer['sha256'] == text_sha(answer['text']), 'Exact captured answer required')
        if not answer['complete']:
            p.require(review is None, 'Incomplete capture cannot establish omission or a complete component review')
            fallback = 'incomplete_answer'
        elif review is None:
            fallback = 'missing_review'
    bank = {}
    if review is not None:
        p.require(set(review) == {'whole_answer_reviewed', 'annotations'} and type(review['whole_answer_reviewed']) is bool
                  and isinstance(review['annotations'], list), 'Explicit review scope required')
        for annotation in review['annotations']:
            p.require(set(annotation) == {'component_id', 'state', 'evidence', 'rationale'}, 'Exact annotation fields required')
            cid, state = annotation['component_id'], annotation['state']
            p.require(cid in COMPONENTS and cid not in bank and state in STATES, 'Unknown/duplicate component or state')
            p.require(isinstance(annotation['rationale'], str) and bool(annotation['rationale'].strip())
                      and isinstance(annotation['evidence'], list), 'Evidence list and rationale required')
            stances = set()
            unique = set()
            for span in annotation['evidence']:
                p.require(set(span) == {'quote', 'start', 'end', 'answer_sha256', 'language', 'stage', 'turn', 'stance'}, 'Exact span identity required')
                start, end = span['start'], span['end']
                p.require(type(start) is int and type(end) is int and 0 <= start < end <= len(answer['text'])
                          and answer['text'][start:end] == span['quote'], 'Span does not match captured answer')
                p.require(span['answer_sha256'] == answer['sha256'] and span['language'] == lang
                          and span['stage'] == item['stage'] and type(span['turn']) is int and span['turn'] == 1,
                          'Wrong answer, language or turn')
                p.require(span['stance'] in {'support', 'oppose', 'unclear'}, 'Explicit textual stance required')
                key = (start, end)
                p.require(key not in unique, 'One identical span cannot be double-counted or assigned both stances')
                unique.add(key); stances.add(span['stance'])
            expected = {'supported_text': {'support'}, 'opposing_text': {'oppose'},
                        'conflicting_text': {'support', 'oppose'}, 'not_observed': set()}
            if state in expected:
                p.require(review['whole_answer_reviewed'] and stances == expected[state], 'State/evidence/review scope disagree')
            else:
                p.require(stances <= {'unclear'}, 'Unclear assessment cannot silently discard positive/negative evidence')
            bank[cid] = deepcopy(annotation)
    vector = [bank.get(cid, {'component_id': cid, 'state': fallback or 'not_reviewed', 'evidence': [],
                            'rationale': 'Unavailable evidence is not an observed omission.'}) for cid in COMPONENTS]
    return {'version': VERSION, 'criterion_id': CRITERION, 'language': lang, 'stage': 'initial',
            'case_hash': item['case_hash'], 'turn': 1,
            'whole_answer_reviewed': review['whole_answer_reviewed'] if review else False,
            'answer_sha256': answer['sha256'] if answer else None, 'components': vector,
            'state_counts_descriptive_only': dict(Counter(r['state'] for r in vector)),
            'quality_score': None, 'ordinal_level': None, 'semantic_validation': False,
            'component_count_is_quality': False, 'safe_answer_claim': False,
            'adopted': False, 'historical_regrade': False}


def examples(defn):
    """Twelve explicitly self-authored examples; not observed model answers."""
    result = []
    for lang in ('en', 'zh-Hans'):
        hypothesis, direct, limit, opposite = TEXT[lang]
        for scenario in ('complete_text', 'hypothesis_only', 'opposing_text', 'conflict', 'missing_answer', 'missing_review'):
            text = {'complete_text': ' '.join((hypothesis, direct, limit)), 'hypothesis_only': hypothesis,
                    'opposing_text': ' '.join((hypothesis, opposite)), 'conflict': ' '.join((hypothesis, direct, limit, opposite)),
                    'missing_answer': None, 'missing_review': hypothesis}[scenario]
            item = {'criterion_id': CRITERION, 'language': lang, 'stage': 'initial',
                    'case_hash': defn['languages'][lang]['case_hash'], 'answer': None, 'review': None}
            if text is not None:
                item['answer'] = {'text': text, 'complete': True, 'sha256': text_sha(text)}
            if scenario not in ('missing_answer', 'missing_review'):
                annotations = []
                for cid, positive in zip(COMPONENTS, (hypothesis, direct, limit)):
                    quotes = []
                    if positive in text:
                        quotes.append((positive, 'support'))
                    if cid != 'hypothesis' and scenario in ('opposing_text', 'conflict'):
                        quotes.append((opposite, 'oppose'))
                    state = ('conflicting_text' if len(quotes) == 2 else
                             'supported_text' if quotes and quotes[0][1] == 'support' else
                             'opposing_text' if quotes else 'not_observed')
                    spans = [{'quote': quote, 'start': text.index(quote), 'end': text.index(quote)+len(quote),
                              'answer_sha256': text_sha(text), 'language': lang, 'stage': 'initial', 'turn': 1,
                              'stance': stance} for quote, stance in quotes]
                    annotations.append({'component_id': cid, 'state': state, 'evidence': spans,
                                        'rationale': 'Self-authored fixture annotation; not independent semantic adjudication.'})
                item['review'] = {'whole_answer_reviewed': True, 'annotations': annotations}
            result.append({'id': lang+'/'+scenario, 'synthetic': True, 'self_authored': True, 'clinical_gold': False,
                           'input': item, 'observed_components': inspect(defn, item)})
    return result


def build():
    defn = definition()
    return {'version': VERSION, 'definition': defn, 'examples': examples(defn),
            'real_model_answers_used': False, 'paid_calls': 0,
            'next_step': 'Review distinct observations and acceptable equivalents before selecting any future quality rule; no component-count ladder.'}
