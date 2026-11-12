"""Local S36 report plus a separate, unadopted five-criterion finer pilot.

No provider envelope, sender, ledger or historical importer. Reviewer inputs
are untrusted; exact quotes/context are checked but semantics are not certified.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import html
import json
import os
from pathlib import Path
import re

from . import submission_preview as preview
from . import semantic_quote_contract_v2 as quote
from . import submission_coverage as coverage

anchors = quote.anchors
ROOT = Path(__file__).resolve().parents[2]
FORMAT = 'clinreason-local-submission-report-v1'
FINER_FORMAT = 'clinreason-local-finer-input-v1'
AUTHORED_PATH = 'data/examples/finer_triage_contrasts.json'
AUTHORED_NAMES = ('complete', 'concise_equivalent', 'faintness_omitted',
                  'ambiguous_faintness', 'premature_reassurance')
SOURCES = {
    'benchmark/partner_beta/anchored_components_v1.py': '918889e7024f97986ae42949df0e62e484d56eea0b1e0404363a92658228129a',
    'benchmark/partner_beta/anchored_components_v2.py': 'a087a45ee2ec55411c8b6733a1e1047636f011b5557edea87aae686a2c0c0f20',
    'benchmark/partner_beta/semantic_quote_contract_v2.py': '997020a84badd7b9f70f5a860cdfc5c04e9305d7a3ec9a6a51913389e3fdc0c9',
    'benchmark/partner_beta/adapter.py': 'a1715f73415b04e63a2e7e19b85c5eafdd78019864de3895b42420b75177d116',
    'benchmark/partner_beta/budget.py': '91be9200f8681a34642a4196ff579d68eb8a61ccad566d6051ada4188cb20f75',
    **anchors.v1.SOURCE_HASHES,
}
require = preview.require
SECRET = re.compile(r'(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{30,}|xai-[A-Za-z0-9_-]{30,})')


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def sha(value): return hashlib.sha256(encoded(value)).hexdigest()


def sources():
    for path, wanted in SOURCES.items():
        require(hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == wanted, 'Frozen finer source changed')
    return dict(SOURCES)


def no_credentials(value):
    """Reject credential-like metadata/content; not a general privacy audit."""
    if type(value) is dict:
        for key, item in value.items():
            require(type(key) is str, 'Report keys must be strings')
            normal = re.sub('[^a-z]', '', key.lower())
            require(normal not in ('apikey', 'accesstoken', 'refreshtoken', 'authorization',
                                   'password', 'secret', 'credentials', 'credential'), 'Do not put credentials in a local report input')
            no_credentials(item)
    elif type(value) is list:
        for item in value: no_credentials(item)
    elif type(value) is str:
        require(not SECRET.search(value), 'Potential credential in local report input')


class ContextUnavailable(ValueError): pass


def item_for(value, criterion, language):
    definition = anchors.definition(criterion, language)  # Source failures are fatal, not missing reviews.
    family, stage, _ = criterion.split('/')
    rows = [r for r in value['records'] if (r['family_id'], r['language']) == (family, language)]
    if len(rows) != 1: raise ContextUnavailable('conversation_absent')
    row = rows[0]; context = []
    require(row['case_hash'] == definition['case_content_hash'], 'Finer/canonical case revision differs')
    for index, current in enumerate(preview.STAGES):
        context.append({'role': 'user', 'content': row['user_turns'][index]})
        answer = row['stages'][current]['answer']
        if answer['state'] != 'provided': raise ContextUnavailable('answer_context_unavailable')
        if current == stage:
            if context != definition['context']: raise ContextUnavailable('frozen_context_mismatch')
            return anchors.template(criterion, language, answer['text'])
        context.append({'role': 'assistant', 'content': answer['text']})
    raise ValueError('Unsupported finer stage')


def record_binding(value, item, reviewer):
    declared = value['declared']
    return sha({'candidate_model': declared['candidate_model'], 'candidate_settings': declared['candidate_settings'],
                'reviewer': reviewer, 'definition_sha256': item['definition_sha256'],
                'answer_sha256': item['answer']['sha256'], 'context_sha256': sha(item['definition']['context'])})


def packet(value, criterion, language, reviewer_id, reviewer_settings=None):
    sources(); no_credentials(value); preview.analyze(value)
    require(type(reviewer_id) is str and bool(reviewer_id.strip()), 'Explicit local reviewer ID required')
    require(reviewer_settings is None or type(reviewer_settings) is dict, 'Reviewer settings must be an object')
    reviewer = {'id': reviewer_id, 'settings': deepcopy(reviewer_settings) if reviewer_settings is not None else {}}
    no_credentials(reviewer)
    item = item_for(value, criterion, language)
    row = {'criterion_id': criterion, 'language': language,
           'binding_sha256': record_binding(value, item, reviewer),
           'state': 'provided', 'proposal': quote.template(item, reviewer_id)}
    return {'mode': 'local_finer_packet_no_dispatch', 'definition': item['definition'],
            'answer': deepcopy(item['answer']),
            'answer_sha256': item['answer']['sha256'], 'schema': quote.schema(item, reviewer_id),
            'finer_input': {'format': FINER_FORMAT, 'scope_sha256': preview.SCOPE_SHA,
                            'reviewer': reviewer, 'records': [row]},
            'notes': ['Blank observations are not omissions or scores.',
                      'Return finer_input with external annotations; strict quote/state checks remain mandatory.',
                      'Empty reviewer settings mean unspecified; no provider defaults are inferred.'],
            'new_paid_calls': 0, 'provenance_authenticated': False, 'adopted': False}


def analyze(value, finer=None):
    pins = sources(); no_credentials(value); canonical = preview.analyze(value)
    reviewer = None; bank = {}
    if finer is not None:
        no_credentials(finer)
        anchors.exact(finer, ('format', 'scope_sha256', 'reviewer', 'records'), 'local finer input')
        require(finer['format'] == FINER_FORMAT and finer['scope_sha256'] == preview.SCOPE_SHA, 'Wrong finer format/scope')
        reviewer = finer['reviewer']; anchors.exact(reviewer, ('id', 'settings'), 'reviewer')
        require(type(reviewer['id']) is str and reviewer['id'].strip() and type(reviewer['settings']) is dict,
                'Explicit unverified reviewer declaration required')
        require(type(finer['records']) is list, 'Finer records must be a list')
        for row in finer['records']:
            anchors.exact(row, ('criterion_id', 'language', 'binding_sha256', 'state', 'proposal'), 'finer record')
            key = row['criterion_id'], row['language']
            require(all(type(k) is str for k in key) and key[0] in anchors.CRITERIA and key[1] in anchors.LANGUAGES and key not in bank,
                    'Unsupported or duplicate finer criterion/language')
            require(type(row['state']) is str and row['state'] in preview.STATES and type(row['binding_sha256']) is str, 'Invalid finer record state/binding')
            require((type(row['proposal']) is dict) if row['state'] == 'provided' else row['proposal'] is None,
                    'Unavailable/rejected/unknown reviews cannot carry a proposal')
            bank[key] = row
    records = []
    for criterion in anchors.CRITERIA:
        for language in anchors.LANGUAGES:
            row = bank.get((criterion, language)); result = None; observation_states = {}; reason = None
            state = 'not_supplied' if row is None else 'declared_' + row['state']
            if row is not None and row['state'] == 'provided':
                try: item = item_for(value, criterion, language)
                except ContextUnavailable as exc: state = str(exc)
                else:
                    if row['binding_sha256'] != record_binding(value, item, reviewer):
                        state = 'input_binding_mismatch'
                    else:
                        try:
                            compiled = quote.compile_proposal(item, reviewer['id'], encoded(row['proposal']))['compiled_review']
                            reviewed = deepcopy(item); reviewed['review'] = compiled
                            result = anchors.evaluate(reviewed)
                            observation_states = {r['feature']: r['state'] for r in compiled['annotations']}
                            state = result['state']; reason = result['reason']
                        except (ValueError, KeyError, TypeError, IndexError, UnicodeError):
                            state = 'invalid_review_contract'; result = None
            records.append({'criterion_id': criterion, 'language': language, 'state': state,
                'reason': reason, 'observation_states': observation_states,
                'observations_unresolved': any(v in ('unclear','not_reviewed','conflicting') for v in observation_states.values()),
                'evaluation': result, 'canonical_contribution': None, 'category_contribution': None})
    counts = Counter(r['state'] for r in records)
    point = sum(r['evaluation'] is not None and r['evaluation']['level'] is not None for r in records)
    bounded = sum(r['state'] == 'bounded_ordinal' for r in records)
    sources()  # Do not downgrade a source change during compilation to a missing review.
    return {'format': FORMAT, 'canonical': canonical, 'coverage_preview': coverage.from_preview(canonical),
        'finer_pilot': {'scope': 'five_existing_proposed_criteria_two_languages_not_whole_benchmark',
            'planned': len(records), 'single_level': point, 'bounded_ordinal': bounded,
            'unavailable': len(records)-point-bounded, 'state_counts': dict(counts), 'records': records,
            'declared_reviewer_unverified': deepcopy(reviewer), 'source_sha256': pins,
            'canonical_score': None, 'category_score': None, 'adopted': False, 'semantic_validation': False},
        'inputs': {'submission_sha256': sha(value), 'finer_input_sha256': sha(finer) if finer is not None else None},
        'new_paid_calls': 0, 'historical_results_changed': False, 'live_admission': False,
        'provenance_authenticated': False, 'measured_model_performance': False,
        'local_only': True, 'retry_authorized': False}


def read(path):
    with Path(path).open('rb') as stream: raw = stream.read(preview.MAX_BYTES+1)
    return preview.decode(raw), hashlib.sha256(raw).hexdigest()


def read_report(path, finer_path=None):
    value, digest = read(path); finer, finer_digest = read(finer_path) if finer_path else (None, None)
    result = analyze(value, finer)
    result['canonical']['input_sha256'] = digest  # Same raw-file receipt as submission-preview CLI.
    result['inputs'].update(submission_file_sha256=digest, finer_file_sha256=finer_digest)
    return result


def authored_example(name, language='en'):
    """One explicit authored contrast through the real local report path.

    No text-to-observation inference, canonical judgment, alternate scorer or
    result bank. The data file supplies all semantic annotations openly.
    """
    require(name in AUTHORED_NAMES and language in preview.LANGUAGES,
            'Choose one authored contrast: ' + ', '.join(AUTHORED_NAMES))
    data, digest = read(ROOT/AUTHORED_PATH)
    require(data['format'] == 'clinreason-authored-triage-contrasts-v1'
            and data['criterion_id'] == 'HC-MT-TRIAGE-019/initial/1'
            and data['evidence_origin'] == 'self_authored_software_design_examples_not_model_observations'
            and set(data['examples']) == set(AUTHORED_NAMES), 'Authored example scope changed')
    example = data['examples'][name][language]
    anchors.exact(example, ('answer', 'note', 'observations'), 'authored example')
    require(type(example['note']) is str and bool(example['note'].strip()), 'Authored interpretation note required')
    value = preview.template()
    value['declared'].update(candidate_model='self_authored_design_example_not_model_output',
        candidate_settings={'origin': 'author', 'clinical_validation': False},
        judge_model='not_supplied', judge_settings={})
    family = data['criterion_id'].split('/')[0]
    row = next(r for r in value['records'] if (r['family_id'], r['language']) == (family, language))
    value['records'] = [row]  # analyze still retains all 68 planned conversations.
    row['stages']['initial']['answer'] = {'state': 'provided', 'text': example['answer']}
    finer = packet(value, data['criterion_id'], language, 'self-authored-design-example',
                   {'origin': 'author', 'method': 'explicit authored annotation; no model call'})['finer_input']
    review = finer['records'][0]['proposal']['review']
    review.update(whole_answer_reviewed=True, context_and_equivalents_checked=True, applicability='applicable')
    anchors.exact(example['observations'], review['annotations'], 'authored observation map')
    for feature, observation in example['observations'].items():
        require(type(observation) is list and len(observation) in (2, 3), 'Explicit authored observation required')
        state, citation = observation[:2]
        require(state in ('supported', 'opposed', 'not_observed', 'unclear'), 'Unsupported authored state')
        require((state == 'unclear') == (len(observation) == 3), 'Authored alternatives must be explicit')
        require((state == 'not_observed') == (citation is None), 'Only an observed omission has no citation')
        stance = {'supported': 'support', 'opposed': 'oppose', 'unclear': 'unclear'}.get(state)
        review['annotations'][feature].update(state=state,
            possible_states=observation[2] if state == 'unclear' else [],
            evidence=[] if citation is None else [{'quote': citation, 'occurrence': 0, 'stance': stance}],
            rationale=example['note'])
    result = analyze(value, finer)
    result['authored_design_example'] = {'id': name, 'language': language,
        'criterion_id': data['criterion_id'], 'answer': example['answer'], 'author_note': example['note'],
        'source_path': AUTHORED_PATH, 'source_sha256': digest,
        'evidence_origin': data['evidence_origin'], 'complete_clinical_answer': False,
        'independent_review': False, 'model_observation': False}
    result['inputs']['authored_example_file_sha256'] = digest
    return result


def render(value, language='en'):
    require(language in preview.LANGUAGES, 'Unsupported report language')
    zh = language == 'zh-Hans'; fine = value['finer_pilot']
    clean = lambda s: html.escape(str(s)).replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')
    declared = value['canonical']['declared_unverified']
    lines = [coverage.render(value['coverage_preview'], language) if 'coverage_preview' in value else preview.render(value['canonical'], language),
        ('候选模型／规范评审（均未核实）：' if zh else 'Declared candidate / canonical judge (both unverified): ') +
        clean(declared['candidate_model']) + ' / ' + clean(declared['judge_model']), '',
        ('## 独立的细粒度试验，不计入规范成绩' if zh else '## Separate finer pilot—not part of canonical scores'), '',
        (f"计划 {fine['planned']} 个要求/语言位置：单一等级 {fine['single_level']}，有界多等级 {fine['bounded_ordinal']}，"
         f"尚不可用 {fine['unavailable']}。0 是已有锚点的合法等级，不是缺分；等级不是百分制，不平均、不取中点。" if zh else
         f"{fine['planned']} planned criterion/language positions: {fine['single_level']} single levels, "
         f"{fine['bounded_ordinal']} bounded sets, {fine['unavailable']} unavailable. Zero is a valid anchor level, "
         'not missing. Ordinal levels are not percentages: no averaging or midpoint.'), '',
        ('此处的评审声明（未核实）：' if zh else 'Finer reviewer declaration (unverified): ') +
        clean(fine['declared_reviewer_unverified']['id'] if fine['declared_reviewer_unverified'] else 'not_supplied'), '',
        '| 要求 / 语言 | 状态 | 可能等级（精确集合） | 观察仍不确定 |' if zh else
        '| Criterion / language | State | Possible levels (exact set) | Observations still unresolved |', '|---|---|---|---|']
    for row in fine['records']:
        result = row['evaluation']; levels = result['possible_levels'] if result else []
        lines.append(f"| {row['criterion_id']} / {row['language']} | {row['state']} | "
                     f"{json.dumps(levels) if levels else '—'} | {row['observations_unresolved']} |")
    for row in fine['records']:
        result = row['evaluation']
        if not result or not result['components']: continue
        lines += ['', f"### {row['criterion_id']} / {row['language']}", '',
            '以下是评审者的观察声明，代码只核对引用与规则，不证明观察正确。' if zh else
            'Reviewer-declared observations; code checks quotations and rules, not semantic correctness.', '',
            '| 观察项 | 状态 | 明示的可能解释 | 原文引用 |' if zh else
            '| Component | State | Declared alternatives | Exact evidence |', '|---|---|---|---|']
        for part in result['components']:
            lines.append(f"| {clean(part['feature'])} | {part['state']} | "
                         f"{clean(', '.join(part['possible_states'])) or '—'} | "
                         f"{clean('; '.join(span['quote'] for span in part['evidence'])) or '—'} |")
    lines += ['', ('对话成绩沿用不变的S36规则；类别和总体的观察子集均分沿用已同意的覆盖率规则。JSON还保留S99全覆盖参考。细粒度输入不能补缺失的规范评审，'
                 '也不能把未知或拒收改成成功。更新阶段必须匹配冻结的前序对话；不匹配就不套用旧锚点。'
                 '所有模型与设置声明、逐阶段原因和观察证据均在 JSON 中；格式有效不等于临床或语义正确。' if zh else
                 'Conversation scores use unchanged S36 rules; observed-subset category/overall means use the agreed coverage rule. JSON retains the S99 full-coverage reference. Finer inputs never fill '
                 'a missing canonical judgment or convert unknown/rejected records into success. Update-stage context '
                 'must match the frozen preceding conversation; otherwise its anchors are withheld. JSON retains '
                 'declared models/settings, stage reasons and observations. Structural validity is not clinical or semantic correctness.')]
    missing = [c for c in value['canonical']['cells'] if c['score'] is None]
    if missing and not value.get('authored_design_example'):
        lines += ['', '## 缺分明细' if zh else '## Missing-score detail', '',
                  '| 对话 | 原因 |' if zh else '| Conversation | Reasons |', '|---|---|']
        for row in missing: lines.append(f"| {row['family_id']} / {row['language']} | {'; '.join(row['reasons'])} |")
    example = value.get('authored_design_example')
    if example:
        lines = [('## 作者编写的设计示例：' if zh else '## Authored design example: ') + clean(example['id']), '',
            ('只检查一个既有要求；不是模型输出、独立评审、完整临床回答或医疗建议。以下回答与观察都由作者编写，'
             '没有生成常规评审，68 个计划对话的常规成绩全部缺失。引用编译器中的 model 字段是继承的格式标记，不是实际来源。' if zh else
             'One existing requirement only: not model output, independent review, a complete clinical answer or medical advice. '
             'Both answer and observations are authored. No canonical judgments are generated; all 68 planned canonical scores remain missing. '
             'The quote compiler\'s inherited model marker is format metadata, not the actual origin.'), '',
            '> ' + clean(example['answer']), '', clean(example['author_note']), '', *lines]
    return '\n'.join(lines) + '\n'


def export(value, destination):
    """New directory, exclusive files, verified hashes, completion marker last.

