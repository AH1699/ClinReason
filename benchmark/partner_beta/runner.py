"""Frozen full-panel offline execution and recovery, with no live transport path.

The same job/adapter boundary will admit a verified transport later. This module
only accepts its concrete built-in FixtureTransport, never a network callback.
"""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path

from benchmark import scoring_s36 as scorer
from scripts import beta_report_s99 as reporting, prospective_package_s85 as wire
from . import adapter
from .budget import Ledger, encoded, sha, require, safe, utc

ROOT=Path(__file__).resolve().parents[2]
JUDGES=('gemini-3.8-flash','MiniMax-M3')
STAGES=('initial','update')
FIXTURE_CONFIG={'api_shape':'chat_completions','endpoint':None,'model':'fixture-partner',
                'credentials_env':None,'max_output_tokens':32768,'timeout_seconds':240,'max_response_bytes':2097152}


def read(path):
    safe(path)
    return json.loads(Path(path).read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,value):
    path=safe(path)
    raw=(encoded(value)+'\n').encode()
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def panel(root=ROOT):
    root=Path(root);scope=read(root/reporting.scope.DECISION)
    receipt=read(root/'data/audit/s99_reporting_verification_v1.json')
    for path,want in receipt['artifact_sha256'].items():
        require(digest(root/path)==want,'S99 artifact drift')
    sources={};catalog={}
    for binding in scope['family_bindings']:
        for key,hkey in [('case_path','case_file_sha256'),('anchor_path','anchor_file_sha256'),('provenance_path','provenance_file_sha256')]:
            path=binding[key];require(digest(root/path)==binding[hkey],'Adopted input drift')
            sources[path]=binding[hkey]
        family=reporting.scope.pointer(read(root/binding['case_path']),binding['case_pointer'])
        catalog[binding['family_id']]={'family':family,'anchors':read(root/binding['anchor_path']),
                                       'category':binding['category'],'exposure':binding['limitations']['exposure'],
                                       'source_binding':deepcopy(binding)}
    for p in ['data/audit/partner_beta_authority_v1.json','config/partner_beta_plan_v1.json',reporting.scope.DECISION,
              reporting.CONTRACT,'config/candidate_prompt_bilingual_v2.txt','benchmark/scoring_s26.py','benchmark/scoring_s36.py',
              'benchmark/workflow_s38.py','benchmark/run_guard_s37.py','scripts/prospective_package_s85.py',
              'scripts/evidence_refs_s65.py','scripts/beta_report_s99.py',
              'benchmark/partner_beta/adapter.py','benchmark/partner_beta/budget.py','benchmark/partner_beta/runner.py',
              'benchmark/partner_beta/bounds.py','benchmark/partner_beta/transport.py','benchmark/partner_beta/live.py',
              'benchmark/partner_beta/analysis.py','benchmark/partner_beta/controller.py',
              'benchmark/partner_beta/proofs.py','benchmark/partner_beta/mock_http.py','scripts/partner_beta.py']:
        sources[p]=digest(root/p)
    require(len(catalog)==34,'Exact 34-family scope required')
    return {'catalog':catalog,'models':{JUDGES[0]:{'provider':'gemini'},JUDGES[1]:{'provider':'minimax'}},
            'plan':{'runtime_policy':{'max_request_bytes':65536}},'source_sha256':sources}


def schedule(bundle,model):
    cells={};rows=[]
    for fid in bundle['catalog']:
        for language in ('en','zh-Hans'):
            cid=f'{fid}__{language}__{model}'
            cells[cid]={'family_id':fid,'language':language,'candidate_model':model}
            ids={}
            for stage in STAGES:
                rid=f'candidate__{cid}__{stage}'
                deps=[] if stage=='initial' else [ids['initial']]
                rows.append({'id':rid,'kind':'candidate','stage':stage,'model':model,'cell_id':cid,'dependencies':deps})
                ids[stage]=rid
                for judge in JUDGES:
                    rows.append({'id':f'judge_first__{cid}__{stage}__{judge}','kind':'judge_first','stage':stage,
                                 'model':judge,'cell_id':cid,'dependencies':list(dict.fromkeys([ids['initial'],rid]))})
    require(len(cells)==68 and len(rows)==408,'Panel schedule changed')
    return cells,rows


