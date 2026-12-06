"""Freeze-derived offline artifacts. No transport, credentials or score fitting."""
from copy import deepcopy
from collections import Counter
from decimal import Decimal
import sqlite3
import time
from .common import ROOT,WORK,M1,PARENT,PRICE_DIR,PROVIDERS,FIELDS,read,save,sha,digest,require
from companions.bank_v2_round2_m2_r1 import requests
from companions.bank_v2_round2_m2.prepare import MODELS,LANGUAGES,hold_summary


def criteria():
    old=read(PARENT/'PASS_CRITERIA.json');out=deepcopy(old)
    out.update(version='round3-final-six-family-criteria-v1',round2_criteria_sha256=digest(PARENT/'PASS_CRITERIA.json'),
        authoring_review_sha256=digest(WORK/'history/docs/BANK_V2_ROUND3_M1_REVIEW.md'),
        owner_amendments_source=str((M1/'OWNER_AMENDMENTS.md').relative_to(ROOT)),owner_amendments_sha256=digest(M1/'OWNER_AMENDMENTS.md'),
        threshold_basis='Owner amendment after two failed authoring rounds: P1 only becomes 2.6–3.5 and at most 70% at 4. P2–P6/rules/counts/missingness unchanged from round2. No new observed scores were used.',
        no_fourth_round=True,round3_failure_owner_choices=['Batch 2 with the ceiling accepted','Stop at Batch 1'],
        M6_early_read={'scope':'Batch 2 after first three units, not an extra M3 pilot stop','pooled_mean_above':'3.6','action':'stop','unchanged':True})
    out['criteria']['P1']['threshold']='2.6–3.5; at most 70% of reviews at 4'
    out['P1_numeric_bounds']={'pooled_pair_mean_min':'2.6','pooled_pair_mean_max':'3.5','score4_fraction_max':'0.70'}
    out['rules']['decision']='If P1–P6 pass, adopt the authoring rules under amended section 4.3. If P6 fails while P1–P5 pass, adopt the authoring rules and fix and re-measure the output contract before M5, unchanged. Inconclusive is not pass. Otherwise return to the owner: choose Batch 2 with the ceiling accepted or stop at Batch 1. This is the third and final authoring pilot; there is no fourth round.'
    for k in ('P2','P3','P4','P5','P6'):require(out['criteria'][k]==old['criteria'][k] and out['rules'][k]==old['rules'][k],'P2–P6 unchanged')
    return out


def prices():
    current=read(PRICE_DIR/'PRICE_EVIDENCE.json');profiles=read(PRICE_DIR/'PROFILES.json');ceiling=deepcopy(current)
    excerpt=current['native_observation']['excerpts']['gemini-4-argon']
    require('$4.00 starting December 1, 2026.' in excerpt[0] and '$20.00 starting December 1, 2026.' in excerpt[1],'Known published December schedule required')
    ceiling['rates']['google'].update(input_rate_per_million_usd='4.00',output_rate_per_million_usd='20.00')
    ceiling['native_observation']['google']['rates_per_million_usd']['gemini-4-argon']=['4.00','20.00']
    ceiling.update(price_selection='maximum_reviewed_schedule_through_2026_12_31',forecast_only=True,admission_eligible=False,
        observation_source=str((PRICE_DIR/'PRICE_EVIDENCE.json').relative_to(ROOT)),observation_source_sha256=digest(PRICE_DIR/'PRICE_EVIDENCE.json'),
        note='Fresh observation timestamp preserved. Reserve uses published December Google rates; current lower rates may be used for live accounting. Admission and unit boundaries require fresh observations, never this forecast as a fresh receipt.')
    return ceiling,profiles


