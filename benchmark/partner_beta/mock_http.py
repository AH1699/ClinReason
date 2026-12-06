"""Deterministic in-process HTTP fixture. No sockets, environment, real rates or keys."""
from datetime import datetime,timedelta,timezone
from . import runner
from .budget import sha,encoded


def profile(current,manifest):
    ctx=current['context'];payload=ctx['payload'];now=datetime.now(timezone.utc)
    endpoint=(manifest['candidate']['adapter']['endpoint'] if ctx['provider']=='partner-unverified'
              else 'https://fixture.invalid/no-network')
    return {'review_status':'verified_complete','fixture_only':True,'simulation':False,'currency':'USD',
        'provider':ctx['provider'],'model':ctx['model'],'api_shape':'gemini_interactions' if ctx['provider']=='gemini' else 'chat_completions',
        'endpoint':endpoint,'documented_endpoint':endpoint,'auth_style':'bearer',
        'source_urls':['https://fixture.invalid/simulated-proof'],'evidence_sha256':sha({'fixture_only':True}),
        'verified_at':(now-timedelta(minutes=1)).isoformat(),'valid_until':(now+timedelta(hours=2)).isoformat(),
        'max_billable_input_tokens':1000000,'max_billable_output_tokens':32768,
        'input_usd_per_million_upper':'0.01','output_usd_per_million_upper':'0.01','other_fees_usd_upper':'0',
        'includes_thinking_and_hidden_billable_components':True,'fees_tax_and_rounding_bounded':True,
        'output_limit_semantics':'combined_thought_and_visible','output_enforcement_proof_sha256':sha({'fixture_output':32768}),
        'input_envelope':{'method':'documented_provider_enforced_request_envelope','payload_sha256':sha(payload),
            'endpoint':endpoint,'model':ctx['model'],'covers_entire_request_and_overhead':True,
            'proof_sha256':sha({'fixture_input':True}),'billable_input_tokens_upper':1000000},
        'usage_semantics_verified':manifest.get('mock_faults',{}).get(current['row']['id'])!='release_unproven',
        'completion_usage_includes_all_thoughts':True}


def factory(current,manifest):
    ctx=current['context'];row=current['row'];fault=manifest.get('mock_faults',{}).get(row['id'])
    text=('Offline HTTP fixture; not medical advice or a model result.' if row['kind']=='candidate'
          else encoded(runner.fixture_judgment(ctx['packet'])))
    if ctx['provider']=='gemini':
        raw={'model':ctx['model'],'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
             'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
    else:
        raw={'model':ctx['model'],'choices':[{'finish_reason':'stop','message':{'content':text,'reasoning_content':'DO_NOT_FORWARD_FIXTURE_THINKING'}}],
             'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
    if fault=='missing_usage':raw.pop('usage')
    if fault=='malformed':raw={'model':ctx['model'],'usage':raw['usage']}
    data=encoded(raw).encode()
    class Response:
        status=429 if fault=='rate_limit' else 200
        length=0
        def read(self,n):return data[:n]
    class Connection:
        def request(self,*args,**kwargs):pass
        def getresponse(self):
            if fault=='timeout':raise TimeoutError()
            if fault=='interrupt':raise KeyboardInterrupt()
            return Response()
        def close(self):pass
    return lambda *args,**kwargs:Connection()