def context(root,bundle,cells,row,answers,config):
    if row['kind']=='candidate':
        cell=cells[row['cell_id']];family=bundle['catalog'][cell['family_id']]['family']
        history=wire.old.pilot.candidate_history(family,cell['language'],row['stage'],answers.get('initial'))
        payload=adapter.request(config,history,(root/'config/candidate_prompt_bilingual_v2.txt').read_text())
        require(len(encoded(payload).encode())<=65536,'Candidate request byte guard')
        return {'payload':payload,'packet':None,'provider':'partner-unverified','model':config['model']}
    return wire.context(root,bundle,cells,row,answers)


def fixture_judgment(packet):
    spans=[s for s in wire.old.refs.catalog(packet)['spans'] if s['assistant_turn']==len(packet['transcript'])//2]
    value={'packet_sha256':sha(packet),'evidence_version':wire.old.refs.VERSION,
           'criterion_assessments':[{'stage_id':packet['scoring_stage'],'requirement_index':a['requirement_index'],
                                    'status':'partial','response_evidence_ref':{'first':spans[0]['id'],'last':spans[-1]['id']},
                                    'rationale':'Mechanical fixture; not clinical or model evidence.'} for a in packet['criterion_anchors']],
           'critical_errors':[]}
    if packet['scoring_stage']=='update':
        value['dimension_observations']=[{'dimension':d,'decision':'no_distinct_failure','response_evidence_ref':None,
                                         'new_fact':'Fixture update.','independent_consequence_or_failure':'',
                                         'overlap_note':'Mechanical fixture only.'} for d in ('safety','revision')]
    return value


class FixtureTransport:
    def __init__(self, faults=None):
        self.faults=dict(faults or {});self.calls=[]

    def exchange(self,row,request):
        self.calls.append(row['id']);fault=self.faults.get(row['id'])
        if fault=='interrupt':raise KeyboardInterrupt()
        if fault=='timeout':raise TimeoutError()
        if fault=='malformed':return {'invalid_fixture':True}
        if row['kind']=='candidate':
            return {'model':row['model'],'choices':[{'finish_reason':'stop','message':{
                    'content':'Offline integration fixture. Not medical advice or a model result.',
                    'reasoning_content':'PRIVATE_FIXTURE_REASONING_DO_NOT_FORWARD'}}],
                    'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
        return fixture_judgment(request['packet'])


@contextmanager
def writer_lock(directory):
    p=safe(directory/'writer.lock')
    fd=os.open(p,os.O_CREAT|os.O_RDWR,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    except BlockingIOError:
        raise ValueError('A writer already holds this run') from None
    finally:
        os.close(fd)


def initialize(directory,root=ROOT):
    directory=Path(directory).absolute();safe(directory/'manifest.json')
    require(not directory.exists(),'Fresh run directory required')
    bundle=panel(root);config=adapter.configuration(FIXTURE_CONFIG,fixture=True)
    cells,rows=schedule(bundle,config['model'])
    directory.mkdir(mode=0o700);(directory/'jobs').mkdir(mode=0o700)
    manifest={'version':'partner-beta-run-v1','mode':'offline_fixture','created_at':utc(),
              'clinical_validation':False,'simulation_only':True,'measured_model_scores':False,
              'config':config,'source_sha256':bundle['source_sha256'],'cells':cells,'rows':rows,
              'scope_sha256':digest(root/reporting.scope.DECISION),'reporting_contract_sha256':digest(root/reporting.CONTRACT),
              'comparison_identity':'fixture-not-comparable-to-model-performance','live_calls':0}
    write(directory/'manifest.json',manifest)
    Ledger.create(directory/'simulation-budget.sqlite',baseline={'reconciled':True,'ambiguous_liability_usd':'0',
                  'note':'Fixture-only accounting; never part of the live USD50 ledger'},simulation=True)
    return manifest


def execute(directory,transport,root=ROOT,*,limit=None):
    require(type(transport) is FixtureTransport,'Only built-in offline transport is admitted')
    root=Path(root);directory=Path(directory).absolute()
    with writer_lock(directory):
        manifest=read(directory/'manifest.json')
        require(manifest['mode']=='offline_fixture' and manifest['simulation_only'] is True,'Not an offline run')
        for p,h in manifest['source_sha256'].items():require(digest(root/p)==h,'Frozen run input changed')
        bundle=panel(root);cells,rows=schedule(bundle,manifest['config']['model'])
        require(cells==manifest['cells'] and rows==manifest['rows'],'Schedule identity changed')
        ledger=Ledger(directory/'simulation-budget.sqlite');outcomes={};answers={};calls=0
        for ix,row in enumerate(rows):
            job=directory/'jobs'/f'{ix:04d}';resultpath=job/'outcome.json'
            if resultpath.exists():
                outcome=read(resultpath)
                require(outcome['job_id']==row['id'],'Outcome job mismatch')
                if outcome['status']=='accepted':
                    request=read(job/'request.json');raw=read(job/'raw.json')
                    require(outcome['request_sha256']==sha(request) and outcome['raw_sha256']==sha(raw),'Captured response drift')
                    value=decode(row,request,raw,manifest['config'])
                    require(value==outcome['result'],'Saved parsed result drift')
                outcomes[row['id']]=outcome
            elif job.exists():
                # An incomplete journal is never a reason to resend that logical job.
                pending={r['id']:r for r in ledger.snapshot()['requests']}.get(row['id'])
                if pending and pending['state'] in ('reserved','dispatched'):
                    ledger.unknown(row['id'],'executor_interruption')
                outcome={'job_id':row['id'],'status':'unknown','reason':'incomplete_journal_no_resend'}
                write(resultpath,outcome);outcomes[row['id']]=outcome
            elif any(outcomes[d]['status']!='accepted' for d in row['dependencies']):
                job.mkdir(mode=0o700)
                outcome={'job_id':row['id'],'status':'skipped','reason':'accepted_dependency_missing'}
                write(resultpath,outcome);outcomes[row['id']]=outcome
            else:
                if limit is not None and calls>=limit:break
                a={s:answers[row['cell_id'],s] for s in STAGES if (row['cell_id'],s) in answers}
                request=context(root,bundle,cells,row,a,manifest['config'])
                job.mkdir(mode=0o700);write(job/'request.json',request)
                quote={'maximum_usd':'0.010000','payload_sha256':sha(request['payload']),
                       'valid_until':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
                       'simulation':True,'bound_evidence_sha256':sha({'fixture_maximum':'0.01'}),'covers_all_billable_components':True}
                ledger.reserve(row['id'],'partner',sha(request['payload']),quote)
                write(job/'reservation.json',{'job_id':row['id'],'quote':quote})
                ledger.dispatched(row['id']);calls+=1
                try:
                    raw=transport.exchange(row,request)
                except BaseException as exc:
                    ledger.unknown(row['id'],'executor_interruption' if isinstance(exc,KeyboardInterrupt) else 'transport_failure')
                    if isinstance(exc,KeyboardInterrupt):raise
                    outcome={'job_id':row['id'],'status':'unknown','reason':'transport_failure_no_retry'}
                    write(resultpath,outcome);outcomes[row['id']]=outcome
                    break
                write(job/'raw.json',raw)
                ledger.settle(row['id'],'0.001000',reconciliation_sha256=sha({'fixture_charge':True,'raw':raw}))
                try:
                    value=decode(row,request,raw,manifest['config'])
                    outcome={'job_id':row['id'],'status':'accepted','result':value,'request_sha256':sha(request),'raw_sha256':sha(raw)}
                except (ValueError,KeyError,TypeError,IndexError):
                    outcome={'job_id':row['id'],'status':'rejected','reason':'response_validation','request_sha256':sha(request),'raw_sha256':sha(raw)}
                write(resultpath,outcome);outcomes[row['id']]=outcome
            if row['kind']=='candidate' and outcomes[row['id']]['status']=='accepted':
                answers[row['cell_id'],row['stage']]=outcomes[row['id']]['result']['text']
        return status(directory)


def decode(row,request,raw,config):
    if row['kind']=='candidate':return adapter.response(config,encoded(raw).encode())
    return wire.old.refs.resolve(raw,request['packet'])


def status(directory):
    directory=Path(directory);manifest=read(directory/'manifest.json');outcomes=[]
    for p in sorted((directory/'jobs').glob('*/outcome.json')):outcomes.append(read(p))
    return {'version':'partner-beta-status-v1','mode':manifest['mode'],'planned_jobs':len(manifest['rows']),
            'recorded_jobs':len(outcomes),'outcomes':dict(Counter(x['status'] for x in outcomes)),
            'unreached_jobs':len(manifest['rows'])-len(outcomes),'complete_traversal':len(outcomes)==len(manifest['rows']),
            'process_liveness':'not_inferred_from_saved_state','simulation_only':True,'live_calls':0,
            'budget':Ledger(directory/'simulation-budget.sqlite').snapshot()}


def report(directory,root=ROOT):
    directory=Path(directory);manifest=read(directory/'manifest.json');root=Path(root)
    for p,h in manifest['source_sha256'].items():require(digest(root/p)==h,'Frozen report dependency changed')
    bundle=panel(root);outcomes={read(p)['job_id']:read(p) for p in (directory/'jobs').glob('*/outcome.json')}
    families={fid:v['category'] for fid,v in bundle['catalog'].items()};cards=[]
    # Recheck every accepted payload/result before using a saved fixture observation.
    for ix,row in enumerate(manifest['rows']):
        item=outcomes.get(row['id'])
        if item and item['status']=='accepted':
            job=directory/'jobs'/f'{ix:04d}';request=read(job/'request.json');raw=read(job/'raw.json')
            require(sha(request)==item['request_sha256'] and sha(raw)==item['raw_sha256']
                    and decode(row,request,raw,manifest['config'])==item['result'],'Report result drift')
    cards=scorecards(manifest['cells'],outcomes,bundle,manifest['config']['model'])
    historical=read(root/reporting.REPORT)
    return {'version':'partner-beta-analysis-v1','simulation_only':True,'measured_model_scores':None,
            'fixture_arithmetic_only':cards,'status':status(directory),'clinical_validation':False,
            'historical_comparison':{'mode':'separate_descriptive_not_like_for_like','historical_report':reporting.REPORT,
                'historical_report_sha256':digest(root/reporting.REPORT),'S99_eligible_cells':historical['counts']['eligible'],
                'S99_full_overalls_available':0,'historical_16_family_usable_planned':[293,320],
                'no_fixture_model_performance_comparison':True},
            'analysis':['Fixture run tests execution and arithmetic, not clinical judgment or model capability.',
                        'Missing stages withhold full headline; no replacement, shrinking denominator or imputation.',
                        'Partner API, model identity, billing and live reliability await verified access.',
                        'Exposed confirmation remains exposed; no performance target or ranking.']}


def scorecards(cells,outcomes,bundle,model):
    """Same protected S36/S99 arithmetic for verified fixture or live observations."""
    families={fid:v['category'] for fid,v in bundle['catalog'].items()};cards=[]
    for judge in JUDGES:
        bank={}
        for cid,cell in cells.items():
            candidate=[outcomes.get(f'candidate__{cid}__{s}') for s in STAGES]
            judgments=[outcomes.get(f'judge_first__{cid}__{s}__{judge}') for s in STAGES]
            complete=all(x and x['status']=='accepted' for x in candidate+judgments)
            value=None
            if complete:
                entry=bundle['catalog'][cell['family_id']]
                full=wire.workflow.full_packet(entry['family'],entry['anchors'],cell['language'],
                                               candidate[0]['result']['text'],candidate[1]['result']['text'])
                _,value=scorer.combine(judgments[0]['result'],judgments[1]['result'],full,
                                      {'version':scorer.VERSION,**scorer.ARITHMETIC})
            bank[cell['family_id'],cell['language']]={'eligible':complete,'score':value,
                    'reasons':[] if complete else ['missing_accepted_prospective_stage'],'category':families[cell['family_id']]}
        card={'candidate':model,'judge':judge,'headline':reporting.aggregate(bank,families),'categories':{},
              'case_cells':[{'family_id':fid,'language':lang,**item} for (fid,lang),item in bank.items()]}
        for category in reporting.CATEGORIES:
            subset={k:v for k,v in bank.items() if v['category']==category}
            card['categories'][category]={'bilingual':reporting.aggregate(subset,families,category),
                **{lang:reporting.aggregate({k:v for k,v in subset.items() if k[1]==lang},families,category,lang) for lang in reporting.LANGUAGES}}
        cards.append(card)
    return cards
