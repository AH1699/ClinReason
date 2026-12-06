"""One bounded offline annotation-view delivery, preserving historical artifacts."""
from contextlib import ExitStack, redirect_stdout
import http.client
import io
import json
import socket
import sqlite3
import sys
import time
import unittest
from unittest.mock import patch

from benchmark import local_settings
from benchmark.partner_beta import annotation_disagreement_v1 as a
from benchmark.partner_beta import saved_extension_live_v1 as live
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts import annotation_disagreement_v1 as cli
from scripts import partner_beta_handoff_summary_v2 as saved
from scripts.verify_saved_extension_report_v2 import new_text

p = a.p
NATIVE_TURN = '01a1bf1d-bd11-7fc3-b0e4-d69161975a84'
LOG = 'data/audit/annotation_disagreement_v1_tests.txt'
EVIDENCE = 'data/audit/annotation_disagreement_v1_evidence.json'
RECEIPT = 'data/audit/annotation_disagreement_v1_verified.json'
PAIRS = 'data/proposals/annotation_disagreement_v1_pairs.json'
READOUT = 'data/audit/annotation_disagreement_v1_readout.json'
DOCS = {lang: 'docs/ANNOTATION_DISAGREEMENT_V1_'+lang.upper()+'.md' for lang in ('en', 'zh')}
FILES = ('benchmark/partner_beta/annotation_disagreement_v1.py', 'scripts/annotation_disagreement_v1.py',
         'scripts/verify_annotation_disagreement_v1.py', 'tests/test_annotation_disagreement_v1.py')


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, text): self.saved.write(text); sys.stdout.write(text); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def document(readout, language):
    zh = language == 'zh'; t = lambda en, cn: cn if zh else en
    lines = [t('# Annotation evidence and disagreement view', '# 标注证据与分歧对照'), '',
        t('November 8, 2026 · America/Los_Angeles. One offline increment; no paid calls, historical score changes or daily-summary schedule changes.',
          '2026年11月8日，洛杉矶时间。本轮只做离线工程，不调用付费模型，不改历史成绩，也不调整每日摘要的范围或时间。'), '',
        t('Compare two supplied sets only when the case, language, stage, turn, component-definition identity and exact answer capture match. Both absent answers produce an availability-only view, not a same-answer claim.',
          '先核对是不是同一病例版本、同一语言、同一轮次、同一套组件定义和同一份回答，再并排查看两组标注。两边都没有回答时，只显示缺材料，不能声称已经比较了同一回答。'), '',
        t('The twelve paired fixtures reuse the existing six-scenario bilingual example. Only self-authored annotation variations change; no new answer is generated. They are not independent annotators, clinical gold or measured semantic agreement.',
          '12组配对样例沿用上一轮中英文回答，只对自编标注做受控变化，没有生成新回答。它们不是两位独立评审的意见，不是临床金标准，也不能用来报告真实语义一致率。'), '',
        t('Original planned components stay three. Jointly reviewed means both sets supplied a component annotation, including unclear; jointly determinate excludes unclear and unavailable reviews. Whole-answer omission reviews remain distinct from missing answers, truncated captures and unreviewed components.',
          '原计划分母始终是三个组件。“双方有标注”包括待定标注；“双方均有确定标签”不包括待定和材料缺失。通读后明确记录的遗漏，与没有回答、回答截断、没有评审或某项未评，是不同情况。'), '',
        t('Same labels can cite different text; identical citations in another order are not a new disagreement. Both labels, all exact spans and rationales remain visible. No winner, omission inference, grade or scoring-policy adoption is automatic.',
          '标签相同也可能引用不同文字；同一组引用只是换了顺序，不算新增分歧。两边的标签、原文位置和理由都保留，不自动裁定谁对，不从缺材料推断遗漏，也不换算分数。'), '',
        t('## Local commands', '## 本地使用'), '', '```sh',
        'PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --language '+language,
        'PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --example '+('zh-Hans' if zh else 'en')+'/partial_unclear --language '+language,
        'PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --language json', '```', '',
        t('To compare supplied annotations, use --input with a small local project JSON containing exactly left and right. Each envelope contains definition_sha256, turn, and observation in the unchanged observable_components_v1 schema. No provider or partner API is involved.',
          '比较自己提供的标注时，可用 --input 指向项目内的小型JSON，顶层只含 left 和 right。每边都提供 definition_sha256、turn 和 observation，后者沿用 observable_components_v1 的原格式。不涉及模型服务商或合作方接口。'), '',
        t('## Synthetic fixture coverage', '## 合成样例的覆盖情况'), '',
        '| '+t('Fixture', '样例')+' | '+t('Planned', '原计划')+' | '+t('Both annotated', '双方有标注')+' | '+t('Both determinate', '双方确定')+' | '+t('Same labels', '同标签')+' | '+t('Different labels', '异标签')+' |',
        '|---|---:|---:|---:|---:|---:|']
    for entry in readout['comparisons']:
        v = entry['comparison']['coverage']
        lines.append('| '+entry['id']+' | '+' | '.join(str(v[k]) for k in ('original_planned_components', 'jointly_reviewed',
                    'jointly_determinate', 'same_determinate_state', 'different_determinate_states'))+' |')
    lines += ['', t('These are per-pair descriptive counts, not independent samples, a quality score, or a measured agreement rate. No totals are pooled across repeated answers.',
                    '这些只是每组的描述性数量，不是独立样本、质量分或实测一致率。重复使用的回答不合并凑成更大的样本量。'), '',
              t('## Verification and preservation', '## 验证与保留'), '',
              t('Twenty-four tests passed: 15 focused comparison tests and nine unchanged component-validator regressions. Network, credentials, provider/enrollment and SQL seams stayed unused. The exact parent receipt, completed scorecards, old failed/qualified history, actual ledgers and holds are preserved.',
                '24项测试通过：15项对照功能测试，以及9项原组件检查器回归测试。没有触发网络、密钥读取、服务商／运行登记或SQL入口。上一轮凭据、已完成分数表、旧失败与有限通过记录、真实账本和保留项均不变。'),
              '`'+RECEIPT+'` · `'+EVIDENCE+'` · `'+READOUT+'`', '',
              t('No blocker for this offline increment. The next useful milestone is a bounded preliminary review of a few actual unresolved criteria using this view, keeping any proposed boundary separate from adopted scores. This view itself does not perform that review or authorize a successor.',
                '本轮离线工程没有阻碍。下一项有价值的工作，是利用这个视图对少量真实待定条目做初步审阅，并把提出的边界与正式成绩分开保存。本视图本身不作这种裁定，也不自动启动后续工作。'), '',
              t('New spending/reservations/releases: $0. Estimated/reserved exposure $39.923258; available $10.076742 of the same $50. Original $5 and all holds retained once; not an invoice.',
                '新增费用、预留和释放均为0。同一笔50美元额度中，估算及预留占用39.923258美元，剩余10.076742美元。原5美元及其他保留项均保持且不重复计入；这不是发票金额。'), '']
    for scenario in ('opposite_annotations', 'partial_unclear'):
        name = ('zh-Hans' if zh else 'en')+'/'+scenario
        value = next(e['comparison'] for e in readout['comparisons'] if e['id'] == name)
        lines.extend(['', '---', '', '**'+name+'**', '', a.render(value, language)])
    return '\n'.join(lines)+'\n'


