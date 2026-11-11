"""Untrusted local submission checks; no enrollment, transport or historical import.

This is a calculation preview, not evidence that a provider produced an answer
or that its judgment is semantically correct. It never updates stored results.
"""
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORMAT = 'clinreason-local-submission-preview-v1'
SCOPE = 'data/audit/s98_beta_scope_decision_v1.json'
SCOPE_SHA = '9d31bc52d254c4d263115327a3f065205b91defb202f90e82dce39f6da7a613e'
CONTRACT = 'data/audit/s99_adopted_reporting_contract_v1.json'
CONTRACT_SHA = 'b8c298d67b40e84196770f14ad90e7a0027cb1ecc9b0f66ec5ca0a724c11ab45'
SOURCES = {
    'benchmark/scoring_s36.py': 'c6bf345cadd1afd9aea25ecb89069159cd084fdb6b540f9dd25f4299495dbe03',
    'benchmark/scoring_s26.py': '8b6d9b055c2ffb1b460b26b7d52c50d6734efcbb2d23c953ee7687ef432306b0',
    'benchmark/multiturn.py': '7dbc4575f144734040795f0a744636e80b511d69f0610193b55ae46b5301bcd7',
    'benchmark/criterion_anchors.py': 'db467ce4abba1740c144a80f7f52de603660cf1c93bd3ff059ce639937be200f',
    'benchmark/multiturn_judging.py': 'ca572a33063375a5647adc58fddb0949c87b6ea0da61d8aa8ddfa696ace129e5',
    'config/scoring_s36_common_judge.txt': 'e6267533220c944bf82fe4dba086070bb46f7433ff76d0fc440f98be2e1d0f2a',
    'config/scoring_s36_evidence_contract.txt': '9b9242871bc6da79a70eb2ddeee9bd049399177424dbd433605ab6a8b5fb6ae2',
}
CATEGORIES = ('triage', 'medication_safety', 'clinical_reasoning')
LANGUAGES = ('en', 'zh-Hans')
STAGES = ('initial', 'update')
STATES = ('provided', 'missing', 'rejected', 'unknown', 'not_dispatched')
MAX_BYTES = 16 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def decode(raw):
    require(len(raw) <= MAX_BYTES, 'Submission exceeds 16 MiB')
    def invalid(_):
        raise ValueError('Non-finite JSON number')
    def finite_number(text):
        value = float(text)
        require(math.isfinite(value), 'Non-finite JSON number')
        return value
    try:
        return json.loads(raw, object_pairs_hook=_pairs, parse_constant=invalid, parse_float=finite_number)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError('Invalid submission JSON') from None


def checked(path, expected):
    raw = (ROOT / path).read_bytes()
    require(digest(raw) == expected, 'Frozen submission source changed: ' + path)
    return decode(raw) if path.endswith('.json') else raw


def catalog():
    for path, expected in SOURCES.items():
        checked(path, expected)
    checked(CONTRACT, CONTRACT_SHA)
    scope = checked(SCOPE, SCOPE_SHA)
    files, result = {}, {}
    for binding in scope['family_bindings']:
        for field in ('case', 'anchor', 'provenance'):
            path = binding[field + '_path']
            if path not in files:
                files[path] = checked(path, binding[field + '_file_sha256'])
        family = files[binding['case_path']]
        for part in binding['case_pointer'].strip('/').split('/'):
            family = family[int(part)] if isinstance(family, list) else family[part]
        require(family['family_id'] == binding['family_id'], 'Frozen family identity differs')
        result[binding['family_id']] = {'family': family, 'anchors': files[binding['anchor_path']],
                                      'binding': binding}
    require(len(result) == 34, 'Exact 34-family local preview scope required')
    return result


