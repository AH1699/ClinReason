"""One finite offline verification/export of the frozen actual-answer review."""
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
from benchmark.partner_beta import preliminary_annotation_review_v1 as a
from benchmark.partner_beta import saved_extension_live_v1 as live
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts import preliminary_annotation_review_v1 as cli
from scripts import partner_beta_handoff_summary_v2 as saved
from scripts.verify_saved_extension_report_v2 import new_text

p = a.p
NATIVE_TURN = '01a1bf2a-5db7-76f0-abf4-bd7f5baf9c40'
LOG = 'data/audit/preliminary_annotation_review_v1_tests.txt'
EVIDENCE = 'data/audit/preliminary_annotation_review_v1_evidence.json'
RECEIPT = 'data/audit/preliminary_annotation_review_v1_verified.json'
READOUT = 'data/audit/preliminary_annotation_review_v1_readout.json'
DOCS = {lang: 'docs/PRELIMINARY_ANNOTATION_REVIEW_V1_'+lang.upper()+'.md' for lang in ('en', 'zh')}
FILES = ('benchmark/partner_beta/preliminary_annotation_review_v1.py',
         'scripts/preliminary_annotation_review_v1.py', 'scripts/verify_preliminary_annotation_review_v1.py',
         'tests/test_preliminary_annotation_review_v1.py', a.SELECTION, a.NOTES)


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, text): self.saved.write(text); sys.stdout.write(text); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def document(value, language):
    zh = language == 'zh'
    lines = [a.render(value, language), '',
             '## 验证与本地查看' if zh else '## Verification and local display', '',
             ('12项聚焦测试通过。它们检查来源绑定、引用位置、材料／评审缺失、结构错误拒绝及双语输出，'
              '不是对临床正确性或五档量表的验证。缺材料等测试只是在临时副本上改动状态，不算新增真实观察。'
              '11个网络、密钥、SQL和运行登记入口的调用计数均为零。'
              '1410个受保护历史文件、原1659文件运行目录，以及24份真实账本保持不变。'
              '旧的有限通过记录也原样保留。'
              if zh else
              'Twelve focused tests passed for source identity, citation spans, missing evidence/reviews, '
              'structural rejection and bilingual rendering—not clinical correctness or a five-level scale. '
              'Unavailable-evidence tests use temporary structural copies, not additional real observations. '
              'All 11 network, credential, SQL and enrollment callback counts were zero. '
              'The 1,410 protected historical files, original 1,659-file run tree and all 24 actual ledgers '
              'remain unchanged, including the earlier qualified verification history.'), '',
             '```sh', 'PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.preliminary_annotation_review_v1 --language '+language,
             'PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.preliminary_annotation_review_v1 --language json', '```', '',
             ('保存记录：' if zh else 'Saved records: ')+', '.join('`'+x+'`' for x in (READOUT, EVIDENCE, RECEIPT)), '']
    return '\n'.join(lines)+'\n'


