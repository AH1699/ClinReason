"""Durable inert run -> closed coverage replay -> bilingual operator analysis.

No production adapter, arbitrary configuration, historical adoption or restart.
The existing atomic controller, archive audit, scorer and coverage policy execute
unchanged. Copied fixture databases are read-only audit artifacts, not ledgers
enrolled for execution. A separately supplied receipt hash authenticates replay.
"""
from collections import Counter
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction
import http.client
import json
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import tempfile
from unittest.mock import patch
from urllib.parse import unquote, urlparse

from . import generic_coverage_v1 as g
from . import preliminary_annotation_review_v1 as prior
from .analysis_report_v1 import safe, TOPICS
from .gated_http_v1 import MockConnection
from .finer_pilot_live_v1 import write_new
from scripts.atomic_admission_v1 import CachedFixtureEvidence
from scripts.verify_saved_extension_report_v2 import new_text

p = g.p
VERSION = 'offline-operator-v1'
PARENT = 'data/audit/preliminary_annotation_review_v1_verified.json'
PARENT_SHA = '601625027a92997ae0281f6be21f977913f4456d57dc9b004e24c34257bd1374'
BASE = p.ROOT/'data/fixtures/offline_operator_v1'
SELF = 'benchmark/partner_beta/offline_operator_v1.py'
CLI = 'scripts/offline_operator_v1.py'
SCENARIOS = {'complete': (272, []), 'unknown': (272, [{'slot': 5, 'attempt': 0, 'fault': 'timeout'}]),
             'interval': (4, [{'slot': 1, 'attempt': 0, 'fault': 'unclear'}])}
FIXTURE_TIME = datetime(2026, 11, 7, 3, 30, tzinfo=timezone.utc)
ARTIFACTS = {'started.json', 'registration.json', 'closure.json', 'stored-scores.json',
             'analysis.json', 'ANALYSIS_EN.md', 'ANALYSIS_ZH.md',
             *('archive/'+n for n in g.archive.REQUIRED | {'report.json'})}