def parent():
    run=PARENT/'execution/pilot';book=run/'authority.sqlite';v=read(run/'VERIFICATION.json');a=read(run/'ADMISSION_ARTIFACTS.json');p=read(PARENT/'m3-handoff/PROTECTION.json')
    require(v['verified'] and v['stop'] is None and digest(book)==v['book_sha256']=='490b9849132765e78c90804d7e16cc6cff0378ca4da7a9f750b7e8f33777ef98','Closed verified round2 book')
    require(p['aggregate_current_protected_micro']==243897201 and p['uncommitted_micro']==56102799,'Unchanged parent authority')
    blocked={k:set(a['AUTHORITY_PROPOSAL.json']['blocked'][k]) for k in FIELDS}
    with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        require(db.execute("SELECT COUNT(*) FROM attempts WHERE state='intent'").fetchone()[0]==0,'No parent inflight')
        for row in db.execute('SELECT id,logical,semantic,payload_sha256 FROM attempts'):
            for key,val in zip(FIELDS,row):blocked[key].add(val)
    tails={p:[r['transport_error'] for r in v['records'] if r['provider']==p][-3:] for p in PROVIDERS}
    summary={'closed_book_path':str(book.relative_to(ROOT)),'closed_book_sha256':digest(book),
        'verification_sha256':digest(run/'VERIFICATION.json'),'admission_artifacts_sha256':digest(run/'ADMISSION_ARTIFACTS.json'),
        'protection_sha256':digest(PARENT/'m3-handoff/PROTECTION.json'),'protected_before_release_micro':243897201,
        'protected_after_reviewed_release_micro':204652653,'available_after_reviewed_release_micro':95347347,
        'prior_content_blocks':v['cumulative_provider_content_blocks'],'prior_transport_unknowns':v['cumulative_transport_unknowns'],
        'prior_transport_error_tail':tails,'parent_E7_last50':{p:{k:v['format_summary'][p][k] for k in ('E7_window_slots','E7_residual_failures')} for p in ('google','minimax')},
        'E7_scope':'Each separate phase starts its own format window, as in reviewed round2 EXECUTION_RULES.md. Round3 has 0 completed slots/0 residuals before admission; historical windows preserved, not added to P6.',
        'incident_scope':'Cumulative per-provider stream across pilot continuations, round2 re-measure/pilot and this pilot; Google candidates and Google judge share the same provider stream.',
        'third_google_block_stops':True,'historical_results_regraded':False}
    authority={'cap_micro':300000000,'protected_current_micro':204652653,'predecessor_summary_hash':sha(summary),
        'shared_lock_paths':a['AUTHORITY_PROPOSAL.json']['shared_lock_paths'],'blocked':{k:sorted(x) for k,x in blocked.items()},
        'new_pilot_settled_usage_release':True,'historical_hold_release':False,'proposal_only':True,
        'release_overlay_required':True,'release_receipt_path':str((WORK/'RELEASE_RECEIPT.json').relative_to(ROOT))}
    return summary,authority