def template():
    records = []
    for fid, entry in catalog().items():
        for lang in LANGUAGES:
            records.append({'family_id': fid, 'language': lang,
                'case_hash': entry['binding']['case_hashes'][lang],
                'user_turns': [t['user'] for t in entry['family']['variants'][lang]['turns']],
                'stages': {s: {'answer': {'state': 'missing', 'text': None},
                              'judgment': {'state': 'missing', 'value': None}} for s in STAGES}})
    return {'format': FORMAT, 'scope_sha256': SCOPE_SHA,
        'declared': {'candidate_model': 'not_specified', 'judge_model': 'not_specified',
                     'candidate_settings': {}, 'judge_settings': {}}, 'records': records}


def _packet(entry, lang, texts):
    from benchmark.criterion_anchors import attach_anchors
    from benchmark.multiturn import variant_id, variant_hash
    family = entry['family']
    turns = family['variants'][lang]['turns']
    transcript = []
    for turn, text in zip(turns, texts):
        transcript += [{'role': 'user', 'content': turn['user']}, {'role': 'assistant', 'content': text}]
    return attach_anchors({'case_id': variant_id(family, lang), 'language': lang,
        'case_content_hash': variant_hash(family, lang), 'transcript': transcript,
        'turn_labels': [{k: deepcopy(t[k]) for k in ('stage_id', 'critical_requirements', 'critical_errors')}
                        for t in turns]}, entry['anchors'])


def _payload(value, field):
    require(type(value) is dict and set(value) == {'state', field}, 'Exact answer/judgment envelope required')
    require(value['state'] in STATES, 'Unsupported submission state')
    if value['state'] != 'provided':
        require(value[field] is None, 'Missing/rejected/unknown material cannot be supplied for scoring')
    elif field == 'text':
        require(type(value[field]) is str and bool(value[field].strip()), 'Provided answer must be nonempty text')
        require('<think>' not in value[field] and '</think>' not in value[field], 'Visible answers only; no reasoning tags')
    else:
        require(type(value[field]) is dict, 'Provided judgment must be a JSON object')


def aggregate(cells):
    """S99 fixed-weight mechanics, isolated from its historical execution imports.

All originally planned cells must be present. Preview-only: never activates the
separate 90% future-run policy or authenticates caller-supplied observations.
"""
    missing = [c for c in cells if c['score'] is None]
    result = {'planned': len(cells), 'complete': len(cells) - len(missing), 'missing': len(missing),
              'point': None, 'point_exact': None, 'scoring_interval': None,
              'status': 'withheld_missing' if missing else 'complete',
              'hard_fail_count': sum(bool(c['score'] and c['score']['hard_fail']) for c in cells),
              'review_flagged_count': sum(bool(c['score'] and c['score']['independent_dimension_review']) for c in cells)}
    if missing:
        return result
    cats = {c['category'] for c in cells}
    langs = {c['language'] for c in cells}
    counts = {(cat, lang): sum((c['category'], c['language']) == (cat, lang) for c in cells)
              for cat in cats for lang in langs}
    require(all(counts.values()), 'Empty category/language cell')
    low = high = Fraction()
    for cell in cells:
        weight = Fraction(1, len(cats) * len(langs) * counts[cell['category'], cell['language']])
        a, b = cell['score']['criterion_score_interval']
        low += weight * Fraction(str(a)); high += weight * Fraction(str(b))
    exact = lambda v: {'numerator': str(v.numerator), 'denominator': str(v.denominator)}
    def display(v):
        whole, rem = divmod((v * 100).numerator, (v * 100).denominator)
        whole += rem * 2 >= (v * 100).denominator
        return f'{whole // 100}.{whole % 100:02d}'
    if all(c['score']['point_score'] is not None for c in cells):
        require(low == high, 'Point score has unequal bounds')
        result.update(status='complete_point', point=display(low), point_exact=exact(low))
    else:
        result.update(status='complete_interval', scoring_interval={'lower': display(low), 'upper': display(high),
            'lower_exact': exact(low), 'upper_exact': exact(high), 'meaning': 'scoring_ambiguity_not_confidence_interval'})
    return result


