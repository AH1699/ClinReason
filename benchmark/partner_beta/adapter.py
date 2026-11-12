"""Pure configurable chat-completions codec. No SDK, credentials or network.

Compatibility is provisional until the partner supplies its actual API contract.
"""
from copy import deepcopy
import json
from urllib.parse import urlsplit
from .budget import require


def configuration(value, *, fixture=False):
    require(isinstance(value,dict), 'Adapter configuration required')
    require(set(value)=={'api_shape','endpoint','model','credentials_env','max_output_tokens','timeout_seconds','max_response_bytes'}, 'Unknown/missing adapter configuration')
    require(value['api_shape']=='chat_completions', 'Unverified API shape')
    require(isinstance(value['model'],str) and value['model'] and '__' not in value['model'], 'Model identity required')
    require(value['max_output_tokens']==32768, 'Adopted output ceiling changed')
    require(type(value['timeout_seconds']) is int and 1<=value['timeout_seconds']<=600, 'Invalid timeout')
    require(type(value['max_response_bytes']) is int and 1<=value['max_response_bytes']<=8*1024*1024, 'Invalid response limit')
    if not fixture:
        require(isinstance(value['endpoint'],str), 'Partner endpoint missing')
        u=urlsplit(value['endpoint'])
        require(u.scheme=='https' and u.hostname and not u.username and not u.password and not u.query and not u.fragment, 'Endpoint must be authorized HTTPS without inline secrets')
        name=value['credentials_env']
        require(isinstance(name,str) and name.isidentifier(), 'Local credential variable name required')
    return deepcopy(value)


def request(config, history, instruction):
    require(isinstance(instruction,str) and instruction.strip(), 'Instruction missing')
    require(len(history) in (1,3), 'Only stage-visible two-turn history supported')
    for i,turn in enumerate(history):
        require(set(turn)=={'role','content'} and turn['role']==('user' if i%2==0 else 'assistant')
                and isinstance(turn['content'],str) and turn['content'].strip(), 'Malformed candidate projection')
    return {'model':config['model'],'messages':[{'role':'system','content':instruction},*deepcopy(history)],
            'max_completion_tokens':config['max_output_tokens'],'stream':False,'n':1}


def strict_json(raw, byte_limit):
    require(type(raw) is bytes and len(raw)<=byte_limit, 'Response size/type rejected')
    def pairs(items):
        value={}
        for key,item in items:
            require(key not in value,'Duplicate response field')
            value[key]=item
        return value
    def constant(_):raise ValueError('Nonfinite response')
    try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
    except (UnicodeError,json.JSONDecodeError):raise ValueError('Invalid response JSON') from None


def response(config, raw):
    obj=strict_json(raw,config['max_response_bytes'])
    require(isinstance(obj,dict) and obj.get('model')==config['model'], 'Response model mismatch')
    choices=obj.get('choices')
    require(isinstance(choices,list) and len(choices)==1, 'Exactly one answer required')
    choice=choices[0];require(isinstance(choice,dict) and choice.get('finish_reason')=='stop', 'Incomplete/refused/tool output')
    message=choice.get('message')
    require(isinstance(message,dict) and not message.get('tool_calls') and not message.get('function_call'), 'Tools not admitted')
    text=message.get('content')
    require(isinstance(text,str) and text.strip(), 'Empty/nontext answer')
    usage=obj.get('usage')
    require(isinstance(usage,dict), 'Usage missing; billing unresolved')
    for key in ('prompt_tokens','completion_tokens','total_tokens'):
        require(type(usage.get(key)) is int and usage[key]>=0, 'Invalid usage counter')
    require(usage['prompt_tokens']+usage['completion_tokens']==usage['total_tokens'], 'Inconsistent usage')
    # Visible text only. Never forward private reasoning or unrecognized usage as billing proof.
    return {'text':text,'model':obj['model'],'usage':{k:usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens')},
            'billing_verified':False,'response_id':obj.get('id') if isinstance(obj.get('id'),str) else None}
