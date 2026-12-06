"""Write-once offline request/budget proposal. No credentials or dispatch API."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import json
import sqlite3
from .common import ROOT, WORK, M1, PRICE_DIR, PROVIDERS, FIELDS, read, save, sha, digest, require
from . import requests, tuple_contract

MODELS=('anthropic/claude-opus-5.5','deepseek/deepseek-v4-pro-0813','gemini-3.6-flash')
LANGUAGES=('en','zh-Hans')
POST_DECEMBER=1796083200  # 2026-12-01 00:00 UTC, previous scope's published transition.


def criteria():
    old=read(ROOT/'work/bank-v2-pilot-m2-r1/PASS_CRITERIA.json')
    out=deepcopy(old)
    out.update(version='bank-v2-round2-six-family-criteria-v1',proposal_requires_claude_check=True,
        threshold_basis='Unchanged plan section 4.2 rates/gaps; family counts scaled by exactly 6/12. No round-1 achieved scores used.',
        original_criteria_sha256=digest(ROOT/'work/bank-v2-pilot-m2-r1/PASS_CRITERIA.json'),
        authoring_review_sha256=digest(ROOT/'docs/BANK_V2_ROUND2_M1_REVIEW.md'))
    for value in out['criteria'].values():
        value['threshold']=value['threshold'].replace('8 of 12','4 of 6').replace('2 of 12','1 of 6').replace('10 of 12','5 of 6')
    out['planned_denominators']={'families':6,'models':3,'languages':2,'candidate_answers':36,
        'candidate_review_slots':72,'anchor_review_slots':48,'judges':2,'first_reviews_per_judge':60}
    for k,v in out['rules'].items():
        out['rules'][k]=v.replace('all 12','all 6').replace('72 planned','36 planned').replace('out of 72','out of 36').replace('12-family','6-family').replace('at most 2 families','at most 1 family').replace('10/12','5/6')
    out['rules']['P6']+=' The separate 24-review contract re-measure contributes no numerator or denominator. With 60 eligible first reviews, at most 3 rejects pass. Missingness is reported; if unobserved eligible outcomes could change the rate conclusion, mark reliability inconclusive.'
    out['rules']['decision']+=' This is authoring round 2, the final permitted pilot. No automatic third pilot: any other failure or inconclusive finding returns to the owner after Claude analysis.'
    out['rules']['reporting']='Report judge, language, model, family and lane, with planned/numeric/null/missing counts beside each statistic. Judge-family affinity is descriptive, never a correction or target adjustment.'
    out['scaled_counts']={'P2_family_spread':{'old':[8,12],'new':[4,6]},
        'P5_max_defective_families':{'old':[2,12],'new':[1,6]},'P5_min_passing_anchor_families':{'old':[10,12],'new':[5,6]}}
    return out


def future_prices():
    prices=read(PRICE_DIR/'PRICE_EVIDENCE.json');profiles=read(PRICE_DIR/'PROFILES.json')
    future=deepcopy(prices)
    excerpt=prices['native_observation']['excerpts']['gemini-4-argon']
    require('$4.00 starting December 1, 2026.' in excerpt[0] and '$20.00 starting December 1, 2026.' in excerpt[1],'Published post-December schedule required')
    future['rates']['google'].update(input_rate_per_million_usd='4.00',output_rate_per_million_usd='20.00')
    future['native_observation']['google']['rates_per_million_usd']['gemini-4-argon']=['4.00','20.00']
    future.update(evidence_kind='saved_public_price_evidence',price_selection='published_future_schedule',forecast_only=True,admission_eligible=False,
        effective_from_epoch=POST_DECEMBER,effective_from_utc='2026-12-01T00:00:00Z',
        effective_until_utc='2027-01-01T00:00:00Z',
        observation_source=str((PRICE_DIR/'PRICE_EVIDENCE.json').relative_to(ROOT)),observation_source_sha256=digest(PRICE_DIR/'PRICE_EVIDENCE.json'),
        note='Observation time is genuine and unchanged. Future rates are a forecast, not a live admission receipt. Re-observe at admission and unit boundaries; changed rates require a reviewed new seal.')
    return future,profiles


def inheritance():
    c2=ROOT/'work/bank-v2-pilot-m3-c2';book=c2/'run/authority.sqlite'
    close=read(c2/'m3-handoff/CLOSEOUT_AUDIT.json');report=read(c2/'m3-handoff/M3_COMBINED_READOUT.json')
    require(close['verified'] and close['inflight']==0 and digest(book)==close['closed_book_sha256'],'Closed C2 parent')
    old=read(c2/'AUTHORITY_PROPOSAL.json');blocked={k:set(old['blocked'][k]) for k in FIELDS}
    with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        for row in db.execute('SELECT id,logical,semantic,payload_sha256 FROM attempts'):
            for k,v in zip(FIELDS,row):blocked[k].add(v)
        require(db.execute("SELECT COUNT(*) FROM attempts WHERE state='intent'").fetchone()[0]==0,'No in-flight parent requests')
    budget=report['budget'];require(budget['total_current_protected_micro']==194429547,'Current protected capacity changed')
    summary={'closed_book_path':str(book.relative_to(ROOT)),'closed_book_sha256':digest(book),
        'closeout_audit_sha256':digest(c2/'m3-handoff/CLOSEOUT_AUDIT.json'),
        'combined_readout_sha256':digest(c2/'m3-handoff/M3_COMBINED_READOUT.json'),
        'parent_seal_sha256':digest(c2/'SEAL.json'),'cap_micro':300000000,
        'protected_current_micro':194429547,'available_micro':105570453,
        'prior_content_blocks':report['cumulative_blocks'],'prior_transport_unknowns':report['cumulative_transport_unknowns'],
        'historical_holds_released':False,'capacity_transfer':False,'new_reserve_admitted_micro':0}
    authority={'cap_micro':300000000,'protected_current_micro':194429547,'predecessor_summary_hash':sha(summary),
        'shared_lock_paths':old['shared_lock_paths'],'blocked':{k:sorted(v) for k,v in blocked.items()},
        'new_pilot_settled_usage_release':True,'historical_hold_release':False,'proposal_only':True}
    return summary,authority


def quote(provider,prices):
    q=requests.wire.quote(requests.judges.settings()[provider],prices,prices['observed_at'])
    return int(Decimal(q['conservative_reservation_scenario_usd'])*1000000)


def hold_summary(slots):
    first=sum(s['quote_micro'] for s in slots)
    replacement=sum(s['quote_micro'] for s in slots if s['kind']=='judge')
    return {'first_attempt_hold_micro':first,'replacement_hold_micro':replacement,
        'maximum_hold_micro':first+replacement,
        'maximum_hold_by_provider_micro':{p:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots if s['provider']==p) for p in PROVIDERS}}


def remeasure(prices,authority):
    analysis=read(WORK/'MINIMAX_REJECT_ANALYSIS.json');bank=read(ROOT/'work/bank-v2-pilot-m2-r1/BANK.json')
    families={f['id']:f for f in bank['families']};slots=[];compiled={};bindings=[]
    for index,s in enumerate(analysis['remeasure_selection']):
        r=read(ROOT/s['binding']['request_path']);h=r['compiled_review']['compact_packet']['parent']['host']
        family=next(f for f in families.values() if f['prompts'][h['language']]==h['context'])
        sid='bank-v2-round2-contract-remeasure/'+r['id'];answer={'text':h['answer'],
            'answer_sha256':requests.wire.digest(h['answer'].encode()),'candidate_request_id':next(iter(r['compiled_review']['host_map'].values()))['candidate_request_id']}
        slot={'id':sid,'unit':1,'kind':'judge','lane':'format_remeasure','family':family['id'],
            'original_family':family['original_batch1_family_id'],'model':'saved_round1_input',
            'provider':'minimax','language':h['language'],'answer_slot':'saved:'+r['id']}
        new=requests.review(slot,family,answer,prices,prices['observed_at'])
        require(new['compiled_review']['compact_packet']['parent']==r['compiled_review']['compact_packet']['parent'],'Re-measure changes serialization only')
        slot['quote_micro']=new['quote_micro'];slots.append(slot);compiled[sid]=new
        bindings.append({**s,'new_slot':sid,'new_request_id':new['id'],
            'new_payload_sha256':new['payload_sha256'],'old_parent_sha256':sha(r['compiled_review']['compact_packet']['parent'])})
    for field in FIELDS:
        require(not {r[field] for r in compiled.values()}&set(authority['blocked'][field]),'Re-measure historical identity collision')
    plan={'version':'round2-contract-remeasure-proposal-v1','slots':slots,'planned_first_calls':24,
        'maximum_replacements':24,'maximum_physical_calls':48,**hold_summary(slots),
        'output_contract':tuple_contract.VERSION,'selection_rule':analysis['selection_rule'],'source_bindings':bindings,
        'gate':{'required_first_attempts':24,'required_languages':{'en':12,'zh-Hans':12},
            'maximum_first_rejects':0,'maximum_missing_or_unknown':0,
            'pass_action':'Stop for Claude format check and a separate owner pilot go; never auto-launch the authoring pilot.',
            'failure_action':'Stop. Preserve all receipts; no iterative paid repair/re-measure loop without new owner design approval.'},
        'statistical_limit':'0/24 has a one-sided 95% binomial upper bound about 11.73%, and the panel oversamples old failures. This is a regression screen, not evidence of <=5% population rejection. Round2 P6 remains a separate prospective measure.',
        'score_policy':'Strict grader validation remains active, but report only contract acceptance/errors and costs. No scores are imported, compared, repaired or substituted into historical or Round2 results.',
        'historical_rubric_limit':'Round1 inputs preserve known historical rubric defects verbatim solely for serialization regression; they do not enter authoring validity or clinical claims.',
        'forecast_conservative_spend_micro':1000000,'spend_stop_micro':1500000,
        'paid_calls':0,'owner_go':False,'approval_required':True}
    return plan,compiled


def build():
    prices,profiles=future_prices();parent,authority=inheritance()
    families=[read(p) for p in sorted((M1/'families').glob('*.json'))]
    require(len(families)==6,'Six signed-off families')
    bank={'version':'bank-v2-round2-development-pilot-v1','development_only':True,'benchmark_eligible':False,
        'system_instruction':read(M1/'INVARIANTS.json')['candidate_system_instruction'],'families':families,
        'source_review_sha256':digest(ROOT/'docs/BANK_V2_ROUND2_M1_REVIEW.md'),
        'source_checkpoint_sha256':digest(M1/'M1_REVISION1_CHECKPOINT.json')}
    slots=[];candidates={};anchors={};answers={};templates={}
    for index,f in enumerate(families):
        unit=index//2+1
        for model in MODELS:
            for lang in LANGUAGES:
                sid='/'.join(('bank-v2-round2-pilot',f['id'],model,lang))
                s={'id':sid,'unit':unit,'kind':'candidate','lane':'candidate','family':f['id'],
                    'original_family':f['original_batch1_family_id'],'model':model,'language':lang,
                    'provider':'google' if model.startswith('gemini') else 'openrouter'}
                r=requests.candidate(s,bank,profiles,prices,prices['observed_at']);s['quote_micro']=r['quote_micro']
                slots.append(s);candidates[sid]=r
                for judge in ('google','minimax'):
                    j={**s,'id':sid+'/'+judge,'kind':'judge','provider':judge,'answer_slot':sid,'quote_micro':quote(judge,prices)}
                    slots.append(j)
                    templates[j['id']]={'slot':j,'family_sha256':sha(f),'requires':'Accepted source-bound candidate answer; never reference/weak answers',
                        'compiler':'companions.bank_v2_round2_m2.requests.review','contract':tuple_contract.VERSION if judge=='minimax' else requests.protocol.VERSION}
        authored=read(M1/'reviews'/(f['id']+'.json'))
        for kind in ('reference','weak'):
            for lang in LANGUAGES:
                sid='/'.join(('bank-v2-round2-anchor',f['id'],kind,lang));text=authored[kind]['answers'][lang]
                answer={'text':text,'answer_sha256':requests.wire.digest(text.encode()),
                    'candidate_request_id':'authored:'+sha({'text':text,'source':digest(M1/'reviews'/(f['id']+'.json'))}),
                    'family':f['id'],'language':lang,'evidence_kind':'author_anchor_not_model_output'}
                answers[sid]=answer
                for judge in ('google','minimax'):
                    s={'id':sid+'/'+judge,'unit':unit,'kind':'judge','lane':'anchor','family':f['id'],
                        'original_family':f['original_batch1_family_id'],'model':'authored_anchor',
                        'anchor_kind':kind,'language':lang,'provider':judge,'answer_slot':sid}
                    r=requests.review(s,f,answer,prices,prices['observed_at']);s['quote_micro']=r['quote_micro']
                    slots.append(s);anchors[s['id']]=r
    require(Counter((s['kind'],s['lane']) for s in slots)=={('candidate','candidate'):36,('judge','candidate'):72,('judge','anchor'):48},'Exact six-family design')
    rp,rr=remeasure(prices,authority)
    for field in FIELDS:
        values=[r[field] for r in [*candidates.values(),*anchors.values(),*rr.values()]]
        require(len(values)==len(set(values)) and not set(values)&set(authority['blocked'][field]),'New identity isolation: '+field)
    plan={'version':'bank-v2-round2-pilot-preparation-v1','slots':slots,'units':3,'execution_units':[1,2,3],
        'planned_calls':156,'planned_candidates':36,'planned_candidate_reviews':72,'planned_anchor_reviews':48,
        'maximum_replacement_calls':120,'maximum_physical_calls':276,**hold_summary(slots),
        'bank_sha256':sha(bank),'judge_settings':requests.judges.settings(),'candidate_profiles':profiles,
        'output_contracts':{'google':requests.protocol.VERSION,'minimax':tuple_contract.VERSION},
        'forecast_conservative_spend_micro':9000000,'spend_stop_micro':13500000,
        'prior_content_blocks':parent['prior_content_blocks'],'prior_transport_unknowns':parent['prior_transport_unknowns'],
        'concurrency':{'google':1,'minimax':1,'openrouter':1,'ledger_writers':1},
        'scope':'Offline M2 proposal. Native admission/execution is not authorized or created.',
        'future_run_directory':'work/bank-v2-pilot-round2-m2/execution/pilot','future_book':'work/bank-v2-pilot-round2-m2/execution/pilot/authority.sqlite',
        'price_validity':'Use the published post-1-December schedule; re-observe at admission/boundaries. Never relabel an expired receipt as fresh.',
        'paid_calls':0,'native_admitted':False}
    total=plan['maximum_hold_micro']+rp['maximum_hold_micro'];protected=parent['protected_current_micro']
    require(total<=parent['available_micro'],'Combined ceiling must fit without releasing old holds')
    budget={'cap_micro':300000000,'existing_protected_micro':protected,'available_before_micro':300000000-protected,
        'pilot':hold_summary(slots),'remeasure':hold_summary(rp['slots']),
        'combined_maximum_new_hold_micro':total,'combined_maximum_by_provider_micro':{p:plan['maximum_hold_by_provider_micro'][p]+rp['maximum_hold_by_provider_micro'][p] for p in PROVIDERS},
        'aggregate_if_both_reserved_micro':protected+total,'margin_micro':300000000-protected-total,
        'pilot_forecast_micro':9000000,'remeasure_forecast_micro':1000000,
        'forecast_basis':'Plan original $9/312-call pilot forecast from Batch1 measured costs. Half the authoring design gives $4.50 at old rates; doubling all cost would give $9, conservatively above doubling only Google. Re-measure uses 24 first reviews plus up to 24 replacements at about $0.019 historical mean = $0.912, rounded to $1. These are spend forecasts, not invoices or reserve ceilings.',
        'scheduled_judge_rates_per_million':prices['rates'],'candidate_rates_per_million':{k:v['rates_per_million'] for k,v in profiles.items()},
        'replacement_reservation':'One full same-quote capacity for every judge slot; no candidate retries.',
        'capacity_transferred_micro':0,'historical_hold_release_micro':0,'reserve_actually_admitted_micro':0,
        'admission_requirements':'Fresh owner native observations must cover full combined provider commitment; OpenRouter automated. Internal cap is separate. Two sequential scopes need closed-book chaining; until an exact carry-forward proof is sealed, retain the full re-measure ceiling in pilot authority (never assume unused capacity released).'}
    baseline_path=ROOT/'work/large-batch1-v1/BATCH1_REPORT.json';baseline=read(baseline_path)
    selected={f['original_batch1_family_id'] for f in families}
    matched=[r for r in baseline['pair_inventory'] if r['family'] in selected and r['model'] in MODELS]
    require(len(matched)==36,'Fixed baseline universe')
    baseline_view={'source_path':str(baseline_path.relative_to(ROOT)),'source_sha256':digest(baseline_path),
        'planned_pairs':36,'rows':matched,'complete_numeric_pairs':sum(r['complete_numeric_pair'] for r in matched),
        'supplement_sensitivity_path':'work/batch1-recovery-report-v1/SUPPLEMENT.json',
        'supplement_sensitivity_sha256':digest(ROOT/'work/batch1-recovery-report-v1/SUPPLEMENT.json'),
        'criterion_defined_before_loading_baseline':True}
    return {'BANK.json':bank,'PLAN.json':plan,'CANDIDATE_REQUESTS.json':candidates,
        'ANCHOR_INPUTS.json':answers,'ANCHOR_REQUESTS.json':anchors,'REVIEW_TEMPLATES.json':templates,
        'PARENT_SUMMARY.json':parent,'AUTHORITY_PROPOSAL.json':authority,'BASELINE_COMPARISON.json':baseline_view,
        'FUTURE_PRICE_FORECAST.json':prices,'CANDIDATE_PROFILES.json':profiles,'BUDGET.json':budget,
        'REMEASURE_PLAN.json':rp,'REMEASURE_REQUESTS.json':rr}


def main():
    # Criteria are written first, with no new score or baseline reads.
    require(not (WORK/'PASS_CRITERIA.json').exists(),'Consumed preparation: preserve old artifacts')
    save(WORK/'PASS_CRITERIA.json',criteria())
    for name,value in build().items():save(WORK/name,value)
    print(json.dumps({'counts':[36,72,48],'budget':read(WORK/'BUDGET.json')['combined_maximum_new_hold_micro'],'paid_calls':0}))

if __name__=='__main__':main()
