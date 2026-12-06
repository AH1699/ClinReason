"""Fixed bilingual boundary observations and prospective-only development decisions."""
from . import bridge as b


def analyze(closeout):
    b.require(closeout['planned_requests'] == 4 and not closeout['historical_scores_changed'], 'Fixed scope')
    material = b.material()
    records = [r for g in closeout['groups'] for r in g['records']]
    b.require(len({(r['criterion_id'], r['judge']) for r in records}) == len(records), 'Duplicate review')
    examples, critiques, comparisons, decisions = [], [], [], []
    case_topics = ('source_fidelity', 'language_en', 'language_zh', 'bilingual_equivalence')
    for case in material['cases']:
        relevant = [r for r in records if r['criterion_id'] == case['id']]
        for judge in ('google', 'minimax'):
            record = next((r for r in relevant if r['judge'] == judge), None)
            observed = {record['host_map'][k]['id']: v for k, v in record['review']['examples'].items()} if record else {}
            for topic in b.TOPICS:
                value = record['review']['critique'][topic] if record else None
                critiques.append({'case': case['id'], 'judge': judge, 'topic': topic,
                    'status': value['status'] if value else 'missing_review', 'rationale': value['rationale'] if value else None})
            for ex in [e for e in material['examples'] if e['case'] == case['id']]:
                row = observed.get(ex['id']); level = row['level'] if row else None
                examples.append({'case': case['id'], 'judge': judge, 'example': ex['id'], 'kind': ex['kind'],
                    'language': ex['language'], 'level': level,
                    'state': 'missing_review' if row is None else 'reviewed_null' if level is None else 'numeric',
                    'rationale': row['rationale'] if row else None,
                    'author_hypothesis': ex['author_hypothesis'], 'not_gold': True})
            for pair in [p for p in material['comparisons'] if p['case'] == case['id']]:
                left, right = observed.get(pair['lower']), observed.get(pair['higher'])
                complete = left is not None and right is not None and left['level'] is not None and right['level'] is not None
                ok = (left['level'] < right['level'] if pair['relation'] == '<' else left['level'] == right['level']) if complete else False
                comparisons.append({'judge': judge, **pair, 'state': 'supported' if ok else 'not_supported' if complete else 'missing_or_null'})
        case_ok = len(relevant) == 2 and all(r['review']['case_verdict'] == 'usable_as_draft' and
            all(r['review']['critique'][k]['status'] == 'acceptable' for k in case_topics) for r in relevant)
        stance_ok = all(x['state'] != 'missing_review' and x['level'] == x['author_hypothesis']
            for x in examples if x['case'] == case['id'] and x['kind'] in ('zero', 'contradictory'))
        ordinal_ok = (case_ok and stance_ok and all(r['review']['ordinal_verdict'] == 'usable_as_draft' and
            all(r['review']['critique'][k]['status'] == 'acceptable' for k in b.TOPICS) for r in relevant) and
            all(x['state'] == 'supported' for x in comparisons if x['case'] == case['id']))
        decisions.append({'case': case['id'], 'group': case['group'], 'accepted_reviews': len(relevant), 'planned_reviews': 2,
            'case_eligible_for_separate_exploration': case_ok,
            'initial_criterion_mode': 'five_level_development' if ordinal_ok else 'observation_only',
            'operational_adoption': False, 'category_score': None,
            'scope': 'Only the new integrated criterion; no replacement of earlier separate requirements or scores.'})
    b.require(len(examples) == 84 and len(critiques) == 36 and len(comparisons) == 84, 'Fixed denominators')
    return {'version': 'category-boundary-v1-analysis', 'closed_result_sha256': b.sha(closeout),
        'examples': examples, 'critiques': critiques, 'comparisons': comparisons,
        'summary': {s: sum(x['state'] == s for x in examples) for s in ('numeric', 'reviewed_null', 'missing_review')},
        'planned_example_judgments': 84, 'planned_critiques': 36, 'prospective_decisions': decisions,
        'clinical_validation': False, 'historical_scores_changed': False, 'overall_score': None, 'category_scores': None,
        'no_automatic_successor': True}