def main():
    p.require(all(not (p.ROOT/f).exists() for f in (LOG, EVIDENCE, RECEIPT, PAIRS, READOUT, *DOCS.values())),
              'Preserve any previous attempt or partial export; no overwrite')
    callbacks = {}
    with ExitStack() as stack:
        targets = [('socket', socket, 'socket'), ('create_connection', socket, 'create_connection'),
                   ('https', http.client, 'HTTPSConnection'), ('sqlite', sqlite3, 'connect'),
                   ('read_setting', local_settings, 'read_setting'), ('secure_credential', saved.report.e, 'secure_credential')]
        targets += [(name, live, name) for name in ('prepare', 'seal', 'configure', 'preflight', 'run')]
        for label, obj, name in targets:
            callbacks[label] = stack.enter_context(patch.object(obj, name, side_effect=AssertionError('Offline annotation comparison only')))
        before = a.preservation(); code = {f: p.digest(p.ROOT/f) for f in FILES}
        suite = unittest.defaultTestLoader.loadTestsFromNames(('tests.test_annotation_disagreement_v1', 'tests.test_observable_components_v1'))
        p.require(suite.countTestCases() == 24, 'Exact 15 focused and 9 validator regression tests required')
        stream = Tee(); start = time.monotonic()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        seconds = round(time.monotonic()-start, 3)
        new_text(p.ROOT/LOG, stream.saved.getvalue())
        counts = {name: mock.call_count for name, mock in callbacks.items()}
        preserved = before == a.preservation() and code == {f: p.digest(p.ROOT/f) for f in FILES}
        write_new(p.ROOT/EVIDENCE, {'native_turn': NATIVE_TURN, 'methods': result.testsRun,
            'passed': result.wasSuccessful(), 'failures': len(result.failures), 'errors': len(result.errors),
            'skipped': len(result.skipped), 'seconds': seconds, 'forbidden_callback_counts': counts,
            'source_sha256': code, 'history_preserved': preserved, 'cost': before['cost'], 'new_cost_usd': '0.000000'})
        p.require(result.wasSuccessful() and result.testsRun == 24 and not result.skipped and preserved and not any(counts.values()),
                  'Focused verification failed; retained evidence; no successful export or automatic repair loop')
        pairs = a.paired_examples()
        readout = {'version': a.VERSION+'-synthetic-readout', 'parent': {'path': a.PARENT, 'sha256': a.PARENT_SHA},
                   'synthetic_pairs': True, 'independent_annotators': False, 'semantic_agreement_measured': False,
                   'comparisons': [{'id': x['id'], 'synthetic': True, 'source_example': x['source_example'],
                                    'comparison': a.compare(x['left'], x['right'])} for x in pairs],
                   'new_calls': 0, 'quality_score': None, 'historical_regrade': False}
        output = io.StringIO()
        with redirect_stdout(output): cli.main(['--language', 'json'])
        cli_value = json.loads(output.getvalue())
        expected = next(e['comparison'] for e in readout['comparisons'] if e['id'] == 'en/opposite_annotations')
        p.require(cli_value['comparison'] == expected and 'synthetic' in cli_value['origin'], 'Actual JSON CLI differs')
        counts = {name: mock.call_count for name, mock in callbacks.items()}
        p.require(not any(counts.values()), 'Forbidden boundary was called')
        write_new(p.ROOT/PAIRS, {'version': a.VERSION+'-synthetic-pairs', 'pairs': pairs})
        write_new(p.ROOT/READOUT, readout)
        p.require(p.read(p.ROOT/READOUT) == readout and p.read(p.ROOT/PAIRS)['pairs'] == pairs, 'JSON readback differs')
        for lang, path in DOCS.items():
            new_text(p.ROOT/path, document(readout, lang))
            p.require((p.ROOT/path).read_text() == document(p.read(p.ROOT/READOUT), lang), 'Persisted bilingual render differs')
        p.require(before == a.preservation() and code == {f: p.digest(p.ROOT/f) for f in FILES}, 'History or current sources changed')
        receipt = {'version': a.VERSION+'-verified', 'native_turn': NATIVE_TURN, 'as_of_date': '2026-11-08',
            'timezone': 'America/Los_Angeles', 'parent': {'path': a.PARENT, 'sha256': a.PARENT_SHA,
                                                      'inherited_generic_qualification': before['parent_qualification']},
            'artifact_sha256': {**code, **{f: p.digest(p.ROOT/f) for f in (LOG, EVIDENCE, PAIRS, READOUT, *DOCS.values())}},
            'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
            'tests': {'methods': result.testsRun, 'focused': 15, 'validator_regression': 9, 'passed': True,
                      'seconds': seconds, 'actual_final_json_cli_runs': 1}, 'forbidden_callback_counts': counts,
            'scope': {'criteria': 1, 'components_per_pair': 3, 'languages': 2, 'synthetic_pairs': 12,
                      'original_example_artifact_rewritten': False, 'old_scorecard_repeated': False},
            'independent_annotators': False, 'semantic_agreement_measured': False, 'automatic_adjudication': False,
            'clinical_gold': False, 'scoring_adoption': False, 'historical_regrade': False,
            'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
            'holds_released': False, 'cost': before['cost'], 'daily_summary_changed': False,
            'actual_blocker': None, 'automatic_successor': False,
            'next_useful_milestone': 'Bounded preliminary review of a few unresolved criteria using the evidence view; proposals remain separate from adopted scores.'}
        write_new(p.ROOT/RECEIPT, receipt)
        print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': receipt['tests'],
                          'artifacts': len(receipt['artifact_sha256']), 'protected_files': len(before['files']),
                          'actual_ledgers': len(before['ledgers']), 'boundary_calls': counts, 'cost': before['cost']}))


if __name__ == '__main__': main()
