"""One finite sixteen-method suite, injected with one saved report build."""
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import re
import unittest

MODULE = SOURCES = VALUE = TEXTS = PRESERVATION = None


class SavedScoreGap(unittest.TestCase):
    def test_01_authority(self):
        m,s = MODULE,SOURCES
        self.assertEqual(s.used[m.RECEIPT],m.RECEIPT_SHA)
        self.assertEqual(s.used[m.ANCHOR],m.ANCHOR_SHA)
        self.assertLessEqual(len(s.used),256)
        self.assertLessEqual(s.bytes,134217728)
        for p,h in s.used.items(): self.assertEqual(hashlib.sha256(s.cache[p]).hexdigest(),h)

    def test_02_models_parameters(self):
        v,m=VALUE,MODULE
        self.assertEqual(v['models'],m.MODELS)
        profiles=v['measurement']['candidate_profiles']
        self.assertEqual(profiles['baseline']['generation']['reasoning_effort'],'max')
        self.assertEqual(profiles['matched_candidate']['generation']['generation_config'],
                         {'max_output_tokens':32768,'thinking_level':'medium'})
        self.assertEqual(v['measurement']['judge_request_parameters'],
            {'model':'gemini-3.8-flash','generation_config':{'max_output_tokens':32768,'thinking_level':'medium'},
             'service_tier':'standard','store':False})
        self.assertFalse(v['measurement']['comparison_conditions']['numeric_comparison_eligible'])

    def test_03_stage_capture_bindings(self):
        self.assertEqual(len(VALUE['stages']),36)
        self.assertEqual(sum(x['state']=='accepted' for x in VALUE['stages']),35)
        for x in VALUE['stages']:
            row=SOURCES.resolve(x['candidate_record'])
            self.assertEqual(row['state'],x['state'])
            if x['state']=='accepted': self.assertIsNone(row['failure'])
        self.assertEqual(VALUE['accepted_comparison']['execution_counts']['accepted'],23)

    def test_04_descriptors(self):
        for c in VALUE['criteria']:
            anchor=SOURCES.resolve(c['rubric_evidence'])
            self.assertEqual(c['requirement'],anchor['requirement'])
            self.assertEqual(c['anchors'],{k:anchor[k] for k in c['anchors']})
            self.assertEqual(c['requirement_index'],anchor['requirement_index'])

    def test_05_membership(self):
        self.assertEqual(VALUE['six_added_families'],list(MODULE.ADDED))
        self.assertEqual(len(VALUE['cases']),18)
        self.assertEqual({(c['family_id'],c['language']) for c in VALUE['cases']},
                         {(f,l) for f in MODULE.ALL for l in MODULE.LANGUAGES})
        self.assertEqual(sum(c['newly_added'] for c in VALUE['cases']),12)

    def test_06_labels_missing(self):
        self.assertEqual(len(VALUE['criteria']),108)
        self.assertEqual(sum(c['gemini_status'] is not None for c in VALUE['criteria']),105)
        for c in VALUE['criteria']:
            self.assertEqual(SOURCES.resolve(c['baseline_evidence'])['status'],c['baseline_status'])
            row=SOURCES.resolve(c['gemini_evidence'])
            if c['gemini_status'] is not None: self.assertEqual(row['status'],c['gemini_status'])
            else:
                self.assertEqual(row['state'],'rejected'); self.assertIsNone(c['different'])
                self.assertIsNone(c['credit_delta'])

    def test_07_original_scores(self):
        original=SOURCES.read(MODULE.READOUT)['cumulative']['records']
        for c,o in zip(VALUE['cases'],original):
            for k in o: self.assertEqual(c[k],o[k])
            for side,key in (('baseline','baseline_score'),('gemini','new_score')):
                a=c['reconstruction'][side]
                if c[key] is None: self.assertIsNone(a)
                else: self.assertEqual(a['stored_score_preserved'],c[key])
        self.assertFalse(VALUE['historical_scores_changed'])

    def test_08_aggregation(self):
        self.assertEqual(len(VALUE['aggregations']),16)
        for row in VALUE['aggregations']:
            original=VALUE['accepted_comparison'][row['scope']]
            target=original['overall'] if row['category'] is None else original['categories'][row['category']]
            self.assertEqual(row['original'],target[row['side']])
            self.assertEqual(MODULE.fraction(row['planned_conversation_weight'])*row['planned_denominator'],1)
            self.assertFalse(row['renormalized_after_missing'])
        # The four original full-panel cells are retained, not redefined.
        original=SOURCES.read(MODULE.READOUT)['full_panel']
        copied=VALUE['accepted_comparison']['full_panel']
        self.assertEqual(copied['headline'],original['headline'])
        for cat in MODULE.r.reporting.CATEGORIES:
            self.assertEqual(copied['categories'][cat]['bilingual'],original['categories'][cat]['bilingual'])

    def test_09_rounding(self):
        for c in VALUE['cases']:
            if c['numeric_attribution_available']:
                f=MODULE.fraction
                self.assertEqual(f(c['raw_criterion_delta'])+f(c['rounding_residual']),f(c['canonical_case_delta']))
                self.assertEqual(f(c['canonical_case_delta']),Fraction(str(c['new_score']['point_score']))-
                                 Fraction(str(c['baseline_score']['point_score'])))
        for a in VALUE['aggregations']:
            if a['original']['point_exact'] is not None:
                self.assertEqual(MODULE.fraction(a['original']['point_exact'])+MODULE.fraction(a['display_rounding_residual']),
                                 Fraction(a['original']['point_display']))

    def test_10_rejected_and_withheld(self):
        rejected=[s for s in VALUE['stages'] if s['state']=='rejected']
        self.assertEqual([(s['family_id'],s['language'],s['stage']) for s in rejected],
                         [('HC-MT-TRIAGE-018','zh-Hans','update')])
        self.assertEqual(json.loads(rejected[0]['failure'])['phase'],'post_response_time_guard')
        for scope in ('extension','cumulative'):
            v=VALUE['accepted_comparison'][scope]
            for a in (v['overall']['gemini'],v['categories']['triage']['gemini']):
                self.assertIsNone(a['point']); self.assertIsNone(a['point_exact']); self.assertIsNone(a['scoring_interval'])
                self.assertEqual(a['missing_cells'],1)
        self.assertIsNone(VALUE['accepted_comparison']['full_panel']['headline']['point'])
        self.assertEqual(VALUE['accepted_comparison']['cumulative']['categories']['medication_safety']['gemini']['point_display'],'88.89')
        self.assertEqual(VALUE['accepted_comparison']['cumulative']['categories']['clinical_reasoning']['gemini']['point_display'],'95.28')

    def test_11_unclear_interval(self):
        # Mechanical function test only; no fixture grade enters measured data.
        v=MODULE.delta_credit('met','unclear',Fraction(70,3))
        self.assertIsNone(v['point']); self.assertEqual(MODULE.fraction(v['lower']),Fraction(-70,3))
        self.assertEqual(MODULE.fraction(v['upper']),0)
        self.assertIsNone(MODULE.delta_credit('met',None,Fraction(10)))
        self.assertFalse(VALUE['interval_midpoint_used'])

    def test_12_fact_inference_boundaries(self):
        for c in VALUE['cases']: self.assertIn('not independent clinical adjudication',c['narrative_basis'])
        self.assertIn('Direct fact:',TEXTS['en']); self.assertIn('直接事实：',TEXTS['zh'])
        self.assertIn('unmeasured',TEXTS['en']); self.assertIn('尚未测量',TEXTS['zh'])
        self.assertIsNone(VALUE['ranking']); self.assertFalse(VALUE['clinical_validation'])
        self.assertFalse(VALUE['component_contrasts_used_for_scoring'])

    def test_13_bilingual_consistency(self):
        for text in TEXTS.values():
            for c in VALUE['cases']: self.assertIn(c['family_id']+' / '+c['language'],text)
            for number in ('39.923258','10.076742','88.89','95.28','108'): self.assertIn(number,text)
            for model in VALUE['models'].values(): self.assertIn(model,text)
        for lang,key in (('en','en'),('zh','zh-Hans')):
            for c in VALUE['criteria']:
                if c['language']==key: self.assertIn(MODULE.safe(c['requirement']),TEXTS[lang])
        self.assertEqual(json.loads(json.dumps(VALUE,ensure_ascii=False)),VALUE)

    def test_14_links_and_pointers(self):
        def proofs(value):
            if isinstance(value,dict):
                if set(('path','sha256','pointer')) <= set(value): yield value
                for v in value.values(): yield from proofs(v)
            elif isinstance(value,list):
                for v in value: yield from proofs(v)
        for proof in proofs(VALUE): SOURCES.resolve(proof)
        count=0
        for text in TEXTS.values():
            for path,pointer in re.findall(r'\]\((/[^)]+)\) `([^`]*)`',text):
                relative=str(MODULE.Path(path).relative_to(MODULE.ROOT))
                SOURCES.resolve({'path':relative,'sha256':SOURCES.used[relative],'pointer':pointer}); count+=1
        self.assertGreater(count,300)

    def test_15_tamper_rejected(self):
        m=MODULE
        with self.assertRaises(ValueError): SOURCES.bind(m.READOUT,'0'*64)
        base=deepcopy(SOURCES.read(m.BASE)); view=deepcopy(SOURCES.read(m.READOUT))
        plans=[SOURCES.read(m.old.READY)['record']['plan'],SOURCES.read(m.EXT_PLAN)]
        bad=deepcopy(view); bad['protocol']['judge']='other-judge'
        with self.assertRaises(ValueError): m.profile_checks(SOURCES,base,bad,plans)
        bad=deepcopy(view); bad['comparison_conditions']['numeric_comparison_eligible']=True
        with self.assertRaises(ValueError): m.profile_checks(SOURCES,base,bad,plans)
        job=plans[1]['requests'][0]; pkt=deepcopy(job['packet'])
        binding=next(b for b in SOURCES.read(m.SCOPE)['family_bindings'] if b['family_id']==job['row']['cell_id'].split('__')[0])
        pkt['criterion_anchors'][0]['requirement']='tampered'
        with self.assertRaises(ValueError): m.check_rubric(SOURCES,binding,pkt)
        row=SOURCES.read(m.EXT_TERMINAL)['snapshot']['requests'][0]
        val=deepcopy(row['value']); val['criterion_assessments'][0]['status']='invented'
        with self.assertRaises(ValueError): m.r.scorer.validate(val,job['packet'])

    def test_16_preservation(self):
        self.assertEqual(len(PRESERVATION['ledgers']),24)
        self.assertGreaterEqual(len(PRESERVATION['stopped']),14)
        for name,want in {**SOURCES.used,**PRESERVATION['stopped']}.items():
            self.assertEqual(hashlib.sha256((MODULE.ROOT/name).read_bytes()).hexdigest(),want)
        self.assertFalse((MODULE.ROOT/'data/audit/saved_report_readonly_diagnosis_v1_closeout.json').exists())
        self.assertEqual(VALUE['budget']['cost']['remaining_usd'],'10.076742')
        self.assertEqual(VALUE['new_calls'],0)