def analyze(value):
    entries = catalog()
    from benchmark import scoring_s36 as scorer
    require(type(value) is dict and set(value) == {'format', 'scope_sha256', 'declared', 'records'},
            'Exact local submission schema required')
    require(value['format'] == FORMAT and value['scope_sha256'] == SCOPE_SHA, 'Wrong local submission format/scope')
    declared = value['declared']
    require(type(declared) is dict and set(declared) ==
            {'candidate_model', 'judge_model', 'candidate_settings', 'judge_settings'}, 'Explicit model/settings declarations required')
    require(all(type(declared[k]) is str and declared[k].strip() for k in ('candidate_model', 'judge_model'))
            and all(type(declared[k]) is dict for k in ('candidate_settings', 'judge_settings')), 'Invalid declarations')
    require(type(value['records']) is list, 'Submission records must be a list')
    bank = {}
    for row in value['records']:
        require(type(row) is dict and set(row) == {'family_id', 'language', 'case_hash', 'user_turns', 'stages'},
                'Exact conversation fields required; supplied scores/anchors are forbidden')
        require(type(row['family_id']) is str and type(row['language']) is str, 'Invalid conversation identity')
        key = row['family_id'], row['language']
        require(key not in bank and key[0] in entries and key[1] in LANGUAGES, 'Extra or duplicate conversation')
        entry = entries[key[0]]
        require(row['case_hash'] == entry['binding']['case_hashes'][key[1]], 'Case revision mismatch')
        require(row['user_turns'] == [t['user'] for t in entry['family']['variants'][key[1]]['turns']], 'Scripted prompt mismatch')
        require(type(row['stages']) is dict and set(row['stages']) == set(STAGES), 'Both stage envelopes required')
        bank[key] = row
    cells = []
    for fid, entry in entries.items():
        for lang in LANGUAGES:
            row = bank.get((fid, lang)); reasons = []; states = {}; texts = []; grades = {}
            if row is None:
                reasons.append('absent_record_delivery_not_inferred')
            else:
                for stage in STAGES:
                    part = row['stages'][stage]
                    require(type(part) is dict and set(part) == {'answer', 'judgment'}, 'Both stage roles required')
                    _payload(part['answer'], 'text'); _payload(part['judgment'], 'value')
                    states[stage] = {role: part[role]['state'] for role in ('answer', 'judgment')}
                    for role in ('answer', 'judgment'):
                        if part[role]['state'] != 'provided':
                            reasons.append(f'{stage}:{role}:{part[role]["state"]}')
                    if part['answer']['state'] == 'provided' and len(texts) == STAGES.index(stage):
                        texts.append(part['answer']['text'])
                    if part['judgment']['state'] != 'provided':
                        continue
                    if len(texts) != STAGES.index(stage) + 1:
                        states[stage]['judgment'] = 'uncheckable_missing_answer_context'
                        reasons.append(stage + ':judgment:uncheckable_missing_answer_context')
                        continue
                    packet = scorer.stage_packet(_packet(entry, lang, texts), stage, entry['anchors']['levels'])
                    try:
                        scorer.validate(part['judgment']['value'], packet)
                    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                        states[stage]['judgment'] = 'invalid_contract'
                        reasons.append(stage + ':judgment:invalid_contract')
                    else:
                        states[stage]['judgment'] = 'contract_valid_not_authenticated'
                        grades[stage] = part['judgment']['value']
            score = None
            if not reasons:
                _, score = scorer.combine(grades['initial'], grades['update'], _packet(entry, lang, texts),
                                          {'version': scorer.VERSION, **scorer.ARITHMETIC})
            cells.append({'family_id': fid, 'language': lang, 'category': entry['binding']['category'],
                'score': score, 'reasons': reasons, 'stage_checks': states,
                'exposure': entry['binding']['limitations']['exposure'],
                'clinical_validation': False})
    return {'format': FORMAT, 'mode': 'untrusted_local_calculation_preview',
        'declared_unverified': deepcopy(declared), 'scope_sha256': SCOPE_SHA,
        'scorer_version': scorer.VERSION, 'reporting_reference_sha256': CONTRACT_SHA,
        'cells': cells, 'overall': aggregate(cells),
        'categories': {cat: {'bilingual': aggregate([c for c in cells if c['category'] == cat]),
            **{lang: aggregate([c for c in cells if c['category'] == cat and c['language'] == lang])
               for lang in LANGUAGES}} for cat in CATEGORIES},
        'provenance_authenticated': False, 'measured_model_performance': False, 'semantic_validation': False,
        'historical_results_changed': False, 'future_90_percent_policy_activated': False,
        'live_admission': False, 'missing_is_zero': False, 'new_paid_calls': 0, 'ranking': None}


