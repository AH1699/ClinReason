"""Offline, additive evidence review of the closed common-category V2 study.

No scoring, provider, ledger or live-run imports. Original grades and gates are
displayed verbatim; authored findings never become operational adjudications.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path('data/reliability/common_category_v2')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_pinned(root, pins):
    out = {}
    for name, expected in pins.items():
        raw = (root / name).read_bytes()
        if sha(raw) != expected:
            raise ValueError('Saved reliability source changed: ' + name)
        out[name] = json.loads(raw) if name.endswith('.json') else raw.decode()
    return out


def identity(row):
    return (row['family'], row['language'], row.get('candidate_model', row.get('model')))


def selected_targets(analysis):
    return {identity(r) for r in analysis['development_pairs']
            if r['gap'] is not None and r['gap'] >= 2} | {
                identity(r) for r in analysis['critical_error_observations'] if r['state'] == 'present'}


def pair_observations(rows, extra):
    pairs = defaultdict(dict)
    for row in rows:
        key = identity(row) + (row[extra],)
        if row['judge'] in pairs[key]:
            raise ValueError('Duplicate judge observation')
        pairs[key][row['judge']] = row['state']
    if any(set(v) != {'google', 'minimax'} for v in pairs.values()):
        raise ValueError('Incomplete judge pair; do not infer agreement')
    return [{'family': k[0], 'language': k[1], 'model': k[2], extra: k[3],
             'google': v['google'], 'minimax': v['minimax'],
             'agree': v['google'] == v['minimax']} for k, v in sorted(pairs.items())]


def quote_spans(text, quotes):
    spans = []
    for quote in quotes:
        if not quote or text.count(quote) != 1:
            raise ValueError('Evidence quote must occur exactly once in the full answer')
        start = text.index(quote)
        spans.append({'start': start, 'end': start + len(quote), 'text': quote,
                      'offset_unit': 'Unicode code points', 'answer_sha256': sha(text.encode())})
    return spans


def reporting_path(scorecard):
    """Explain the existing gate. Do not recompute it or apply authored findings."""
    categories = []
    for model in scorecard['models']:
        for group, result in model['provisional_eligible_groups'].items():
            cells = [c for c in model['cells'] if c['group'] == group]
            blockers = []
            for cell in cells:
                reasons = ([cell['reason']] if cell['reason'] else [])
                if cell['fitness_withheld']:
                    reasons.append('family_fitness_withheld')
                if cell['structural_flag_withheld']:
                    reasons.append('structural_full_credit_conflict')
                if reasons:
                    blockers.append({'family': cell['family'], 'language': cell['language'], 'reasons': reasons})
            categories.append({'model': model['model'], 'group': group,
                               'planned_answer_cells': len(cells), 'planned_judgments': len(cells) * 2,
                               'available_provisional_cells': sum(c['provisional_eligible']['score'] is not None for c in cells),
                               'saved_provisional_score': result['score'], 'blockers': blockers,
                               'official_score': None, 'authored_findings_applied': False})
    return {'method': scorecard['method'], 'categories': categories,
            'comparisons': deepcopy(scorecard['category_comparisons']),
            'overall': [{'model': m['model'], 'raw': deepcopy(m['raw_overall']),
                         'eligible': deepcopy(m['eligible_overall']),
                         'critical_observations_blocking_eligible': m['critical_missing_present_or_unclear'],
                         'official': None} for m in scorecard['models']],
            'critical_gate_scope': 'Eligible overall only; category previews are not separately safety-gated.',
            'inventory_adopted': False, 'missing_as_zero': False,
            'historical_scores_changed': False, 'replacement_grades': 0}


def build(root=ROOT):
    pins = json.loads((root / PACKAGE / 'source_pins.json').read_text())
    sources = load_pinned(root, pins)
    prefix = 'work/common-category-v2/'
    analysis, closeout, card, verification = [sources[prefix + n + '.json']
                                              for n in ('ANALYSIS', 'CLOSEOUT', 'SCORECARD', 'VERIFICATION')]
    for flag in ('closed_replay_equal', 'analysis_equal', 'scorecard_equal', 'source_pins_equal',
                 'prior_rows_and_audit_prefix_equal'):
        if verification[flag] is not True:
            raise ValueError('Closed verification is not established: ' + flag)
    for name in ('analysis', 'closeout', 'scorecard'):
        if verification[name + '_sha256'] != pins[prefix + name.upper() + '.json']:
            raise ValueError('Verification/result binding mismatch')
    notes = sources[str(PACKAGE / 'findings.json')]
    if len({identity(n) for n in notes}) != len(notes) or {identity(n) for n in notes} != selected_targets(analysis):
        raise ValueError('Dossier must cover exactly all large gaps and positive safety targets')
    cases = {c['id']: c for c in sources['companions/common_category_v2/material.json']['cases']}
    answers = {}
    receipts = defaultdict(list)
    for record in closeout['records']:
        for alias, answer in record['host_map'].items():
            key = identity(answer)
            if sha(answer['text'].encode()) != answer['answer_sha256']:
                raise ValueError('Answer identity mismatch')
            if key in answers and answers[key] != answer:
                raise ValueError('Conflicting saved answer')
            answers[key] = answer
            receipts[key].append({'judge': record['slot']['judge'], 'judge_model': record['model'],
                                  'review_request_id': record['request_id'], 'answer_alias': alias,
                                  'resolved_evidence': record['assessment']['resolved_evidence'][alias]})
    dossiers = []
    for note in notes:
        key = identity(note)
        answer = answers[key]
        if note['answer_sha256'] != answer['answer_sha256'] or note['whole_answer_reviewed'] is not True:
            raise ValueError('Authored review must bind to the whole saved answer')
        case = cases[key[0]]
        dossiers.append({'identity': list(key), 'answer': deepcopy(answer),
                         'prompt': case['prompt'][key[1]], 'components': deepcopy(case['components']),
                         'criterion': deepcopy(case['criterion']), 'critical_claims': deepcopy(case['critical_claims']),
                         'original_judgments': [r for r in analysis['rows'] if identity(r) == key],
                         'original_critical_observations': [r for r in analysis['critical_error_observations'] if identity(r) == key],
                         'original_evidence': receipts[key], 'authored_finding': deepcopy(note),
                         'checked_quote_spans': quote_spans(answer['text'], note['quotes']),
                         'replacement_grade': None, 'operational_adjudication': False})
    component_pairs = pair_observations(analysis['component_rows'], 'component')
    safety_pairs = pair_observations(analysis['critical_error_observations'], 'error_id')
    settings = Counter()
    for path, request in sources.items():
        if path.startswith(prefix + 'run/request-'):
            config = {k: v for k, v in request['body'].items() if k in (
                'generation_config', 'temperature', 'max_completion_tokens', 'max_tokens',
                'thinking', 'reasoning_split', 'service_tier', 'stream', 'store')}
            settings[(request['kind'], request['provider'], request['model'],
                      json.dumps(config, sort_keys=True))] += 1
    return {'version': 'v2-reliability-dossier-v1', 'source_pins': pins,
            'scope': 'Saved exposed development study; agent-authored review, not independent clinical validation.',
            'summary': {'planned_judgments': len(analysis['rows']), 'planned_answer_pairs': len(analysis['development_pairs']),
                        'large_gap_pairs': sum(r['gap'] is not None and r['gap'] >= 2 for r in analysis['development_pairs']),
                        'target_answers_reviewed': len(dossiers), 'other_answers_not_semantically_audited_here': len(answers) - len(dossiers),
                        'component_pairs': len(component_pairs), 'component_agreements': sum(r['agree'] for r in component_pairs),
                        'safety_pairs': len(safety_pairs), 'safety_agreements': sum(r['agree'] for r in safety_pairs),
                        'judgment_states': dict(Counter(r['state'] for r in analysis['rows']))},
            'by_judge': analysis['by_judge'], 'by_language': analysis['by_language'],
            'recorded_settings': [{'kind': k[0], 'provider': k[1], 'model': k[2],
                                   'settings': json.loads(k[3]), 'requests': n} for k, n in sorted(settings.items())],
            'all_original_pairs': analysis['development_pairs'], 'all_original_judgments': analysis['rows'],
            'component_pairs': component_pairs, 'safety_pairs': safety_pairs,
            'dossiers': dossiers, 'saved_scorecard': card, 'reporting_path': reporting_path(card),
            'budget_snapshot': {'retained_usd': verification['full_retained_micro'] / 1e6,
                                'available_usd': verification['available_micro'] / 1e6,
                                'known_conservative_estimate_usd': verification['known_cumulative_estimate_micro'] / 1e6,
                                'actual_charges_unknown': True, 'fresh_admission_check': False},
            'new_paid_calls': 0, 'new_reservations': 0, 'holds_released': 0,
            'historical_scores_changed': False, 'clinical_validation': False,
            'official_overall': None, 'official_category_scores': None}


def render(value, language='en'):
    zh = language == 'zh-Hans'
    lines = ['# V2 reliability dossier / V2 评分证据核查', '',
             ('这是一份基于封存记录的离线核查，不是重新评分，也没有替任一评委定案。八份目标答案逐一核对全文；其余四十份没有在这里做语义审查。' if zh else
              'Offline review of preserved records, not regrading or a choice of a preferred judge. Eight target answers were read in full; the other forty have not been semantically audited here.'), '',
             json.dumps(value['summary'], ensure_ascii=False), '',
             '## Category reporting / 分类报告', '',
             '| Model | Category | Available/planned answer cells | Saved provisional score | Withheld cells |',
             '|---|---|---:|---:|---:|']
    for row in value['reporting_path']['categories']:
        lines.append(f"| {row['model']} | {row['group']} | {row['available_provisional_cells']}/{row['planned_answer_cells']} | {row['saved_provisional_score']} | {len(row['blockers'])} |")
    lines += ['', ('None 表示缺分，不是零分。两个题族的适用性限制覆盖全部模型和语言；安全标记另行限制可用总分。官方分类、总分仍未启用。完整缺分原因见 JSON。' if zh else
                   'None means missing, never zero. Family fitness exclusions cover both models and languages; safety flags separately gate eligible overall. Official category and overall remain unadopted. JSON contains every cell and blocker.'), '',
              '## Evidence findings / 证据核查', '']
    for d in value['dossiers']:
        n = d['authored_finding']
        lines += ['### ' + ' / '.join(d['identity']), '',
                  ('原始分数 / Original levels: ' + str({r['judge']: r['level'] for r in d['original_judgments']})), '',
                  n['finding_zh' if zh else 'finding'], '',
                  ('待明确 / Remaining interpretation: ' + n['uncertainty_zh' if zh else 'uncertainty']), '',
                  'Agent-authored obligation observations (nonordinal; no points):', '',
                  *['- ' + o['component_or_predicate'] + ' — ' + o['obligation'] + ': ' + o['assessment']
                    for o in n['obligation_observations']], '',
                  'Answer SHA256: `' + n['answer_sha256'] + '`', '',
                  'Candidate request: `' + d['answer']['candidate_request_id'] + '`', '',
                  'Review requests: ' + ', '.join('`' + r['request_id'] + '`' for r in d['original_judgments']), '',
                  '#### Complete saved answer / 完整原回答', '', d['answer']['text'], '',
                  '#### Exact frozen component definitions / 冻结的观察项定义', '']
        lines += ['- ' + k + ': ' + v['definition'][language] for k, v in d['components'].items()]
        lines += ['', '#### Original judge rationales / 原始评委理由', '']
        lines += ['- ' + r['judge'] + ': ' + r['rationale'] for r in d['original_judgments']]
    lines += ['', '## Limits / 使用边界', '',
              'Exact spans prove quotation provenance, not semantic correctness. No replacement grades, safety clearance, fitness-gate release, inventory adoption or historical regrading.',
              '引用位置核对只能确认来源，不能证明判断正确。局部支持不等于完整功能；现有状态词对复合要求的“部分覆盖”仍有表达空缺。不得把观察项数量直接加总成分数。',
              'Budget is a saved snapshot: ' + json.dumps(value['budget_snapshot']),
              'No provider calls, new holds or hold releases in this milestone.']
    return '\n'.join(lines) + '\n'


def export(value, directory):
    dest = Path(directory)
    dest.mkdir(parents=True, exist_ok=False)
    payloads = {'REPORT.json': json.dumps(value, ensure_ascii=False, indent=2) + '\n',
                'REPORT.md': render(value), 'REPORT.zh.md': render(value, 'zh-Hans')}
    manifest = {}
    for name, text in payloads.items():
        raw = text.encode()
        (dest / name).write_bytes(raw)
        manifest[name] = sha(raw)
        if sha((dest / name).read_bytes()) != manifest[name]:
            raise ValueError('Export verification failed')
    (dest / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest
