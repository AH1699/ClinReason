"""Additive read-only closeout route with separate outcome diagnostics."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs, unquote
import argparse
import json
import sqlite3

from scripts import finer_live_v3_closeout as old
from benchmark.partner_beta import finer_outcome_diagnostics_v1 as d

READOUT = 'data/audit/finer_outcome_diagnostics_v1_readout.json'


@contextmanager
def read_only_guard():
    """Pin the legacy reader's two RO journals to immutable read-only access."""
    allowed = {d.p.ROOT / 'work/finer-stage-v3-coordinator' / name for name in ('claims.sqlite', 'finer-execution.sqlite')}
    original = sqlite3.connect; opened = []
    def connect(database, *args, **kwargs):
        uri = urlparse(str(database)); query = parse_qs(uri.query)
        path = Path(unquote(uri.path))
        d.p.require(kwargs.get('uri') is True and uri.scheme == 'file' and path in allowed
                    and query in ({'mode': ['ro']}, {'mode': ['ro'], 'immutable': ['1']}),
                    'Only exact read-only journals')
        opened.append(str(path.relative_to(d.p.ROOT)))
        # The sealed Store.inventory reader supplies mode=ro without immutable.
        # Normalize only this reporting connection; never edit that reader.
        return original(path.as_uri() + '?mode=ro&immutable=1', *args, **kwargs)
    def forbidden(*args, **kwargs): raise AssertionError('Read-only reporting forbids execution, credentials, network and writes')
    with ExitStack() as guards:
        guards.enter_context(patch.object(sqlite3, 'connect', side_effect=connect))
        for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                       'benchmark.local_settings.read_setting', 'benchmark.partner_beta.finer_live_v3.run',
                       'benchmark.partner_beta.finer_production_v2.run_authorized', 'benchmark.partner_beta.finer_atomic_v3.execute'):
            guards.enter_context(patch(target, side_effect=forbidden))
        guards.enter_context(patch.object(Path, 'write_text', side_effect=forbidden))
        guards.enter_context(patch.object(Path, 'write_bytes', side_effect=forbidden))
        yield opened


def build_closed():
    pins, budget = d.preserved()
    with read_only_guard() as opened:
        historical = old.replay()
        saved = d.p.read(d.p.ROOT / d.SAVED_CLOSEOUT)
        d.p.require(historical == {k: v for k, v in saved.items() if k != 'read_only_verification'}, 'Existing closeout replay differs')
        plan = d.p.read(d.p.ROOT / d.frozen.PLAN)['plan']; terminal = d.p.read(d.p.ROOT / d.TERMINAL)
        diagnostics = d.diagnose_closed(plan, terminal)
    d.p.require(d.preserved() == (pins, budget), 'Reporting changed preserved records')
    return {'version': 'finer-live-v3-closeout-v2-read-only', 'fixture_only': False,
            'historical_closeout': historical, 'outcome_diagnostics': diagnostics,
            'read_only_verification': {'sqlite_connections': len(opened), 'opened': opened,
                                       'credentials_network_execution_writes_forbidden': True},
            'source_sha256': {p: pins[p] for p in (d.TERMINAL, d.SAVED_CLOSEOUT, d.frozen.PLAN)},
            'budget_unchanged': budget, 'new_calls': 0, 'new_cost_usd': '0.000000',
            'new_reservations_usd': '0.000000', 'canonical_score_changes': 0,
            'production_activated': False, 'pilot_reopened': False}


