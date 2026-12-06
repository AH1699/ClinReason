"""Same twelve acceptance methods; corrected artifact namespace/setup only."""
import shutil
from unittest.mock import patch

from tests import test_portable_saved_v1 as original
from scripts import recover_portable_saved_v1 as recovery

s=original.s
BASE=s.p.ROOT/'data/fixtures/portable_saved_v1_corrected_inputs'
RESULTS=original.RESULTS
RECOVERY_SHA='c3e76f68e9f3b543e7662db758446ae1bd4074986a6f9f8b5d5fbece7a16b9f4'


class PortableSavedCorrectedTests(original.PortableSavedTests):
    @classmethod
    def setUpClass(cls):
        p=s.p
        p.require(p.digest(p.ROOT/recovery.PROOF)==RECOVERY_SHA,'Independent relocation proof changed')
        proof=p.read(p.ROOT/recovery.PROOF)
        recovered=p.ROOT/proof['destination']
        p.require(BASE.exists() and set(BASE.iterdir())=={recovered}
                  and recovery.marks(recovered,proof['relative_file_sha256'])==proof['destination_marks'],
                  'Only reconciled, unchanged recovered input may exist before the one test set')
        p.require(recovery.ledgers()==proof['original_24_ledger_sha256']
                  and s.preservation()['ledgers']==proof['original_24_ledger_sha256'],
                  'Original unchanged inventory must pass before tests')
        # Inherited test bodies refer to original.BASE. Scoped setup correction,
        # not edits to the failed source or any product/trust/scoring function.
        context=patch.object(original,'BASE',BASE);context.start();cls.addClassCleanup(context.stop)
        cls.catalog=s.catalog();cls.sources=cls.catalog['inputs']
        cls.fixture_sources=[x for x in cls.sources if x['kind']=='fixture_archive']
        cls.measured_source=next(x for x in cls.sources if x['kind']=='measured_readout')
        cls.inputs={};cls.reports={}
        for source in cls.fixture_sources:
            run=source['run_id'];source_folder=p.ROOT/source['original_input'];copy=BASE/('relocated-'+run)
            if copy==recovered:
                p.require(recovery.marks(copy,proof['relative_file_sha256'])==proof['destination_marks'],
                          'Reuse the exact recovered copy; do not overwrite or recopy')
            else:
                p.require(not copy.exists(),'No repeat/overwrite of an existing test input')
                shutil.copytree(source_folder,copy)
            cls.inputs[run]=copy;cls.reports[run]=s.report(copy,source['receipt_file_sha256'])
        copy=BASE/'renamed-measured.json';p.require(not copy.exists(),'Measured test copy already exists')
        shutil.copyfile(p.ROOT/cls.measured_source['original_input'],copy)
        cls.measured_path=copy
        cls.measured=s.report(copy,cls.measured_source['receipt_file_sha256'],'measured_readout')
        a,b=cls.fixture_sources[1:]
        cls.comparison=s.compare(cls.inputs[a['run_id']],cls.inputs[b['run_id']],a['receipt_file_sha256'],b['receipt_file_sha256'])
        RESULTS.update(fixture_reports={run:{'complete':v['report']['aggregation']['complete'],
            'planned':v['report']['aggregation']['planned'],'missing':v['report']['aggregation']['missing'],
            'request_states':v['report']['request_states']} for run,v in cls.reports.items()},
            measured_common=cls.measured['report']['cumulative']['common_complete_conversations'],
            measured_planned=cls.measured['report']['cumulative']['planned_conversations'],
            measured_new_replay=cls.measured['immutable_journal_replay'],
            common_complete=cls.comparison['report']['common']['common_complete'],
            overall_difference=cls.comparison['report']['common']['overall_difference'])
