"""Allowlisted sealed qv3 fixture readout. No runtime import or registration.

Trust starts at the independently pinned integration receipt, never a caller's
manifest/hash. Only maintained local codec/view functions execute. Archived
source paths are hash evidence, not code to import or run.
"""
from copy import deepcopy
import base64
import hashlib
import json
from pathlib import Path
import sqlite3
from types import FunctionType
from urllib.parse import urlsplit

from . import semantic_quote_provider_v3 as codec
from . import semantic_pair_view_v1 as pair
from scripts import beta_saved_scores_v1 as saved

ROOT=Path(__file__).resolve().parents[2]
COPY_ROOT=ROOT/'data/fixtures/quote_saved_readout_v1'
RECEIPT='data/audit/isolated_quote_integration_v3_verified.json'
RECEIPT_SHA='d7d6480c321747d11884416f201221a37da18b4c641c9061e07085406c733331'
PAIR_SOURCE='benchmark/partner_beta/semantic_pair_view_v1.py'
PAIR_SHA='ad6c6c9077f78a96cb9beb96c4896b1ff7f55257299751267d7b43268c2ee0ef'
SCENARIOS=('unclear','rejected','usage-unknown','timeout','inject_header','wrong_route')
VERSION='quote-saved-readout-v1'
require=codec.q.require


def sha(raw):return hashlib.sha256(raw).hexdigest()


def checked(path, expected):
    path=Path(path)
    require(not any(p.is_symlink() for p in (path,*path.parents)) and path.is_file() and path.stat().st_nlink==1,
            'Missing/linked/nonregular saved evidence')
    raw=path.read_bytes();require(sha(raw)==expected,'Saved evidence hash mismatch: '+path.name)
    return raw


def parsed(raw):return codec.q.strict_json(raw,32*1024*1024)


def receipt():
    value=parsed(checked(ROOT/RECEIPT,RECEIPT_SHA))
    require(value['version']=='isolated-quote-integration-v3-verified' and value['tests_passed']==9 and
            value['real_provider_calls']==0 and not value['production_installation'],'Wrong integration evidence domain')
    checked(ROOT/PAIR_SOURCE,PAIR_SHA)
    # Check exactly the pinned interpreter/quote/compiler sources before use.
    for name in ('benchmark/partner_beta/semantic_quote_provider_v3.py',
                 'benchmark/partner_beta/semantic_quote_contract_v2.py',
                 'benchmark/partner_beta/anchored_components_v2.py',
                 'benchmark/partner_beta/anchored_components_v1.py'):
        checked(ROOT/name,value['preserved_sha256'][name])
    return value


def expected_files(scenario, proof):
    require(type(scenario) is str and scenario in SCENARIOS,'Unknown sealed scenario; arbitrary archives are not supported')
    paths=proof['results'][scenario]['archive_sha256']
    by_name={Path(name).name:(Path(name),digest) for name,digest in paths.items()}
    require(len(by_name)==len(paths)==6 and set(by_name)=={
        'registration.json','manifest.json','execution.sqlite','exchange-events.jsonl','closure.json','closed.json'},
        'Wrong sealed archive membership')
    return by_name


