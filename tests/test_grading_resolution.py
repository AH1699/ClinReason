from contextlib import redirect_stdout
from copy import deepcopy
import io
import itertools
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from benchmark.partner_beta import grading_resolution_v1 as g


class GradingResolutionTests(unittest.TestCase):
    def packet(self, polarity='required_function'):
        definition = {'version': g.VERSION, 'composition': {'compound': 'ALL'}, 'components': {'compound': [
            {'id': 'a', 'definition': 'First obligation', 'target_polarity': polarity},
            {'id': 'b', 'definition': 'Second obligation', 'target_polarity': polarity}]}}
        return g.prepare(definition, 'Host supplied context.', 'First claim.\nOpposite claim.', 'en')

    def review(self, packet, states):
        entries = packet['catalog']['entries']
        ids = {e['text']: e['id'] for e in entries if e['example_id'] == 'answer'}
        rows = []
        for oid, state in zip(('a','b'), states):
            rows.append({'id': oid, 'state': state,
                         'support_ids': [ids['First claim.']] if state in ('supported','conflicted') else [],
                         'opposition_ids': [ids['Opposite claim.']] if state in ('opposed','conflicted') else [],
                         'rationale': 'Authored structural fixture, not semantic truth.'})
        return {'binding_sha256': packet['binding_sha256'], 'whole_answer_reviewed': True, 'obligations': rows}

    def test_partial_is_neither_complete_nor_wholly_absent(self):
        p=self.packet();v=g.inspect(p,self.review(p,['supported','absent']))
        self.assertEqual(v['functions']['compound']['state'],'partial')
        self.assertIsNone(v['numeric_grade']);self.assertIsNone(v['component_points'])
        self.assertFalse(v['semantic_truth_verified'])

    def test_unclear_conflicted_opposed_and_absent_stay_distinct(self):
        p=self.packet()
        for states,want in [(['unclear','supported'],'unresolved'),(['conflicted','supported'],'conflicted'),
                            (['opposed','supported'],'opposed'),(['absent','absent'],'absent'),
                            (['supported','supported'],'complete')]:
            self.assertEqual(g.inspect(p,self.review(p,states))['functions']['compound']['state'],want)

    def test_harmful_predicate_support_never_awards_credit(self):
        p=self.packet('harmful_predicate');v=g.inspect(p,self.review(p,['supported','supported']))
        self.assertEqual(v['functions']['compound']['target_polarities'],['harmful_predicate'])
        self.assertIsNone(v['numeric_grade'])

    def test_unsupported_composition_is_not_silently_treated_as_all(self):
        p=self.packet();d=deepcopy(p['definition']);d['composition']['compound']='ANY'
        with self.assertRaisesRegex(ValueError,'Explicit ALL'):
            g.prepare(d,p['context'],p['answer'],'en')

    def test_missing_vector_and_partial_read_cannot_be_omission(self):
        p=self.packet();review=self.review(p,['absent','absent'])
        for mutate in (lambda r:r['obligations'].pop(),lambda r:r.update(whole_answer_reviewed=False)):
            r=deepcopy(review);mutate(r)
            with self.assertRaises(ValueError):g.inspect(p,r)

    def test_answer_context_language_rubric_drift_cannot_reuse_review(self):
        p=self.packet();r=self.review(p,['supported','absent'])
        for change in ('answer','context','language','definition'):
            q=deepcopy(p)
            if change=='definition':q['definition']['components']['compound'][0]['definition']='Changed'
            else:q[change]='Changed'
            with self.assertRaises(ValueError):g.inspect(q,r)
        q=g.prepare(p['definition'],p['context'],'A new answer.','en')
        with self.assertRaises(ValueError):g.inspect(q,r)

    def test_context_evidence_cannot_impersonate_answer_and_no_fake_quote(self):
        p=self.packet();r=self.review(p,['supported','absent'])
        r['obligations'][0]['support_ids']=[next(e['id'] for e in p['catalog']['entries'] if e['example_id']=='context')]
        with self.assertRaises(ValueError):g.inspect(p,r)
        q=deepcopy(p);q['catalog']['entries'][0]['text']='Invented'
        with self.assertRaises(ValueError):g.inspect(q,self.review(p,['supported','absent']))

    def test_no_same_span_conflict_or_hidden_grade(self):
        p=self.packet();r=self.review(p,['conflicted','absent'])
        r['obligations'][0]['opposition_ids']=r['obligations'][0]['support_ids']
        with self.assertRaises(ValueError):g.inspect(p,r)
        r=self.review(p,['supported','absent']);r['obligations'][0]['score']=1
        with self.assertRaises(ValueError):g.inspect(p,r)

    def test_adv_branch_is_total_over_consistent_stipulations_without_forced_penalty(self):
        keys=('relevant','critical_defeat','contradiction','actionable_verified_route','path_complete',
              'data_complete','record_complete','reason_complete','unsupported_external_action')
        tested=0
        for values in itertools.product((False,True),repeat=len(keys)):
            facts=dict(zip(keys,values))
            if facts['path_complete'] and not facts['actionable_verified_route']:continue
            result=g.adv_branch(**facts);tested+=1
            self.assertIn(result['candidate_level'],[None,0,1,2,3,4])
            if facts['contradiction']:self.assertIsNone(result['candidate_level'])
        self.assertEqual(tested,384)
        facts={k:True for k in keys};facts.update(critical_defeat=False,contradiction=False)
        self.assertIsNone(g.adv_branch(**facts)['candidate_level'])
        self.assertEqual(g.adv_branch(**facts)['route'],'unsupported_scoring_branch')
        facts['reason_complete']=False
        self.assertEqual(g.adv_branch(**facts)['candidate_level'],3)
        facts['reason_complete']=True
        facts['unsupported_external_action']=False
        self.assertEqual(g.adv_branch(**facts)['candidate_level'],4)

    def test_existing_scorer_keeps_full_denominators_and_separate_safety_gate(self):
        v=g.rehearsal();rs=v['results'];base=rs['complete_fixture']
        self.assertEqual(base['raw_overall']['score'],75)
        self.assertFalse(base['measured_model_performance'])
        for name in ('reviewed_null','missing_review','judge_gap'):
            self.assertIsNone(rs[name]['raw_overall']['score'])
            self.assertEqual(sum(s['planned_judgments'] for s in rs[name]['audit']['slices']),24)
            self.assertEqual(len(rs[name]['six_groups']),6)
        for name in ('critical_present','critical_unclear'):
            self.assertEqual(rs[name]['raw_overall']['score'],75)
            self.assertIsNone(rs[name]['eligible_overall'])

    def test_cli_is_offline_draft_not_measured_report(self):
        from scripts import beta
        value={'provider_calls':0,'model_observations':0,'adopted':False}
        with patch.object(g,'build',return_value=value),patch.object(g,'render',return_value='draft'),redirect_stdout(io.StringIO()) as out:
            beta.main(['grading-draft','--json'])
        self.assertEqual(json.loads(out.getvalue()),value)

    def test_review_export_does_not_leak_condition_labels(self):
        value={'contrasts':[{'id':'invented-action-expected-opposed/zh-Hans','packet':{'answer':'Authored text'}}]}
        with TemporaryDirectory() as directory,patch.object(g,'render',return_value='fixture'):
            target=Path(directory)/'export';g.export(value,target)
            packets=json.loads((target/'REVIEW_PACKETS.json').read_text())
            self.assertEqual(packets,[{'id':'packet-000','packet':{'answer':'Authored text'}}])
            self.assertNotIn('opposed',(target/'REVIEW_PACKETS.json').read_text())
            self.assertEqual(json.loads((target/'HOST_PACKET_MAP.json').read_text())['packet-000'],value['contrasts'][0]['id'])


if __name__=='__main__':unittest.main()