def render(value, language='en'):
    d.p.require(language in ('en', 'zh'), 'English or Chinese report required')
    zh = language == 'zh'; rows = value['outcome_diagnostics']['outcomes']; summary = value['outcome_diagnostics']
    d.p.require(value['fixture_only'] is False and summary['fixture_only'] is False and summary['planned'] == 16
                and summary['historical_state_counts'] == {'accepted': 13, 'unknown': 1}
                and (summary['local_contract_valid_count'], summary['local_contract_invalid_count'],
                     summary['local_contract_not_assessable_count']) == (13, 0, 3)
                and summary['diagnostic_assessment_states'] == {'graded': 12, 'unresolved_anchor': 31},
                'This renderer describes only the exact closed measured unit')
    lines = ['# ' + ('已关闭测试的响应分类' if zh else 'Response classification for the closed test'), '',
        ('这是实际已关闭单元的只读重放，不是新实验。旧状态、失败原因、判分和费用原样保留。'
         if zh else 'Read-only replay of the real closed unit, not a new experiment. Historical states, reasons, judgments and billing remain unchanged.'), '',
        ('计划16项，13项原先接受、1项不确定、2项未执行。13份完整响应均通过既有本地验证；其余3项不可评估，不算无效输出或零分。'
         if zh else '16 planned slots: 13 historically accepted, one unknown and two never reached. All 13 complete captures pass the existing local validator; the remaining three are not assessable, not invalid outputs or zero scores.'), '',
        ('| 位置 | 历史状态 | 捕获 | 供应商完成及身份 | 本地合同 | 严格响应规则 | 用量状态 |' if zh else
         '| Slot | Historical state | Capture | Provider completed and matched | Local contract | Strict response rules | Usage |'),
        '|---|---|---|---|---|---|---|']
    label = lambda x: ('不可评估' if zh else 'not assessable') if x is None else ('是' if zh else 'yes') if x else ('否' if zh else 'no')
    for r in rows:
        state = r['historical']['state'] if r['historical'] else 'never_reached'
        lines.append('| ' + ' | '.join((str(r['position']), state, r['capture']['outcome'],
            label(r['provider']['completed_response_observed']), label(r['local_contract']['valid']),
            label(r['strict_fixed_pilot']['body_meets_unchanged_decoder_rules']), r['usage']['status'])) + ' |')
    lines += ['', ('诊断条目状态（包含一次已完成重复评审，不是独立样本）：' if zh else
                   'Diagnostic assessment states (including the completed repeat, not independent samples):'),
              '`' + json.dumps(summary['diagnostic_assessment_states'], sort_keys=True) + '`', '',
        ('本次真实响应没有出现“本地有效但严格试验不接受”的区间／边界待定结果。该区别由有限内存样例检验，不能把样例数量当作实测发生率。'
         if zh else 'No captured real response in this unit exhibits a valid interval/boundary response rejected solely by the strict pilot. Bounded in-memory fixtures demonstrate that distinction; fixture counts are not measured prevalence.'), '',
        ('位置13仍不确定，没有状态码、用量或正文。不能补推当时捕获的异常，也不能改说确定未发送。位置14–15未执行，不构成补发权限。'
         if zh else 'Slot 13 remains unknown, with no HTTP status, usage or body. The missing caught exception cannot be inferred, nor can this be relabelled definitely unsent. Slots 14–15 were not reached; this is not resend authority.'), '',
        ('本地验证只检查既有格式、身份、证据范围和条目约束，不证明语义、临床正确或服务商强制执行所有schema。严格试验、全轮成功及重复一致性结论均未改变。'
         if zh else 'Local validation checks the existing format, identity, evidence ranges and row constraints—not semantic/clinical correctness or provider enforcement of every schema keyword. Strict pilot rules, whole-unit success and repeatability conclusions remain unchanged.'), '',
        ('总分96.65及分类成绩不变。新增调用、费用和预留为零；同一个累计50美元上限下，占用35.923258美元、剩余14.076742美元。所有旧保留项及7.10美元整轮预留不释放。'
         if zh else 'Overall 96.65 and topic scores are unchanged. New calls, cost and reservations are zero. The same cumulative $50 cap retains $35.923258 exposure and $14.076742 available, with all historical holds and the $7.10 envelope retained.'), '',
        '[JSON](../../' + READOUT + ')', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--language', choices=('en', 'zh', 'json'), default='json')
    args = cli.parse_args(); value = build_closed()
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) if args.language == 'json' else render(value, args.language))