def main():
    p.require(all(not (p.ROOT/f).exists() for f in (LOG, EVIDENCE, RECEIPT, READOUT, *DOCS.values())),
              'Preserve any prior attempt or partial export; no overwrite')
    callbacks = {}
    with ExitStack() as stack:
        targets = [('socket', socket, 'socket'), ('create_connection', socket, 'create_connection'),
                   ('https', http.client, 'HTTPSConnection'), ('sqlite', sqlite3, 'connect'),
                   ('read_setting', local_settings, 'read_setting'), ('secure_credential', saved.report.e, 'secure_credential')]
        targets += [(name, live, name) for name in ('prepare', 'seal', 'configure', 'preflight', 'run')]
        for label, obj, name in targets:
            callbacks[label] = stack.enter_context(patch.object(obj, name, side_effect=AssertionError('Offline preliminary review only')))
        before = a.preservation(); sources = {f: p.digest(p.ROOT/f) for f in FILES}
        p.require(sources[a.SELECTION] == a.SELECTION_SHA and sources[a.NOTES] == a.NOTES_SHA, 'Frozen selection/notes changed')
        suite = unittest.defaultTestLoader.loadTestsFromName('tests.test_preliminary_annotation_review_v1')
        p.require(suite.countTestCases() == 12, 'Exactly twelve focused methods required')
        stream = Tee(); start = time.monotonic()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        seconds = round(time.monotonic()-start, 3)
        new_text(p.ROOT/LOG, stream.saved.getvalue())
        counts = {name: mock.call_count for name, mock in callbacks.items()}
        preserved = before == a.preservation() and sources == {f: p.digest(p.ROOT/f) for f in FILES}
        write_new(p.ROOT/EVIDENCE, {'native_turn': NATIVE_TURN, 'methods': result.testsRun,
            'passed': result.wasSuccessful(), 'failures': len(result.failures), 'errors': len(result.errors),
            'skipped': len(result.skipped), 'seconds': seconds, 'forbidden_callback_counts': counts,
            'source_sha256': sources, 'history_preserved': preserved,
            'scope': 'Two actual saved answers; mutations are in-memory structural checks, not new observations or semantic validation.',
            'old_synthetic_example_or_scorecard_suite_repeated': False,
            'cost': before['cost'], 'new_cost_usd': '0.000000'})
        p.require(result.wasSuccessful() and result.testsRun == 12 and not result.skipped and preserved and not any(counts.values()),
                  'Focused verification failed; preserve evidence, no successful export or automatic repair loop')
        value = a.build()
        output = io.StringIO()
        with redirect_stdout(output): cli.main(['--language', 'json'])
        p.require(json.loads(output.getvalue()) == value, 'Actual final JSON CLI differs')
        write_new(p.ROOT/READOUT, value)
        restored = p.read(p.ROOT/READOUT)
        p.require(restored == value, 'Saved JSON readback differs')
        a.validate(restored)
        for lang, path in DOCS.items():
            new_text(p.ROOT/path, document(value, lang))
            p.require((p.ROOT/path).read_text() == document(restored, lang), 'Persisted bilingual render differs')
        counts = {name: mock.call_count for name, mock in callbacks.items()}
        p.require(not any(counts.values()) and before == a.preservation()
                  and sources == {f: p.digest(p.ROOT/f) for f in FILES}, 'Offline boundaries, sources or history changed')
        receipt = {'version': a.VERSION+'-verified', 'native_turn': NATIVE_TURN,
            'as_of_date': '2026-11-08', 'timezone': 'America/Los_Angeles',
            'parent': {'path': a.PARENT, 'sha256': a.PARENT_SHA,
                       'inherited_generic_qualification': before['parent_qualification']},
            'artifact_sha256': {**sources, **{f: p.digest(p.ROOT/f) for f in (LOG, EVIDENCE, READOUT, *DOCS.values())}},
            'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
            'original_candidate_tree': {'files': before['original_candidate_tree'][0], 'sha256': before['original_candidate_tree'][1],
                                        'authority_path': a.CLOSEOUT, 'authority_sha256': before['files'][a.CLOSEOUT]},
            'tests': {'methods': result.testsRun, 'focused': 12, 'passed': True, 'seconds': seconds,
                      'old_synthetic_or_scorecard_suite_repeated': False, 'actual_final_readonly_json_cli_runs': 1},
            'forbidden_callback_counts': counts,
            'selection': {'path': a.SELECTION, 'sha256': a.SELECTION_SHA, 'before_saved_answer_inspection': True,
                          'blinded_to_all_project_history': False},
            'coverage': value['coverage'], 'historical_primary_state_counts': value['historical_primary_state_counts'],
            'single_assistant_preliminary_interpretation': True, 'prior_judge_rationales_visible': True,
            'second_reviewer': None, 'independent_agreement': False, 'semantic_validation': False, 'clinical_gold': False,
            'scoring_adoption': False, 'historical_regrade': False, 'new_answers_generated': 0, 'source_expansion': False,
            'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
            'cost': before['cost'], 'daily_summary_changed': False, 'automatic_successor': False,
            'actual_engineering_blocker': None, 'remaining_semantic_gap': value['boundary_gap'],
            'next_decision': 'Contrasting omission/partial-function evidence and explicit severity adjudication are needed before a future ordinal boundary; not supplied or adopted by this fixed positive pair.'}
        write_new(p.ROOT/RECEIPT, receipt)
        print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': receipt['tests'],
                          'coverage': value['coverage'], 'artifacts': len(receipt['artifact_sha256']),
                          'protected_files': len(before['files']), 'candidate_tree_files': before['original_candidate_tree'][0],
                          'actual_ledgers': len(before['ledgers']), 'boundary_calls': counts, 'cost': before['cost']}))


if __name__ == '__main__': main()
