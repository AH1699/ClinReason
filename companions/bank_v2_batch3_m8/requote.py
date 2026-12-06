"""Explicit free re-quote only. Never claims, consumes a go or calls a model."""
import base64,time
from .common import *
from .preflight import observe_prices,check_prices,observe_router_credit,check_credentials
from .credit import price_freshness,observe_and_save
from .prices import quote
from .native import validate_plan

def run():
    require(not (WORK/'REQUOTED.json').exists() and not (WORK/'requote-02').exists(),'One second free quote only; no further retry')
    amendment=read(WORK/'OWNER_CREDIT_AMENDMENT.json')
    require(amendment['owner_decision_verbatim']=='The openrouter balance check should never be a hard block' and amendment['second_free_requote_authorized'] is True and amendment['maximum_additional_free_requotes']==1,'Exact owner amendment')
    require(file_hash(WORK/'REQUOTE_FAILED.json')==amendment['failure_sha256']=='4d0d265d7b39a805e150f19af32048963d8b4a9a61a5146202041a61ee40f7b0','Bound first failure')
    review=amendment['claude_evidence'];require(file_hash(local(ROOT,review['path']))==review['sha256']=='42f9b00892fd4cbfd875fb2e90f42fe48befe402be0a154855ac84869dcb71ed','Bound review')
    evidence=WORK/'requote-02';save(evidence/'ATTEMPT_STARTED.json',{'owner_amendment_sha256':file_hash(WORK/'OWNER_CREDIT_AMENDMENT.json'),'prior_failure_sha256':amendment['failure_sha256'],'at':time.time(),'paid_calls':0})
    plan=read(WORK/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json')
    require(not (WORK/'OWNER_GO.json').exists() and not (WORK/'execution').exists(),'Preparation only')
    try:
        check_credentials(ROOT)
        fresh,profiles=observe_prices(evidence/'prices');check_prices(fresh,profiles,bindings,time.time())
        price_freshness(fresh,time.time())
        balance,credit_check=observe_and_save(observe_router_credit,evidence/'OPENROUTER_OBSERVATION.json',validate_plan(plan)['openrouter'])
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
        require(len(rows)==1512,'All quotes')
        holds=validate_plan(plan);require(sum(holds.values())==745209423 and RETAINED+sum(holds.values())<=CAP,'Full hold fits after authorized release')
        result={'state':'PASS','observed_at':time.time(),'quotes_and_bounds_verified':len(rows),'provider_holds_micro':holds,'maximum_new_hold_micro':sum(holds.values()),'recovery_pool_micro':10544751,'aggregate_after_admission_micro':RETAINED+sum(holds.values()),'uncommitted_after_admission_micro':CAP-RETAINED-sum(holds.values()),'prices_sha256':file_hash(evidence/'prices/BOUND_PRICES.json'),'profiles_sha256':digest(profiles),'profiles_digest_kind':'canonical observed profile object (observer returns it in memory)','openrouter_observation_sha256':file_hash(evidence/'OPENROUTER_OBSERVATION.json'),'openrouter_observation':balance,'openrouter_credit_check':credit_check,'credit_warnings':credit_check['warnings'],'credit_is_advisory':True,'owner_credit_amendment_sha256':file_hash(WORK/'OWNER_CREDIT_AMENDMENT.json'),'evidence_directory':str(evidence.relative_to(ROOT)) if evidence.is_relative_to(ROOT) else str(evidence),'reference_prices_unchanged':True,'routes_settings_bounds_unchanged':True,'quote_rows':rows,'public_gets':7,'account_gets':2,'model_calls':0,'new_hold_admitted_micro':0}
        save(WORK/'REQUOTED.json',result);return {k:v for k,v in result.items() if k!='quote_rows'}
    except BaseException as e:
        save(evidence/'REQUOTE_FAILED.json',{'state':'STOP_NO_SEAL','error_class':type(e).__name__,'reason':str(e),'at':time.time(),'model_calls':0,'no_retry':True});raise
if __name__=='__main__':
    import json
    print(json.dumps(run()))