def preservation():
    value = prior.sealed(PARENT, PARENT_SHA)
    files = {**value['inherited_protected_sha256'], **value['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/f) == h for f, h in files.items()), 'Protected history changed')
    previous = prior.preservation()
    p.require(previous['ledgers'] == value['actual_ledger_inventory_sha256'] and previous['cost'] == value['cost'],
              'Actual liabilities or preserved candidate tree changed')
    return {**previous, 'files': files}


def sources():
    return {**g.sources(), SELF: p.digest(p.ROOT/SELF), CLI: p.digest(p.ROOT/CLI)}


def directory(name):
    p.require(type(name) is str and bool(re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', name)), 'Simple local run name required')
    folder = BASE/name
    p.require(folder.absolute() == folder.resolve() and BASE.absolute() == BASE.resolve(), 'Linked output path denied')
    return folder


@contextmanager
def offline(archive=None, writing=False):
    """Deny real I/O; permit only private fixture SQL or exact immutable archive."""
    counters = {'network_or_credentials': 0, 'private_fixture_sql': 0, 'readonly_archive_sql': 0}
    connect = sqlite3.connect
    def deny(*args, **kwargs):
        counters['network_or_credentials'] += 1
        raise AssertionError('Offline operator: real network and credentials forbidden')
    def sql(database, *args, **kwargs):
        raw = str(database); parsed = urlparse(raw)
        file = Path(unquote(parsed.path) if raw.startswith('file:') else raw).absolute()
        p.require(file == file.resolve() and not file.is_symlink(), 'SQL path alias denied')
        immutable = raw.startswith('file:') and parsed.query == 'mode=ro&immutable=1' and kwargs.get('uri') is True
        if archive is not None and file.parent == archive and file.name in ('admission.sqlite', 'execution.sqlite'):
            p.require(immutable, 'Exported fixture SQL is immutable read-only')
            counters['readonly_archive_sql'] += 1
        else:
            temp = Path(tempfile.gettempdir()).resolve()
            relative = file.relative_to(temp) if file.is_relative_to(temp) else Path('.')
            private = relative.parts and relative.parts[0].startswith('clinreason-atomic-admission-v1-')
            generic = relative.parts and relative.parts[0].startswith('clinreason-generic-coverage-')
            p.require(writing and not file.is_relative_to(p.ROOT) and (private or (generic and immutable)),
                      'Only newly isolated fixture SQL permitted')
            counters['private_fixture_sql'] += 1
        return connect(database, *args, **kwargs)
    with ExitStack() as stack:
        for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                       'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(target, side_effect=deny))
        stack.enter_context(patch.object(sqlite3, 'connect', side_effect=sql))
        yield counters


def _files(folder, names):
    values = {}
    for name in names:
        file = folder/name
        p.require(file.resolve() == file.absolute() and file.is_file() and file.stat().st_nlink == 1,
                  'Missing or linked exported artifact: '+name)
        values[name] = p.digest(file)
    return values


def _material(folder):
    """Authenticate copied closed evidence without the expired runtime registry."""
    record = p.read(folder/'registration.json'); closed = p.read(folder/'closure.json')
    stored = p.read(folder/'stored-scores.json'); started = p.read(folder/'started.json')
    p.require(record['fixture_only'] is True and record['version'] == g.VERSION and record['pre_admission_claims'] == 0,
              'Exact new fixture pre-dispatch registration required')
    p.require(record['implementation_sha256'] == g.sources() and started['source_sha256'] == sources(), 'Producer/source drift')
    p.require(record['manifest_sha256'] == p.sha(record['manifest']) and record['unit_id'] == started['run_id']
              and record['policy_binding'] == g.plan_binding(record['unit_id'], record['manifest'])
              and record['stage_origins'] == g.stage_origins(record), 'Original plan/policy/origin drift')
    p.require(closed['registration_sha256'] == p.digest(folder/'registration.json')
              and closed['stored_scores']['sha256'] == p.digest(folder/'stored-scores.json'), 'Closure binding differs')
    old_ref = closed['archive']; ref = deepcopy(old_ref)
    p.require(old_ref['origin']['kind'] == 'fresh_generic_atomic_controller'
              and old_ref['origin']['registration_sha256'] == closed['registration_sha256'], 'Wrong archive origin')
    p.require(_files(folder/'archive', old_ref['artifact_sha256']) == old_ref['artifact_sha256'], 'Archive copy differs')
    ref['directory'] = str(folder/'archive')
    replay = g.archive.report_archive(ref)
    p.require(replay['archive']['closed_unit_replay'], 'No final report for an open or incomplete journal')
    p.require(p.read(folder/'archive/manifest.json') == record['manifest'], 'Archived manifest not original registration')
    raw = p.read(folder/'archive/report.json')
    p.require(closed['terminal_reason'] == raw['terminal_reason'], 'Terminal reason differs')
    # A relocation changes only locators/reference hash, never any bytes, grades,
    # identities or source authority. Preserve originals and compare in original
    # coordinates rather than rewriting their stored material or old closure.
    original_coordinates = deepcopy(replay)
    original_coordinates['archive']['reference'] = deepcopy(old_ref)
    for row in original_coordinates['request_outcomes']:
        p.require(row['provenance']['archive_directory'] == ref['directory'], 'Unexpected result location')
        row['provenance']['archive_directory'] = old_ref['directory']
    p.require(stored == g.result_material(record, original_coordinates), 'Stored scores/origins differ from authenticated replay')
    units = g.policy.m.inventory(record['policy_binding']['original_plan'], stored['records'], record['policy_binding']['protocol'])
    return record, closed, replay, g.policy.aggregate(units, record['policy_binding']['config'])


def _analysis(folder, cost):
    record, closed, replay, aggregation = _material(folder)
    return {'version': VERSION, 'run_id': record['unit_id'], 'scenario': p.read(folder/'started.json')['scenario'],
        'fixture_only': True, 'measured_model_scores': False, 'closed_verified': True,
        'saved_state_proves_liveness': False, 'terminal_reason': closed['terminal_reason'],
        'planned_requests': len(record['manifest']['rows']), 'dispatches': replay['archive']['dispatches'],
        'request_states': replay['archive']['original_request_states'],
        'logical_states': dict(sorted(Counter(x['state'] for x in replay['request_outcomes']).items())),
        'policy_sha256': g.policy.POLICY_SHA256, 'policy_applies_only_to_this_new_fixture': True,
        'binding_sha256': p.sha(record['policy_binding']), 'aggregation': aggregation,
        'missing_reasons': dict(sorted(Counter(reason for u in aggregation['units'] if not u['complete'] for reason in u['reasons']).items())),
        'canonical_scorecard': replay['canonical_scorecard'], 'stage_safety': replay['stage_safety'],
        'criterion_diagnostic': replay['mapping_diagnostic'], 'request_coverage': replay['request_coverage'],
        'request_outcomes': replay['request_outcomes'], 'historical_fixture_accounting': closed['fixture_historical_simulation_only'],
        'current_project_budget': deepcopy(cost), 'new_provider_calls': 0, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'holds_released': False, 'runtime_reenrolled': False,
        'resume_supported': False, 'clinical_validation': False, 'formal_quality_dimension_scores': None,
        'historical_scores_changed': False, 'partner_endpoint_verified': False}


def _score(value):
    if value is None: return 'withheld / 不出分'
    def exact(x):
        f = Fraction(int(x['numerator']), int(x['denominator']))
        return str(f.numerator) if f.denominator == 1 else str(f.numerator)+'/'+str(f.denominator)
    return exact(value['point_exact']) if value['point_exact'] is not None else '['+exact(value['lower_exact'])+', '+exact(value['upper_exact'])+']'


def render(value, language='en'):
    p.require(language in ('en', 'zh') and value['version'] == VERSION and value['fixture_only'] is True, 'Inert analysis only')
    zh = language == 'zh'; t = lambda en, cn: cn if zh else en; a = value['aggregation']
    lines = [t('# Offline benchmark rehearsal — NOT measured model scores', '# 离线流程演练——不是模型实测成绩'), '',
        t('The actual atomic/controller, archived replay and adopted future coverage policy were used with inert responses. No provider or partner API was called.',
          '本次走的是现有原子执行器、控制器、归档核验及未来运行的覆盖率规则，但响应是纯本地模拟。没有调用模型服务商或合作方接口。'), '',
        t('Run: ', '运行：')+safe(value['run_id'])+' · '+safe(value['scenario']),
        t('Verified closed stop reason: ', '已核验关闭，停止原因：')+safe(value['terminal_reason']),
        t('Dispatched / original planned requests: ', '模拟发送／原计划请求：')+str(value['dispatches'])+'/'+str(value['planned_requests']),
        t('Complete / planned conversations: ', '完整／原计划对话：')+str(a['complete'])+'/'+str(a['planned'])+
            t('; missing: ', '；缺失：')+str(a['missing']),
        t('Overall fixture score: ', '模拟总分：')+_score(a['overall']), '',
        t('Saved status does not prove process liveness. Unknown or consumed requests cannot be resent; this archive cannot resume a writer.',
          '保存状态不证明进程仍在运行。不明或已消耗的请求不能重发；归档不能恢复执行器。'), '',
        t('## Topic and language coverage', '## 主题与语言覆盖'), '',
        t('| Topic | Language | Complete / planned | Minimum | Missing | Interval-only | Score |',
          '| 主题 | 语言 | 完整／计划 | 最低完整数 | 缺失 | 仅区间 | 分数 |'), '|---|---|---:|---:|---:|---:|---|']
    for cat in g.policy.m.CATEGORIES:
        group = a['categories'][cat]
        for lang in g.policy.m.LANGUAGES:
            r = group['languages'][lang]
            lines.append('| '+TOPICS[cat][zh]+' | '+lang+' | '+str(r['complete'])+'/'+str(r['planned'])+' | '+
                         str(r['minimum'])+' | '+str(r['missing'])+' | '+str(r['interval_only'])+' | '+_score(r['value'])+' |')
        lines.append('| '+TOPICS[cat][zh]+' | '+t('topic total', '主题合计')+' | — | — | — | — | '+_score(group['value'])+' |')
    lines += ['', t('Each topic/language independently needs ceil(9*N/10) complete conversations from its original plan. Language and topic weights are unchanged. Bounds are scoring intervals, not confidence intervals; no midpoint, zero filling or denominator shrinkage.',
        '每个主题的每种语言，都要按原计划满足向上取整的90%完整对话数。语言、主题权重不变。区间是评分边界，不是置信区间；不取中点，不把缺失填成零，也不缩小分母。'), '',
        t('## Missing reasons and recorded states', '## 缺失原因与已记录状态'), '']
    lines.append(t('Attempt states: ', '尝试状态：')+safe(json.dumps(value['request_states'], sort_keys=True)))
    if not value['missing_reasons']: lines.append(t('No missing conversations.', '没有缺失对话。'))
    for reason, count in value['missing_reasons'].items(): lines.append('- '+safe(reason)+': '+str(count))
    lines += ['', t('Reason counts may overlap within a conversation; they are not an extra denominator.', '一段对话可能有多个缺失原因，原因次数不是新的样本分母。'), '',
              t('## Conversation analysis', '## 对话明细'), '',
              t('| Family | Language | Complete | Stored point or interval | Missing reasons |',
                '| 病例族 | 语言 | 完整 | 保存的点分／区间 | 缺失原因 |'), '|---|---|---|---|---|']
    for u in a['units']:
        score = u['score']; point = score['point_score'] if score else None
        display = ('missing / 缺失' if score is None else str(point) if point is not None else str(score['criterion_score_interval']))
        lines.append('| '+safe(u['family_id'])+' | '+u['language']+' | '+str(u['complete'])+' | '+display+' | '+
                     safe(', '.join(u['reasons']))+' |')
    unassessed = sum(x['critical_errors'] is None for x in value['stage_safety'])
    errors = sum(len(x['critical_errors'] or []) for x in value['stage_safety'])
    cost = value['current_project_budget']
    lines += ['', t('## Safety, interpretation and finances', '## 安全记录、解读与费用'), '',
              t('Unassessed stages: ', '未评安全的阶段：')+str(unassessed)+t('; recorded critical errors: ', '；记录的关键错误：')+str(errors)+'.',
              t('Missing safety evidence is not proof of safety. Topic scores are not newly adopted correctness/safety/reasoning/communication/uncertainty dimensions. No clinical review or five-level scoring boundary was added.',
                '缺少安全评估不等于安全。主题分数不是新设的准确性／安全／推理／沟通／不确定性能力分；本轮没有新增临床判断或五档评分边界。'), '',
              t('New calls/cost/reservations/releases: zero. Current estimated/reserved project exposure $', '新增调用、费用、预留和释放均为零。当前项目估算及预留占用：$')+
              cost['estimated_reserved_total_usd']+t('; remaining $', '；剩余$')+cost['remaining_usd']+'.',
              t('The original $5 and all holds remain counted once. Estimates are not invoices. Historical simulated accounting in the JSON is NOT current spending or headroom.',
                '原5美元及所有保留项仍各计一次。估算不是发票；JSON里的历史模拟账务不是当前支出或可用余额。'), '',
              t('analysis.json retains exact scores, stage-safety records, criterion diagnostics, all request states and evidence pointers. No global rank or clinical validity is established.',
                'analysis.json保留精确分数、各阶段安全记录、准则诊断、全部请求状态和证据位置。这不建立全球排名或临床有效性。')]
    return '\n'.join(lines)+'\n'


def run(name, scenario='complete', progress=None):
    p.require(scenario in SCENARIOS, 'Only the three fixed inert scenarios are supported')
    folder = directory(name)
    p.require(not folder.exists(), 'Existing or interrupted run is consumed; no overwrite, resume or resend')
    before = preservation(); source = sources()
    BASE.mkdir(mode=0o700, exist_ok=True); folder.mkdir(mode=0o700)
    run_id = 'offline-'+name
    write_new(folder/'started.json', {'version': VERSION, 'run_id': run_id, 'scenario': scenario, 'fixture_only': True,
        'created_at_utc': datetime.now(timezone.utc).isoformat(), 'fixture_clock': FIXTURE_TIME.isoformat(),
        'source_sha256': source, 'parent_sha256': PARENT_SHA, 'planned_requests': 272, 'planned_conversations': 68,
        'saved_state_proves_liveness': False, 'automatic_resume': False})
    dispatched = 0
    with offline(folder/'archive', writing=True) as boundaries:
        reader = CachedFixtureEvidence()
        # Existing frozen historical fixture evidence is never represented as
        # today's ledger. Current actual liabilities are independently pinned.
        old_policy = json.loads(reader.read(g.operator.atomic.liability.POLICY)[0])
        reader.inventory = tuple(sorted(old_policy['ledger_inventory_sha256']))
        calls, faults = SCENARIOS[scenario]
        cfg = p.read(p.ROOT/g.operator.shared.EXAMPLE)
        cfg.update(unit_cap_usd='8.000000', unit_max_calls=calls, intent_max_calls=272)
        cfg['candidate']['model'] = 'fixture-generic-'+name
        with g.fixture_enrollment(reader, lambda: FIXTURE_TIME, cfg, run_id) as entry:
            shutil.copyfile(entry['registration']['path'], folder/'registration.json')
            request = MockConnection.request
            def observe(conn, *args, **kwargs):
                nonlocal dispatched
                dispatched += 1
                if progress and (dispatched == 1 or dispatched % 32 == 0): progress(dispatched, 272)
                return request(conn, *args, **kwargs)
            try:
                with patch.object(MockConnection, 'request', observe): g.run_fixture(run_id, faults=deepcopy(faults))
                closed = g.read_pin(entry['closure'], Path(entry['root']))
                shutil.copyfile(entry['closure']['path'], folder/'closure.json')
                shutil.copyfile(closed['stored_scores']['path'], folder/'stored-scores.json')
                (folder/'archive').mkdir(mode=0o700)
                for file in closed['archive']['artifact_sha256']:
                    shutil.copyfile(Path(closed['archive']['directory'])/file, folder/'archive'/file)
                value = _analysis(folder, before['cost'])
                write_new(folder/'analysis.json', value)
                for language in ('en', 'zh'): new_text(folder/('ANALYSIS_'+language.upper()+'.md'), render(value, language))
            except BaseException as exc:
                # Retain private failure evidence before the fixture contexts
                # clean up. This marker never certifies closure or safe retry.
                copied = {}
                for label, file in (('admission', entry['runtime'].store.path), ('execution', entry['runtime'].path)):
                    if file.exists():
                        target = folder/('interrupted-'+label+'.sqlite'); shutil.copyfile(file, target)
                        copied[target.name] = p.digest(target)
                write_new(folder/'interrupted.json', {'fixture_only': True, 'exception_type': type(exc).__name__,
                    'observed_inert_dispatch_entries': dispatched, 'saved_state_proves_liveness': False,
                    'closed_verified': False, 'resume_allowed': False, 'retained_artifact_sha256': copied})
                raise
        p.require(not boundaries['network_or_credentials'] and before == preservation() and source == sources(),
                  'Real boundary/history/source changed; do not seal')
        receipt = {'version': VERSION, 'run_id': run_id, 'fixture_only': True, 'closed_verified': True,
            'parent': {'path': PARENT, 'sha256': PARENT_SHA}, 'source_sha256': source,
            'artifact_sha256': _files(folder, ARTIFACTS), 'boundaries': deepcopy(boundaries),
            'current_project_budget': before['cost'], 'new_calls': 0, 'new_cost_usd': '0.000000',
            'new_reservations_usd': '0.000000', 'holds_released': False, 'resume_supported': False}
        write_new(folder/'receipt.json', receipt)
    return {'directory': str(folder), 'receipt_sha256': p.digest(folder/'receipt.json'), **summary(value)}


def _check(folder, digest):
    p.require(type(digest) is str and bool(re.fullmatch('[0-9a-f]{64}', digest)), 'Supply the receipt SHA-256 printed at run completion')
    p.require(_files(folder, {'receipt.json'})['receipt.json'] == digest, 'Receipt hash differs')
    receipt = p.read(folder/'receipt.json')
    p.require(receipt['version'] == VERSION and receipt['fixture_only'] is True and receipt['closed_verified'] is True,
              'Exact closed offline fixture receipt required')
    p.require(receipt['parent'] == {'path': PARENT, 'sha256': PARENT_SHA} and receipt['source_sha256'] == sources(), 'Source authority differs')
    p.require(set(receipt['artifact_sha256']) == ARTIFACTS and _files(folder, ARTIFACTS) == receipt['artifact_sha256'], 'Copied evidence or analysis drift')
    return receipt


def report(name, receipt_sha256):
    folder = directory(name); receipt = _check(folder, receipt_sha256)
    before = preservation()
    p.require(receipt['current_project_budget'] == before['cost'], 'Saved budget is not the current pinned project budget')
    with offline(folder/'archive') as counters:
        value = _analysis(folder, before['cost'])
        p.require(value == p.read(folder/'analysis.json'), 'Saved analysis differs from immutable journal replay')
        for lang in ('en', 'zh'):
            p.require((folder/('ANALYSIS_'+lang.upper()+'.md')).read_text() == render(value, lang), 'Bilingual export differs')
    p.require(counters['network_or_credentials'] == counters['private_fixture_sql'] == 0, 'Report activated a runtime')
    p.require(_check(folder, receipt_sha256) == receipt and preservation() == before, 'History/package changed during replay')
    return value


def summary(value):
    return {'run_id': value['run_id'], 'fixture_only': True, 'closed_verified': True,
        'terminal_reason': value['terminal_reason'], 'dispatches': value['dispatches'],
        'planned_requests': value['planned_requests'], 'request_states': value['request_states'],
        'complete': value['aggregation']['complete'], 'planned': value['aggregation']['planned'],
        'missing': value['aggregation']['missing'], 'overall': value['aggregation']['overall'],
        'current_project_budget': value['current_project_budget'], 'new_provider_calls': 0,
        'resume_supported': False, 'saved_state_proves_liveness': False}


def status(name, receipt_sha256=None):
    folder = directory(name)
    if receipt_sha256 is not None: return summary(report(name, receipt_sha256))
    # No hash, no trusted scores; file presence is not process liveness or proof
    # of completion/failure. No writer or automatic recovery is entered.
    return {'name': name, 'verification': 'not_verified', 'directory_present': folder.is_dir(),
        'terminal_receipt_present': (folder/'receipt.json').is_file(),
        'interruption_marker_present': (folder/'interrupted.json').is_file(),
        'closed_verified': False, 'process_state': 'unknown', 'scores': None, 'resume_supported': False,
        'next_step': 'If completed, use the receipt SHA-256 printed by run for verified status/report. Do not restart an existing name.'}
