"""Exactly one approved operational request; additive practical-estimate policy.

This does NOT certify a contractual all-components maximum, enable the full
runner, change frozen inputs, retry, or release an uncertain commitment.
"""
import argparse
from datetime import datetime,timezone
from decimal import Decimal
import json
from pathlib import Path
from urllib.parse import urlsplit

from benchmark.partner_beta import budget,runner,live,transport,adapter
from benchmark.local_settings import read_setting

ROOT=runner.ROOT
REFERENCE='work/partner-beta-v1/reference-002'
DIRECTORY='work/partner-beta-v1/reference-002-initial-operational-001'
APPROVAL='data/audit/partner_beta_single_minimax_authority_v1.json'
EVIDENCE='data/audit/partner_beta_single_minimax_estimate_v1.json'
SELF='scripts/partner_beta_single_minimax.py'
ENDPOINT='https://api.minimax.io/v1/chat/completions'
MODEL='MiniMax-M3.1-Flash'
REQUEST='2b1c934016444298efd35ff76b0fa9f6764bdce292189d92eca90cdfa0d84eae'
PAYLOAD='8b5e04b6d9e2c945b29f0925a3eb1ed3719ca26e019005f09fe8cf9c591c2ccc'
MANIFEST='4ef3b84d6b4b08e7703db1abb7455520cd62e9cccdabafe6ed04429f4bb7ff41'
OWNER='Sentinel_bc57dd0c8a9881919a152af06447add9'
BASE_OWNER='Sentinel_8047fe30af548191a56cfa7ae32006cc'
require,sha=budget.require,budget.sha


def quote(payload,evidence,approval,*,now=None):
    now=now or datetime.now(timezone.utc)
    require(approval['owner_message_id']==OWNER and approval['max_paid_requests']==1 and
            approval['request_id']==REQUEST and approval['payload_sha256']==PAYLOAD,'Wrong single-request authority')
    require(approval['endpoint']==ENDPOINT and approval['model']==MODEL and
            approval['retries']==0 and approval['subsequent_calls']==0,'Authority scope changed')
    require(sha(payload)==PAYLOAD,'Exact public payload changed')
    require(payload['model']==MODEL and payload['max_completion_tokens']==32768 and
            payload['thinking']=={'type':'adaptive'} and payload['reasoning_effort']=='max' and
            payload['reasoning_split'] is True,'Frozen settings changed')
    require(set(payload)=={'model','messages','max_completion_tokens','thinking','reasoning_effort','reasoning_split'},
            'Unapproved billable feature')
    require([m['role'] for m in payload['messages']]==['system','user'] and
            all(set(m)=={'role','content'} and isinstance(m['content'],str) for m in payload['messages']),
            'Plaintext candidate only')
    start=datetime.fromisoformat(evidence['reviewed_at']);end=datetime.fromisoformat(evidence['valid_until'])
    require(start.tzinfo is not None and end.tzinfo is not None and start<=now<end,'Estimate expired or not current')
    require(end<=datetime.fromisoformat(approval['operational_deadline_at']),'Estimate exceeds authority deadline')
    require(evidence['review_status']=='practical_conservative_estimate_not_verified_contractual_maximum' and
            evidence['endpoint']==ENDPOINT and evidence['model']==MODEL and evidence['payload_sha256']==PAYLOAD,
            'Wrong estimate interpretation or binding')
    require(evidence['account_specific_terms_verified'] is False and evidence['usage_release_supported'] is False,
            'Do not fabricate factual verification')
    values=evidence['arithmetic']
    require(values=={'input_token_allowance':1000000,'generated_output_allowance':524288,
                     'additional_reasoning_allowance':524288,'input_usd_per_million':'0.15',
                     'output_usd_per_million':'0.60','rounded_token_allowance_usd':'0.779146',
                     'tax_fee_rounding_and_other_uncertainty_reserve_usd':'4.220854','reserved_usd':'5.000000'},
            'Practical estimate changed; finite review required')
    token=(Decimal(1000000)*Decimal('.15')+Decimal(1048576)*Decimal('.60'))/1000000
    require(budget.dollars(budget.ticks(token))==values['rounded_token_allowance_usd'],'Estimate arithmetic drift')
    require(Decimal(values['rounded_token_allowance_usd'])+Decimal(values['tax_fee_rounding_and_other_uncertainty_reserve_usd'])==5,
            'Uncertainty reserve omitted')
    require(len(evidence['source_findings'])==4 and len(evidence['assumptions_and_limits'])>=4,'Missing documented basis')
    return {'policy_version':'single-minimax-practical-estimate-v1','maximum_usd':'5.000000',
            'amount_interpretation':'conservative_planning_commitment_not_verified_contractual_maximum',
            'payload_sha256':PAYLOAD,'valid_until':end.isoformat(),'simulation':False,
            'bound_evidence_sha256':sha(evidence),'authority_sha256':sha(approval),
            'covers_all_billable_components':False,'explicit_uncertainty_reserve_usd':'4.220854',
            'endpoint':ENDPOINT,'model':MODEL,'no_downward_settlement_without_support':True}


