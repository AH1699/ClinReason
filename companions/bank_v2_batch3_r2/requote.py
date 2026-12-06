"""Exactly one owner-gated free re-quote; no model call, go or launch."""
import base64,time
from .common import *
from .preflight import observe_prices,check_prices,observe_router_credit,check_credentials
from .credit import price_freshness,observe_and_save
from .prices import quote
from .native import validate_plan
from . import releases

REVIEW='docs/BANK_V2_M8_R2_GATE_STOP_REVIEW.md'
REVIEW_SHA='4f20ecfeff198526748fb5b8215356e63d403199f0135ab57903abf89e48ed73'
INSTRUCTION='Build the missing revision-2 re-quote and seal code. Once all tests pass, apply the reviewed release, run one free re-quote and seal revision 2. No paid call, go or launch.'

def verify_authority(directory=WORK,root=ROOT):
    a=read(directory/'OWNER_FREEZE_PATH_INSTRUCTION.json');old=read(directory/'OWNER_CONDITIONAL_FREEZE_AUTHORIZATION.json')
    require(a['owner_instruction_verbatim']==INSTRUCTION and a['maximum_free_requotes']==1 and a['gate_required'] is True,'Exact one-use owner instruction')
    require(a['paid_calls_authorized'] is False and a['go_authorized'] is False and a['launch_authorized'] is False,'No paid authority')
    require(a['conditional_authorization_sha256']==file_hash(directory/'OWNER_CONDITIONAL_FREEZE_AUTHORIZATION.json'),'Prior conditional authority binding')
    require(old['owner_authorization']=='After the two required changes pass, apply the reviewed release, run one free re-quote and seal revision 2. No paid call, go or launch.','Prior instruction')
    require(a['claude_evidence']=={'path':REVIEW,'sha256':REVIEW_SHA} and file_hash(local(root,REVIEW))==REVIEW_SHA,'Exact Claude gate-stop review')
    gate=read(directory/'freeze-path-receipts/TEST_GATE.json')
    require(gate['state']=='PASS' and gate['sockets_blocked'] is True and not gate['failures'] and not gate['errors'] and not gate['skipped'],'All targeted tests must pass')
    sources={str(p.relative_to(root)):file_hash(p) for p in (root/'companions/bank_v2_batch3_r2').glob('*.py')}
    require(gate['source_hashes']==sources,'Code unchanged after passing gate')
    return a

def run():
    evidence=WORK/'requote-01'
    require(not any((WORK/n).exists() for n in ('REQUOTED.json','REQUOTE_FAILED.json','requote-01','SEAL.json','OWNER_GO.json','execution')),'One free quote only; no retry or execution')
    save(evidence/'ATTEMPT_STARTED.json',{'at':time.time(),'model_calls':0,'retry_allowed':False})
    try:
        verify_authority(WORK,ROOT)
        plan=read(WORK/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json');holds=validate_plan(plan)
        receipt=releases.reconcile(ROOT,WORK/'RELEASE_PROPOSAL.json')
        require(receipt==read(WORK/'RELEASE_RECEIPT.json') and receipt['state']=='APPLIED' and receipt['amount_micro']==RELEASE and receipt['retained_donor_protection_micro']==DONOR_RETAINED,'Reviewed release committed and reconciled')
        require(sum(holds.values())==638460280 and RETAINED+sum(holds.values())<=CAP,'Full continuation fits after release')
        check_credentials(ROOT)
        fresh,profiles=observe_prices(evidence/'prices');check_prices(fresh,profiles,bindings,time.time());price_freshness(fresh,time.time())
        balance,credit_check=observe_and_save(observe_router_credit,evidence/'OPENROUTER_OBSERVATION.json',holds['openrouter'])
        rows=[]
        for s in plan['slots']:
            if s['kind']=='candidate':
                q=profiles[s['model']]['conservative_quote_micro'];request=read(local(ROOT,bindings['candidate_request_paths'][s['id']]))
                require(digest(request)==bindings['candidate_request_digests'][s['id']],'Candidate pin')
                require(len(base64.b64decode(request['wire_base64'],validate=True))+4096<=profiles[s['model']]['input_cap'],'Actual candidate serialized bound')
            else:
                price=fresh['rates'][s['provider']];q=quote(65536,8192 if s['provider']=='google' else 32768,price['input_rate_per_million_usd'],price['output_rate_per_million_usd'])
            require(q==s['quote_micro'],'Quote changed: stop, never fit bounds')
            rows.append({'slot_id':s['id'],'quote_micro':q,'unchanged':True})
        require(len(rows)==1512,'All quotes');price_freshness(fresh,time.time())
        result={'state':'PASS','observed_at':time.time(),'quotes_and_bounds_verified':len(rows),'provider_holds_micro':holds,'maximum_new_hold_micro':sum(holds.values()),'aggregate_after_admission_micro':RETAINED+sum(holds.values()),'uncommitted_after_admission_micro':CAP-RETAINED-sum(holds.values()),'prices_sha256':file_hash(evidence/'prices/BOUND_PRICES.json'),'profiles_sha256':digest(profiles),'profiles_digest_kind':'canonical observed profile object','openrouter_observation_sha256':file_hash(evidence/'OPENROUTER_OBSERVATION.json'),'openrouter_observation':balance,'openrouter_credit_check':credit_check,'credit_warnings':credit_check['warnings'],'credit_is_advisory':True,'owner_instruction_sha256':file_hash(WORK/'OWNER_FREEZE_PATH_INSTRUCTION.json'),'conditional_authorization_sha256':file_hash(WORK/'OWNER_CONDITIONAL_FREEZE_AUTHORIZATION.json'),'test_gate_sha256':file_hash(WORK/'freeze-path-receipts/TEST_GATE.json'),'release_receipt_sha256':digest(receipt),'evidence_directory':str(evidence.relative_to(ROOT)) if evidence.is_relative_to(ROOT) else str(evidence),'reference_prices_unchanged':True,'routes_settings_bounds_unchanged':True,'quote_rows':rows,'public_gets':7,'account_gets_planned':2,'model_calls':0,'new_hold_admitted_micro':0}
        save(WORK/'REQUOTED.json',result);return {k:v for k,v in result.items() if k!='quote_rows'}
    except BaseException as e:
        save(WORK/'REQUOTE_FAILED.json',{'state':'STOP_NO_SEAL','error_class':type(e).__name__,'reason':str(e),'at':time.time(),'model_calls':0,'no_retry':True});raise

if __name__=='__main__':
    import json
    print(json.dumps(run()))
