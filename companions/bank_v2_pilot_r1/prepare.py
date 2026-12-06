"""Build the development-only 312-slot pilot, never admit or send it."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import time
from .common import ROOT, WORK, PRICE_DIR, M1, FIELDS, read, digest, sha, save, require
from . import requests

MODELS=('anthropic/claude-opus-5.5','deepseek/deepseek-v4-pro-0813','gemini-3.6-flash')


def inheritance():
    tail=ROOT/'work/batch1-backfill-tail-v1';book=tail/'authority.sqlite'
    verification=read(tail/'VERIFICATION.json')
    require(verification['closed_replay_equal'] and digest(book)==verification['closed_book_sha256'],'Verified predecessor book')
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Predecessor book unclosed')
    db=sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        require(all(row[0]=='closed' for row in db.execute('SELECT state FROM units')),'Prior running unit')
        authority=json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0])
        blocked={k:set(authority['blocked'][k]) for k in FIELDS}
        for row in db.execute('SELECT id,logical,semantic,payload_sha256 FROM requests'):
            for k,v in zip(FIELDS,row):blocked[k].add(v)
    finally:db.close()
    supplement=read(ROOT/'work/batch1-recovery-report-v1/SUPPLEMENT.json')
    require(supplement['fresh_allowance_micro']==300000000 and supplement['retained_micro']==35990000,'Current authority amount changed')
    summary={'book_path':str(book.relative_to(ROOT)),'book_sha256':digest(book),
        'verification_sha256':digest(tail/'VERIFICATION.json'),
        'supplement_path':'work/batch1-recovery-report-v1/SUPPLEMENT.json',
        'supplement_sha256':digest(ROOT/'work/batch1-recovery-report-v1/SUPPLEMENT.json'),
        'cap_micro':300000000,'protected_current_micro':35990000,'available_micro':264010000,
        'prior_separate_micro':supplement['prior_retained_micro'],
        'older_separate_usd':supplement['older_separate_liabilities_usd'],
        'blocked_counts':{k:len(v) for k,v in blocked.items()},'historical_holds_released':False}
    new={'cap_micro':300000000,'protected_current_micro':35990000,
        'predecessor_summary_hash':sha(summary),'shared_lock_paths':authority['shared_lock_paths'],
        'blocked':{k:sorted(v) for k,v in blocked.items()},
        'new_pilot_settled_usage_release':True,'historical_hold_release':False}
    return summary,new


def criteria():
    plan=ROOT/'docs/BANK_V2_EXECUTION_PLAN.md';text=plan.read_text()
    section=text.split('### 4.2 Pre-registered pass criteria',1)[1].split('### 4.3 Outcomes',1)[0]
    rows=[line for line in section.splitlines() if line.startswith('| P')]
    require(len(rows)==6,'Six unchanged pass criteria')
    return {'version':'bank-v2-pilot-criteria-r1','plan_sha256':digest(plan),'plan_section_4_2_verbatim':section.strip(),
        'owner_amendments_source':'docs/BANK_V2_M2_REVIEW.md',
        'owner_amendments_sha256':digest(ROOT/'docs/BANK_V2_M2_REVIEW.md'),
        'criteria':{line.split('|')[1].strip():{'name':line.split('|')[2].strip(),'threshold':line.split('|')[3].strip()} for line in rows},
        'planned_denominators':{'families':12,'models':3,'languages':2,'candidate_answers':72,'candidate_review_slots':144,'anchor_review_slots':96,'judges':2},
        'rules':{
         'P1':'Candidate lane only. Mean of complete two-judge pair means, equally weighted across available family/model/language cells; score-4 fraction on numeric candidate reviews. Show planned/available/missing/null counts. Also report 0–4 bounds over missing cells; if missingness can reverse a threshold conclusion, mark that part inconclusive.',
         'P2':'Opus minus Gemini 3.6 on matched family/language cells; two-judge gap at least 0.5 and positive under each judge separately on matched numeric cells. Family spread uses language-averaged model pair means on common languages; count zero/nonzero/unavailable among all 12. Missing cells never become zero.',
         'P3':'Candidate lane complete numeric judge pairs only: both <4 divided by either <4. Zero eligible pairs is inconclusive; disclose excluded missing/null pairs and the fixed 72 planned pairs.',
         'P4':'Primary is the immutable original Batch1 baseline, matched to pilot by original family/subskill, model and language with both judges numeric on both sides. Report matched n out of 72 and dropouts explicitly. Reduction is matched baseline pair mean minus matched pilot pair mean >=0.5. The additive recovery supplement is a separately labelled sensitivity, never silently substituted or pooled.',
         'P5':'Claude records the 12-family validity audit: at most 2 families with a prompt/rubric defect causing a correct answer deduction. Anchor family means across two languages and two judges: reference >=3.5 AND weak <=2 in at least 10/12. Missing anchor reviews make that family unassessed, not passing; show range of possible passing families. No code substitutes for Claude’s validity judgment.',
         'P6':'Primary first-attempt format/contract rejects divided by complete known-accounting HTTP-200 first reviews per judge, combining candidate and anchor lanes; <=5% each. Separately report all physical attempts including replacements, replacement yields and unresolved/missing counts by judge/language/lane. Replacement success does not erase an initial failure or dilute this primary denominator.',
         'replacement_selection':'First valid accepted review per slot; the second attempt exists only after a known-charge format/contract rejection. Raw proposed grades in rejects never enter results or retry selection.',
         'missingness':'No imputed scores, denominator changes, repaired rejected grades or regrading. Numeric nulls and missing reviews remain distinct. Report counts beside every mean.',
         'decision':'If P1–P6 pass, adopt the authoring rules under section 4.3. Owner-approved R3: if P6 fails while P1–P5 pass, adopt the authoring rules and fix and re-measure the output contract before M5; P6 failure alone does not trigger an authoring re-pilot. Inconclusive is not pass. Otherwise Claude reviews under section 4.3; the maximum two authoring pilot rounds remains unchanged.'},
        'sealed_before_paid_calls':True,'paid_calls':0,'clinical_validation':False}


def build():
    prices=read(PRICE_DIR/'PRICE_EVIDENCE.json');profiles=read(PRICE_DIR/'PROFILES.json')
    now=time.time();require(prices['observed_at']<=now<prices['expires_at'],'Fresh prices required before long proof')
    families=[read(p) for p in sorted((M1/'families').glob('*.json'))]
    require(len(families)==12,'Exact signed-off family inventory')
    bank={'version':'bank-v2-development-pilot-v1','development_only':True,'benchmark_eligible':False,
        'system_instruction':read(M1/'INVARIANTS.json')['candidate_system_instruction'],
        'families':families,'source_m1_check_sha256':digest(M1/'CHECK_REPORT.json'),
        'source_review_sha256':digest(ROOT/'docs/BANK_V2_M1_REVIEW.md')}
    slots=[];answers={};candidate_requests={};anchor_requests={}
    for index,f in enumerate(families):
        unit=index//2+1
        for model in MODELS:
            for lang in ('en','zh-Hans'):
                sid='/'.join(('bank-v2-pilot',f['id'],model,lang))
                slot={'id':sid,'unit':unit,'kind':'candidate','lane':'candidate','family':f['id'],
                    'original_family':f['original_batch1_family_id'],'model':model,'language':lang,
                    'provider':'google' if model.startswith('gemini') else 'openrouter'}
                request=requests.candidate(slot,bank,profiles,prices,now)
                slot['quote_micro']=request['quote_micro'];slots.append(slot);candidate_requests[sid]=request
                for judge in ('google','minimax'):
                    q=requests.wire.quote(requests.judges.settings()[judge],prices,now)
                    slots.append({'id':sid+'/'+judge,'unit':unit,'kind':'judge','lane':'candidate',
                        'family':f['id'],'original_family':f['original_batch1_family_id'],'model':model,
                        'language':lang,'provider':judge,'answer_slot':sid,
                        'quote_micro':int(__import__('decimal').Decimal(q['conservative_reservation_scenario_usd'])*1000000)})
        review=read(M1/'reviews'/(f['id']+'.json'))
        for kind in ('reference','weak'):
            for lang in ('en','zh-Hans'):
                sid='/'.join(('bank-v2-anchor',f['id'],kind,lang));text=review[kind]['answers'][lang]
                answers[sid]={'text':text,'answer_sha256':requests.wire.digest(text.encode()),
                    'candidate_request_id':'authored:'+sha({'text':text,'source':digest(M1/'reviews'/(f['id']+'.json'))}),
                    'family':f['id'],'language':lang,'evidence_kind':'author_anchor_not_model_output'}
                for judge in ('google','minimax'):
                    slot={'id':sid+'/'+judge,'unit':unit,'kind':'judge','lane':'anchor','family':f['id'],
                        'original_family':f['original_batch1_family_id'],'model':'authored_anchor',
                        'anchor_kind':kind,'language':lang,'provider':judge,'answer_slot':sid}
                    request=requests.review(slot,f,answers[sid],prices,now)
                    slot['quote_micro']=request['quote_micro'];slots.append(slot);anchor_requests[slot['id']]=request
    counts=Counter((s['kind'],s['lane']) for s in slots)
    require(counts=={('candidate','candidate'):72,('judge','candidate'):144,('judge','anchor'):96},'Fixed 312-call design')
    parent,authority=inheritance()
    for field in FIELDS:
        values=[r[field] for r in [*candidate_requests.values(),*anchor_requests.values()]]
        require(len(values)==len(set(values)) and not set(values)&set(authority['blocked'][field]),'Prepared source/identity duplicate: '+field)
    by_provider={p:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots if s['provider']==p) for p in ('google','minimax','openrouter')}
    total=sum(by_provider.values());require(total<=parent['available_micro'],'Full pilot plus replacement ceiling must fit remaining authority')
    plan={'version':'bank-v2-pilot-run-r1','slots':slots,'units':6,'planned_calls':312,
        'planned_candidates':72,'planned_candidate_reviews':144,'planned_anchor_reviews':96,
        'maximum_replacement_calls':240,'maximum_physical_calls':552,
        'first_attempt_hold_micro':sum(s['quote_micro'] for s in slots),
        'replacement_hold_micro':sum(s['quote_micro'] for s in slots if s['kind']=='judge'),
        'maximum_hold_micro':total,'maximum_hold_by_provider_micro':by_provider,
        'forecast_conservative_spend_micro':9000000,'spend_stop_micro':13500000,
        'budget_cap_micro':300000000,'protected_current_micro':35990000,
        'after_full_commitment_available_micro':264010000-total,
        'input_price_expiry':prices['expires_at'],'bank_sha256':sha(bank),
        'judge_settings':requests.judges.settings(),'output_contract':requests.protocol.VERSION,
        'candidate_profiles':profiles,'concurrency':{'google':1,'minimax':1,'openrouter':1,'ledger_writers':1},
        'source_verify_policy':'once per sealed version per executor; request/capture binding per transaction',
        'replacement_policy':'one identical-wire review replacement only after known settled format/contract rejection; never UNKNOWN; no proposed-grade inspection',
        'E7_window':'Each judge, latest 50 completed slots across candidate and anchor lanes, or fewer early in the run. A first format rejection awaiting its replacement is not a completed slot. Count residual failures only: slots still rejected after their one replacement. Stop at 5 or more residual failures. UNKNOWN stops separately and is never retried. P6 remains first-attempt format rate.',
        'E10_policy':'One owner observation per native account at admission, sufficient for that provider’s full batch commitment. At boundaries, admission observation minus conservative settled cost minus outstanding reserve must be >=0; no further native console receipts. OpenRouter automated observation at admission and every boundary, valid for at most 15 minutes. Owner keeps the observed allocation available to this batch.',
        'owner_amendments_source':'docs/BANK_V2_M2_REVIEW.md',
        'owner_amendments_sha256':digest(ROOT/'docs/BANK_V2_M2_REVIEW.md'),
        'target_launch_date_local':'2026-11-29','timezone':'America/New_York',
        'historical_holds_unchanged':True,'native_admitted':False,'paid_calls':0}
    baseline=read(ROOT/'work/large-batch1-v1/BATCH1_REPORT.json')
    originals={f['original_batch1_family_id'] for f in families}
    matched=[r for r in baseline['pair_inventory'] if r['family'] in originals and r['model'] in MODELS]
    require(len(matched)==72,'Predeclared baseline universe')
    baseline_view={'source_path':'work/large-batch1-v1/BATCH1_REPORT.json','source_sha256':digest(ROOT/'work/large-batch1-v1/BATCH1_REPORT.json'),
        'planned_pairs':72,'complete_numeric_pairs':sum(r['complete_numeric_pair'] for r in matched),'rows':matched,
        'supplement_sensitivity_path':'work/batch1-recovery-report-v1/SUPPLEMENT.json',
        'supplement_sensitivity_sha256':digest(ROOT/'work/batch1-recovery-report-v1/SUPPLEMENT.json')}
    return {'BANK.json':bank,'ANCHOR_INPUTS.json':answers,'PLAN.json':plan,
        'CANDIDATE_REQUESTS.json':candidate_requests,'ANCHOR_REQUESTS.json':anchor_requests,
        'PARENT_SUMMARY.json':parent,'AUTHORITY_PROPOSAL.json':authority,'PASS_CRITERIA.json':criteria(),
        'BASELINE_COMPARISON.json':baseline_view}


def main():
    artifacts=build()
    require(not any((WORK/name).exists() for name in artifacts),'Keep previous prepared artifacts; use a reviewed revision')
    for name,value in artifacts.items():save(WORK/name,value)
    print(json.dumps({k:v for k,v in artifacts['PLAN.json'].items() if k in ('planned_calls','maximum_physical_calls','maximum_hold_micro','maximum_hold_by_provider_micro','after_full_commitment_available_micro','paid_calls')}))


if __name__=='__main__':main()