def reserve_once(ledger,request_id,payload,value,approval,*,fixture=False):
    """Narrow versioned reservation on the SAME aggregate ledger; not a flag bypass."""
    require(request_id==REQUEST and sha(payload)==PAYLOAD,'Wrong request identity')
    require(approval['owner_message_id']==OWNER and approval['max_paid_requests']==1 and
            approval['request_id']==REQUEST and approval['payload_sha256']==PAYLOAD and
            sha(approval)==value['authority_sha256'],'Changed authority at reservation')
    require(value['maximum_usd']=='5.000000' and value['policy_version']=='single-minimax-practical-estimate-v1' and
            value['covers_all_billable_components'] is False,'Wrong commitment semantics')
    require(datetime.now(timezone.utc)<datetime.fromisoformat(value['valid_until']),'Expired before reservation')
    with ledger.transaction() as db:
        meta=ledger.meta(db)
        require(meta['cap']==budget.CAP and meta['allocations']==budget.ALLOCATIONS and not meta['halted'],'Budget policy changed/halted')
        require(meta['simulation']==fixture and meta['baseline']['reconciled'],'Wrong ledger or unresolved baseline')
        require(meta['baseline']['owner_message_id']==BASE_OWNER and meta['baseline']['approval_at']=='2026-11-06T01:24:33Z',
                'Wrong incremental budget boundary')
        require(not db.execute('SELECT 1 FROM requests WHERE id=?',(REQUEST,)).fetchone(),'Already reserved; never resend')
        require('single_minimax_once_v1' not in meta,'Single-request admission already consumed')
        used=ledger.totals(db);liability=budget.ticks(meta['baseline'].get('ambiguous_liability_usd','0'))
        amount=budget.ticks('5');total=sum(used.values())+liability+amount
        require(total<=budget.CAP,'Aggregate cap would be exceeded')
        require(used['reference']+amount<=budget.ALLOCATIONS['reference'],'Reference allocation exceeded')
        require(budget.CAP-total>=budget.ticks('25'),'Insufficient remaining partner-validation headroom')
        admitted=meta.get('admitted_quotes',{})
        admitted[REQUEST]={'quote_sha256':sha(value),'authority_sha256':sha(approval),
                           'authority_expires_at':value['valid_until'],'policy':'single_practical_estimate_only'}
        db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',('admitted_quotes',budget.encoded(admitted)))
        db.execute('INSERT INTO meta VALUES (?,?)',('single_minimax_once_v1',budget.encoded({
            'request_id':REQUEST,'owner_message_id':OWNER,'estimate_sha256':value['bound_evidence_sha256']})))
        # Keep global paid_admission FALSE: the old full-panel contract is not certified.
        db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?)',
                   (REQUEST,'reference',PAYLOAD,amount,'reserved',None,budget.encoded(value)))
        ledger.event(db,REQUEST,'single_practical_estimate_reserved',{'amount_ticks':amount,'policy':value['policy_version'],
            'owner_message_id':OWNER,'aggregate_committed_ticks':total,'contractual_maximum_verified':False})


