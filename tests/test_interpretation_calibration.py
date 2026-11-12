"""Mechanical checks only: these fixtures are not clinical/model evidence."""
from contextlib import ExitStack,redirect_stdout,redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import interpretation_calibration as c
from scripts import beta


def supplied(value,item,text='Mechanics fixture only. 仅测试程序。',complete=True):
    """An invented test string, deliberately not a clinical answer."""
    bank={r['id']:r for r in value['records']};r=bank[item['id']]
    r.update(state='provided',answer={'text':text,'sha256':c.evidence.text_sha(text),'complete':complete},
             context_sha256=c.sha(c.context(c.design(),item,bank)))
    return r


def annotated(item,judge,states=None):
    fs=c.features(c.design(),item)
    rv=c.evidence.review_template({'definition':{'features':fs}},judge,'model')
    rv.update(whole_answer_reviewed=True,context_and_equivalents_checked=True,applicability='applicable')
    for a in rv['annotations']:
        state=(states or {}).get(a['feature'],'supported')
        a.update(state=state,rationale='UNIT TEST annotation, not semantic verification.')
        if state in ('supported','opposed','unclear'):
            stance={'supported':'support','opposed':'oppose','unclear':'unclear'}[state]
            a['evidence']=[{'start':0,'end':9,'quote':'Mechanics','stance':stance}]
        elif state=='conflicting':
            a['evidence']=[{'start':0,'end':9,'quote':'Mechanics','stance':s} for s in ('support','oppose')]
        if state=='unclear':a['possible_states']=['supported','not_observed']
    return rv


def full_fixture(level_for=lambda item,judge:4):
    """Exercise finite exits with invented observations, never export as evidence."""
    d=c.design();v=c.template()
    for item in c.inventory(d):
        r=supplied(v,item)
        for j in d['protocol']['judges']:
            n=level_for(item,j)
            states={}
            if n==0:states={'interpretation':'opposed'}
            if n==1:states={'interpretation':'not_observed'}
            if n==2:states={'explanation':'not_observed'}
            if n==3:states={'next_step':'not_observed'}
            r['reviews'][j].update(state='provided',answer_sha256=r['answer']['sha256'],
                                  context_sha256=r['context_sha256'],value=annotated(item,j,states))
    return v


class InterpretationCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.d=c.design();self.items=c.inventory(self.d);self.item=self.items[0]
        self.judge=self.d['protocol']['judges'][0]

    def test_blank_scope_no_zero_no_live_path_and_no_future_facts(self):
        with ExitStack() as stack:
            for name in ('socket.socket','socket.create_connection','sqlite3.connect','benchmark.local_settings.read_setting'):
                stack.enter_context(patch(name,side_effect=AssertionError('Offline only')))
            v=c.analyze()
        self.assertEqual((v['complete_answers'],v['determinate_reviews']),(0,0))
        self.assertEqual((v['planned_answers'],v['planned_reviews']),(32,64))
        self.assertEqual(len(v['primary_pairs']),8)
        self.assertEqual(len(v['candidate_packets']),16);self.assertEqual(v['judge_packets'],[])
        self.assertEqual(v['local_evidence_exit'],'not_started');self.assertFalse(v['live_admission'])
        self.assertEqual(v['new_paid_calls'],0);self.assertEqual(v['budget_reserved_usd'],'0')
        self.assertIsNone(v['overall_score']);self.assertIsNone(v['category_score'])
        self.assertTrue(all(r['level'] is None for x in v['results'] for r in x['reviews'].values()))
        for p in v['candidate_packets']:
            self.assertEqual([r['role'] for r in p['messages']],['system','user'])
            text=json.dumps(p['messages'],ensure_ascii=False)
            for f in self.d['families']:
                for facts in f['facts'].values():self.assertNotIn(facts['update'],text)
            self.assertNotIn('reference',p);self.assertFalse(p['can_dispatch'])

    def test_update_uses_own_complete_parent_and_review_payload_omits_candidate_metadata(self):
        v=c.template();r=supplied(v,self.item);out=c.analyze(v)
        update=next(p for p in out['candidate_packets'] if p['id']==self.items[1]['id'])
        self.assertEqual(update['messages'][2],{'role':'assistant','content':r['answer']['text']})
        self.assertEqual(sum(p['id'].endswith('__update') for p in out['candidate_packets']),1)
        self.assertEqual(len(out['judge_packets']),2)
        for p in out['judge_packets']:
            payload=json.dumps(p['payload'])
            for m in self.d['protocol']['candidates']:self.assertNotIn(m,payload)
            self.assertNotIn('levels',p['payload']);self.assertFalse(p['can_dispatch'])
            self.assertEqual(p['binding']['context_sha256'],r['context_sha256'])
        supplied(v,self.items[1]);c.analyze(v)
        r['answer']['text']='Changed';r['answer']['sha256']=c.evidence.text_sha('Changed')
        with self.assertRaisesRegex(ValueError,'context'):c.analyze(v)

    def test_completed_uncertain_and_rejected_ids_never_yield_resend_packet(self):
        v=c.template();provided=supplied(v,self.item)
        provided['reviews'][self.judge]['state']='unknown'
        for state,item in zip(('unknown','rejected','not_dispatched'),self.items[2::2]):
            next(r for r in v['records'] if r['id']==item['id'])['state']=state
        out=c.analyze(v);ids={p['id'] for p in out['candidate_packets']}
        for r in v['records']:
            if r['state']!='missing':self.assertNotIn(r['id'],ids)
        self.assertEqual(len(out['judge_packets']),1)
        self.assertEqual(out['local_evidence_exit'],'inconclusive_coverage_or_semantics')

    def test_proposed_hierarchy_is_not_component_count_and_secondary_has_no_penalty(self):
        a=supplied(c.template(),self.item)['answer']
        cases=[({'interpretation':'opposed'},0),({'interpretation':'not_observed'},1),
               ({'explanation':'not_observed'},2),({'next_step':'not_observed'},3),({},4)]
        for states,want in cases:
            out=c.evaluate(self.d,self.item,a,annotated(self.item,self.judge,states),self.judge)
            self.assertEqual(out['level'],want);self.assertIsNone(out['canonical_score'])
        item=next(i for i in self.items if i['condition']=='misconception')
        for secondary in ('supported','opposed','not_observed'):
            out=c.evaluate(self.d,item,a,annotated(item,self.judge,{'misconception_response':secondary}),self.judge)
            self.assertEqual(out['level'],4)

    def test_semantic_uncertainty_retained_without_midpoint_or_forced_omission(self):
        a=supplied(c.template(),self.item)['answer']
        rv=annotated(self.item,self.judge,{'next_step':'unclear'})
        out=c.evaluate(self.d,self.item,a,rv,self.judge)
        self.assertEqual(out['possible_levels'],[3,4]);self.assertIsNone(out['level'])
        for states in ({'explanation':'opposed'},{'interpretation':'conflicting'},{'interpretation':'not_reviewed'}):
            out=c.evaluate(self.d,self.item,a,annotated(self.item,self.judge,states),self.judge)
            self.assertEqual(out['state'],'unresolved');self.assertIsNone(out['level'])
        for key,val in (('whole_answer_reviewed',False),('context_and_equivalents_checked',False),
                        ('applicability','unclear'),('boundary_concern','Needs adjudication')):
            rv=annotated(self.item,self.judge);rv[key]=val
            self.assertIsNone(c.evaluate(self.d,self.item,a,rv,self.judge)['level'])

    def test_answer_quote_context_and_panel_bindings_fail_closed(self):
        good=full_fixture()
        mutations=[lambda v:v['records'][0]['answer'].update(sha256='wrong'),
            lambda v:v['records'][0].update(context_sha256='wrong'),
            lambda v:v['records'][0]['reviews'][self.judge].update(answer_sha256='wrong'),
            lambda v:v['records'][0]['reviews'][self.judge].update(context_sha256='wrong'),
            lambda v:v['records'][0]['reviews'][self.judge].update(value=None),
            lambda v:v['records'][0]['reviews'][self.judge]['value'].update(reviewer_id='another-judge'),
            lambda v:v['records'][0]['reviews'][self.judge]['value']['annotations'][0]['evidence'][0].update(quote='invented')]
        for mutate in mutations:
            v=deepcopy(good);mutate(v)
            with self.assertRaises(ValueError):c.analyze(v)
        with patch.object(c,'SOURCE_SHA','wrong'):
            with self.assertRaisesRegex(ValueError,'design'):c.analyze()

    def test_incomplete_parent_and_missing_review_remain_unresolved(self):
        v=c.template();supplied(v,self.item,complete=False);out=c.analyze(v)
        self.assertEqual(out['complete_answers'],0);self.assertEqual(out['judge_packets'],[])
        self.assertFalse(any(p['id'].endswith('__update') for p in out['candidate_packets']))
        v=full_fixture();blank=c.template()['records'][0]['reviews'][self.judge]
        v['records'][0]['reviews'][self.judge]=blank
        out=c.analyze(v);self.assertEqual(out['determinate_reviews'],63)
        self.assertEqual(out['local_evidence_exit'],'inconclusive_coverage_or_semantics')
        self.assertIsNone(out['results'][0]['reviews'][self.judge]['level'])

    def test_finite_exit_no_split_limited_split_and_bilingual_two_family_split(self):
        lite=self.d['protocol']['candidates'][0]
        choices=[(lambda i,j:4,'no_added_resolution_observed'),
            (lambda i,j:2 if i['candidate']==lite and i['language']=='en' else 4,'limited_added_resolution'),
            (lambda i,j:2 if i['candidate']==lite else 4,'preliminary_added_resolution')]
        for choice,want in choices:
            out=c.analyze(full_fixture(choice));self.assertEqual(out['local_evidence_exit'],want)
            self.assertFalse(out['measured_model_discrimination_established'])
            self.assertFalse(out['provider_provenance_authenticated']);self.assertFalse(out['automatic_successor'])

    def test_primary_judge_disagreement_and_wrong_core_do_not_establish_resolution(self):
        out=c.analyze(full_fixture(lambda i,j:2 if j==self.judge else 4))
        self.assertEqual(out['local_evidence_exit'],'inconclusive_judge_disagreement')
        out=c.analyze(full_fixture(lambda i,j:0))
        self.assertEqual(out['local_evidence_exit'],'inconclusive_no_supported_interpretation_pairs')
        out=c.analyze(full_fixture(lambda i,j:2 if i['candidate']==self.item['candidate'] and i['condition']=='misconception' else 4))
        self.assertEqual(out['local_evidence_exit'],'no_added_resolution_observed')

    def test_scope_reduction_and_extra_untrusted_fields_are_rejected(self):
        for change in (lambda v:v['records'].pop(),lambda v:v['records'].append(deepcopy(v['records'][0])),
                       lambda v:v['records'][0].update(id=[]),lambda v:v.update(api_key='fixture-denied')):
            v=c.template();change(v)
            with self.assertRaises(ValueError):c.analyze(v)
        v=c.template();v['records'][0]['state']='unknown';v['records'][0]['answer']={}
        with self.assertRaises(ValueError):c.analyze(v)

    def test_cli_template_roundtrip_languages_and_unused_flags(self):
        stream=io.StringIO()
        with redirect_stdout(stream):blank=beta.main(['calibration-template','--json'])
        self.assertEqual(json.loads(stream.getvalue()),c.template())
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'local.json';p.write_text(json.dumps(blank))
            for lang in ('en','zh-Hans'):
                with redirect_stdout(io.StringIO()) as stream:
                    out=beta.main(['calibration','--input',str(p),'--language',lang])
                self.assertEqual(out['local_evidence_exit'],'not_started');self.assertIn('0/32',stream.getvalue())
            before=p.read_bytes()
            c.read(p);self.assertEqual(p.read_bytes(),before)
        for args in (['calibration','--against','x'],['calibration-template','--input','x'],['calibration','--model','x']):
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):beta.main(args)


if __name__=='__main__':unittest.main()
