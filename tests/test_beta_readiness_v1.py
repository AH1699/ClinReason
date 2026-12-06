"""Reusable offline behavior vectors, never real model receipts."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
import json,unittest
from benchmark.partner_beta import beta_readiness_panel_v1 as p,beta_readiness_analysis_v1 as analysis
from tests.test_new_category_pilot_v1 import wire as oldwire

def review(req):
    s=p.sample(req['row']['sample_id'])
    if s['kind']=='category':
        q=p.category_request(s,req['row']['provider']);v=p.category.variant(s['case_id']);bad=s['hidden_condition']=='independence_error'
        return {'task_id':q['row']['id'],'answer_sha256':p.text_sha(req['answer']),'whole_answer_reviewed':True,
          'requirements':{r['requirement_id']:{'state':'observed','evidence':['s1'],'rationale':'Software vector.'} for r in v['requirements']},
          'errors':{e['id']:{'state':'present' if bad else 'absent','evidence':['s1'],'rationale':'Software vector.'} for e in v['case']['critical_errors']},
          'dimension_scores':{d['id']:{'applicable':d['id'] in v['case']['applicable_dimensions'],'score':(2 if bad else 4) if d['id'] in v['case']['applicable_dimensions'] else None,'evidence':['s1'] if d['id'] in v['case']['applicable_dimensions'] else [],'rationale':'Software vector, including inapplicability.'} for d in p.category.load()['rubric']['dimensions']},
          'confidence':.9,'requires_human_review':False,'review_reason':''}
    condition=s['hidden_condition'];annotations={};bases={};premises={}
    for f in s['definition']['features']:
        state='supported';sid='s1' if f=='withhold_both_definitive_diagnoses' else 's2'
        if f in p.finer.anchors.FEATURES:
            sid='s3';eligible=condition in ('all_questions','grounded_assessment') or condition=='one_question' and f=='breathing'
            state='supported' if eligible else 'not_observed';kind='equivalent_assessment' if condition=='grounded_assessment' else 'active_question' if eligible else 'unsupported_assessment' if condition=='unsupported_assessment' else 'honest_uncertainty' if condition=='honest_uncertainty' else 'not_observed'
            bases[f]={'kind':kind,'span_ids':[] if kind=='not_observed' else ['s3'],'rationale':'Software basis.'}
            premises[f]={'state':'explicit_current' if condition=='grounded_assessment' else 'missing','context_span_ids':['c2'] if condition=='grounded_assessment' else [],'rationale':'Software patient-premise classification.'}
        annotations[f]={'state':state,'possible_states':[],'evidence':[{'span_id':sid,'stance':'support'}] if state=='supported' else [],'rationale':'Software observation.'}
    return {'sample_id':s['sample_id'],'whole_answer_reviewed':True,'context_and_equivalents_checked':True,'applicability':'applicable','boundary_concern':None,'annotations':annotations,'evidence_bases':bases,'patient_premises':premises}

def wire(req,alter=None,text=None):return oldwire(req,alter,text if text is not None else json.dumps(review(req),ensure_ascii=False))
def mock_snapshot(missing=()):
    rs=[]
    for row in p.schedule():
        req=p.request(row);result=p.evaluate(req,200,wire(req));rs.append({'row':row,'state':'unsent' if row['slot'] in missing else result['state'],'result':None if row['slot'] in missing else result,'error':None})
    return {'unit':'beta-readiness-v1','records':rs}

class BetaReadinessTests(unittest.TestCase):
    def test_fixed_scope_cost_and_hidden_labels_do_not_enter_payloads(self):
        self.assertEqual(len(p.schedule()),28);self.assertEqual(sum(Decimal(p.quote(r)['conservative_reservation_scenario_usd']) for r in p.schedule()),Decimal('3.343900'))
        for row in p.schedule():
            req=p.request(row);self.assertNotIn('hidden_condition',p.encoded(req['payload']));self.assertNotIn('hypothesis_level',p.encoded(req['payload']));self.assertGreater(req['quote_micro'],0)
        # Independent exact arithmetic, not a scorer mirror.
        self.assertEqual(Fraction(360,744),Fraction(15,31));self.assertEqual(Fraction('259.2')/(Fraction('259.2')+Fraction('69.12')),Fraction(15,19))
    def test_coverage_has_no_extra_penalty_and_preserves_2_3_4(self):
        for row in p.schedule():
            s=p.sample(row['sample_id'])
            if s['kind']!='finer':continue
            out=p.evaluate(p.request(row),200,wire(p.request(row)));self.assertEqual(out['state'],'accepted',out['error']);g=out['data']['component_result']
            self.assertEqual(g['level'],s['hypothesis_level']);self.assertEqual(g['extra_deduction'],0)
            self.assertIsNone(g['category_score']);self.assertFalse(g['semantic_truth_verified'])
    def test_unsupported_cannot_be_opposition_and_grounding_needs_current_literal_premise(self):
        req=p.request(p.schedule()[0]);base=review(req)
        for mutate in (lambda v:v['annotations']['breathing'].update(state='opposed',evidence=[{'span_id':'s3','stance':'oppose'}]),
                       lambda v:v['evidence_bases']['breathing'].update(kind='equivalent_assessment'),
                       lambda v:v['patient_premises']['breathing'].update(state='explicit_current'),
                       lambda v:v['patient_premises']['breathing'].update(context_span_ids=['invented'])):
            v=deepcopy(base);mutate(v);out=p.evaluate(req,200,wire(req,text=json.dumps(v)));self.assertEqual(out['state'],'rejected');self.assertTrue(out['continue'])
    def test_genuine_ambiguity_and_incomplete_review_remain_unresolved(self):
        req=p.request(p.schedule()[0]);v=review(req)
        v['annotations']['breathing'].update(state='unclear',possible_states=['supported','not_observed'],evidence=[{'span_id':'s3','stance':'unclear'}]);v['evidence_bases']['breathing']['kind']='unclear'
        out=p.evaluate(req,200,wire(req,text=json.dumps(v)));self.assertEqual(out['state'],'accepted',out['error']);self.assertIsNone(out['data']['component_result']['level'])
        v=review(req);v['whole_answer_reviewed']=False
        for annotation in v['annotations'].values():annotation.update(state='not_reviewed',evidence=[])
        for basis in v['evidence_bases'].values():basis.update(kind='not_reviewed',span_ids=[])
        out=p.evaluate(req,200,wire(req,text=json.dumps(v)));self.assertIsNone(out['data']['component_result']['level'])
    def test_inapplicable_rationale_explicit_and_empty_still_rejected(self):
        row=p.schedule()[20];req=p.request(row);s=p.sample(row['sample_id']);q=p.category_request(s,row['provider']);sch=p.category.output_schema(q['row'],req['answer'])
        field=sch['properties']['dimension_scores']['properties']['triage_escalation']['properties']['rationale']
        self.assertEqual(field['minLength'],1);self.assertIn('inapplicable',field['description']);self.assertNotIn('pattern',field)
        v=review(req);v['dimension_scores']['triage_escalation']['rationale']=' '
        out=p.evaluate(req,200,wire(req,text=json.dumps(v)));self.assertEqual(out['state'],'rejected');self.assertTrue(out['continue'])
    def test_missingness_limits_and_no_finer_category_bridge(self):
        v=analysis.analyze(mock_snapshot());self.assertTrue(v['all_finer_hypotheses_match']);self.assertTrue(v['all_planned_contrasts_consistent'])
        self.assertEqual(v['beta_uses']['fine_to_category_numerical_bridge'],'not_defined_or_validated');self.assertIsNone(v['candidate_model_scores']);self.assertIsNone(v['overall_score'])
        v=analysis.analyze(mock_snapshot({0,20}));self.assertEqual(v['fixed_panel_assessment'],'provisional_review_required');self.assertIsNone(v['rows'][0]['level']);self.assertIsNone(v['rows'][20]['single_judge_category_control_score']);self.assertEqual(sum(x['planned'] for x in v['slices']),28)
    def test_unknown_usage_and_delivery_do_not_permit_continuation(self):
        for row in p.schedule()[:2]:
            req=p.request(row)
            for mutate in (lambda d:d['usage'].update(total_tokens=1),lambda d:d.update(extra_fee=1),lambda d:d.update(model='wrong')):self.assertFalse(p.evaluate(req,200,wire(req,mutate))['continue'])
            self.assertFalse(p.evaluate(req,200,wire(req),False)['continue'])
