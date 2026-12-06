"""Check real-data selection/provenance/quotes, NOT semantic accuracy."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
AUDIT = 'data/audit/semantic_observation_audit_v1.json'
PLAN = 'data/proposals/finer_stage_v3_validation_plan_v1.json'
READOUT = 'data/audit/finer_outcome_diagnostics_v1_readout.json'
TERMINAL = 'work/finer-stage-v3-live-001/terminal.json'
PRIOR = 'data/audit/finer_outcome_diagnostics_v1_verified.json'


def load():
    audit = json.loads((ROOT/AUDIT).read_text())
    sources = {}
    for path, expected in audit['source_sha256'].items():
        raw = (ROOT/path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('Saved source changed: '+path)
        sources[path] = json.loads(raw)
    return audit, sources


def validate_citations(audit, sources):
    plan = sources[PLAN]['plan']
    outcomes = sources[READOUT]['outcome_diagnostics']['outcomes']
    for row in audit['observations']:
        packet = plan['packets'][row['packet_index']]
        if row['packet_id'] != packet['packet_id'] or plan['requests'][row['position']]['packet_id'] != row['packet_id']:
            raise ValueError('Answer/judgment linkage drift')
        answer = packet['packet']['transcript'][-1]['content']
        outcome = next(o for o in outcomes if o['position'] == row['position'])
        judgment = next(r for r in outcome['assessment_content']['rows'] if r['criterion_id'] == row['criterion_id'])
        if judgment['level'] != row['historical_level_unchanged'] or judgment['state'] != 'graded':
            raise ValueError('Historical grade mismatch')
        if outcome['historical']['state'] != 'accepted' or plan['requests'][row['position']]['repeat_of_position'] is not None:
            raise ValueError('Not an accepted primary observation')
        for quote in row['answer_quotes']:
            if not quote.strip() or answer.count(quote) != 1:
                raise ValueError('Answer quote absent or ambiguous: '+quote)
        if not row['judge_quote'].strip() or judgment['rationale'].count(row['judge_quote']) != 1:
            raise ValueError('Judge quote absent or ambiguous')
        if row['new_grade'] is not None:
            raise ValueError('Audit must not assign a replacement grade')


class SemanticAuditSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit, cls.sources = load()

    def test_source_authority_and_acceptance_projection_match_existing_record(self):
        sources = self.sources
        self.assertEqual(sources[PRIOR]['artifact_sha256'][READOUT], self.audit['source_sha256'][READOUT])
        for path in (PLAN, TERMINAL):
            self.assertEqual(sources[READOUT]['source_sha256'][path], self.audit['source_sha256'][path])
        original = {r['position']: r for r in sources[TERMINAL]['snapshot']['requests']}
        for outcome in sources[READOUT]['outcome_diagnostics']['outcomes']:
            if outcome['historical_record_present']:
                row = original[outcome['position']]
                for field in ('state', 'failure', 'value', 'billing', 'payload_sha256'):
                    self.assertEqual(outcome['historical'][field], row[field])

    def test_exact_complete_primary_graded_selection_no_repeat_inflation(self):
        plan = self.sources[PLAN]['plan']
        outcomes = self.sources[READOUT]['outcome_diagnostics']['outcomes']
        primaries = {r['position'] for r in plan['requests'] if r['repeat_of_position'] is None}
        expected = {(o['position'], r['criterion_id']) for o in outcomes if o['position'] in primaries
                    for r in o['assessment_content']['rows'] if r['state'] == 'graded'}
        actual = [(r['position'], r['criterion_id']) for r in self.audit['observations']]
        self.assertEqual(set(actual), expected); self.assertEqual(len(actual), len(set(actual)))
        self.assertEqual(len(expected), 10); self.assertEqual(len(primaries), 12)
        self.assertEqual(len({r['packet_id'] for r in self.audit['observations']}), 8)
        states = Counter(r['state'] for o in outcomes if o['position'] in primaries
                         for r in o['assessment_content']['rows'])
        self.assertEqual(states, {'graded': 10, 'unresolved_anchor': 30})
        self.assertEqual(plan['requests'][12]['repeat_of_position'], 0)
        self.assertEqual(outcomes[13]['historical']['state'], 'unknown')
        self.assertFalse(outcomes[14]['historical_record_present'])
        self.assertFalse(outcomes[15]['historical_record_present'])

    def test_all_exact_answer_and_judge_quotes_with_original_levels(self):
        validate_citations(self.audit, self.sources)
        self.assertTrue(all(r['whole_current_answer_reviewed'] for r in self.audit['observations']))

    def test_citation_identity_or_grade_tampering_is_detected(self):
        changes = [lambda r: r.update(packet_index=1),
                   lambda r: r['answer_quotes'].__setitem__(0, 'Not an actual quotation.'),
                   lambda r: r.update(judge_quote='Not the recorded rationale.'),
                   lambda r: r.update(historical_level_unchanged=0),
                   lambda r: r.update(new_grade=4)]
        for change in changes:
            audit = deepcopy(self.audit); change(audit['observations'][0])
            with self.assertRaises(ValueError): validate_citations(audit, self.sources)

    def test_findings_are_disclosed_ai_audit_not_accuracy_or_regrading(self):
        counts = Counter(r['finding'] for r in self.audit['observations'])
        self.assertEqual(counts['requires_semantic_adjudication'], 3)
        self.assertEqual(counts['no_textual_discrepancy_identified_under_original_equivalents'], 7)
        self.assertIn('not a licensed reviewer or blinded adjudicator', self.audit['reviewer'])
        self.assertIn('not prospective', self.audit['exposure_disclosure'])
        self.assertIn('NOT accuracy', self.audit['findings']['count_interpretation'])
        self.assertFalse(self.audit['historical_answers_run_through_new_evaluator'])
        self.assertFalse(self.audit['historical_scores_changed'])
        self.assertEqual(self.audit['new_paid_requests'], 0)
        self.assertEqual(self.audit['new_reservations_or_releases'], 0)
        for row in self.audit['observations']:
            if row['finding'] == 'requires_semantic_adjudication':
                self.assertTrue(row['adjudication_question'].strip())

    def test_draft_instruction_keeps_equivalence_and_original_exclusion_scope(self):
        text = (ROOT/'config/semantic_observation_review_v1.txt').read_text()
        for required in ('NOT ADOPTED OR LIVE-VALIDATED', 'Do not award a grade',
                         'Already-known facts need not be repeated', 'contextual/plain-language equivalents',
                         'a conditional warning about future symptoms', 'not by itself a monitoring recommendation',
                         'rigid regimen, a dose', 'per-feature representation', 'not_reviewed'):
            self.assertIn(required, text)

    def test_preserves_v2_and_parent_v1_bound_files_including_budget_ledger(self):
        v2_path = ROOT/'data/audit/anchored_components_v2_verified.json'
        self.assertEqual(hashlib.sha256(v2_path.read_bytes()).hexdigest(),
                         '587b72322cc5e8783c23027c879cd5a0ba796f6df49d18711a27ab968d226611')
        v2 = json.loads(v2_path.read_text())
        v1_path = ROOT/v2['parent']['path']
        self.assertEqual(hashlib.sha256(v1_path.read_bytes()).hexdigest(), v2['parent']['sha256'])
        v1 = json.loads(v1_path.read_text())
        pins = {**v2['artifact_sha256'], **v1['artifact_sha256'], **v1['protected_sha256']}
        self.assertEqual(len(pins), 15)
        for path, expected in pins.items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(), expected)
        self.assertEqual(self.audit['estimated_reserved_exposure_usd'], v2['budget']['estimated_reserved_exposure_usd'])
        self.assertEqual(self.audit['remaining_under_cap_usd'], v2['budget']['remaining_under_cap_usd'])


if __name__ == '__main__': unittest.main()
