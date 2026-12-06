"""Read-only current project anchor, including all stopped implementation history."""
from copy import deepcopy
import sys

from . import runner as r
from .partner_liability_binding_v1 import DiskEvidence
from scripts.partner_beta_evidence import tree_hash
from scripts.recover_portable_saved_v1 import marks

SELF = 'benchmark/partner_beta/canonical_runtime_audit_v1.py'
PARENT = 'data/audit/portable_saved_v1_corrected_verified.json'
PARENT_SHA = 'df1c26015f8221e3a3185d0700317e607179cd9b581c3d801eb7e6f1871e6a79'
PINS = {
    'data/audit/local_producer_witness_v1_failed.json': 'd496d0021e2ace101b359054747c5ba0630facef5428067ecb38b04050ddb5b1',
    'data/audit/local_producer_witness_v1_failure_closeout.json': 'cb018a0482b7614cef5ccd980e9fe66a5ba0426ddb20824fc110eaa4702edcc6',
    'data/audit/local_producer_witness_v1_corrected_failed.json': 'ed2f8539e9f2e73462621fb7e2735d67ca8c62c3c3a8a7957ce21f1b586562a4',
    'data/audit/closed_outcome_report_v1_failed.json': 'f0bb09efd1c85d4ffc74cc5de1382999f8449b2c94c59b0f7de1aff53dfbde01',
    'data/audit/closed_outcome_report_v1_evidence.json': '316df850d251cb8921b4dec977e1cbe87bcbf241fd4fa24b13d07f08f9851c73',
    'data/audit/closed_outcome_report_v1_tests.txt': '22e3dfe69ec8d291d7ebe0e9d9a6ab15691a0f5b15c49de8ce5cd7296644a8d3',
    'data/audit/producer_authority_decision_v1.json': 'dd8eddce900debd63005262ee55eb9bca6c01e9c8ecaff1c56b570a91321bba3',
    'CLOSED_OUTCOME_REPORT_V1_EN.md': 'dbe353d8ffd80d388932752f55e465fa1a91c5b873fade789b9f0b98ca6ee26e',
    'CLOSED_OUTCOME_REPORT_V1_ZH.md': '2708a0fb63525474a8be5916600e95593e66e04cd3cdf77801a9cb112cc50ade',
    'BETA_OPERATOR_GUIDE_UNBOUND_EN.md': '09b674eacc69a709da6a649ff03bae8b3ba90600e8dfe8d32803cbcfda763ab0',
    'BETA_OPERATOR_GUIDE_UNBOUND_ZH.md': '72444033a49ace13a367ab36238e0941c69a358a004343554d90dd5e54a533f8',
    'DEVELOPMENT_QUEUE_UNBOUND.md': '96175ad55aa882f7a16131928caa9653f0128f52e208e42179b1182def74a3c9',
}


def preservation():
    r.require(r.digest(r.ROOT / PARENT) == PARENT_SHA, 'Successful portable authority changed')
    parent = r.read(r.ROOT / PARENT)
    files = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'],
             **parent['failed_attempt_sha256'], PARENT: PARENT_SHA, **PINS}
    for path, digest in PINS.items():
        r.require(r.digest(r.ROOT / path) == digest, 'Stopped source/history changed: ' + path)
    witness = r.read(r.ROOT / 'data/audit/local_producer_witness_v1_corrected_failed.json')
    failed = r.read(r.ROOT / 'data/audit/closed_outcome_report_v1_failed.json')
    files.update(witness['artifact_sha256'])
    files.update(failed['source_sha256'])
    r.require(all(r.digest(r.ROOT / path) == digest for path, digest in files.items()), 'Protected bytes changed')
    ledgers = {name: r.digest(r.ROOT / name) for name in DiskEvidence().ledgers()}
    r.require(len(ledgers) == 24 and ledgers == parent['actual_ledger_inventory_sha256'], 'Actual ledger inventory changed')
    tree = tree_hash(r.ROOT / 'work/partner-beta-gemini-v2/run-001')
    r.require(tree == (parent['original_candidate_tree']['files'], parent['original_candidate_tree']['sha256']), 'Candidate tree changed')
    recovery = r.read(r.ROOT / parent['relocation']['path'])
    r.require(marks(r.ROOT / recovery['destination'], recovery['relative_file_sha256']) == recovery['destination_marks'],
              'Recovered 13-file package identity changed')
    r.require(not any('local_producer_witness' in name or 'closed_outcome_report' in name for name in sys.modules),
              'Stopped implementation imported')
    for name in ('data/provenance/local_producer_witness_v1', 'data/fixtures/local_producer_witness_v1/beta-witness-001',
                 'data/audit/local_producer_witness_v1_corrected_execution_intent.json'):
        r.require(not (r.ROOT / name).exists(), 'Stopped lifecycle activated')
    return {'files': files, 'ledgers': ledgers, 'candidate_tree': tree, 'cost': deepcopy(parent['cost'])}


def budget_anchor(snapshot):
    return {'cost': deepcopy(snapshot['cost']), 'actual_ledger_file_sha256': deepcopy(snapshot['ledgers']),
            'protected_history_sha256': r.sha(snapshot['files']), 'candidate_tree': list(snapshot['candidate_tree']),
            'current_actual_budget_read_only': True, 'fictional_accounting_is_separate': True}
