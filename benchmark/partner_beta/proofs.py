"""Select reviewed proof, never infer tokens or retarget an exact-count receipt."""
from copy import deepcopy
from .budget import require,sha,encoded
from . import bounds


def plaintext(payload,shape,maximum_bytes):
    require(type(maximum_bytes) is int and 1<=maximum_bytes<=65536,'Invalid audited byte applicability guard')
    require(len(encoded(payload).encode())<=maximum_bytes,'Outside audited payload scope')
    if shape=='chat_completions':
        require(set(payload)<={'model','messages','max_completion_tokens','thinking','reasoning_effort','reasoning_split','service_tier','n','stream'},'Extra payload features outside global proof')
        messages=payload.get('messages')
        require(isinstance(messages,list) and messages and all(isinstance(m,dict) and set(m)=={'role','content'}
            and m['role'] in ('system','user','assistant') and isinstance(m['content'],str) for m in messages),'Not plain text')
    elif shape=='gemini_interactions':
        require(set(payload)<={'model','system_instruction','input','generation_config','store','service_tier','response_format'},'Extra payload features outside global proof')
        require(isinstance(payload.get('input'),str) and isinstance(payload.get('system_instruction'),str),'Not plain text')
        require(set(payload.get('generation_config',{}))<={'max_output_tokens','thinking_level'},'Extra generation settings')
    else:raise ValueError('Unsupported global proof shape')


def select(bundle,context):
    require(isinstance(bundle,dict) and bundle.get('version')=='partner-beta-proof-bundle-v1','Proof bundle required')
    require(set(bundle)<={'version','exact_payload_profiles','global_envelopes'},'Unknown proof bundle fields')
    payload=context['payload'];digest=sha(payload)
    exact=bundle.get('exact_payload_profiles',{})
    require(isinstance(exact,dict),'Invalid exact proof map')
    if digest in exact:
        profile=deepcopy(exact[digest])
    else:
        global_rows=bundle.get('global_envelopes',[])
        require(isinstance(global_rows,list),'Invalid global proof list')
        candidates=[p for p in global_rows if p.get('model')==context['model'] and
            p.get('provider')==('partner' if context['provider']=='partner-unverified' else context['provider'])]
        require(len(candidates)==1,'No unique reviewed proof for the next exact request')
        profile=deepcopy(candidates[0]);proof=profile.get('input_envelope',{})
        require(proof.get('method')=='documented_provider_enforced_request_envelope','Exact-count/tokenizer proof cannot be retargeted')
        require(proof.get('payload_sha256') is None,'A previously bound request is not a reusable global proof')
        scope=profile.get('global_binding_review',{})
        require(scope.get('review_status')=='verified_complete' and scope.get('scope')=='all_permitted_plaintext_requests_including_overhead'
                and scope.get('proof_sha256'),'Audited global applicability missing')
        plaintext(payload,profile.get('api_shape'),scope.get('max_request_bytes'))
        # Bind an already-audited global envelope, without changing its limit or evidence.
        profile['global_template_sha256']=sha(candidates[0]);proof['payload_sha256']=digest
    require(profile.get('fixture_only') is not True,'Fixture evidence forbidden for live command')
    require(profile.get('provider')==('partner' if context['provider']=='partner-unverified' else context['provider']),'Provider proof mismatch')
    bounds.quote(payload,profile)
    return profile
