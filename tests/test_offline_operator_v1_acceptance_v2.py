"""One harness correction; reuse the already completed full fixture, never resend."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json

from tests import test_offline_operator_v1 as original

o = original.o
FULL_RECEIPT_SHA = '23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644'


class RecoveredOfflineOperatorTests(original.OfflineOperatorTests):
    @classmethod
    def setUpClass(cls):
        cls.before = o.preservation(); cls.outputs = {}; cls.reports = {}
        failed = o.p.read(o.p.ROOT/'data/audit/offline_operator_v1_evidence.json')
        o.p.require(not failed['passed'] and failed['tests_run'] == 0 and failed['errors'] == 1
                    and failed['protected_history_unchanged'], 'Preserved first harness failure required')
        for file, digest in failed['source_sha256'].items():
            o.p.require(o.p.digest(o.p.ROOT/file) == digest, 'Original failed source must remain intact')
        name = original.NAMES['complete']
        print('Reuse closed full fixture; NO second full execution.', flush=True)
        value = o.report(name, FULL_RECEIPT_SHA)
        result = {'directory': str(o.directory(name)), 'receipt_sha256': FULL_RECEIPT_SHA, **o.summary(value)}
        cls.reports['complete'] = value; cls.outputs['complete'] = result
        original.RESULTS['complete'] = result
        for scenario in ('unknown', 'interval'):
            name = original.NAMES[scenario]
            print('Executing previously unrun CLI inert scenario: '+scenario, flush=True)
            output, progress = io.StringIO(), io.StringIO()
            with redirect_stdout(output), redirect_stderr(progress):
                result = original.cli.main(['run', '--name', name, '--scenario', scenario])
            print(progress.getvalue(), end='', flush=True)
            assert json.loads(output.getvalue()) == result
            cls.outputs[scenario] = result
            cls.reports[scenario] = o.report(name, result['receipt_sha256'])
            original.RESULTS[scenario] = result