def authenticate(scenario):
    proof=receipt();expected=expected_files(scenario,proof);folder=COPY_ROOT/scenario
    require(folder.is_dir() and folder==folder.resolve() and {p.name for p in folder.iterdir()}==set(expected)|{'origin-registration.json'},
            'Saved copy membership/path changed')
    blobs={name:checked(folder/name,digest) for name,(_,digest) in expected.items()}
    origin_registration=checked(folder/'origin-registration.json',expected['registration.json'][1])
    reg,m,closed,origin=(parsed(blobs[n]) for n in ('registration.json','manifest.json','closure.json','closed.json'))
    plan=reg['plan'];uid=reg['run_id']
    require(origin_registration==blobs['registration.json'] and reg['domain']=='isolated-synthetic-no-real-novelty' and
            reg['fixture_transport_only'] is True and reg['before_claim'] is True and reg['no_resume'] is True and
            origin['known_private_closure'] is True and origin['run_id']==closed['run_id']==plan['run_id']==uid and
            closed['known_operator_closed'] is True and closed['automatic_resume'] is False,
            'Independent origin/closure/domain mismatch')
    require(origin['registration_sha256']==closed['registration_sha256']==sha(blobs['registration.json']) and
            origin['artifact_sha256']=={n:sha(blobs[n]) for n in expected if n!='closed.json'} and
            reg['source_sha256']==origin['source_sha256']==plan['sources_sha256']==json.loads(reg['source_json']) and
            m==plan['manifest'] and closed['plan_sha256']==sha(codec.encoded(plan)) and
            closed['exchange_events_sha256']==sha(blobs['exchange-events.jsonl']), 'Origin/source/archive chain mismatch')
    # No archived-code execution or path-selected import. Only attest bytes.
    for name,digest in reg['source_sha256'].items():
        require(type(name) is str and not Path(name).is_absolute() and '..' not in Path(name).parts,'Invalid source evidence path')
        checked(ROOT/name,digest)
    require(json.loads(reg['plans_json'])[uid]==plan and plan['offline_quote_binding']['codec_version']==codec.VERSION and
            plan['offline_quote_binding']['modes']=={'review_google':'schema','review_minimax':'prompt_only'} and
            plan['offline_quote_binding']['production_adoption'] is False and
            m['offline_quote_binding_version']=='isolated-maintained-quote-binding-v3' and
            reg['transport_binding']['accounts_json']==codec.encoded(plan['accounts']).decode(), 'Unsupported installed quote contract')
    dbpath=folder/'execution.sqlite'
    require(not any(Path(str(dbpath)+s).exists() for s in ('-wal','-shm','-journal')),'Unresolved saved SQLite sidecar')
    with sqlite3.connect(dbpath.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF')
        require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Corrupt saved database')
        tables={name:{row[0]:parsed(row[1].encode()) for row in db.execute('SELECT id,data FROM '+name)}
                for name in ('units','requests')}
    unit=tables['units'][uid];rows=sorted((r for r in tables['requests'].values() if r['unit']==uid),key=lambda r:r['slot'])
    require(unit['state'] in ('closed','closed_uncertain') and unit['plan']==plan and
            unit['closure']==sha(codec.encoded(closed)) and
            closed['request_sha256']=={r['id']:sha(codec.encoded(r)) for r in rows} and
            [r['slot'] for r in rows]==list(range(len(rows))) and
            [r['kind'] for r in m['rows']]==['candidate',*pair.ROLES] and len(m['rows'])==3,
            'Saved terminal rows/planned denominator changed')
    observations={};previous='genesis';claims={r['id']:r for r in rows}
    for seq,line in enumerate(blobs['exchange-events.jsonl'].splitlines(),1):
        event=parsed(line);body=event['body'];rid=body['request_id']
        require(body['seq']==seq and body['previous']==previous and event['sha256']==sha(codec.encoded(body)) and rid in claims,
                'Saved wire chain changed')
        previous=event['sha256'];obs=observations.setdefault(rid,{'actions':[],'wire':None,'capture':None})
        action=body['action'];value=body['value'];row=claims[rid]
        obs['actions'].append(action)
        if action=='claimed':
            require(value=={'slot':row['slot'],'context_sha256':sha(codec.encoded(row['context'])),'account':row['account']},'Claim provenance mismatch')
        elif action=='single_use_send_consumed':require(value=={'account':row['account']},'Send account mismatch')
        elif action=='wire_entered':
            wire=base64.b64decode(value['body_base64'],validate=True)
            role=m['rows'][row['slot']]['kind'];account=plan['accounts'][role]
            target=urlsplit(account['endpoint'])
            profile={'endpoint':account['endpoint'],'model':account['model'],
                     'auth_style':'google_api_key' if account['provider']=='google' else 'bearer'}
            require(value['body_sha256']==sha(wire) and wire==codec.encoded(row['context']['payload']) and
                    value['account']==row['account']==account and value['plan_sha256']==closed['plan_sha256'] and
                    value['source_sha256']==sha(codec.encoded(reg['source_sha256'])) and
                    value['settings_sha256']==sha(codec.encoded(m['config']['adapter'])) and
                    value['method']=='POST' and value['path']==target.path and value['profile']==profile and
                    target.scheme=='https' and target.hostname.endswith('.invalid') and
                    value['headers_contract']=='existing_secure_supplier_value_not_persisted',
                    'Saved wire/body/account/route binding mismatch')
            if row['slot']:
                req=row['context']['quote_request'];role=m['rows'][row['slot']]['kind']
                require(value['nonsecret_headers']==req['headers_without_auth']==plan['offline_quote_binding']['nonsecret_headers'][role] and
                        value['quote_mode']==req['mode']==plan['offline_quote_binding']['modes'][role] and
                        value['quote_body_sha256']==req['body_sha256'] and
                        value['quote_wire_version']==plan['offline_quote_binding']['version'],'Quote headers/mode mismatch')
            obs['wire']=value
        elif action=='capture':obs['capture']=value
        elif action=='unknown':obs.update(capture=value['capture'],failure=value['failure'])
        else:raise ValueError('Unexpected exchange event')
    for row in rows:
        obs=observations[row['id']];prefix=['claimed','single_use_send_consumed','wire_entered']
        require(row['state'] in ('accepted','rejected','unknown'),'Active rows cannot be read as terminal')
        require(obs['actions']==prefix+['capture'] if row['state']!='unknown' else
                obs['actions'] in (prefix+['unknown'],prefix[:2]+['unknown'],prefix[:1]+['unknown']), 'Incomplete exchange sequence')
        cap=obs['capture']
        if cap is not None:
            raw=base64.b64decode(cap['body_base64'],validate=True)
            require(sha(raw)==cap['body_sha256'] and len(raw)==cap['bytes'],'Capture bytes mismatch')
            if row['state']!='unknown':
                require(cap['complete'] and row['outcome']=={'raw_hex':raw.hex(),'http_status':cap['http_status']},'Raw outcome mismatch')
            else:require(not cap['complete'] and row['value'] is None,'Unknown promoted to usable review')
        else:require(row['state']=='unknown','Terminal result without capture')
    # Recheck bytes after SQLite reading to catch concurrent replacement.
    for name,(_,digest) in expected.items():checked(folder/name,digest)
    return proof,reg,rows,observations


def build(scenario='unclear'):
    proof,reg,rows,observations=authenticate(scenario);plan=reg['plan'];m=plan['manifest']
    candidate=next(r for r in rows if r['slot']==0)
    require(candidate['state']=='accepted','This sealed readout requires its recorded complete candidate')
    task=m['semantic_task'];item=codec.q.anchors.template(task['criterion_id'],task['language'],candidate['value']['text'])
    item=parsed(codec.encoded(item))
    # Fixed dependency adapter over the SAME reviewed view code, not a new
    # comparator and not a declaration that qv3 used the frozen v1 prompt.
    protocol={**pair.PROTOCOL,'version':'supplied-quote-observations-v3',
        'review_instructions':'benchmark/partner_beta/semantic_quote_provider_v3.py',
        'review_instructions_sha256':proof['preserved_sha256']['benchmark/partner_beta/semantic_quote_provider_v3.py']}
    compare=FunctionType(pair.compare.__code__,{**pair.compare.__globals__,'PROTOCOL':protocol},'compare_saved_quote_v3')
    reviewers={role:{'reviewer_id':plan['model_identities'][role],'reviewer_kind':'model'} for role in pair.ROLES}
    slots={};details={}
    for slot,planned in enumerate(m['rows']):
        role=planned['kind'];row=next((r for r in rows if r['slot']==slot),None)
        state=row['state'] if row else 'not_dispatched';decoded=None;usage=None;usage_state='not_dispatched'
        if row is not None:
            usage_state='unknown_delivery' if state=='unknown' else 'unknown_usage'
            if row['outcome'] is not None:
                raw=bytes.fromhex(row['outcome']['raw_hex'])
                if slot:
                    ctx=row['context'];require(ctx['item']==item and ctx['reviewer_id']==reviewers[role]['reviewer_id'],'Review input/reviewer drift')
                    decoded=codec.decode(ctx['quote_request'],item,ctx['reviewer_id'],row['outcome']['http_status'],raw)
                    if decoded['usage_model_attributable']:
                        usage=decoded['usage'];usage_state='attributable_inert_fixture_not_invoice'
                    if state=='accepted':
                        require(decoded['machine_checkable'] and decoded==row['value']['quote_decode'] and
                                decoded['compiled_review']==row['value']['review'],'Saved mechanical acceptance/decoder mismatch')
                    else:require(not decoded['machine_checkable'] and row['value'] is None,'Rejected output may not be promoted')
                else:
                    value=parsed(raw)
                    require(value['model']==planned['model'],'Candidate attribution mismatch')
                    usage=codec._usage(plan['accounts'][role]['provider'],value)
                    usage_state='attributable_inert_fixture_not_invoice'
            if slot:
                slots[role]={'state':state,'item':{**deepcopy(item),'review':decoded['compiled_review']} if state=='accepted' else None,
                             'protocol':deepcopy(protocol) if state=='accepted' else None}
        elif slot:slots[role]={'state':state,'item':None,'protocol':None}
        details[role]={'record_state':state,'model':planned['model'],'usage_state':usage_state,'reported_usage':usage,
            'saved_exposure_ticks':row['exposure'] if row else None,'decoded_state':decoded['state'] if decoded else None,
            'decode':deepcopy(decoded),'wire':deepcopy(observations[row['id']]['wire']) if row else None,
            'failure':deepcopy(observations[row['id']].get('failure')) if row else None,
            'raw_outcome':deepcopy(row['outcome']) if row else None,
            'capture':deepcopy(observations[row['id']]['capture']) if row else None,
            'request_context':deepcopy(row['context']) if row else None,
            'request_id':row['id'] if row else None,'wire_entered':bool(row and observations[row['id']]['wire'])}
    comparison=compare(item,reviewers,slots)
    for row in rows:
        if row['slot'] and row['state']=='accepted':
            role=m['rows'][row['slot']]['kind']
            require(comparison['reviews'][role]['evaluation']==row['value']['component_result'],'Saved evaluation changed')
    history=saved.build()
    return {'version':VERSION,'scenario':scenario,'run_id':reg['run_id'],
        'historical':history['historical'],'missing_scores':history['missing_scores'],
        'observation':{'origin':'authenticated_sealed_inert_fixture_not_provider_execution','comparison':comparison,
                       'protocol':protocol,'source_sha256':reg['source_sha256'],'records':details},
        'coverage':{'planned_requests':3,'planned_reviews':2,'records_present':len(rows),
                    'not_dispatched':3-len(rows),'missing_is_zero':False,'denominator_shrunk':False},
        'provenance':{'independent_receipt':RECEIPT,'receipt_sha256':RECEIPT_SHA,
                      'copy_root':str(COPY_ROOT/scenario),'original_origin':str(Path(reg['root'])/'origins'/reg['run_id']),
                      'archive_sha256':{n:d for n,(_,d) in expected_files(scenario,proof).items()},
                      'historical_source':history['source'],'historical_source_sha256':history['source_sha256'],
                      'byte_preserving_copy':True,'origin_identity_not_recreated':True},
        'fixture_only':True,'provider_execution_established':False,'semantic_accuracy_established':False,
        'overall_score':None,'category_scores':None,'ranking':None,'adopted':False,
        'historical_scores_changed':False,'provider_calls':0,'runtime_restored':False,'credentials_available':False,
        'new_spending_usd':'0.000000','new_reservations_usd':'0.000000','current_project_balance_claimed':False}


def render(value,language='en'):
    require(language in ('en','zh-Hans'),'Unsupported language');zh=language=='zh-Hans'
    lines=[saved.render(value,language),
        '## 已封存的观察协议软件测试' if zh else '## Sealed observation-protocol software test','',
        '以下来自虚构响应，不是真实模型或临床结果；没有恢复执行器。' if zh else
        'These are inert fixture responses, not real model or clinical results. No runner is restored.','',
        '| 位置 | 记录状态 | 用量状态 |' if zh else '| Position | Record state | Usage state |','|---|---|---|']
    for role,row in value['observation']['records'].items():
        lines.append('| '+' | '.join((role,row['record_state'],row['usage_state']))+' |')
    cov=value['observation']['comparison']['review_coverage']
    lines += ['',(f"计划评审固定为 2；机械接收记录 {cov['accepted_records']}/2，明确等级 {cov['determinate_ordinal']}/2，未解决或缺失 {cov['unresolved_or_missing']}/2。" if zh else
        f"Fixed planned reviews: 2. Mechanically accepted records {cov['accepted_records']}/2; determinate levels {cov['determinate_ordinal']}/2; unresolved/missing {cov['unresolved_or_missing']}/2."),'',
        '| 观察项 | Google | MiniMax | 对照 |' if zh else '| Component | Google | MiniMax | Relation |','|---|---|---|---|']
    for feature in value['observation']['comparison']['features']:
        states=[]
        for role in pair.ROLES:
            obs=feature['observations'][role];states.append(obs['state']+(' ['+', '.join(obs['possible_states'])+']' if obs['possible_states'] else ''))
        lines.append('| '+' | '.join([feature['feature'],*states,feature['comparison']])+' |')
    lines += ['', '不补零、不缩小分母、不裁决、不生成总分或分类分，不结算费用，也不产生发送权限。' if zh else
        'No zero filling, denominator reduction, adjudication, total/category grade, charge settlement or send permission.',
        '引文、原始响应和来源保存在 JSON 读出中。旧 Google 拒收记录未转换。' if zh else
        'Quotes, raw responses and provenance remain in the JSON readout. The old rejected Google record is not migrated.','']
    return '\n'.join(lines)
