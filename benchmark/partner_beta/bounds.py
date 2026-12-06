"""Conservative tariff/token/fee arithmetic. Incomplete evidence fails closed.

A published output setting alone is not a verified all-components billing bound.
Review metadata is an auditable input, not something this arithmetic can certify.
"""
from datetime import datetime,timezone
from decimal import Decimal
from .budget import require,sha,ticks,dollars


def envelope(payload,profile):
    """Validate an exact-request token bound; never infer tokens from byte length."""
    require(profile.get('documented_endpoint')==profile.get('endpoint') and profile.get('endpoint'), 'Endpoint not bound to billing evidence')
    shape=profile.get('api_shape')
    if shape=='chat_completions':
        require('messages' in payload and 'generation_config' not in payload and 'generationConfig' not in payload,
                'Payload/API envelope mismatch')
        require('max_tokens' not in payload and 'max_output_tokens' not in payload,'Ambiguous output limit fields')
        requested=payload.get('max_completion_tokens')
        require(payload.get('n',1)==1 and type(payload.get('n',1)) is int,'Multiple/invalid output count')
    elif shape=='gemini_interactions':
        require('input' in payload and 'generation_config' in payload and 'messages' not in payload
                and 'generationConfig' not in payload and 'max_completion_tokens' not in payload,'Payload/API envelope mismatch')
        config=payload['generation_config'];require(isinstance(config,dict),'Invalid generation envelope')
        requested=config.get('max_output_tokens')
        require(not any(k in config for k in ('candidate_count','candidateCount','maxOutputTokens')),'Ambiguous/multiple output envelope')
    else:raise ValueError('Unsupported billing API envelope')
    require(type(requested) is int and requested>0,'Enforced request output ceiling missing')
    liability=profile.get('max_billable_output_tokens')
    require(type(liability) is int and liability>=requested,'Output liability bound below requested cap')
    semantics=profile.get('output_limit_semantics')
    if semantics=='combined_thought_and_visible':
        require(profile.get('output_enforcement_proof_sha256'),'Combined output enforcement proof missing')
    elif semantics=='visible_with_separately_bounded_thoughts':
        thought=profile.get('max_billable_thought_tokens')
        require(type(thought) is int and thought>=0 and profile.get('output_enforcement_proof_sha256'), 'Separate thinking bound missing')
        require(liability>=requested+thought,'Total output bound omits thinking liability')
    else:raise ValueError('Output limit billing semantics unproven')
    proof=profile.get('input_envelope')
    require(isinstance(proof,dict),'Actual payload input-envelope proof missing')
    require(proof.get('payload_sha256')==sha(payload),'Input proof is for a different payload')
    require(proof.get('endpoint')==profile['endpoint'] and proof.get('model')==profile['model'], 'Input proof endpoint/model mismatch')
    require(proof.get('method') in ('provider_verified_total_token_count','audited_tokenizer_plus_documented_overhead',
                                  'documented_provider_enforced_request_envelope'), 'Unsupported input-bound method; byte ratios are not proof')
    require(proof.get('covers_entire_request_and_overhead') is True and proof.get('proof_sha256'),'Input overhead proof missing')
    count=proof.get('billable_input_tokens_upper')
    require(type(count) is int and count>=0 and type(profile.get('max_billable_input_tokens')) is int
            and count<=profile['max_billable_input_tokens'],'Actual input envelope exceeds reserved bound')
    return {'request_output_cap':requested,'exact_payload_sha256':sha(payload),'input_proof_sha256':sha(proof),
            'input_tokens_upper':count,'total_output_liability_upper':liability}