def record_usage_anomaly(ledger,usage,estimate):
    if usage is None:return False
    anomaly=(usage['prompt_tokens']+usage['completion_tokens']!=usage['total_tokens'] or
             usage['prompt_tokens']>1000000 or usage['completion_tokens']>1048576 or
             estimate is not None and Decimal(estimate)>5)
    if anomaly:
        with ledger.transaction() as db:
            # Do not hide an observed charge beyond the planned reserve or release it.
            if estimate is not None and Decimal(estimate)>5:
                amount=budget.ticks(Decimal(estimate)+Decimal('4.220854'))
                db.execute('UPDATE requests SET bound=MAX(bound,?) WHERE id=?',(amount,REQUEST))
            db.execute('UPDATE meta SET value=? WHERE key=?',(budget.encoded(True),'halted'))
            ledger.event(db,REQUEST,'unexpected_usage_halted_full_liability_retained',{'usage':usage,'token_estimate_usd':estimate})
    return anomaly


class SingleAttempt(transport.HTTPSAttempt):
    def __init__(self,ledger,evidence,approval,*,connection_factory=None):
        super().__init__(ledger,connection_factory=connection_factory)
        self.evidence=evidence;self.approval=approval

    def _reserve(self,request_id,bucket,payload,profile,directory,credential,timeout,max_bytes):
        require(bucket=='reference' and profile=={'endpoint':ENDPOINT,'auth_style':'bearer'},'Wrong route or bucket')
        require(isinstance(credential,str) and credential and credential.isascii() and
                not any(c.isspace() for c in credential),'Credential missing/invalid')
        require(timeout==240 and max_bytes==2097152,'Capture/time guard changed')
        directory=Path(directory).absolute();runner.safe(directory/'request.json')
        require(not directory.exists(),'Existing capture; never resend')
        value=quote(payload,self.evidence,self.approval)
        value['simulation']=self.fixture
        reserve_once(self.ledger,request_id,payload,value,self.approval,fixture=self.fixture)
        return urlsplit(ENDPOINT),value,directory


def binding(root=ROOT):
    root=Path(root)
    require(runner.digest(root/REFERENCE/'manifest.json')==MANIFEST,'Reference manifest changed')
    current=live.prepare(root/REFERENCE)
    require(current['status']=='prepared_not_admitted' and current['request_id']==REQUEST,'Reference position no longer unattempted')
    require(current['row']['id']=='candidate__HC-MT-MEDSAFE-013__en__MiniMax-M3.1-Flash__initial','Wrong logical stage')
    approval=runner.read(root/APPROVAL);evidence=runner.read(root/EVIDENCE)
    value=quote(current['context']['payload'],evidence,approval)
    return {'version':'partner-beta-single-reference-binding-v1','reference_manifest_sha256':MANIFEST,
            'request_id':REQUEST,'context':current['context'],'row':current['row'],'quote':value,
            'authority_file_sha256':runner.digest(root/APPROVAL),'estimate_file_sha256':runner.digest(root/EVIDENCE),
            'execution_source_sha256':runner.digest(root/SELF),'max_paid_requests':1,
            'no_subsequent_call':True,'separate_from_frozen_reference_journal':True}


def prepare(root=ROOT):
    root=Path(root);bound=binding(root);directory=root/DIRECTORY
    runner.safe(directory/'binding.json');require(not directory.exists(),'Single binding already exists')
    directory.mkdir(mode=0o700);runner.write(directory/'binding.json',bound)
    return {'status':'prepared_not_sent','request_id':REQUEST,'payload_sha256':PAYLOAD,'reserved_usd_if_sent':'5.000000'}


