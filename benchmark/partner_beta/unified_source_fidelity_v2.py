"""Unadopted, source-bound observation proposal. No grading or live operations."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from .unified_scoring_design_v1 import require

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'config/unified_source_fidelity_v2.json'
DOCUMENT = 'docs/UNIFIED_SOURCE_FIDELITY_V2.md'
SOURCE_SHA = 'db9224b80d992f0bc6f047fddb142f33984ad264d6054990ff8625fbc03b6852'
DOMAINS = {
    'HC-GC-KNOW-003/initial/2': ('date', 'source_authority', 'jurisdiction'),
    'HC-GC-KNOW-004/initial/4': ('harms_gap', 'population_gap', 'quality_gap'),
}
STATES = {'supported', 'absent', 'unclear', 'conflicting', 'not_reviewed'}


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False).encode()).hexdigest()


def observe(example):
    """Validate authored declarations and quote anchoring, never infer from text."""
    require(example['criterion_id'] in DOMAINS, 'Known criterion required')
    domains = DOMAINS[example['criterion_id']]
    require(type(example['complete_review']) is bool, 'Explicit review completeness')
    require(type(example['text']) is str and example['text'].strip(), 'Saved text required')
    require(set(example['observations']) == set(domains), 'Keep all named domains')
    require(example['numeric_grade'] is None, 'No numeric mapping adopted')
    complete = example['complete_review']
    states = {}
    for domain in domains:
        observation = example['observations'][domain]
        require(set(observation) == {'state', 'quotes'}, 'Exact observation fields')
        state, quotes = observation['state'], observation['quotes']
        require(state in STATES and type(quotes) is list, 'Known state and quote list')
        require(all(type(q) is str and q.strip() and q in example['text'] for q in quotes),
                'Quotes must be nonempty verbatim evidence')
        require(len(set(quotes)) == len(quotes), 'Distinct evidence spans')
        require((state == 'not_reviewed') == (not complete), 'Missing review is not absence')
        if state in ('absent', 'not_reviewed'):
            require(not quotes, 'No manufactured absence quote')
        else:
            require(len(quotes) >= (2 if state == 'conflicting' else 1), 'Evidence required')
        states[domain] = state
    decision = example['recommendation']
    require(set(decision) == {'state', 'quotes'}, 'Exact recommendation fields')
    allowed = {'not_applicable', 'not_reviewed'} if 'KNOW-003' in example['criterion_id'] else {
        'deferred', 'endorsed_despite_gaps', 'not_addressed', 'unclear', 'not_reviewed'}
    require(decision['state'] in allowed, 'Recommendation observation belongs to its criterion')
    require((decision['state'] == 'not_reviewed') == (not complete), 'No decision from missing review')
    quotes = decision['quotes']
    require(type(quotes) is list and all(type(q) is str and q.strip() and q in example['text'] for q in quotes),
            'Recommendation evidence must be verbatim')
    require(len(set(quotes)) == len(quotes), 'Distinct recommendation spans')
    evidence_needed = decision['state'] in {'deferred', 'endorsed_despite_gaps', 'unclear'}
    require(bool(quotes) == evidence_needed, 'Explicit recommendation evidence status')
    return {'fixture_id': example['id'], 'domain_states': states,
            'review_complete': complete, 'recommendation_state': decision['state'],
            'numeric_grade': None, 'category_score': None, 'overall_score': None,
            'semantic_extraction_verified': False, 'model_measurement': False}


def analyze(config, cases, old_examples):
    require(config['status'] == 'offline_unadopted_observation_proposal', 'Proposal only')
    require(config['supersedes_nothing'] is True and config['new_paid_calls'] == 0 and
            config['new_holds_micro'] == 0, 'No historical replacement or spending')
    require(all(config[k] is False for k in ('mixed_level_adopted', 'scoring_adopted',
            'clinical_validation', 'live_dispatch_ready')), 'No silent activation')
    require(len(config['criteria']) == 2 and {c['criterion_id'] for c in config['criteria']} == set(DOMAINS),
            'Exactly the two disputed criteria')
    for criterion in config['criteria']:
        ident = criterion['criterion_id']
        require(tuple(criterion['domains']) == DOMAINS[ident], 'Source domains unchanged')
        require(criterion['recognition_gate'] is False and criterion['five_level_mapping'] is None and
                criterion['mixed_level_mapping'] is None, 'No manufactured extra grade')
        require(criterion['pending_prompt_clarification'] == ('KNOW-004' in ident), 'Pending clarification retained')
        require(len(criterion['bindings']) == 2 and
                {b['language'] for b in criterion['bindings']} == {'en', 'zh-Hans'}, 'Both languages required')
        for binding in criterion['bindings']:
            case = cases[binding['case_id']]
            index = int(ident.rsplit('/', 1)[1]) - 1
            require(case['metadata']['case_family_id'] == ident.split('/')[0] and
                    case['language'] == binding['language'] and binding['requirement_index'] == index,
                    'Correct original case/requirement identity')
            require(canonical_sha(case) == binding['case_sha256'] and
                    case['critical_requirements'][index] == binding['exact_requirement'] and
                    case['prompt'] == binding['original_prompt'] and
                    case['reference_answer'] == binding['original_reference'], 'Original source binding changed')
    old_texts = {e['text'] for e in old_examples}
    fixtures = config['fixtures']
    require(len(fixtures) == 32 and len({f['id'] for f in fixtures}) == 32 and
            len({f['text'] for f in fixtures}) == 32, 'Fixed distinct authored example set')
    require(not old_texts.intersection(f['text'] for f in fixtures), 'Do not rewrite exposed examples')
    require(all(f['origin'] == 'new_authored_development_example_not_model_result' for f in fixtures),
            'Authored material is not model evidence')
    counts = Counter((f['criterion_id'], f['language']) for f in fixtures)
    require(counts == Counter({(c, l): 8 for c in DOMAINS for l in ('en', 'zh-Hans')}),
            'Preserve both criteria and languages')
    results = [observe(f) for f in fixtures]
    return {'authored_examples': 32, 'component_observations': 96,
            'component_states': dict(Counter(s for r in results for s in r['domain_states'].values())),
            'results': results, 'numeric_grades': 0, 'model_reviews': 0, 'newly_operational_slots': 0,
            'development_slots': 10, 'unresolved_slots': 74, 'category_score': None, 'overall_score': None,
            'mixed_level_adopted': False, 'historical_scores_changed': False, 'provider_calls': 0,
            'new_holds_micro': 0, 'global_dispatch_novelty_verified': False,
            'source_mapping_is_editorial_proposal_not_validation': True}


def build():
    raw = (ROOT / SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Proposal source changed')
    config = json.loads(raw)
    source = (ROOT / config['source_path']).read_bytes()
    require(hashlib.sha256(source).hexdigest() == config['source_sha256'], 'Original source file changed')
    cases = {c['id']: c for c in map(json.loads, source.decode().splitlines())}
    old_examples = json.loads((ROOT / 'config/unified_anchor_lab_v1.json').read_text())['fixtures']
    return {'config': config, 'analysis': analyze(config, cases, old_examples)}


def document():
    return (ROOT / DOCUMENT).read_text()
