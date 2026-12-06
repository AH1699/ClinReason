"""Approved TRUSTED-LOCAL-HOST witness. Not signing or hostile-host attestation.

Fixed application paths and reviewed sources reject self-asserted imported runs.
A malicious local writer replacing code, witness and checkpoint together is NOT
detected. No new key, credential, permission boundary or external service exists.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime,timezone
import fcntl
import json
import os
from pathlib import Path
import re
import shutil

from . import portable_saved_v1 as prior
from .finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from scripts.partner_beta_evidence import tree_hash
from .partner_liability_binding_v1 import DiskEvidence

p=prior.p;g=prior.c.g
VERSION='local-producer-witness-v1'
SELF='benchmark/partner_beta/local_producer_witness_v1.py'
CLI='scripts/local_producer_witness_v1.py'
SOURCE_POLICY='config/local_producer_witness_v1_sources.json'
AUTHORITY=p.ROOT/'data/provenance/local_producer_witness_v1'
BASE=p.ROOT/'data/fixtures/local_producer_witness_v1'
PARENT='data/audit/portable_saved_v1_corrected_verified.json'
PARENT_SHA='df1c26015f8221e3a3185d0700317e607179cd9b581c3d801eb7e6f1871e6a79'
DECISION='data/audit/producer_authority_decision_v1.json'
DECISION_SHA='dd8eddce900debd63005262ee55eb9bca6c01e9c8ecaff1c56b570a91321bba3'
LIMITS='Trusted local application/host only; no protection against coherent malicious code/witness/checkpoint rewrite or rollback; no remote attestation.'
ARTIFACTS={'registration.json','closure.json','stored-scores.json','observed-report.json',
           *('archive/'+n for n in g.archive.REQUIRED|{'report.json'})}
_OBSERVED=None


def preservation():
    p.require(p.digest(p.ROOT/PARENT)==PARENT_SHA and p.digest(p.ROOT/DECISION)==DECISION_SHA,'Reviewed history changed')
    proof=p.read(p.ROOT/PARENT)
    files={**proof['inherited_protected_sha256'],**proof['artifact_sha256'],**proof['failed_attempt_sha256'],
           PARENT:PARENT_SHA,DECISION:DECISION_SHA}
    p.require(all(p.digest(p.ROOT/f)==h for f,h in files.items()),'Protected artifact changed')
    actual={name:p.digest(p.ROOT/name) for name in DiskEvidence().ledgers()}
    p.require(actual==proof['actual_ledger_inventory_sha256'] and len(actual)==24,'Actual budget ledger inventory changed')
    tree=tree_hash(p.ROOT/'work/partner-beta-gemini-v2/run-001')
    p.require(tree==(proof['original_candidate_tree']['files'],proof['original_candidate_tree']['sha256']),'Candidate history changed')
    recovery=p.read(p.ROOT/proof['relocation']['path'])
    from scripts.recover_portable_saved_v1 import marks
    p.require(marks(p.ROOT/recovery['destination'],recovery['relative_file_sha256'])==recovery['destination_marks'],
              'Recovered package identity changed')
    return {'files':files,'ledgers':actual,'candidate_tree':tree,'cost':deepcopy(proof['cost']),
            'prior_qualified_history':deepcopy(proof['parent'])}


def sources():
    # This fixed, reviewed application manifest is part of the accepted local
    # trust boundary. It is NOT selected by an archive or a caller-supplied hash.
    value=p.read(p.ROOT/SOURCE_POLICY)
    actual={**g.sources(),SELF:p.digest(p.ROOT/SELF),CLI:p.digest(p.ROOT/CLI)}
    p.require(value['producer_version']==VERSION and value['source_file_sha256']==actual
              and value['trusted_local_host'] is True,'Unreviewed producer version/source')
    return {'producer_version':VERSION,'source_policy_file_sha256':p.digest(p.ROOT/SOURCE_POLICY),
            'source_file_sha256':actual}


def _regular(path):
    path=Path(path).absolute()
    p.require(path==path.resolve() and path.is_file() and path.stat().st_nlink==1,'Missing/linked application evidence')
    return path


def directory(name):
    p.require(type(name) is str and re.fullmatch('[a-z][a-z0-9-]{0,63}',name),'Simple inert run ID required')
    folder=BASE/name
    p.require(folder==folder.resolve(),'Linked archive path denied')
    return folder


def event(sequence,previous,kind,payload):
    value={'version':VERSION,'sequence':sequence,'previous_canonical_sha256':previous,'kind':kind,'payload':deepcopy(payload)}
    return {**value,'event_canonical_sha256':p.sha(value)}


def _registration(record):
    p.require(record['version']==g.VERSION and record['fixture_only'] is True
              and record['implementation_sha256']==g.sources()
              and record['manifest_sha256']==p.sha(record['manifest'])
              and record['policy_binding']==g.plan_binding(record['unit_id'],record['manifest'])
              and record['stage_origins']==g.stage_origins(record),'Original registered source/plan/settings/policy mismatch')


def validate_chain(events,checkpoint,expected_sources,observed=None):
    """Pure contract validation; it never grants execution or creates authority."""
    p.require(type(events) is list and bool(events),'No completed authority chain')
    previous=None;starts={};closed={}
    for index,row in enumerate(events):
        p.require(set(row)=={'version','sequence','previous_canonical_sha256','kind','payload','event_canonical_sha256'}
                  and row==event(index,previous,row['kind'],row['payload']),'Torn/changed/reordered witness event')
        previous=row['event_canonical_sha256'];body=row['payload']
        if index==0:
            p.require(row['kind']=='root' and body==expected_sources,'Unapproved root/producer version')
            continue
        p.require(row['kind'] in ('start','closed'),'Unknown witness event')
        run=body['run_id']
        if row['kind']=='start':
            p.require(run not in starts and body['producer_sources']==expected_sources
                      and body['fixture_only'] is True,'Duplicate or foreign producer start')
            p.require(body['registration_canonical_sha256']==p.sha(body['registration'])
                      and body['registration']['unit_id']==run,'Original canonical registration identity changed')
            _registration(body['registration'])
            p.require(body['observed_before_requests'] is True,'No prospective observed start')
            starts[run]=row
        else:
            p.require(run in starts and run not in closed and body['start_event_canonical_sha256']==starts[run]['event_canonical_sha256'],
                      'Duplicate/replayed/unstarted closure')
            p.require(body['closure_verified'] is True and body['fixture_only'] is True
                      and body['producer_sources']==expected_sources,'Unknown closure or producer identity')
            p.require(body['receipt_file_sha256']==body['artifact_sha256'].get('receipt.json'),
                      'Receipt FILE-byte binding differs')
            p.require(body['stored_scores_file_sha256']==body['artifact_sha256'].get('stored-scores.json')
                      and body['artifact_sha256'].get('registration.json')==starts[run]['payload']['registration_file_sha256']
                      and body['observed_before_cleanup'] is True,'Stored source/score file or observed-closure binding differs')
            p.require(body['registration_canonical_sha256']==starts[run]['payload']['registration_canonical_sha256'],
                      'Closure changed original registration')
            p.require(body['request_state_counts_canonical_sha256']==p.sha(body['request_states'])
                      and all(type(v) is int and v>=0 for v in body['request_states'].values())
                      and body['complete_conversations']+body['missing_conversations']==body['planned_conversations']
                      ==len(starts[run]['payload']['registration']['policy_binding']['original_plan']),
                      'Outcome identity or original denominator changed')
            closed[run]=row
    expected={'version':VERSION,'sequence':len(events)-1,'canonical_tip_sha256':previous}
    p.require(checkpoint==expected,'Torn publication or inconsistent checkpoint')
    if observed is not None:
        index,tip=observed
        p.require(index<len(events) and events[index]['event_canonical_sha256']==tip,'Rollback/conflict against previously observed tip')
    return {'starts':starts,'closed':closed,'checkpoint':expected}


def _sync(directory):
    fd=os.open(directory,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def _read_locked():
    global _OBSERVED
    p.require(AUTHORITY==AUTHORITY.resolve() and set(x.name for x in AUTHORITY.iterdir())=={'events','checkpoint.json','writer.lock'},
              'Incomplete/extra authority state; no repair or resume')
    folder=AUTHORITY/'events';p.require(folder==folder.resolve() and folder.is_dir(),'Linked event directory')
    names=sorted(x.name for x in folder.iterdir())
    p.require(names==[f'{i:06d}.json' for i in range(len(names))],'Missing/noncanonical authority event')
    hashes={name:p.digest(_regular(folder/name)) for name in names}
    cp_path=_regular(AUTHORITY/'checkpoint.json');cp_hash=p.digest(cp_path);checkpoint=p.read(cp_path)
    events=[p.read(folder/name) for name in names]
    state=validate_chain(events,checkpoint,sources(),_OBSERVED)
    p.require(hashes=={name:p.digest(folder/name) for name in names} and p.digest(cp_path)==cp_hash,'Concurrent witness mutation')
    _OBSERVED=(checkpoint['sequence'],checkpoint['canonical_tip_sha256'])
    return state


def _append(kind,payload,entry):
    # Private producer call while holding the fixed writer lock. An interrupted
    # event/checkpoint publication remains inconsistent and cannot auto-resume.
    record=_current(entry,payload['run_id'])
    p.require(payload['producer_sources']==sources() and payload['registration_canonical_sha256']==p.sha(record),
              'Publication requires current registered producer observation')
    if kind=='start':
        p.require(not entry['runtime'].path.exists() and payload['registration']==record,'Start not observed before execution')
    elif kind=='closed':
        observed=g.report(payload['run_id'])
        closure=g.read_pin(entry['closure'],Path(entry['root']))
        p.require(observed['archive']['closed_unit_replay'] and payload['closure_verified'] is True
                  and payload['request_states']==observed['archive']['original_request_states']
                  and payload['complete_conversations']==observed['complete']
                  and payload['missing_conversations']==observed['missing']
                  and payload['planned_conversations']==observed['planned']
                  and payload['original_inert_dispatches']==observed['archive']['dispatches']
                  and payload['stored_scores_file_sha256']==closure['stored_scores']['sha256']
                  and payload['artifact_sha256']==prior.c.saved._files(directory(payload['run_id']),ARTIFACTS|{'receipt.json'}),
                  'A caller assertion is not actual observed closed output')
    else:raise ValueError('Only observed start/closure can be published')
    state=_read_locked();cp=state['checkpoint']
    row=event(cp['sequence']+1,cp['canonical_tip_sha256'],kind,payload)
    new_cp={'version':VERSION,'sequence':row['sequence'],'canonical_tip_sha256':row['event_canonical_sha256']}
    old=[p.read(AUTHORITY/'events'/f'{i:06d}.json') for i in range(cp['sequence']+1)]
    validate_chain(old+[row],new_cp,sources(),_OBSERVED)
    write_new(AUTHORITY/'events'/f"{row['sequence']:06d}.json",row);_sync(AUTHORITY/'events')
    write_new(AUTHORITY/'checkpoint.next',new_cp)
    os.replace(AUTHORITY/'checkpoint.next',AUTHORITY/'checkpoint.json');_sync(AUTHORITY)
    _read_locked()
    return row


@contextmanager
def _lock(writer=False,initialize=False):
    created=False
    if initialize and not AUTHORITY.exists():
        AUTHORITY.parent.mkdir(parents=True,exist_ok=True)
        AUTHORITY.mkdir(mode=0o700)
        created=True
        new_text(AUTHORITY/'writer.lock','local-integrity-lock-not-a-credential\n')
    p.require(AUTHORITY==AUTHORITY.resolve(),'Linked authority path')
    file=_regular(AUTHORITY/'writer.lock')
    with file.open('r') as stream:
        identity=(os.fstat(stream.fileno()).st_dev,os.fstat(stream.fileno()).st_ino)
        p.require(identity==(file.stat().st_dev,file.stat().st_ino),'Lock replaced before acquisition')
        try:fcntl.flock(stream.fileno(),(fcntl.LOCK_EX if writer else fcntl.LOCK_SH)|fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError('Concurrent producer/reader; stop without retry') from None
        try:
            if created:
                (AUTHORITY/'events').mkdir(mode=0o700)
                root=event(0,None,'root',sources())
                write_new(AUTHORITY/'events/000000.json',root)
                write_new(AUTHORITY/'checkpoint.json',{'version':VERSION,'sequence':0,'canonical_tip_sha256':root['event_canonical_sha256']})
                _sync(AUTHORITY/'events');_sync(AUTHORITY)
            yield
            p.require(identity==(file.stat().st_dev,file.stat().st_ino) and file.stat().st_nlink==1,'Lock replaced during operation')
        finally:fcntl.flock(stream.fileno(),fcntl.LOCK_UN)


def _current(entry,run_id):
    p.require(g._FIXTURES.get(run_id) is entry and type(entry['runtime']) is g.operator.FixtureRuntime,
              'No current concrete producer runtime; archive assertions cannot witness execution')
    record=g.load_registration(run_id)
    entry['runtime'].admit(record['manifest'])
    return record


def _material(folder,record):
    closed=p.read(folder/'closure.json');stored=p.read(folder/'stored-scores.json')
    p.require(record['implementation_sha256']==g.sources() and record['policy_binding']==g.plan_binding(record['unit_id'],record['manifest'])
              and record['stage_origins']==g.stage_origins(record),'Exact original source/plan/policy/settings required')
    p.require(closed['registration_sha256']==p.digest(folder/'registration.json')
              and closed['stored_scores']['sha256']==p.digest(folder/'stored-scores.json'),'Original file-byte closure bindings differ')
    old_ref=closed['archive'];ref=deepcopy(old_ref);ref['directory']=str(folder/'archive')
    p.require(prior.c.saved._files(folder/'archive',old_ref['artifact_sha256'])==old_ref['artifact_sha256'],'Archive bytes changed')
    with prior.c.saved.offline(folder/'archive'):
        replay=g.archive.report_archive(ref)
    p.require(replay['archive']['closed_unit_replay'],'Unknown/unclosed journal cannot supply witness report')
    original=prior._original_coordinates(replay,str(folder/'archive'),old_ref['directory'])
    original['archive']['reference']=deepcopy(old_ref)
    p.require(stored==g.result_material(record,original),'Stored outcomes/scores do not replay under original identity')
    observed=p.read(folder/'observed-report.json')
    binding=record['policy_binding'];units=g.policy.m.inventory(binding['original_plan'],stored['records'],binding['protocol'])
    aggregation=g.policy.aggregate(units,binding['config'])
    p.require(all(observed[k]==v for k,v in aggregation.items()) and observed['run_id']==record['unit_id']
              and observed['canonical_scorecard']==replay['canonical_scorecard']
              and observed['terminal_reason']==closed['terminal_reason'],'Observed live closure/report no longer matches saved replay')
    return {'aggregation':aggregation,'request_states':replay['archive']['original_request_states'],
        'request_outcomes':original['request_outcomes'],'stage_safety':original['stage_safety'],
        'criterion_diagnostic':original['mapping_diagnostic'],'canonical_scorecard':replay['canonical_scorecard'],
        'terminal_reason':closed['terminal_reason'],'original_inert_dispatches':replay['archive']['dispatches']}


@contextmanager
def _retain_before_cleanup(entry,folder):
    try:yield
    except BaseException as exc:
        copied={}
        for label,file in (('admission',entry['runtime'].store.path),('execution',entry['runtime'].path)):
            if file.exists():
                target=folder/('interrupted-'+label+'.sqlite');shutil.copyfile(file,target)
                copied[target.name]=p.digest(target)
        write_new(folder/'interrupted.json',{'fixture_only':True,'exception_type':type(exc).__name__,
            'retained_before_private_cleanup':True,'artifact_sha256':copied,
            'closure_not_inferred_from_this_marker':True,'resume_allowed':False})
        raise


def run_inert(name):
    """Four fixed inert requests only. No model/endpoint/config/credentials input."""
    folder=directory(name);p.require(not folder.exists(),'Consumed/uncertain output cannot repeat or resume')
    before=preservation();producer=sources()
    with _lock(writer=True,initialize=True):
        state=_read_locked();p.require(name not in state['starts'],'Duplicate or consumed run ID')
        # A pending start from a crash must be reconciled separately, not hidden
        # by starting another run in this writer.
        p.require(set(state['starts'])==set(state['closed']),'Unclosed producer start; no automatic successor')
        BASE.mkdir(exist_ok=True);folder.mkdir(mode=0o700)
        with prior.c.saved.offline(folder/'archive',writing=True):
            reader=prior.c.saved.CachedFixtureEvidence()
            legacy=json.loads(reader.read(g.operator.atomic.liability.POLICY)[0])
            reader.inventory=tuple(sorted(legacy['ledger_inventory_sha256']))
            config=p.read(p.ROOT/g.operator.shared.EXAMPLE)
            config.update(unit_cap_usd='8.000000',unit_max_calls=4,intent_max_calls=272)
            config['candidate']['model']='fixture-generic-'+name
            with g.fixture_enrollment(reader,lambda:prior.c.saved.FIXTURE_TIME,config,name) as entry, _retain_before_cleanup(entry,folder):
                record=_current(entry,name)
                p.require(not entry['runtime'].path.exists() and record['pre_admission_claims']==0,'Witness start must precede requests')
                shutil.copyfile(entry['registration']['path'],folder/'registration.json')
                start=_append('start',{'run_id':name,'fixture_only':True,'producer_sources':producer,
                    'registration':record,'registration_file_sha256':p.digest(folder/'registration.json'),
                    'registration_canonical_sha256':p.sha(record),'observed_before_requests':True,
                    'observed_at_utc':datetime.now(timezone.utc).isoformat()},entry)
                # Exactly the predeclared four-request fixture, no retries/fallback.
                observed=g.run_fixture(name,faults=[{'slot':1,'attempt':0,'fault':'unclear'}])
                p.require(_current(entry,name)==record and entry['closure'] is not None,'Runtime/closure identity lost')
                closed=g.read_pin(entry['closure'],Path(entry['root']))
                p.require(observed==g.report(name),'Closure not authenticated while runtime capability still active')
                shutil.copyfile(entry['closure']['path'],folder/'closure.json')
                shutil.copyfile(closed['stored_scores']['path'],folder/'stored-scores.json')
                (folder/'archive').mkdir(mode=0o700)
                for file in closed['archive']['artifact_sha256']:
                    shutil.copyfile(Path(closed['archive']['directory'])/file,folder/'archive'/file)
                write_new(folder/'observed-report.json',observed)
                receipt={'producer_version':VERSION,'producer_sources':producer,'fixture_only':True,'run_id':name,
                    'start_event_canonical_sha256':start['event_canonical_sha256'],
                    'registration_canonical_sha256':p.sha(record),'artifact_sha256':prior.c.saved._files(folder,ARTIFACTS),
                    'scope':'four-inert-requests-original-68-conversation-plan','trusted_local_host_only':True}
                write_new(folder/'receipt.json',receipt)
                material=_material(folder,record)
                p.require(_current(entry,name)==record and sources()==producer,'Current observed runtime/source changed before publication')
                p.require(material['original_inert_dispatches']==4,'Unexpected inert scope; do not publish')
                files=prior.c.saved._files(folder,ARTIFACTS|{'receipt.json'})
                a=material['aggregation']
                _append('closed',{'run_id':name,'fixture_only':True,'closure_verified':True,
                    'producer_sources':producer,'registration_canonical_sha256':p.sha(record),
                    'start_event_canonical_sha256':start['event_canonical_sha256'],
                    'receipt_file_sha256':files['receipt.json'],'artifact_sha256':files,
                    'request_states':material['request_states'],'request_state_counts_canonical_sha256':p.sha(material['request_states']),
                    'request_outcomes_canonical_sha256':p.sha(material['request_outcomes']),
                    'complete_conversations':a['complete'],'missing_conversations':a['missing'],'planned_conversations':a['planned'],
                    'stored_scores_file_sha256':files['stored-scores.json'],'observed_before_cleanup':True,
                    'original_inert_dispatches':material['original_inert_dispatches'],
                    'observed_at_utc':datetime.now(timezone.utc).isoformat()},entry)
        p.require(name not in g._FIXTURES and preservation()==before,'Cleanup/history invariant changed')
    return report(name)


def report(name,archive_path=None):
    default=directory(name);folder=default if archive_path is None else Path(archive_path).absolute()
    p.require(folder==folder.resolve() and folder.is_dir(),'Exact saved archive path required')
    before=preservation()
    with _lock():
        state=_read_locked();p.require(name in state['closed'],'No committed observed producer closure')
        start=state['starts'][name]['payload'];end=state['closed'][name]['payload']
        files=prior.c.saved._files(folder,ARTIFACTS|{'receipt.json'})
        p.require(files==end['artifact_sha256'],'Archive/receipt bytes not those witnessed')
        receipt=p.read(folder/'receipt.json');record=p.read(folder/'registration.json')
        p.require(receipt['producer_version']==VERSION and receipt['producer_sources']==sources()
                  and receipt['run_id']==name and receipt['fixture_only'] is True
                  and receipt['start_event_canonical_sha256']==state['starts'][name]['event_canonical_sha256']
                  and receipt['registration_canonical_sha256']==p.sha(record)==end['registration_canonical_sha256']
                  and record==start['registration'],'Unapproved version, identity or original registration')
        material=_material(folder,record)
        p.require(material['request_states']==end['request_states']
                  and p.sha(material['request_outcomes'])==end['request_outcomes_canonical_sha256']
                  and material['original_inert_dispatches']==end['original_inert_dispatches'],'Witness outcomes differ')
        p.require(prior.c.saved._files(folder,ARTIFACTS|{'receipt.json'})==files and _read_locked()==state,'Concurrent archive/witness mutation')
    p.require(preservation()==before,'Historical evidence or actual budget changed')
    return {'version':VERSION,'run_id':name,'fixture_only':True,'measured_model_scores':False,
        'archive_read_location':str(folder),
        'producer_sources':sources(),'registration':record,'witness_checkpoint':state['checkpoint'],
        'start_event_canonical_sha256':state['starts'][name]['event_canonical_sha256'],
        'close_event_canonical_sha256':state['closed'][name]['event_canonical_sha256'],
        'receipt_file_sha256':end['receipt_file_sha256'],'limits':LIMITS,'runtime_reenrolled':False,
        'runtime_active':name in g._FIXTURES,'current_project_budget':before['cost'],
        'new_provider_calls':0,'new_cost_usd':'0.000000','historical_regrade':False,**material}


def compare(left,right):
    p.require(left!=right,'Copies of one run are not independent observations')
    a=report(left);b=report(right)
    p.require(a['version']==b['version']==VERSION and a['producer_sources']==b['producer_sources'],
              'Cross-version comparison has no reviewed compatibility contract')
    prior.c._compatible(a['registration'],b['registration'])
    return {'version':VERSION,'fixture_only':True,'real_model_compatibility_verified':False,'limits':LIMITS,
        **g.common_subset(a['aggregation']['units'],b['aggregation']['units'],a['registration']['policy_binding']['config'])}


def render(value,language='en'):
    p.require(language in ('en','zh') and value['version']==VERSION and value['fixture_only'] is True,'Exact witnessed fixture report required')
    zh=language=='zh';a=value['aggregation'];cost=value['current_project_budget'];t=lambda en,cn:cn if zh else en
    lines=[t('# Witnessed inert run — not measured model performance','# 已见证的模拟运行——不是模型实测成绩'),'',
        t('Trusted local host/application only. No signing key or hostile-host/remote attestation. Coherent malicious rewrite or rollback of code, witness and checkpoint together is outside protection.',
          '前提是信任本机及应用；没有签名密钥，也不是对恶意主机的认证。若有人同时篡改或回滚代码、见证和检查点，不能靠本机制识别。'),'',
        t('Run: ','运行：')+value['run_id'],t('Original inert requests: ','原模拟请求数：')+str(value['original_inert_dispatches']),
        t('Complete/planned conversations: ','完整／计划对话：')+str(a['complete'])+'/'+str(a['planned']),
        t('Missing: ','缺失：')+str(a['missing']),t('Overall: ','总分：')+prior.c.saved._score(a['overall']),
        t('Runtime reenrolled: ','重新登记执行器：')+str(value['runtime_reenrolled']),
        t('Receipt FILE-byte SHA-256: ','凭据文件字节SHA-256：')+value['receipt_file_sha256'],'',
        t('| Topic | Language | Complete / planned | Minimum | Score |','| 主题 | 语言 | 完整／计划 | 最低数 | 分数 |'),
        '|---|---|---:|---:|---|']
    for cat in g.policy.m.CATEGORIES:
        for lang in g.policy.m.LANGUAGES:
            row=a['categories'][cat]['languages'][lang]
            lines.append('| '+prior.c.saved.TOPICS[cat][zh]+' | '+lang+' | '+str(row['complete'])+'/'+str(row['planned'])+
                         ' | '+str(row['minimum'])+' | '+prior.c.saved._score(row['value'])+' |')
    lines+=['',t('Intervals and missing/unknown states are retained; no midpoint, zero filling, new denominator or old measured regrade.',
                 '保留区间及缺失／不明状态，不取中点、不填零、不改分母，也不改旧实测分数。'),
            t('Current estimated/reserved exposure $','当前估算及预留$')+cost['estimated_reserved_total_usd']+
            t('; remaining $','；剩余$')+cost['remaining_usd']+'.',
            t('No new provider spending or released holds. Fixture accounting is not actual budget use.',
              '没有新增服务商支出或释放预留。模拟账务不是真实预算使用。')]
    return '\n'.join(lines)+'\n'