def send(root=ROOT):
    root=Path(root);directory=root/DIRECTORY
    ledger=budget.Ledger(root/'work/partner-beta-v1/budget.sqlite')
    with runner.writer_lock(root/REFERENCE),runner.writer_lock(directory):
        require(not (directory/'attempt-started.json').exists() and not (directory/'terminal.json').exists(),'Attempt closed or interrupted; no resend')
        bound=binding(root);require(bound==runner.read(directory/'binding.json'),'Single-request binding changed')
        before=ledger.snapshot();require(not any(r['id']==REQUEST for r in before['requests']),'Request already committed')
        # Existing approved literal local reader. Never execute an env file or log keys.
        try:credential=read_setting(root/'.env.local','MINIMAX_API_KEY',secret=True)
        except (ValueError,OSError):
            terminal={'status':'blocked_not_sent','paid_requests':0,'reason':'existing_credential_unavailable','automatic_retry':False}
            runner.write(directory/'terminal.json',terminal);return terminal
        runner.write(directory/'attempt-started.json',{'at':budget.utc(),'request_id':REQUEST,'payload_sha256':PAYLOAD})
        channel=SingleAttempt(ledger,runner.read(root/EVIDENCE),runner.read(root/APPROVAL))
        result=None;parsed=None;usage=None;estimate=None;http_status=None
        try:
            result=channel.exchange(REQUEST,'reference',bound['context']['payload'],{'endpoint':ENDPOINT,'auth_style':'bearer'},
                directory/'transport',credential=credential,timeout=240,max_bytes=2097152)
            http_status=result['http_status']
            raw=adapter.strict_json(result['raw'],2097152)
            if isinstance(raw,dict) and raw.get('model')==MODEL:
                u=raw.get('usage',{});names=('prompt_tokens','completion_tokens','total_tokens')
                if isinstance(u,dict) and all(type(u.get(k)) is int and u[k]>=0 for k in names):
                    usage={k:u[k] for k in names}
                    if u['prompt_tokens']+u['completion_tokens']==u['total_tokens']:
                        estimate=budget.dollars(budget.ticks((Decimal(u['prompt_tokens'])*Decimal('.15')+
                            Decimal(u['completion_tokens'])*Decimal('.60'))/1000000))
            require(http_status==200,'HTTP refusal')
            parsed=runner.wire.workflow.decode_candidate(raw,'minimax',MODEL)
            runner.write(directory/'visible-answer.json',parsed)
            status='accepted_single_candidate_capture'
        except transport.PreSendRefusal:
            status='blocked_not_sent'
        except KeyboardInterrupt:
            status='interrupted_stop_no_retry'
        except (ValueError,KeyError,TypeError,IndexError,OSError):
            status='captured_rejected_stop' if result is not None else 'delivery_or_capture_unknown_stop'
        finally:credential=None
        billing_anomaly=record_usage_anomaly(ledger,usage,estimate)
        after=ledger.snapshot();new=[r for r in after['requests'] if r['id']==REQUEST]
        terminal={'version':'partner-beta-single-reference-terminal-v1','closed_at':budget.utc(),'status':status,
            'request_id':REQUEST,'payload_sha256':PAYLOAD,'endpoint':ENDPOINT,'model':MODEL,
            'paid_requests_at_most':len(new),'http_status':http_status,'usage':usage,'token_estimate_before_tax_fees_usd':estimate,
            'known_actual_invoice_usd':None,'full_commitment_retained_usd':budget.dollars(new[0]['bound']) if new else '0.000000',
            'unexpected_usage_halted':billing_anomaly,
            'usage_released_any_reservation':False,'visible_answer_sha256':sha(parsed) if parsed is not None else None,
            'visible_answer_characters':len(parsed['text']) if parsed is not None else None,
            'judge_calls':0,'calibration_claim':False,'partner_compatibility_claim':False,'automatic_retry':False,
            'subsequent_call_authorized':False,'reference_journal_modified':False,
            'budget':{k:v for k,v in after.items() if k not in ('requests','baseline')}}
        runner.write(directory/'terminal.json',terminal)
        return terminal


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','send-once','status'))
    args=parser.parse_args()
    if args.action=='prepare':result=prepare()
    elif args.action=='send-once':result=send()
    else:
        path=ROOT/DIRECTORY/'terminal.json'
        result=runner.read(path) if path.exists() else {'status':'no_terminal_record','process_liveness':'not_inferred'}
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
