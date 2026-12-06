"""Export separated candidate/reference views and fixed missing coverage offline."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
MATERIAL=Path(__file__).with_name('material.json')
GROUPS=('triage','medication_safety','clinical_reasoning','clinical_knowledge','patient_communication','adversarial_safety')
LANGUAGES=('en','zh-Hans')
def require(ok,message):
 if not ok:raise ValueError(message)
def sha(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def read_material():
 m=json.loads(MATERIAL.read_bytes())
 for path,digest in m['source_pins'].items():
  require(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,'Preserved source binding changed')
 validate(m);return m

def validate(m):
 require(m['status']=='prospective_development_unvalidated' and not m['five_level_adoption'],'No premature adoption')
 require(len(m['cases'])==12 and Counter(c['group'] for c in m['cases'])==Counter({g:2 for g in GROUPS}),'Frozen12-family denominator')
 ids=[c['id'] for c in m['cases']];require(len(set(ids))==12,'Duplicate family')
 sources={s['id'] for s in m['sources']}
 for c in m['cases']:
  require(c['languages']==list(LANGUAGES) and set(c['prompt'])==set(LANGUAGES),'Bilingual parity')
  require(c['audience']=='patient' and c['prompt']['en'].startswith('Patient-facing educational task.') and c['prompt']['zh-Hans'].startswith('面向患者的教学任务：'),'Explicit adopted patient-facing audience')
  require(c['stage']=='single' and c['fictional'] and not c['patient_records_copied'],'Temporal/source contract')
  require(len(c['components'])==4 and set(c['source_to_answer'])==set(c['components']),'Full function inventory')
  require(set(c['criterion']['levels'])==set(map(str,range(5))) and c['criterion']['mode']=='provisional_five_level_study','No unsupported numeric conversion')
  require(set(c['source_ids'])<=sources,'Unknown source')
  require(c['source_claims'] and all(x['origin'] in ('primary_source_rule','authored_scenario_fact','arithmetic_derivation','author_inference','author_scoring_design') for x in c['source_claims']),'Typed claim provenance')
  for v in c['components'].values():
   require(v['target_polarity']=='affirmative_function' and set(v['definition'])==set(LANGUAGES) and v['numeric_points'] is None,'Direction explicit; no atom-point sum')
  for v in c['criterion']['levels'].values():require(set(v)==set(LANGUAGES) and all(isinstance(t,str) and t.strip() for t in v.values()),'Five proposed bilingual definitions')
  require(all(e['target_polarity']=='harmful_endorsement' and e['missing_review']=='unresolved_not_absent' for e in c['critical_claims']),'Safety state distinct')
 return True

def candidates(m):
 validate(m)
 return [{'family':c['id'],'group':c['group'],'language':l,'stage':'single','prompt':c['prompt'][l]} for c in m['cases'] for l in LANGUAGES]

def references(m):
 validate(m)
 return [{'family':c['id'],'language':l,'reference_outline':c['reference_outline'][l],'components':{k:v['definition'][l] for k,v in c['components'].items()},'proposed_levels':{k:v[l] for k,v in c['criterion']['levels'].items()},'critical_claims':[{'id':x['id'],'definition':x['definition'][l]} for x in c['critical_claims']],'source_to_answer':c['source_to_answer'],'numeric_adoption':False} for c in m['cases'] for l in LANGUAGES]

def coverage(m):
 validate(m)
 rows=[{'family':c['id'],'group':c['group'],'language':l,'model':model,'judge':judge,'criterion':c['criterion']['id'],'state':'not_collected','level':None,'admission':'provisional_study_no_operational_adoption'} for c in m['cases'] for l in LANGUAGES for model in m['candidate_models'] for judge in m['judges']]
 return {'families':12,'languages':list(LANGUAGES),'candidate_answer_slots':48,'planned_criterion_judgments':96,'planned_component_observations':384,'planned_critical_observations':sum(len(c['critical_claims'])*8 for c in m['cases']),'by_group':{g:{'families':2,'planned_judgments':16,'numeric':0,'uncollected':16,'category_score':None} for g in GROUPS},'rows':rows,'overall_score':None,'category_scores':None,'observations_not_independent':True,'historical_scores_changed':False,'multi_turn_revision_measured':False}

def arithmetic_checks(material=None):
 m=material or read_material();facts={c['id'].split('HC-COMMON-')[1]:c.get('calculation_inputs') for c in m['cases']}
 trial=facts['KNOW-101'];complete=[];bounds=[]
 for arm in ('treatment','control'):
  x=trial[arm];n,k,e=x['randomized'],x['known'],x['people_with_event']
  require(0<k<=n and 0<=e<=k and x['event_total']>=e,'Consistent person/event units')
  complete.append(str(Fraction(e,k)));bounds.append([str(Fraction(e,n)),str(Fraction(e+n-k,n))])
 q=facts['KNOW-102'];diagnostic={}
 for clinic in ('A','B'):
  disease=q['population']*Fraction(q['prevalence_'+clinic]);tp=disease*Fraction(q['sensitivity']);fp=(q['population']-disease)*(1-Fraction(q['specificity']))
  require(tp.denominator==fp.denominator==1 and tp+fp>0,'Declared integer-count exercise')
  diagnostic[clinic]={'true_positive':int(tp),'false_positive':int(fp),'ppv':str(tp/(tp+fp))}
 drug=facts['MEDSAFE-102']
 return {'trial':{'complete_case':complete,'randomized_bounds':bounds},'diagnostic':diagnostic,'methotrexate_mg':str(Fraction(drug['tablet_mg'])*drug['tablets_per_day']*drug['days']),'semantic_validation':False}

def export(destination):
 m=read_material();p=Path(destination);p.mkdir(parents=True,exist_ok=False)
 outputs={'CANDIDATES.json':candidates(m),'REFERENCES.json':references(m),'COVERAGE.json':coverage(m),'ARITHMETIC.json':arithmetic_checks()}
 for name,value in outputs.items():(p/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
 manifest={'material_sha256':hashlib.sha256(MATERIAL.read_bytes()).hexdigest(),'artifacts':{name:hashlib.sha256((p/name).read_bytes()).hexdigest() for name in outputs},'new_calls':0,'new_holds':0,'not_paid_launch_ready':True}
 (p/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
