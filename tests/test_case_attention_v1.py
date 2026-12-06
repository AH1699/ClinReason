"""Finite display checks; synthetic arithmetic examples are not measured cases."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
import json
import socket
import sqlite3
import unittest

from benchmark.partner_beta import case_attention_v1 as a
from benchmark import scoring_s26
from scripts import case_attention_v1 as cli


def fixture(initial=('met','met','met'), update=('met','met','met'), severities=()):
    """Synthetic statuses only. Use old arithmetic, bypass clinical text validation."""
    stages=[]; combined=[]; errors=[]
    for name,statuses in (('initial',initial),('update',update)):
        criteria=[{'criterion_id':'fixture/'+name+'/'+str(i),'requirement_index':i,
                   'status':status,'state':'valid','source':{'path':'fixture-only','pointer':'/criterion/'+str(i)}}
                  for i,status in enumerate(statuses,1)]
        combined.extend({'stage_id':name,'requirement_index':c['requirement_index'],'status':c['status']} for c in criteria)
        recorded=[] if name=='initial' else [{'error_id':'fixture-error-'+str(i),'severity':v,
                'source':{'path':'fixture-only','pointer':'/errors/'+str(i)}} for i,v in enumerate(severities)]
        errors.extend(recorded)
        stages.append({'stage':name,'criteria':criteria,'errors':recorded,'source':{'path':'fixture-only','pointer':'/result'}})
    judgment={'criterion_assessments':combined,'critical_errors':errors,'dimension_observations':[]}
    with patch.object(scoring_s26,'validate'):
        score=scoring_s26.score(judgment,{},a.POLICY)
    return {'fixture_only':True,'stages':stages,'score':score}


def display_case(name, point=None, bounds=None, complete=True):
    """Isolated ordering fixture, never admitted through the public measured loader."""
    ar=None if not complete else {'point':None if point is None else a.exact(point),
        'lower':a.exact(bounds[0] if bounds else point),'upper':a.exact(bounds[1] if bounds else point)}
    return {'fixture_only':True,'family_id':name,'language':'en','complete':complete,
            'score':{} if complete else None,'arithmetic':ar}


class AttentionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=a.preserved()
        cls.value=a.build_saved()
        cls.saved=a.r.read(a.r.ROOT/a.READOUT)
        cls.old=a.r.read(a.r.ROOT/a.OLD_READOUT)['reports']['measured']

    def test_public_authenticated_build_matches_saved(self):
        self.assertEqual(self.value,self.saved)
        self.assertFalse(self.value['fixture_only'])

    def test_full_inventory_and_selection_completeness(self):
        v=self.value; inv=v['complete_inventory']; rows=v['nonperfect_cases']
        self.assertEqual(v['counts'],{'families':34,'conversations':68,'criterion_language_units':446,
            'nonperfect_point':26,'perfect_point':42,'interval_unranked':0,'incomplete_unranked':0})
        self.assertEqual(len(inv),68); self.assertEqual(a.r.sha(inv),v['inventory_sha256'])
        selected={c['case_id'] for c in inv if c['selection']=='nonperfect_point'}
        self.assertEqual(selected,{c['case_id'] for c in rows})
        self.assertEqual(len(selected),len(rows))

    def test_exact_real_order_and_lowest_scores(self):
        rows=self.value['nonperfect_cases']
        keys=[(a.fraction(c['arithmetic']['point']),c['family_id'],c['language']) for c in rows]
        self.assertEqual(keys,sorted(keys))
        self.assertEqual([(c['case_id'],c['score']['point_score']) for c in rows[:3]],
            [('HC-MT-MEDSAFE-018/en',73.75),('HC-MT-MEDSAFE-019/en',77.5),('HC-MT-REASON-029/en',82.5)])
        self.assertEqual(keys[0][0],Fraction(295,4))

    def test_rational_reconstruction_not_rounded_score_inference(self):
        row=next(c for c in self.value['nonperfect_cases'] if c['case_id']=='HC-MT-REASON-015/en')
        self.assertEqual(a.fraction(row['arithmetic']['point']),Fraction(250,3))
        self.assertEqual(row['score']['point_score'],83.33)
        self.assertNotEqual(a.fraction(row['arithmetic']['point']),Fraction('83.33'))

    def test_same_display_not_exact_tie_and_true_ties_stable(self):
        cases=[display_case('a',Fraction(90002,1000)),display_case('z',Fraction(90001,1000)),
               display_case('b',Fraction(90001,1000))]
        self.assertEqual({a.decimal_round(a.fraction(c['arithmetic']['point'])) for c in cases},{'90.00'})
        self.assertEqual([c['family_id'] for c in a.selection(cases)['nonperfect_point']],['b','z','a'])

    def test_language_identity_and_topic_preserved(self):
        original={(c['family_id'],c['language']):c for c in self.old['case_inventory']}
        for c in self.value['complete_inventory']:
            old=original[c['family_id'],c['language']]
            for key in ('category','case_hash','complete','reasons','score'): self.assertEqual(c[key],old[key])
            self.assertEqual(c['case_id'],c['family_id']+'/'+c['language'])
        self.assertEqual({c['language'] for c in original.values()},{'en','zh-Hans'})

    def test_composed_identity_is_not_a_native_variant_claim(self):
        identity=self.value['case_identity']
        self.assertEqual(identity['display_field'],'case_id')
        self.assertIn('measurement cell',identity['meaning'])
        self.assertIsNone(identity['native_variant_id'])
        self.assertFalse(identity['native_variant_id_supplied_by_sanitized_route'])
        self.assertIn('不是新编或另行认证的来源变体ID',a.render(self.value,'zh'))

    def test_all_source_pointers_grades_hashes_and_stages(self):
        cache={}
        def follow(proof):
            path=proof['path']
            self.assertEqual(a.r.digest(a.r.ROOT/path),proof['sha256'])
            if path not in cache: cache[path]=a.r.read(a.r.ROOT/path)
            value=cache[path]
            for key in proof['pointer'].strip('/').split('/'):
                value=value[int(key)] if isinstance(value,list) else value[key]
            return value
        for c in self.value['nonperfect_cases']:
            original=follow(c['source'])
            self.assertEqual(c['score'],{k:original[k] for k in c['score']})
            for st in c['arithmetic']['stages']:
                self.assertIn(st['stage'],('initial','update'))
                for cr in st['criteria']:
                    source=follow(cr['source'])
                    self.assertEqual(source['status'],cr['status'])
                    self.assertEqual(source['stage_id'],st['stage'])
                    self.assertEqual(source['requirement_index'],cr['requirement_index'])
                    self.assertEqual(a.r.sha(source),cr['source']['assessment_sha256'])
                    self.assertEqual(cr['criterion_id'],c['family_id']+'/'+st['stage']+'/'+str(cr['requirement_index']))

    def test_stage_contributions_and_saved_rounding(self):
        for c in self.value['nonperfect_cases']:
            ar=c['arithmetic']; total=Fraction(0)
            for st in ar['stages']:
                subtotal=sum(a.fraction(x['weighted_lower']) for x in st['criteria'])
                self.assertEqual(subtotal,a.fraction(st['weighted_lower']));total+=subtotal
            self.assertEqual(a.gate(total,ar['deduction'],ar['caps']),a.fraction(ar['point']))
            self.assertEqual(ar['legacy_display_bounds'],[f'{v:.2f}' for v in c['score']['criterion_score_interval']])
        self.assertTrue(self.value['all_rational_rounding_matches_saved'])

    def test_half_even_diagnostic_does_not_replace_float_rounding(self):
        self.assertEqual(a.decimal_round(Fraction(107,40)),'2.68')
        self.assertEqual(round(float(Fraction(107,40)),2),2.67)
        f=fixture(('partial','met','met'),('met','missed','met'))
        value=a.arithmetic(f['stages'],f['score'])
        self.assertEqual(value['stored_score_preserved'],f['score'])
        changed=deepcopy(f['score']);changed['point_score']=99
        with self.assertRaises(ValueError): a.arithmetic(f['stages'],changed)

    def test_recorded_deductions_caps_hard_fail_and_zero_floor(self):
        for severities,expected in (((1,),95),((2,),50),((3,),20),((1,1),90),((1,)*21,0),((1,2,3),20)):
            with self.subTest(severities=severities):
                f=fixture(severities=severities); before=deepcopy(f)
                ar=a.arithmetic(f['stages'],f['score'])
                self.assertEqual(a.fraction(ar['point']),expected)
                self.assertEqual(len(ar['recorded_errors']),len(severities))
                self.assertEqual(f,before)
                self.assertEqual(ar['stored_score_preserved']['hard_fail'],3 in severities)
                self.assertTrue(all(x['source']['pointer'].startswith('/errors/') for x in ar['recorded_errors']))

    def test_unclear_interval_no_midpoint(self):
        f=fixture(('unclear','met','met'))
        ar=a.arithmetic(f['stages'],f['score'])
        self.assertIsNone(ar['point']);self.assertFalse(ar['midpoint_used'])
        self.assertEqual((a.fraction(ar['lower']),a.fraction(ar['upper'])),(90,100))
        self.assertIsNone(ar['stored_score_preserved']['point_score'])

    def test_overlapping_intervals_remain_unranked(self):
        cases=[display_case('z',bounds=(20,70)),display_case('a',bounds=(60,90))]
        groups=a.selection(cases)
        self.assertEqual(groups['nonperfect_point'],[])
        self.assertEqual([c['family_id'] for c in groups['interval_unranked']],['a','z'])

    def test_missing_is_not_zero_or_interval(self):
        case=display_case('missing',complete=False)
        groups=a.selection([case])
        self.assertEqual(groups['nonperfect_point'],[]);self.assertEqual(groups['interval_unranked'],[])
        self.assertIsNone(groups['incomplete_unranked'][0]['score'])
        bad=deepcopy(case);bad['score']={'point_score':0}
        with self.assertRaises(ValueError):a.selection([bad])

    def test_duplicate_missing_stage_and_criterion_order_rejected(self):
        c=display_case('duplicate',95)
        with self.assertRaises(ValueError):a.selection([c,c])
        f=fixture()
        with self.assertRaises(ValueError):a.arithmetic(f['stages'][:1],f['score'])
        f['stages'][0]['criteria'][0]['requirement_index']=2
        with self.assertRaises(ValueError):a.arithmetic(f['stages'],f['score'])

    def test_canonical_and_old_reports_unchanged(self):
        self.assertEqual(self.value['canonical_unchanged'],self.old['canonical'])
        self.assertEqual(self.value['canonical_unchanged']['headline']['point_display'],'96.65')
        self.assertEqual(a.preserved(),self.before)

    def test_payloads_answers_and_hidden_rationales_absent(self):
        def keys(v):
            if isinstance(v,dict):
                for k,x in v.items(): yield k;yield from keys(x)
            elif isinstance(v,list):
                for x in v: yield from keys(x)
        self.assertFalse(set(keys(self.value)) & {'payload','raw','rationale','response_evidence','content','prompt','api_key','transcript'})

    def test_bilingual_display_lists_every_selected_case_with_sources(self):
        for lang in ('en','zh'):
            text=a.render(self.value,lang)
            for c in self.value['nonperfect_cases']: self.assertIn(a.a.safe(c['case_id']),text)
            self.assertIn('/result/criterion_assessments/',text)
            self.assertIn('/gemini_primary_scorecard/case_cells/',text)
            self.assertIn('446',text);self.assertIn('96.65',text);self.assertIn('14.076742',text)
            self.assertNotIn('rationale',text)
            self.assertNotIn('5/2/3',text)
            self.assertNotIn('35&#47;4&#47;35&#47;2',text)
        self.assertIn('不是新的计分样本',a.render(self.value,'zh'))
        self.assertIn('Credit 5/2; count 3',a.render(self.value))

    def test_unranked_formatter_preserves_exact_and_stored_interval(self):
        # Synthetic formatter-only record, not inserted into the measured report.
        f={'fixture_only':True,'case_id':'fixture/en','reasons':[],
           'arithmetic':{'lower':a.exact(Fraction(250,3)),'upper':a.exact(100)},
           'score':{'point_score':None,'criterion_score_interval':[83.33,100.0]}}
        for zh in (False,True):
            text=a.unranked_line(f,zh)
            self.assertIn('250&#47;3',text);self.assertIn('83.33–100.00',text)
        f.update(arithmetic=None,score=None,reasons=['initial:judge:unknown'])
        self.assertIn('withheld',a.unranked_line(f))
        self.assertNotIn('0.00',a.unranked_line(f))

    def test_missing_or_tampered_preserved_source_fails(self):
        original=a.r.digest
        with patch.object(a.r,'digest',side_effect=lambda path:'0'*64 if path==a.r.ROOT/a.PRIOR else original(path)):
            with self.assertRaises(ValueError):a.build_saved()
        with patch.object(a.r,'digest',side_effect=FileNotFoundError('fixture missing preserved source')):
            with self.assertRaises(FileNotFoundError):a.build_saved()

    def test_tampered_measured_report_cannot_be_promoted(self):
        changed=deepcopy(self.old);changed['case_inventory'][0]['language']='changed'
        with patch.object(a.a,'build_saved',return_value=changed):
            with self.assertRaises(ValueError):a.build_saved()

    def test_guard_blocks_network_database_credentials_and_writes(self):
        with a.offline_guard():
            with self.assertRaises(AssertionError):socket.socket()
            with self.assertRaises(AssertionError):sqlite3.connect(':memory:')
            with self.assertRaises(AssertionError):Path('/tmp/no-attention-output').write_text('forbidden')

    def test_cli_uses_authenticated_builder_and_no_output_write(self):
        from contextlib import redirect_stdout
        import io
        output=io.StringIO()
        with patch.object(cli.a,'build_saved',return_value=self.value) as builder,redirect_stdout(output):
            cli.main(['--language','zh'])
        builder.assert_called_once_with();self.assertEqual(output.getvalue(),a.render(self.value,'zh'))

    def test_no_new_budget_or_policy(self):
        self.assertEqual(self.value['budget'],self.before['budget'])
        self.assertEqual(self.value['new_calls'],0)
        self.assertEqual(self.value['new_cost_usd'],'0.000000')
        self.assertEqual(self.value['new_reservations_usd'],'0.000000')
        self.assertFalse(self.value['scoring_policy_changed']);self.assertIsNone(self.value['model_ranking'])


if __name__=='__main__': unittest.main()