def read_submission(path):
    with Path(path).open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    result = analyze(decode(raw))
    result['input_sha256'] = digest(raw)
    return result


def packet_for(value, family_id, language, stage):
    """Expose the original judge contract locally; never dispatch this material."""
    analyze(value)  # Validate identities and declared states, not provenance.
    require(stage in STAGES and language in LANGUAGES, 'Unknown stage/language')
    rows = [r for r in value['records'] if (r['family_id'], r['language']) == (family_id, language)]
    require(len(rows) == 1, 'Requested conversation is absent')
    row = rows[0]; texts = []
    for s in STAGES[:STAGES.index(stage) + 1]:
        require(row['stages'][s]['answer']['state'] == 'provided', 'Packet requires provided answer context')
        texts.append(row['stages'][s]['answer']['text'])
    entry = catalog()[family_id]
    from benchmark import scoring_s36 as scorer
    packet = scorer.stage_packet(_packet(entry, language, texts), stage, entry['anchors']['levels'])
    return {'mode': 'local_packet_only_no_dispatch', 'scope_sha256': SCOPE_SHA,
        'instruction': scorer.instruction(ROOT, packet), 'packet': packet, 'schema': scorer.schema(packet),
        'provider_calls': 0, 'provenance_authenticated': False, 'live_admission': False}


def render(value, language='en'):
    zh = language == 'zh-Hans'
    lines = ['# 本地提交预览（未核实来源）' if zh else '# Local submission preview (unverified provenance)', '',
        ('只检查格式、引用和计算，不证明模型来源、医学正确性或评审质量。不会改历史记录，也不会调用 API。' if zh else
         'Checks structure, evidence spans and arithmetic—not provider identity, clinical correctness or judgment quality. No history writes or API calls.'), '',
        '| 范围 | 预览分数 | 完整/计划 | 缺失 |' if zh else '| Scope | Preview score | Complete/planned | Missing |',
        '|---|---:|---:|---:|']
    groups = [('总分' if zh else 'Overall', value['overall'])]
    for cat in CATEGORIES:
        for lang in ('bilingual', *LANGUAGES):
            groups.append((cat + '/' + lang, value['categories'][cat][lang]))
    for label, row in groups:
        score = row['point']
        if row['scoring_interval']:
            score = row['scoring_interval']['lower'] + '–' + row['scoring_interval']['upper']
        lines.append(f'| {label} | {score or ("不出分" if zh else "withheld")} | {row["complete"]}/{row["planned"]} | {row["missing"]} |')
    lines += ['', ('固定 34 个病例族、68 个对话；缺失不填零、不缩分母。这里不启用未来运行的 90% 覆盖率政策。区间不是置信区间，也不取中点。' if zh else
        'Fixed 34-family/68-conversation scope; missing is not zero and denominators do not shrink. No future-run 90% policy activation. Intervals are scoring ambiguity, not confidence intervals; no midpoint.'), '',
        ('逐阶段原因与安全标记见 --json。provided 只是提交者声明，不是历史 accepted 状态；拒收和未知记录不修复、不重试。' if zh else
         'Use --json for stage reasons and safety flags. “provided” is a submitter declaration, not historical acceptance. Rejected/unknown records are not repaired or retried.'), '']
    return '\n'.join(lines)
