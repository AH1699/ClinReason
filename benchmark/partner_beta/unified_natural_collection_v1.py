"""Exact prospective candidate/criterion compilation; no I/O to providers or books."""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import base64
import json
from . import unified_natural_plan_v1 as design
from . import unified_five_level_panel_v1 as original
from . import unified_provider_bridge_v1 as bridge
from . import unified_scoring_v1 as scoring
from .unified_scoring_design_v1 import require


def candidate_quote(model,prices):
    rate=prices['candidate_rates'][model]
    token=(Decimal(rate['input_rate_per_million_usd'])*16000+
           Decimal(rate['output_rate_per_million_usd'])*8192)/1000000
    conservative=(token*Decimal('1.30')+Decimal('.01')).quantize(Decimal('.000001'),rounding=ROUND_CEILING)
    return {'input_scenario_tokens':16000,'billed_output_scenario_tokens':8192,
            'input_rate_per_million_usd':rate['input_rate_per_million_usd'],
            'output_rate_per_million_usd':rate['output_rate_per_million_usd'],
            'conservative_reservation_scenario_usd':str(conservative),'hard_bound':False,'invoice_verified':False}


def candidate_request(slot,accepted,prices):
    body=design.candidate_body(slot,accepted.get(slot['dependency']))
    raw=bridge.encoded(body);quote=candidate_quote(slot['candidate_model'],prices)
    require(len(raw)+4096<=quote['input_scenario_tokens'],'Candidate context exceeds fixed input scenario')
    meaning={'role':'candidate','provider':'google','model':slot['candidate_model'],
             'family':slot['family'],'language':slot['language'],'stage':slot['stage'],
             'input_sha256':scoring.text_sha(body['input']),
             'system_sha256':scoring.text_sha(body['system_instruction'])}
    semantic=scoring.sha(meaning)
    return {'kind':'candidate','slot_id':slot['id'],'provider':'google','model':slot['candidate_model'],
            'family':slot['family'],'language':slot['language'],'stage':slot['stage'],
            'id':scoring.sha({'semantic':semantic,'settings':slot['settings']}),'semantic':semantic,
            'logical':scoring.sha({k:meaning[k] for k in ('role','provider','model','family','language','stage')}),
            'body':body,'payload_sha256':bridge.digest(raw),'request_bytes_base64':base64.b64encode(raw).decode(),
            'endpoint':bridge.ENDPOINTS['google'],'quote':quote,
            'quote_micro':int(Decimal(quote['conservative_reservation_scenario_usd'])*1000000)}


def candidate_capture(request,status,raw,complete):
    require(type(raw) is bytes and len(raw)<=bridge.LIMIT+1,'Bounded original bytes')
    result={'outcome':'unknown' if not complete else 'rejected','answer':None,'accounting':None,
            'accounting_is_provisional':not complete,'can_continue':False,'stop_reasons':[]}
    data=None
    try:
        data=bridge.strict_json(raw,bridge.LIMIT);bridge.usage.finite_json(data)
        require(type(data) is dict,'Provider object required')
        result['accounting']=bridge.usage.account({'judge':'google','model':request['model'],'quote':request['quote']},data)
    except (ValueError,TypeError,KeyError,ArithmeticError,UnicodeError,RecursionError):
        result['stop_reasons'].append('unknown_or_inconsistent_usage')
    try:
        require(complete and status==200 and type(data) is dict and data.get('model')==request['model'],'Incomplete or rejected provider envelope')
        text=bridge.usage.original_wire._text('google',data)
        require(len(text.encode())<=64000,'Candidate answer exceeds fixed collector bound')
        result['answer']={'slot_id':request['slot_id'],'candidate_model':request['model'],'family':request['family'],
             'language':request['language'],'stage':request['stage'],'state':'accepted','text':text,
             'answer_sha256':scoring.text_sha(text),'candidate_request_id':request['id'],
             'candidate_payload_sha256':request['payload_sha256']}
        result['outcome']='accepted'
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):
        result['stop_reasons'].append('candidate_envelope_or_output_rejected')
    if not complete:result['stop_reasons'].append('incomplete_capture')
    if result['accounting'] is not None and result['accounting']['state']!='consistent_conservative_estimate':
        result['stop_reasons'].append('outside_reserved_scenario')
    result['can_continue']=not result['stop_reasons']
    return {'kind':'candidate','request_id':request['id'],'request_body_sha256':request['payload_sha256'],
            'http_status':status,'complete':complete,'raw_sha256':bridge.digest(raw),
            'raw_base64':base64.b64encode(raw).decode(),'evaluation':result}


