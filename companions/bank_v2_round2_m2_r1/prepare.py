"""Prepare two mutually exclusive pilot variants; never execute requests."""
from copy import deepcopy
import json
from .common import ROOT,WORK,PARENT_WORK,FIELDS,read,save,digest,sha,require
from . import requests,tuple_contract


def build():
    bank=read(WORK/'BANK.json');answers=read(WORK/'ANCHOR_INPUTS.json')
    prices=read(WORK/'FUTURE_PRICE_FORECAST.json');oldplan=read(PARENT_WORK/'PLAN.json')
    oldanchors=read(PARENT_WORK/'ANCHOR_REQUESTS.json');artifacts={};manifest={}
    blocked=read(WORK/'AUTHORITY_PROPOSAL.json')['blocked']
    for name,contract in [('positional',tuple_contract.VERSION),('original',requests.protocol.VERSION)]:
        plan=deepcopy(oldplan);anchors={};templates={}
        plan.update(version='bank-v2-round2-pilot-r1',selected_variant=name,
            future_run_directory='work/bank-v2-pilot-round2-m2-r1/execution/pilot',
            future_book='work/bank-v2-pilot-round2-m2-r1/execution/pilot/authority.sqlite')
        plan['output_contracts']['minimax']=contract
        for slot in plan['slots']:
            if slot['kind']!='judge':continue
            slot['output_contract']=contract if slot['provider']=='minimax' else requests.protocol.VERSION
            family=next(f for f in bank['families'] if f['id']==slot['family'])
            if slot['lane']=='anchor':
                r=requests.review(slot,family,answers[slot['answer_slot']],prices,prices['observed_at'])
                if name=='positional' or slot['provider']=='google':require(r==oldanchors[slot['id']],'Preserved wire request drift')
                anchors[slot['id']]=r
            else:templates[slot['id']]={'slot':slot,'family_sha256':sha(family),
                'requires':'Accepted source-bound candidate answer; never reference/weak answers',
                'compiler':'companions.bank_v2_round2_m2_r1.requests.review','contract':slot['output_contract']}
        for field in FIELDS:
            values=[r[field] for r in [*anchors.values(),*read(WORK/'CANDIDATE_REQUESTS.json').values()]]
            require(len(values)==len(set(values)) and not set(values)&set(blocked[field]),'Historical identity collision')
        prefix='variants/'+name+'/'
        for filename,value in [('PLAN.json',plan),('ANCHOR_REQUESTS.json',anchors),('REVIEW_TEMPLATES.json',templates)]:artifacts[prefix+filename]=value
        manifest[name]={'contract':contract,'plan':prefix+'PLAN.json','anchors':prefix+'ANCHOR_REQUESTS.json',
            'templates':prefix+'REVIEW_TEMPLATES.json','maximum_hold_micro':plan['maximum_hold_micro'],
            'candidate_requests_sha256':digest(WORK/'CANDIDATE_REQUESTS.json'),'criteria_sha256':digest(WORK/'PASS_CRITERIA.json')}
    rp=deepcopy(read(PARENT_WORK/'REMEASURE_PLAN.json'))
    rp.update(version='round2-contract-selection-r1',
        gate={'purpose':'Select MiniMax pilot output contract only; never a pilot pass/fail gate',
            'required_first_attempts':24,'required_languages':{'en':12,'zh-Hans':12},'maximum_first_rejects':1,
            'no_unknown_or_terminal_on_any_attempt':True,'no_new_failure_type_on_any_attempt':True,
            'qualifying_variant':'positional','otherwise_variant':'original',
            'either_action':'Stop for Claude check and separate owner pilot go; run exactly the selected sealed variant. No new paid format loop; failed contract belongs to M5.'},
        score_policy='Owner-approved R2: report descriptive exact-level agreement for the 11 accepted-first controls only. Never read grades from rejects or import/replace/pool any historical or pilot result. Grade differences cannot change contract selection.',
        statistical_limit='At most 1/24 first rejects is a contract-selection screen on an enriched panel, not proof of <=5% population rejection. Pilot P6 is separate.')
    controls=[]
    for row in rp['source_bindings']:
        if row['stratum']!='hash_selected_accepted_control':continue
        binding=row['binding']
        for kind in ('request','capture'):require(digest(ROOT/binding[kind+'_path'])==binding[kind+'_sha256'],'Control source drift')
        req=read(ROOT/binding['request_path']);cap=read(ROOT/binding['capture_path'])
        require(not req.get('replacement_of') and cap['result']['outcome']=='accepted','Only original accepted-first controls')
        level=cap['result']['review']['level'];require(type(level) is int and 0<=level<=4,'Numeric accepted control level')
        controls.append({'slot':row['new_slot'],'language':row['language'],'lane':row['lane'],
            'source_request_id':row['source_request_id'],'original_accepted_level':level,'binding':binding})
    require(len(controls)==11,'Exactly 11 controls')
    artifacts.update({'REMEASURE_PLAN.json':rp,'CONTROL_BASELINES.json':{'version':'accepted-first-controls-r1',
        'controls':controls,'planned_controls':11,'owner_approved':True,'descriptive_only':True,
        'primary':'First accepted review per control, including its sole permitted replacement; report first-attempt agreement separately and missing/null explicitly.',
        'flag':'Claude flags at least 3 numeric differences of >=1 level among 11 before pilot go; no automatic contract switch or scoring adjustment.'},
        'PILOT_VARIANTS.json':{'version':'two-mutually-exclusive-pilot-contracts-r1','variants':manifest,
        'run_exactly_one':True,'second_pilot_not_authorized':True,'budget_counts_one_variant_only':True,
        'shared_candidate_requests':'CANDIDATE_REQUESTS.json','shared_bank':'BANK.json','shared_criteria':'PASS_CRITERIA.json'},
        'FAILURE_TAXONOMY.json':{'version':'predeclared-serialization-failures-r1',
            'basis_sha256':digest(WORK/'MINIMAX_REJECT_ANALYSIS.json'),
            'exact_errors':{'Duplicate response field':'duplicate_json_field',
                'Exact flat observation fields':'observation_field_shape','Exact positional observations row width':'observation_field_shape',
                'Exact flat critical fields':'critical_field_shape','Exact positional critical row width':'critical_field_shape'},
            'syntax_regex':r"Expecting ',' delimiter: line \d+ column \d+ \(char \d+\)",
            'syntax_category':'missing_comma_syntax',
            'scope':'All rejected physical attempts, including replacements. Observed field-shape categories map only to exact positional row-width failures. The missing-comma category was observed as a secondary defect in a round-1 duplicate-field reject.',
            'new_failure':'Every other validation/envelope/type/prerequisite/evidence/ID/row-count/root-shape error, or rejection without a known format error, is new. No post-call category expansion.'}})
    return artifacts


def main():
    require(not (WORK/'PILOT_VARIANTS.json').exists(),'Write-once revision preparation')
    for path,value in build().items():save(WORK/path,value)
    print(json.dumps({'pilot_variants':2,'run_variants':1,'controls':11,'paid_calls':0}))

if __name__=='__main__':main()
