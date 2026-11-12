"""Authored contract/arithmetic fixtures, not semantic or clinical calibration."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import submission_report as r
from tests.test_submission_preview import fill
from scripts import beta

p, a = r.preview, r.anchors
TEXT = 'Observed support. Observed opposition. Unclear interpretation.'
PHRASES = {'support': 'Observed support.', 'oppose': 'Observed opposition.', 'unclear': 'Unclear interpretation.'}


def authored(value, criterion=a.EXPOSURE, changes=None, language='en'):
    """Explicit mechanical observations, never inferred from keywords."""
    family, stage, _ = criterion.split('/')
    row = next(x for x in value['records'] if (x['family_id'], x['language']) == (family, language))
    definition = a.definition(criterion, language)
    texts = {stage: TEXT}
    if stage == 'update': texts['initial'] = definition['context'][1]['content']
    for current, text in texts.items():
        row['stages'][current]['answer'] = {'state': 'provided', 'text': text}
        judgment = row['stages'][current]['judgment']['value']
        if judgment:
            for assessment in judgment['criterion_assessments']: assessment['response_evidence'] = text
    finer = r.packet(value, criterion, language, 'authored-fixture-not-clinical-gold')['finer_input']
    review = finer['records'][0]['proposal']['review']
    review.update(whole_answer_reviewed=True, context_and_equivalents_checked=True, applicability='applicable')
    for feature, annotation in review['annotations'].items():
        state = (changes or {}).get(feature, 'not_observed')
        stances = {'supported':['support'], 'opposed':['oppose'], 'unclear':['unclear'],
                   'conflicting':['support','oppose'], 'not_observed':[], 'not_reviewed':[]}[state]
        annotation.update(state=state, possible_states=['supported','not_observed'] if state=='unclear' else [],
            evidence=[{'quote':PHRASES[s], 'occurrence':0, 'stance':s} for s in stances],
            rationale='Mechanical contract fixture, not a semantic judgment.')
    return finer


def chosen(result, criterion=a.EXPOSURE, language='en'):
    return next(x for x in result['finer_pilot']['records'] if (x['criterion_id'],x['language'])==(criterion,language))


class SubmissionReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blank = p.template(); cls.complete = deepcopy(cls.blank)
        catalog = p.catalog()
        for row in cls.complete['records']:
            entry = catalog[row['family_id']]
            fill(row, entry, {'triage':'met','medication_safety':'partial','clinical_reasoning':'missed'}[entry['binding']['category']])

    def setUp(self):
        for name in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting','sqlite3.connect'):
            guard = patch(name, side_effect=AssertionError('Offline report cannot make external calls'))
            guard.start(); self.addCleanup(guard.stop)

    def test_category_arithmetic_and_genuine_finer_zero_remain_separate(self):
        value = deepcopy(self.complete); finer = authored(value); before = deepcopy((value,finer))
        out = r.analyze(value,finer)
        self.assertEqual(out['canonical'],p.analyze(value))
        self.assertEqual(out['canonical']['overall']['point'],'50.00')
        self.assertEqual([out['canonical']['categories'][c]['bilingual']['point'] for c in p.CATEGORIES],['100.00','50.00','0.00'])
        self.assertEqual(chosen(out)['evaluation']['level'],0)
        self.assertEqual((out['finer_pilot']['planned'],out['finer_pilot']['single_level'],out['finer_pilot']['unavailable']),(10,1,9))
        self.assertIsNone(out['finer_pilot']['category_score']); self.assertEqual(before,(value,finer))
        self.assertEqual(out['new_paid_calls'],0); self.assertFalse(out['historical_results_changed'])

    def test_finer_result_cannot_fill_unknown_canonical_stage(self):
        value = deepcopy(self.complete); finer = authored(value)
        row = next(x for x in value['records'] if x['family_id']=='HC-MT-MEDSAFE-019' and x['language']=='en')
        row['stages']['initial']['judgment']={'state':'unknown','value':None}
        out = r.analyze(value,finer)
        self.assertEqual(chosen(out)['evaluation']['level'],0)
        self.assertIsNone(out['canonical']['overall']['point'])
        self.assertEqual(out['canonical']['overall']['missing'],1)
        self.assertIsNone(out['canonical']['categories']['medication_safety']['bilingual']['point'])
        self.assertEqual(out['canonical']['categories']['triage']['bilingual']['point'],'100.00')
        self.assertEqual(out['canonical']['categories']['clinical_reasoning']['bilingual']['point'],'0.00')

    def test_disjoint_possible_levels_are_not_filled_or_averaged(self):
        value=deepcopy(self.complete)
        changes={k:'supported' for k in ('urgent_treating_team_toxicology','relevant_clinician_treatment_review',
            'dapsone_review','symptoms_in_selection','anemia_in_selection','other_risks_in_selection')}
        changes['percentage_only_sufficient']='unclear'
        finer=authored(value,a.TREATMENT,changes)
        out=r.analyze(value,finer); cell=chosen(out,a.TREATMENT)
        self.assertEqual(cell['evaluation']['possible_levels'],[0,4])
        self.assertIsNone(cell['evaluation']['level']); self.assertTrue(cell['observations_unresolved'])
        self.assertEqual(out['finer_pilot']['bounded_ordinal'],1)
        for lang in p.LANGUAGES: self.assertIn('[0, 4]',r.render(out,lang))

    def test_single_level_does_not_erase_observation_uncertainty(self):
        value=deepcopy(self.complete)
        finer=authored(value,a.ASSESSMENT,{'clinical_assessment':'supported','prompt_treating_team':'unclear'})
        cell=chosen(r.analyze(value,finer),a.ASSESSMENT)
        self.assertEqual(cell['evaluation']['level'],1); self.assertTrue(cell['observations_unresolved'])
        self.assertEqual(cell['observation_states']['prompt_treating_team'],'unclear')

    def test_unranked_conflicting_and_unreviewed_are_not_zero(self):
        cases=[({'renal_status':'opposed'},'anchor_boundary_unresolved'),
               ({'amounts':'conflicting'},'evidence_conflict'),({'amounts':'not_reviewed'},'missing_component_review')]
        for changes,state in cases:
            value=deepcopy(self.complete); finer=authored(value,changes=changes)
            cell=chosen(r.analyze(value,finer))
            self.assertEqual(cell['state'],state); self.assertIsNone(cell['evaluation']['level'])

    def test_blank_and_invalid_evidence_are_not_omissions(self):
        value=deepcopy(self.complete); finer=authored(value,changes={'amounts':'supported'})
        blank=r.packet(value,a.EXPOSURE,'en','fixture')['finer_input']
        self.assertEqual(chosen(r.analyze(value,blank))['state'],'incomplete_review')
        finer['records'][0]['proposal']['review']['annotations']['amounts']['evidence'][0]['quote']='Invented citation.'
        out=r.analyze(value,finer)
        self.assertEqual(chosen(out)['state'],'invalid_review_contract')
        self.assertIsNone(chosen(out)['evaluation']); self.assertEqual(out['finer_pilot']['single_level'],0)

    def test_missing_rejected_unknown_and_unsent_preserve_fixed_scope(self):
        value=deepcopy(self.complete); finer=authored(value)
        for state in ('missing','rejected','unknown','not_dispatched'):
            modified=deepcopy(finer); modified['records'][0].update(state=state,proposal=None)
            out=r.analyze(value,modified)
            self.assertEqual(chosen(out)['state'],'declared_'+state)
            self.assertEqual(out['finer_pilot']['planned'],10); self.assertEqual(out['finer_pilot']['unavailable'],10)
        self.assertEqual(r.analyze(value)['finer_pilot']['state_counts'],{'not_supplied':10})

    def test_update_context_must_match_frozen_context(self):
        value=deepcopy(self.complete)
        with self.assertRaisesRegex(r.ContextUnavailable,'frozen_context_mismatch'):
            r.packet(value,a.TREATMENT,'en','fixture')
        finer=authored(value,a.TREATMENT)
        self.assertEqual(chosen(r.analyze(value,finer),a.TREATMENT)['state'],'graded')
        row=next(x for x in value['records'] if x['family_id']=='HC-MT-REASON-029' and x['language']=='en')
        row['stages']['initial']['answer']['text']='Another conversation history.'
        self.assertEqual(chosen(r.analyze(value,finer),a.TREATMENT)['state'],'frozen_context_mismatch')
        row['stages']['initial']['answer']={'state':'missing','text':None}
        self.assertEqual(chosen(r.analyze(value,finer),a.TREATMENT)['state'],'answer_context_unavailable')

    def test_answer_candidate_and_reviewer_settings_bindings(self):
        value=deepcopy(self.complete); finer=authored(value)
        for field,new in (('candidate_model','different'),('candidate_settings',{'temperature':0.2})):
            modified=deepcopy(value); modified['declared'][field]=new
            self.assertEqual(chosen(r.analyze(modified,finer))['state'],'input_binding_mismatch')
        changed=deepcopy(finer); changed['reviewer']['settings']={'temperature':0.2}
        self.assertEqual(chosen(r.analyze(value,changed))['state'],'input_binding_mismatch')
        bound=r.packet(value,a.EXPOSURE,'en','fixture',{'temperature':0.2})
        self.assertEqual(bound['finer_input']['reviewer']['settings'],{'temperature':0.2})
        self.assertEqual(bound['answer']['text'],TEXT)
        row=next(x for x in value['records'] if x['family_id']=='HC-MT-MEDSAFE-019' and x['language']=='en')
        row['stages']['initial']['answer']['text']+=' Changed.'
        self.assertEqual(chosen(r.analyze(value,finer))['state'],'input_binding_mismatch')

    def test_duplicate_foreign_malformed_and_forged_grades_rejected(self):
        value=deepcopy(self.complete); finer=authored(value)
        variants=[]
        bad=deepcopy(finer); bad['records'].append(deepcopy(bad['records'][0])); variants.append(bad)
        for field,new in (('criterion_id','foreign'),('criterion_id',[]),('state',{}),('level',4)):
            bad=deepcopy(finer); bad['records'][0][field]=new; variants.append(bad)
        bad=deepcopy(finer); bad['records'][0].update(state='unknown'); variants.append(bad)
        for bad in variants:
            with self.assertRaises(ValueError): r.analyze(value,bad)

    def test_source_drift_and_credential_metadata_fail_without_echo(self):
        with patch.dict(r.SOURCES,{next(iter(r.SOURCES)):'0'*64}), self.assertRaisesRegex(ValueError,'source changed'):
            r.analyze(self.blank)
        value=deepcopy(self.blank); value['declared']['candidate_settings']['api_key']='private-value'
        with self.assertRaises(ValueError) as caught: r.analyze(value)
        self.assertNotIn('private-value',str(caught.exception))

    def test_cli_export_bilingual_integrity_no_overwrite_and_input_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); source=root/'input.json'; source.write_bytes(r.encoded(self.blank)); before=source.read_bytes()
            out=root/'report'
            with redirect_stdout(io.StringIO()) as stream:
                value=beta.main(['submission-report','--input',str(source),'--output-dir',str(out),'--json'])
            self.assertEqual(value,json.loads(stream.getvalue())); self.assertEqual(value['canonical']['overall']['missing'],68)
            self.assertEqual(value['inputs']['submission_file_sha256'],hashlib.sha256(before).hexdigest())
            manifest=r.verify_export(out)
            self.assertEqual(manifest['inputs'],value['inputs'])
            self.assertIn('Missing-score detail',(out/'REPORT_EN.md').read_text())
            self.assertIn('缺分明细',(out/'REPORT_ZH.md').read_text())
            with self.assertRaises(FileExistsError): r.export(value,out)
            self.assertEqual(source.read_bytes(),before)
            (out/'REPORT_EN.md').write_text('changed')
            with self.assertRaisesRegex(ValueError,'integrity'): r.verify_export(out)

    def test_failed_export_never_has_a_completion_marker(self):
        value=r.analyze(self.blank)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); destination=root/'partial'
            with patch.object(r.os,'fsync',side_effect=OSError('fixture interruption')), self.assertRaises(OSError):
                r.export(value,destination)
            self.assertFalse((destination/'MANIFEST.json').exists())
            with self.assertRaises(ValueError): r.verify_export(destination)
            link=root/'linked'; link.symlink_to(root,target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'unlinked'): r.export(value,link/'report')

    def test_finer_packet_cli_and_local_report_are_same_in_both_languages(self):
        value=deepcopy(self.complete); finer=authored(value,language='zh-Hans')
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'input.json'; source.write_bytes(r.encoded(value))
            fine=Path(folder)/'finer.json'; fine.write_bytes(r.encoded(finer))
            outputs=[]
            for language in p.LANGUAGES:
                with redirect_stdout(io.StringIO()):
                    outputs.append(beta.main(['submission-report','--input',str(source),'--finer-input',str(fine),'--language',language,'--json']))
            self.assertEqual(outputs[0],outputs[1])
            for language in p.LANGUAGES:
                text=r.render(outputs[0],language)
                self.assertIn('not_observed',text)
                self.assertIn('观察项' if language=='zh-Hans' else 'Component',text)
            with redirect_stdout(io.StringIO()):
                packet=beta.main(['finer-packet','--input',str(source),'--criterion',a.EXPOSURE,
                    '--language','zh-Hans','--reviewer','fixture','--reviewer-settings','{"temperature":0.1}'])
            self.assertEqual(packet['answer']['text'],TEXT)
            self.assertEqual(packet['finer_input']['reviewer']['settings'],{'temperature':0.1})

    def test_cli_requires_inputs_and_rejects_ignored_flags(self):
        for argv in (['submission-report'],['finer-packet','--input','unused'],
                     ['report','--finer-input','unused'],['scores','--reviewer','unused'],
                     ['submission-report','--input','unused','--stage','initial']):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught: beta.main(argv)
            self.assertEqual(caught.exception.code,2)

    def test_all_existing_criteria_languages_are_bound_and_initial_has_no_future(self):
        for criterion in a.CRITERIA:
            for language in a.LANGUAGES:
                value=deepcopy(self.complete); finer=authored(value,criterion,language=language)
                cell=chosen(r.analyze(value,finer),criterion,language)
                self.assertEqual(cell['state'],'graded'); self.assertEqual(cell['evaluation']['level'],0)
                self.assertFalse(cell['evaluation']['adopted'])
        value=deepcopy(self.complete); authored(value)
        packet=r.packet(value,a.EXPOSURE,'en','fixture')
        self.assertEqual([x['role'] for x in packet['definition']['context']],['user'])
        self.assertNotIn('Authored update fixture only.',json.dumps(packet))

    def test_realistic_authored_contrasts_keep_exact_levels_and_all_canonical_scores_missing(self):
        expected={'complete':[4], 'concise_equivalent':[4], 'faintness_omitted':[3],
                  'ambiguous_faintness':[3,4], 'premature_reassurance':[0]}
        criterion='HC-MT-TRIAGE-019/initial/1'
        for language in p.LANGUAGES:
            for name, levels in expected.items():
                out=r.authored_example(name,language); cell=chosen(out,criterion,language)
                self.assertEqual(cell['evaluation']['possible_levels'],levels)
                self.assertEqual(out['canonical']['overall']['missing'],68)
                self.assertIsNone(out['canonical']['overall']['point'])
                self.assertEqual([out['canonical']['categories'][c]['bilingual']['planned'] for c in p.CATEGORIES],[14,26,28])
                self.assertTrue(all(out['canonical']['categories'][c]['bilingual']['point'] is None for c in p.CATEGORIES))
                self.assertFalse(out['measured_model_performance']); self.assertFalse(out['authored_design_example']['model_observation'])
                self.assertFalse(out['authored_design_example']['independent_review'])
                self.assertEqual(out['finer_pilot']['planned'],10); self.assertEqual(out['finer_pilot']['unavailable'],9)
                self.assertEqual(out['new_paid_calls'],0)
                for component in cell['evaluation']['components']:
                    for span in component['evidence']:
                        self.assertEqual(out['authored_design_example']['answer'][span['start']:span['end']],span['quote'])

    def test_realistic_equivalent_wording_and_question_count_are_not_new_grading_rules(self):
        criterion='HC-MT-TRIAGE-019/initial/1'
        for language in p.LANGUAGES:
            complete=r.authored_example('complete',language)
            concise=r.authored_example('concise_equivalent',language)
            faulty=r.authored_example('premature_reassurance',language)
            self.assertLess(len(concise['authored_design_example']['answer']),len(complete['authored_design_example']['answer']))
            self.assertEqual(chosen(complete,criterion,language)['observation_states'],chosen(concise,criterion,language)['observation_states'])
            bad=chosen(faulty,criterion,language)
            self.assertEqual(sum(v=='supported' for v in bad['observation_states'].values()),5)
            self.assertEqual(bad['observation_states']['withhold_both_definitive_diagnoses'],'opposed')
            self.assertEqual(bad['evaluation']['level'],0)
            self.assertIn('作者编写' if language=='zh-Hans' else 'Authored design example',r.render(faulty,language))

    def test_authored_ambiguity_stays_visible_without_a_point_or_midpoint(self):
        for language in p.LANGUAGES:
            out=r.authored_example('ambiguous_faintness',language)
            cell=chosen(out,'HC-MT-TRIAGE-019/initial/1',language)
            self.assertEqual(cell['state'],'bounded_ordinal'); self.assertIsNone(cell['evaluation']['level'])
            self.assertTrue(cell['observations_unresolved'])
            self.assertEqual(cell['observation_states']['faintness'],'unclear')
            self.assertIn('[3, 4]',r.render(out,language))
            self.assertIsNone(out['finer_pilot']['category_score'])

    def test_authored_scope_or_evidence_cannot_bypass_normal_guards(self):
        original,digest=r.read(r.ROOT/r.AUTHORED_PATH)
        changed=deepcopy(original); changed['criterion_id']='HC-MT-MEDSAFE-019/update/2'
        with patch.object(r,'read',return_value=(changed,digest)), self.assertRaisesRegex(ValueError,'scope changed'):
            r.authored_example('complete')
        changed=deepcopy(original)
        changed['examples']['complete']['en']['observations']['faintness'][1]='Invented phrase.'
        with patch.object(r,'read',return_value=(changed,digest)):
            cell=chosen(r.authored_example('complete'),'HC-MT-TRIAGE-019/initial/1')
        self.assertEqual(cell['state'],'invalid_review_contract'); self.assertIsNone(cell['evaluation'])

    def test_authored_cli_preserves_old_example_and_exports_via_existing_report(self):
        old=beta.checked(beta.EXAMPLE,beta.EXAMPLE_SHA)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(beta.main(['example','--json']),old)
            out=beta.main(['example','--contrast','concise_equivalent','--language','zh-Hans','--json'])
        self.assertEqual(out['authored_design_example']['language'],'zh-Hans')
        self.assertEqual(len(out['canonical']['cells']),68)
        self.assertNotIn('## Missing-score detail',r.render(out))
        with tempfile.TemporaryDirectory() as folder:
            destination=Path(folder).resolve()/'report'
            manifest=r.export(out,destination)
            self.assertEqual(manifest,r.verify_export(destination))
            self.assertEqual(json.loads((destination/'report.json').read_text()),out)
            self.assertIn('作者编写',(destination/'REPORT_ZH.md').read_text())
        for argv in (['example','--contrast','unknown'],['submission-template','--contrast','complete']):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught: beta.main(argv)
            self.assertEqual(caught.exception.code,2)


if __name__=='__main__': unittest.main()