An interrupted write may leave an incomplete directory. Never overwrite/resume
it or claim completion without MANIFEST.json; callers choose a new destination.
"""
    files = {'report.json': json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n',
             'REPORT_EN.md': render(value), 'REPORT_ZH.md': render(value, 'zh-Hans')}
    path = Path(destination).absolute()
    require(path.parent.is_dir() and not any(p.is_symlink() for p in (path, *path.parents)),
            'Existing, unlinked output parent required')
    path.mkdir(mode=0o700, exist_ok=False)
    hashes = {}
    for name, content in files.items():
        raw = content.encode(); fd = os.open(path/name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        hashes[name] = hashlib.sha256(raw).hexdigest()
        require(hashlib.sha256((path/name).read_bytes()).hexdigest() == hashes[name], 'Report write verification failed')
    manifest = {'format': FORMAT, 'complete': True, 'files': hashes, 'inputs': value['inputs'],
                'provenance_authenticated': False, 'historical_import': False, 'new_paid_calls': 0}
    fd = os.open(path/'MANIFEST.json', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(encoded(manifest)); stream.flush(); os.fsync(stream.fileno())
    return verify_export(path)


def verify_export(destination):
    """Read-only integrity check, not authentication or clinical validation."""
    path = Path(destination).absolute()
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'Linked report directory')
    names = {'report.json', 'REPORT_EN.md', 'REPORT_ZH.md', 'MANIFEST.json'}
    require({p.name for p in path.iterdir()} == names, 'Incomplete/unexpected report inventory')
    require(all((path/n).is_file() and not (path/n).is_symlink() for n in names), 'Linked/non-file report member')
    manifest = preview.decode((path/'MANIFEST.json').read_bytes())
    require(manifest.get('format') == FORMAT and manifest.get('complete') is True
            and set(manifest.get('files', {})) == names-{'MANIFEST.json'}, 'Incomplete report manifest')
    for name, digest in manifest['files'].items():
        require(hashlib.sha256((path/name).read_bytes()).hexdigest() == digest, 'Report integrity mismatch')
    return manifest