def build():
    freeze=read(WORK/'FROZEN_INPUTS.json')
    for path,item in freeze['files'].items():require(digest(ROOT/path)==item['sha256']==digest(ROOT/item['source']),'Frozen content drift')
    criteria_value=criteria();require(read(WORK/'PASS_CRITERIA.json')==criteria_value,'Criteria frozen before request/baseline construction')
    price,profiles=prices();summary,authority=parent()
    families=[read(p) for p in sorted((WORK/'inputs/families').glob('*.json'))];require(len(families)==6,'Six frozen families')
    bank={'version':'bank-v2-round3-final-development-pilot-v1','development_only':True,'benchmark_eligible':False,
        'system_instruction':read(M1/'INVARIANTS.json')['candidate_system_instruction'],'families':families,
        'source_review_sha256':freeze['signed_off_review_sha256'],'frozen_inputs_sha256':digest(WORK/'FROZEN_INPUTS.json')}
    slots=[];candidates={};anchors={};answers={};templates={}
    for index,f in enumerate(families):
        unit=index//2+1
        for model in MODELS:
            for lang in LANGUAGES:
                sid='/'.join(('bank-v2-round3-pilot',f['id'],model,lang))
                s={'id':sid,'unit':unit,'kind':'candidate','lane':'candidate','family':f['id'],'original_family':f['original_batch1_family_id'],
                    'model':model,'language':lang,'provider':'google' if model.startswith('gemini') else 'openrouter'}
                r=requests.candidate(s,bank,profiles,price,price['observed_at']);s['quote_micro']=r['quote_micro'];slots.append(s);candidates[sid]=r
                for judge in ('google','minimax'):
                    q=requests.wire.quote(requests.judges.settings()[judge],price,price['observed_at'])
                    j={**s,'id':sid+'/'+judge,'kind':'judge','provider':judge,'answer_slot':sid,
                        'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000),'output_contract':requests.protocol.VERSION}
                    slots.append(j);templates[j['id']]={'slot':j,'family_sha256':sha(f),'requires':'Accepted source-bound candidate answer only; no reference/weak leakage',
                        'compiler':'companions.bank_v2_round2_m2_r1.requests.review','contract':requests.protocol.VERSION}
        authored=read(WORK/'inputs/reviews'/(f['id']+'.json'))
        for kind in ('reference','weak'):
            for lang in LANGUAGES:
                sid='/'.join(('bank-v2-round3-anchor',f['id'],kind,lang));text=authored[kind]['answers'][lang]
                answer={'text':text,'answer_sha256':requests.wire.digest(text.encode()),
                    'candidate_request_id':'authored:'+sha({'text':text,'source':digest(WORK/'inputs/reviews'/(f['id']+'.json'))}),
                    'family':f['id'],'language':lang,'evidence_kind':'author_anchor_not_model_output'}
                answers[sid]=answer
                for judge in ('google','minimax'):
                    s={'id':sid+'/'+judge,'unit':unit,'kind':'judge','lane':'anchor','family':f['id'],'original_family':f['original_batch1_family_id'],
                        'model':'authored_anchor','anchor_kind':kind,'language':lang,'provider':judge,'answer_slot':sid,'output_contract':requests.protocol.VERSION}
                    r=requests.review(s,f,answer,price,price['observed_at']);s['quote_micro']=r['quote_micro'];slots.append(s);anchors[s['id']]=r
    require(Counter((s['kind'],s['lane']) for s in slots)=={('candidate','candidate'):36,('judge','candidate'):72,('judge','anchor'):48},'Same six-family counts')
    for field in FIELDS:
        values=[r[field] for r in [*candidates.values(),*anchors.values()]]
        require(len(values)==len(set(values)) and not set(values)&set(authority['blocked'][field]),'No duplicate/historical identity: '+field)
    holds=hold_summary(slots)
    plan={'version':'bank-v2-round3-pilot-m2-v1','slots':slots,'units':3,'execution_units':[1,2,3],
        'planned_calls':156,'planned_candidates':36,'planned_candidate_reviews':72,'planned_anchor_reviews':48,'maximum_replacement_calls':120,'maximum_physical_calls':276,**holds,
        'bank_sha256':sha(bank),'judge_settings':requests.judges.settings(),'candidate_profiles':profiles,'output_contracts':{p:requests.protocol.VERSION for p in ('google','minimax')},
        'forecast_conservative_spend_micro':9000000,'spend_stop_micro':13500000,
        'prior_content_blocks':summary['prior_content_blocks'],'prior_transport_unknowns':summary['prior_transport_unknowns'],'prior_transport_error_tail':summary['prior_transport_error_tail'],
        'concurrency':{'google':1,'minimax':1,'openrouter':1,'ledger_writers':1},
        'finish_before_epoch':1798761600,'finish_before_local':'2026-12-31 19:00 EST (next published price transition)','closeout_margin_seconds':720,
        'protected_current_micro':authority['protected_current_micro'],'scope':'Round3 only; original flat contracts, one E8 replacement per judge slot. No re-measure.',
        'future_run_directory':str((WORK/'execution/pilot').relative_to(ROOT)),'future_book':str((WORK/'execution/pilot/authority.sqlite').relative_to(ROOT)),
        'paid_calls':0,'native_admitted':False}
    total=holds['maximum_hold_micro'];available=summary['available_after_reviewed_release_micro']
    budget={'cap_micro':300000000,'protected_before_release_micro':243897201,'release_micro':39244548,
        'protected_after_release_micro':204652653,'available_after_release_micro':available,'pilot':holds,
        'aggregate_if_admitted_micro':204652653+total,'margin_micro':available-total,'fits_after_release':total<=available,
        'pilot_forecast_micro':9000000,'spend_stop_micro':13500000,'forecast_basis':'Same $9 conservative six-family forecast and $13.50 E7 spend stop as round2; forecast is not reserve or invoice.',
        'current_observed_judge_rates':read(PRICE_DIR/'PRICE_EVIDENCE.json')['rates'],'ceiling_judge_rates':price['rates'],
        'candidate_rates':{k:v['rates_per_million'] for k,v in profiles.items()},'replacement_reservation':'One full identical-quote E8 allowance for each of 120 judge slots; zero candidate retries.',
        'new_reserve_admitted_micro':0,'old_remeasure_ceiling_retained_micro':4160544,'donor_sent_cost_retained_micro':5908792,'donor_unproven_reserve_retained_micro':153770,
        'balance_scope':'Fresh owner observations cover this entire new pilot allocation; historical costs and unproven reserves remain protected in the aggregate cap. No old balance is refreshed by changing a date.'}
    minimums={p:((n+9999)//10000)*10000 for p,n in holds['maximum_hold_by_provider_micro'].items()}
    balances={'state':'AWAITING_OWNER_CONFIRMATION_AT_SEPARATE_PAID_GO','minimum_micro':minimums,'exact_hold_micro':holds['maximum_hold_by_provider_micro'],
        'wording':'At the later go, confirm yes/no that each listed minimum remains available to this pilot, with no competing spend. No console receipt required for Google/MiniMax.',
        'recording_rule':'For each confirmed provider: state=owner_observed; observer=owner; remaining_micro=the exact displayed confirmed minimum; observed_at=the actual timestamp of the go message; source=that message. No observations exist at M2.',
        'openrouter':'Owner confirmation does not replace fresh automated account/key credit at admission and every unit boundary (15-minute maximum age).',
        'paid_go':False,'owner_observations_created':False}
    baseline_path=ROOT/'work/large-batch1-v1/BATCH1_REPORT.json';base=read(baseline_path);selected={f['original_batch1_family_id'] for f in families}
    matched=[r for r in base['pair_inventory'] if r['family'] in selected and r['model'] in MODELS];require(len(matched)==36,'Fixed original baseline universe')
    baseline={'source_path':str(baseline_path.relative_to(ROOT)),'source_sha256':digest(baseline_path),'planned_pairs':36,'rows':matched,
        'complete_numeric_pairs':sum(r['complete_numeric_pair'] for r in matched),'primary':'Original baseline only',
        'supplement_sensitivity_path':'work/batch1-recovery-report-v1/SUPPLEMENT.json','supplement_sensitivity_sha256':digest(ROOT/'work/batch1-recovery-report-v1/SUPPLEMENT.json'),
        'supplement_role':'Labelled sensitivity only, never substituted or pooled','criteria_sha256_before_baseline_read':digest(WORK/'PASS_CRITERIA.json')}
    return {'BANK.json':bank,'PLAN.json':plan,'CANDIDATE_REQUESTS.json':candidates,'ANCHOR_INPUTS.json':answers,'ANCHOR_REQUESTS.json':anchors,'REVIEW_TEMPLATES.json':templates,
        'PARENT_SUMMARY.json':summary,'AUTHORITY_PROPOSAL.json':authority,'BASELINE_COMPARISON.json':baseline,'BUDGET.json':budget,'BALANCE_PREFLIGHT.json':balances,'CEILING_PRICE_EVIDENCE.json':price,'CANDIDATE_PROFILES.json':profiles}


def main():
    require(not (WORK/'PASS_CRITERIA.json').exists(),'Consumed preparer; preserve artifacts')
    save(WORK/'PASS_CRITERIA.json',criteria())
    save(WORK/'CRITERIA_FREEZE.json',{'sha256':digest(WORK/'PASS_CRITERIA.json'),'frozen_at':time.time(),'paid_calls':0,'baseline_loaded':False})
    artifacts=build()
    for name,value in artifacts.items():save(WORK/name,value)
    print({'slots':len(artifacts['PLAN.json']['slots']),'ceiling_micro':artifacts['PLAN.json']['maximum_hold_micro'],
        'per_provider_micro':artifacts['PLAN.json']['maximum_hold_by_provider_micro'],'margin_micro':artifacts['BUDGET.json']['margin_micro'],'paid_calls':0})

if __name__=='__main__':main()