def quote(payload,profile,*,now=None):
    now=now or datetime.now(timezone.utc)
    require(profile.get('review_status')=='verified_complete','Complete billing-bound evidence missing')
    require(profile.get('simulation') is False,'Fixture prices are not live evidence')
    require(profile.get('currency')=='USD','USD billing contract required')
    require(profile.get('source_urls') and profile.get('evidence_sha256'),'Price/limit source evidence missing')
    require(profile.get('model')==payload.get('model'),'Price model mismatch')
    valid_from=datetime.fromisoformat(profile['verified_at']);valid_until=datetime.fromisoformat(profile['valid_until'])
    require(valid_from.tzinfo is not None and valid_until.tzinfo is not None and valid_from<=now<valid_until,'Price evidence expired or future')
    require(profile.get('includes_thinking_and_hidden_billable_components') is True,'Thinking/other token liability unresolved')
    require(profile.get('fees_tax_and_rounding_bounded') is True,'Fees/tax/rounding liability unresolved')
    verified_envelope=envelope(payload,profile)
    require(not any(payload.get(k) for k in ('tools','grounding','cached_content','previous_interaction_id','background','stream')),'Extra billable features not admitted')
    require(payload.get('store',False) is False,'Storage not admitted')
    require(payload.get('service_tier','standard')=='standard','Unpriced service tier')
    for key in ('max_billable_input_tokens','max_billable_output_tokens'):
        require(type(profile.get(key)) is int and profile[key]>0,'Validated token bound missing')
    for key in ('input_usd_per_million_upper','output_usd_per_million_upper','other_fees_usd_upper'):
        ticks(profile.get(key))
    total=(Decimal(profile['max_billable_input_tokens'])*Decimal(profile['input_usd_per_million_upper'])+
           Decimal(profile['max_billable_output_tokens'])*Decimal(profile['output_usd_per_million_upper']))/1000000
    total+=Decimal(profile['other_fees_usd_upper'])
    require(ticks(total)>0,'Zero-charge assumption not admitted')
    return {'maximum_usd':dollars(ticks(total)),'payload_sha256':sha(payload),'valid_until':profile['valid_until'],
            'simulation':False,'bound_evidence_sha256':sha(profile),'covers_all_billable_components':True,
            'model':profile['model'],'endpoint':profile['endpoint'],'verified_payload_envelope':verified_envelope}


def usage_upper(raw,payload,profile):
    """Verified usage narrows liability conservatively; not an invoice claim."""
    bound=quote(payload,profile)
    require(profile.get('usage_semantics_verified') is True,'Usage billing semantics unproven')
    require(isinstance(raw,dict) and raw.get('model')==profile['model'],'Billed model identity unresolved')
    usage=raw.get('usage');require(isinstance(usage,dict),'Usage unavailable')
    if profile['api_shape']=='gemini_interactions':
        names=('total_input_tokens','total_output_tokens','total_thought_tokens','total_tokens')
        require(all(type(usage.get(k)) is int and usage[k]>=0 for k in names),'Incomplete Gemini usage')
        require(usage.get('total_tool_use_tokens',0)==0,'Unpriced tool usage')
        input_tokens=usage['total_input_tokens'];output_tokens=usage['total_output_tokens']+usage['total_thought_tokens']
        total=usage['total_tokens']
    else:
        names=('prompt_tokens','completion_tokens','total_tokens')
        require(all(type(usage.get(k)) is int and usage[k]>=0 for k in names),'Incomplete chat usage')
        require(profile.get('completion_usage_includes_all_thoughts') is True,'Thinking usage inclusion unproven')
        input_tokens=usage['prompt_tokens'];output_tokens=usage['completion_tokens'];total=usage['total_tokens']
    require(input_tokens+output_tokens==total,'Inconsistent billable usage')
    require(input_tokens<=bound['verified_payload_envelope']['input_tokens_upper']
            and output_tokens<=profile['max_billable_output_tokens'],'Observed usage violates proven envelope')
    amount=(Decimal(input_tokens)*Decimal(profile['input_usd_per_million_upper'])+
            Decimal(output_tokens)*Decimal(profile['output_usd_per_million_upper']))/1000000+Decimal(profile['other_fees_usd_upper'])
    require(ticks(amount)<=ticks(bound['maximum_usd']),'Usage bound exceeds reservation')
    return {'conservative_charge_upper_usd':dollars(ticks(amount)),'provider_invoice_verified':False,
            'raw_sha256':sha(raw),'profile_sha256':sha(profile),'input_tokens':input_tokens,'output_tokens':output_tokens}