def reviews(plan,accepted,prices,prepared_at):
    require(set(accepted)=={s['id'] for s in plan['candidate_slots']},'All 16 new candidates required before review phase')
    for slot in plan['candidate_slots']:
        a=accepted[slot['id']]
        require(a['state']=='accepted' and (a['candidate_model'],a['family'],a['language'],a['stage'])==
                (slot['candidate_model'],slot['family'],slot['language'],slot['stage']) and
                a['answer_sha256']==scoring.text_sha(a['text']),'Candidate provenance mismatch')
    catalog=json.loads((design.ROOT/'config/finer_anchor_criteria_v1.json').read_bytes())
    packets=json.loads((design.ROOT/design.CONTEXT).read_bytes())['packets']
    context={(r['family_id'],r['language'],r['stage']):r['packet'] for r in packets}
    settings=original.settings();bundles=[]
    for model in design.MODELS:
        p={'status':'frozen_for_prospective_scoring','numerical_policy_adopted':True,
           'candidate_id':model,'protocol_version':scoring.PROTOCOL,'policy_sha256':scoring.POLICY_SHA,
           'evidence_kind':'prospective_model_reviews','judges':['google','minimax'],
           'judge_models':{j:s['model'] for j,s in settings.items()},
           'judge_settings_sha256':{j:scoring.sha(s) for j,s in settings.items()},
           'criteria':[],'execution_permitted':False,'development_only':True,'original_family_exposed':True}
        sources={'answers':{},'contexts':{},'anchors':{},'critical_errors':{}}
        for family in design.FAMILIES:
            for stage in ('initial','update'):
                en=next(x for x in context[family,'en',stage]['turn_labels'] if x['stage_id']==stage)['critical_errors']
                zh=next(x for x in context[family,'zh-Hans',stage]['turn_labels'] if x['stage_id']==stage)['critical_errors']
                require([e['id'] for e in en]==[e['id'] for e in zh],'Bilingual critical error identity mismatch')
                for e,z in zip(en,zh):
                    require(e['severity']==z['severity'],'Safety source mismatch')
                    sources['critical_errors'][e['id']]={'id':e['id'],'description':e['description'],
                         'description_zh_Hans':z['description'],'original_severity_metadata_not_a_numeric_weight':e['severity'],
                         'source_sha256':design.CONTEXT_SHA,'stage':stage}
            for language in ('en','zh-Hans'):
                for stage in ('initial','update'):
                    slot=next(s for s in plan['candidate_slots'] if s['id']==design.key(model,family,language,stage))
                    answer=accepted[slot['id']];transcript=[deepcopy(slot['user_messages'][0])]
                    if stage=='update':transcript += [{'role':'assistant','content':accepted[slot['dependency']]['text']},deepcopy(slot['user_messages'][1])]
                    ctx=json.dumps(transcript,ensure_ascii=False,sort_keys=True,separators=(',',':'))
                    ah=answer['answer_sha256'];ch=scoring.text_sha(ctx)
                    sources['answers'][ah]=answer['text'];sources['contexts'][ch]=ctx
                    packet=context[family,language,stage]
                    label=next(x for x in packet['turn_labels'] if x['stage_id']==stage)
                    anchors=[a for a in packet['criterion_anchors'] if a['stage_id']==stage]
                    require(len(anchors)==len(label['critical_requirements']),'Original requirements cannot disappear')
                    for orig in anchors:
                        cid=family+'/'+stage+'/'+str(orig['requirement_index']);definition=catalog['criteria'][cid]
                        require(orig['requirement']==label['critical_requirements'][orig['requirement_index']-1],'Anchor order changed')
                        anchor={'criterion_id':cid,'version':original.VERSION,'original_anchor':deepcopy(orig),
                            'source_catalog_sha256':plan['source_sha256']['config/finer_anchor_criteria_v1.json'],
                            'source_context_sha256':design.CONTEXT_SHA,'boundary_rule':catalog['boundary_rule'],
                            'clinical_validation':False,'development_only':True}
                        if definition['anchorability']=='proposed_five_levels':
                            anchor.update(boundary_mode='five_levels',levels={str(i):v for i,v in enumerate(definition['anchors'])})
                        else:
                            require(definition['anchorability']=='unresolved','Unadopted grading mode')
                            anchor.update(boundary_mode='unresolved',levels={},unresolved_reason=definition['reason'])
                        anchor_hash=scoring.sha(anchor);sources['anchors'][anchor_hash]=anchor
                        p['criteria'].append({'family_id':family,'case_id':family+'-'+language,'language':language,'stage_id':stage,
                            'criterion_id':cid,'criterion_version':original.VERSION,'group':'medication_safety' if family==design.FAMILIES[0] else 'clinical_reasoning',
                            'applicable':True,'audience':'patient','answer_sha256':ah,'context_sha256':ch,'anchor_sha256':anchor_hash,
                            'critical_error_ids':[e['id'] for e in label['critical_errors']]})
        p['critical_error_definitions_sha256']=scoring.sha(sources['critical_errors']);p=scoring.bind_plan(p)
        bundles.append(bridge.prepare(p,sources,settings,prices,prepared_at))
    requests=[]
    for slot in plan['review_slots']:
        model,family,language,stage=slot['candidate_slot'].split('/')
        bundle=next(b for b in bundles if b['plan']['candidate_id']==model)
        r=next(r for r in bundle['requests'] if r['packet']['scope']==[family+'-'+language,language,stage] and r['judge']==slot['judge'])
        requests.append({**r,'kind':'judge','slot_id':slot['candidate_slot']+'/'+slot['judge'],'bundle_sha256':bundle['bundle_sha256']})
    require(len(requests)==24 and sum(len(b['plan']['criteria'])*2 for b in bundles)==112,'Fixed review scope mismatch')
    return bundles,requests
