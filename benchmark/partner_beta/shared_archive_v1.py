"""Authenticated, versioned OWNED-store archive adapter; pure existing reports.

Not an old fixture-archive relabel. The new loader validates the new coordinator
and observed wire journal. The existing report construction function is reused
with exactly these two code-owned loader/check dependencies; no scorer/renderer
fork, arbitrary loader injection or global patch of the frozen module exists.
"""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
import base64
import hashlib
import json
from pathlib import Path
import sqlite3
from types import FunctionType, SimpleNamespace

from . import shared_operator_v1 as op

p,owned,policy,coverage=op.p,op.owned,op.policy,op.coverage
old=coverage.archive
VERSION='authenticated-owned-archive-v1-corrected'
CORE={'registration.json','closure.json','exchange-events.jsonl','execution.sqlite','manifest.json'}


def producer_domain(registration):
    """Origin comes from the trusted producer, never a caller-supplied flag."""
    domain=registration['domain'];uid=registration['run_id']
    p.require(domain in ('isolated-synthetic-no-real-novelty','real-project'),'Unknown producer domain')
    synthetic=domain=='isolated-synthetic-no-real-novelty'
    root=Path(registration['root'])
    p.require(root==root.resolve() and registration['fixture_transport_only'] is synthetic,'Producer domain/transport mismatch')
    if synthetic:
        import tempfile
        bound=registration['transport_binding'] is not None
        p.require((uid in op.NAMES or bound) and root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
                  not root.is_relative_to(p.ROOT),
                  'Only exact retained isolated producer root')
        if bound:
            key=(registration['project_id'],uid);entry=op._ISOLATED_BOUND_OPERATORS.get(key);transport=op._ISOLATED_BOUND_TRANSPORTS.get(key)
            p.require(type(entry) is op._Entry and entry.record.root==root and entry.record.metadata_json==registration['metadata_json'] and
                      entry.record.plans_json==registration['plans_json'] and entry.record.source_json==registration['source_json'] and
                      registration['transport_binding']=={'project_id':transport.project_id,'run_id':transport.run_id,
                      'accounts_json':transport.accounts_json,'source_json':transport.source_json}, 'Exact isolated account-bound origin required')
            op.bound_authority(entry,transport)
    else:
        key=(registration['project_id'],uid);entry=op._PRODUCTION_OPERATORS.get(key);transport=op._PRODUCTION_TRANSPORTS.get(key)
        p.require(type(entry) is op._Entry and type(transport) is op._TransportAuthority,
                  'No authenticated actual producer installation/transport')
        record=op.owned._APPLICATION_INSTALLATIONS.get(key[0])
        p.require(record is entry.record and record.domain=='real-project' and root==record.root==p.ROOT and
                  entry.uid==uid and record.owner==registration['owner'] and
                  record.metadata_json==registration['metadata_json'] and record.plans_json==registration['plans_json'] and
                  record.source_json==registration['source_json'] and
                  owned._load(record.marks_json)==registration['installation_marks'] and
                  owned._load(record.plans_json).get(uid)==registration['plan'] and
                  registration['transport_binding']=={'project_id':transport.project_id,'run_id':transport.run_id,
                      'accounts_json':transport.accounts_json,'source_json':transport.source_json} and
                  (transport.project_id,transport.run_id)==key and transport.source_json==record.source_json and
                  owned._load(transport.accounts_json)==registration['plan']['accounts'],
                  'Archive differs from original application installation/account/plan')
        owned._history(record)  # Incomplete/unverified real source cannot be relabelled admitted.
        p.require(all(transport.supplier_handles[a['supplier_handle']] is record.handles[a['supplier_handle']]
                      for a in registration['plan']['accounts'].values()),'Opaque transport identity changed')
    return synthetic


def reference(uid):
    package,origin=op.paths(uid)
    p.require(uid not in op._RUNNING,'Active runtime cannot be an independent saved report')
    p.require(origin.is_dir() and package.is_dir() and not origin.is_symlink() and not package.is_symlink(), 'Known local producer origin required')
    registration=p.read(origin/'registration.json');closed=p.read(origin/'closed.json')
    p.require(registration['version']==closed['version']==op.VERSION and registration['run_id']==closed['run_id']==uid and
              registration['before_claim'] is True and
              registration['no_resume'] is True and registration['supplier_handles_invoked'] is False and
              closed['known_private_closure'] is True,
              'No authenticated shared producer closure')
    producer_domain(registration)
    p.require(registration['source_sha256']==closed['source_sha256']==registration['plan']['sources_sha256'] and
              all(owned.experiments.source_matches(n,h) for n,h in registration['source_sha256'].items()) and
              op._marks(origin)==registration['origin_marks'] and op._marks(package)==registration['package_marks'] and
              registration['package']==str(package) and p.digest(origin/'registration.json')==closed['registration_sha256'],
              'Producer identity/source/settings binding changed')
    root=Path(registration['root'])
    for rel,want in registration['installation_marks'].items():
        target=root/rel
        p.require(not any(x.is_symlink() for x in (target,*target.parents)) and op._marks(target)==want,
                  'Original owned storage identity/owner changed')
    p.require(set(closed['artifact_sha256'])==set(closed['artifact_marks'])==CORE,'Unknown archive artifact membership')
    return {'version':VERSION,'run_id':uid,'directory':str(package),'artifact_sha256':closed['artifact_sha256'],
            'source_sha256':closed['source_sha256'],'origin':{'kind':'shared_owned_coordinator_known_closure',
              'registration_sha256':closed['registration_sha256'],'closure_index_sha256':p.digest(origin/'closed.json')}}


def _check(ref):
    p.require(ref==reference(ref['run_id']),'Caller archive reference is not an application-owned origin')
    folder,origin=op.paths(ref['run_id']);closed=p.read(origin/'closed.json');marks={}
    p.require({x.name for x in folder.iterdir()}<=CORE|{'analysis.json','ANALYSIS_EN.md','ANALYSIS_ZH.md'},'Unknown archive member or interrupted unit')
    for name,want in ref['artifact_sha256'].items():
        path=folder/name
        p.require(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and
                  op._marks(path)==closed['artifact_marks'][name] and p.digest(path)==want,'Archive identity/bytes changed: '+name)
        marks[name]=[*op._marks(path),path.stat().st_size,path.stat().st_mtime_ns,want]
    p.require(not any(Path(str(folder/'execution.sqlite')+suffix).exists() for suffix in ('-wal','-shm','-journal')),
              'Unresolved archive sidecar')
    p.require(p.read(folder/'registration.json')==p.read(origin/'registration.json'),'Package is not original producer registration')
    return folder,marks


def exchanges(folder,registration,coordinator):
    m=registration['plan']['manifest'];uid=registration['run_id'];previous='genesis';by_id={};actions={}
    claims={r['id']:r for r in coordinator['tables']['requests'].values() if r['unit']==uid}
    for seq,line in enumerate((folder/'exchange-events.jsonl').read_text().splitlines(),1):
        e=owned.strict_json(line.encode(),8*1024*1024);body=e['body'];rid=body['request_id']
        p.require(body['seq']==seq and body['previous']==previous and e['sha256']==p.sha(body) and rid in claims,'Exchange event chain/claim mismatch')
        previous=e['sha256'];claim=claims[rid];row=m['rows'][claim['slot']];data=body['value'];action=body['action']
        obs=by_id.setdefault(rid,{'slot':claim['slot'],'wire':None,'capture':None,'failure':None});actions.setdefault(rid,[]).append(action)
        if action=='claimed':
            p.require(data=={'slot':claim['slot'],'context_sha256':p.sha(claim['context']),'account':claim['account']},'Observed claim origin differs')
        elif action=='single_use_send_consumed':p.require(data=={'account':claim['account']},'Send account changed')
        elif action=='wire_entered':
            prof=op.request_profile(m,row);raw=base64.b64decode(data['body_base64'],validate=True)
            from urllib.parse import urlsplit
            p.require(raw==p.encoded(claim['context']['payload']).encode() and data['body_sha256']==hashlib.sha256(raw).hexdigest() and
                data['method']=='POST' and data['path']==(urlsplit(prof['endpoint']).path or '/') and data['profile']==prof and
                data['account']==claim['account'] and data['settings_sha256']==p.sha(m['config']['adapter']) and
                data['plan_sha256']==p.sha(registration['plan']) and data['source_sha256']==p.sha(registration['source_sha256']) and
                data['headers_contract']==('fixed_builtin_fake_token_only' if registration['transport_binding'] is None else
                    'existing_secure_supplier_value_not_persisted'),'Transport bytes/account/source/settings changed')
            obs['wire']=data
        elif action=='capture':obs['capture']=data
        elif action=='unknown':obs.update(capture=data['capture'],failure=data['failure'])
        else:raise ValueError('Unknown exchange action')
    p.require(set(by_id)==set(claims),'Missing authoritative request observation')
    for rid,claim in claims.items():
        normal=['claimed','single_use_send_consumed','wire_entered']
        if claim['state'] in ('accepted','rejected'):
            p.require(actions[rid]==normal+['capture'],'Duplicate, incomplete or non-terminal exchange sequence')
        else:
            p.require(claim['state']=='unknown' and actions[rid] in (
                normal+['unknown'],normal[:2]+['unknown'],normal[:1]+['unknown']), 'Unknown claim has invalid send history')
        cap=by_id[rid]['capture']
        if cap is None:
            p.require(claim['state']=='unknown' and by_id[rid]['wire'] is None and claim['value'] is None,
                      'Missing capture must remain unknown, never a scored result')
            continue
        p.require(cap['profile']==op.request_profile(m,m['rows'][claim['slot']]) and
                  cap['limits']==policy.request_limits(m,m['rows'][claim['slot']]),'Capture route/limits differ')
        raw=base64.b64decode(cap['body_base64'],validate=True)
        p.require(hashlib.sha256(raw).hexdigest()==cap['body_sha256'] and len(raw)==cap['bytes'],'Capture bytes changed')
        if claim['state']=='unknown':p.require(not cap['complete'] and claim['value'] is None,'Unknown outcome promoted')
    return by_id


class _ArchivedCoordinator:
    # Pure read projection through the accepted same event/baseline algorithm;
    # no resolver, writable constructor, runtime enrollment or send permit.
    _read=owned.OwnedCoordinator._read
    _baseline=owned.OwnedCoordinator._baseline
    _transition=staticmethod(owned.OwnedCoordinator._transition)
    def __init__(self,ref,registration):
        self.ref=ref;self.registration=registration;self._transaction_open=False
        self.record=SimpleNamespace(root=Path(registration['root']),owner=registration['owner'],
            project_id=registration['project_id'],metadata_json=registration['metadata_json'],
            plans_json=registration['plans_json'],source_json=registration['source_json'])
        self.directory=self.record.root/Path(owned.OWNED).parent
        self.path=self.record.root/owned.OWNED
    def guard(self):_check(self.ref)


class _ReportRegistry:
    def __init__(self,registration,snapshot):
        self.registration=registration;self._snapshot=snapshot
        self.bundle=None if owned.experiments.enabled(registration['plan']) or owned.semantic.enabled(registration['plan']) else policy.shared.runner.panel()
        self.anchor=registration['source_anchor']
    def snapshot(self):return deepcopy(self._snapshot)
    @contextmanager
    def connection(self):yield None
    def get_manifest(self,iid,db=None):
        m=self.registration['plan']['manifest'];p.require(iid==p.sha({'measurement':m['measurement_sha256']}),'Wrong archived intent');return m


def _load(ref):
    folder,before=_check(ref);registration=p.read(folder/'registration.json');plan=registration['plan'];m=plan['manifest']
    semantic=owned.semantic.enabled(plan)
    finite=owned.experiments.enabled(plan) or semantic
    expected_coverage=owned.semantic.COVERAGE if semantic else {'kind':'stage-experiment-no-headline','historical_scores_changed':False}
    p.require(p.read(folder/'manifest.json')==m and (plan['coverage']==expected_coverage if finite else
              plan['coverage']==coverage.plan_binding(registration['run_id'],m)),
              'Original manifest/policy/protocol altered')
    view=_ArchivedCoordinator(ref,registration)
    with sqlite3.connect((folder/'execution.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF')
        p.require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Corrupt closed coordinator')
        coordinator=view._read(db)
    uid=registration['run_id'];unit=coordinator['tables']['units'][uid];closed=p.read(folder/'closure.json')
    own={r['id']:r for r in coordinator['tables']['requests'].values() if r['unit']==uid}
    p.require(not coordinator['accounting']['pending_acknowledgements'] and unit['state'] in ('closed','closed_uncertain') and
        unit['plan']==plan and unit['closure']==p.sha(closed) and closed['version']==op.VERSION and closed['run_id']==uid and
        closed['known_operator_closed'] is True and closed['automatic_resume'] is False and
        closed['registration_sha256']==ref['artifact_sha256']['registration.json'] and closed['plan_sha256']==p.sha(plan) and
        closed['request_sha256']=={rid:p.sha(r) for rid,r in own.items()} and
        closed['exchange_events_sha256']==ref['artifact_sha256']['exchange-events.jsonl'] and
        not any(r['state'] in ('reserved','dispatched','sent') for r in own.values()), 'Unknown/foreign/active closure cannot produce numeric report')
    observed=exchanges(folder,registration,coordinator);rows=op.project_requests(plan,uid,coordinator,observed)
    snap=op.projection_snapshot(registration,coordinator,rows,closed);registry=_ReportRegistry(registration,snap)
    if finite:
        p.require(_check(ref)[1]==before,'Archive changed during read')
        return folder,m,registry,snap,None,{r['job_id']:[r] for r in rows},True,before
    ordinary=op.controller.report_registry(registry)
    synthetic=producer_domain(registration)
    p.require(ordinary['final_closed_replay'] and ordinary['fixture_only'] is synthetic and
              ordinary['measured_model_scores'] is (not synthetic),'Source domain changed during closed replay')
    card=ordinary['scorecards'][0]['fixture_scorecard'];by_job={r['job_id']:[r] for r in rows}
    p.require(_check(ref)[1]==before,'Archive changed during read')
    return folder,m,registry,snap,card,by_job,True,before


# Fixed dependency adapter over the unchanged report-construction code object.
# The legacy _load/_check are neither patched globally nor called for new data.
_projection=FunctionType(old.report_archive.__code__,{**old.report_archive.__globals__,
    '_load':_load,'_check':_check,'VERSION':VERSION},'owned_archive_projection')


def report(uid):
    ref=reference(uid);folder,_=_check(ref);registration=p.read(folder/'registration.json');plan=registration['plan']
    if owned.experiments.enabled(plan) or owned.semantic.enabled(plan):
        _,_,_,snap,_,_,_,_=_load(ref)
        closed=p.read(folder/'closure.json')
        result={'version':VERSION,'experiment_version':owned.semantic.VERSION if owned.semantic.enabled(plan) else owned.experiments.VERSION,'run_id':uid,'closed_verified':True,
                'fixture_only':producer_domain(registration),'planned_requests':len(plan['manifest']['rows']),
                'dispatches':snap['dispatches'],'terminal_reason':closed['terminal_reason'],
                'request_states':dict(Counter(r['state'] for r in snap['requests'])),
                'slots':[{'slot':r['slot'],'id':r['id'],'state':r['state'],'judgment':r['value'],
                         'point_score':None,'failure':r['failure']} for r in snap['requests']],
                'missing_slots':len(plan['manifest']['rows'])-sum(r['state']=='accepted' for r in snap['requests']),
                'overall_score':None,'category_scores':None,'ranking':None,'coverage_policy_applied':False,
                'scope':('Fresh response and separate feature reviews; unresolved review is not a score; no score adoption or clinical validation'
                         if owned.semantic.enabled(plan) else 'Stage-only experimental judgments; not benchmark performance or clinical validation'),
                'budget':snap['owned_accounting'],'plan_sha256':p.sha(plan),'source_sha256':registration['source_sha256'],
                'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
                'historical_scores_changed':False,'holds_released':False,'resume_supported':False}
        if owned.semantic.enabled(plan):
            by_role={plan['manifest']['rows'][r['slot']]['kind']:r for r in snap['requests']}
            reviews=[]
            for role in owned.semantic.ROLES[1:]:
                r=by_role.get(role); accepted=r is not None and r['state']=='accepted'
                component=r['value']['component_result'] if accepted else None
                reviews.append({'role':role,'request_state':r['state'] if r else 'unattempted',
                                'review_state':component['state'] if component else 'missing_review',
                                'level':component['level'] if component else None})
            result['review_coverage']={'planned':2,'observations':reviews,
                'determinate':sum(r['level'] is not None for r in reviews),
                'unresolved_or_missing':sum(r['level'] is None for r in reviews),
                'missing_is_zero':False,'independent_requests_not_independent_clinical_validation':True}
        return result
    replay=_projection(ref);binding=plan['coverage'];synthetic=producer_domain(registration)
    # The reused construction function's legacy top-level fixture labels and
    # unselected preview are not exported. For a real source, validate the same
    # mapping with its genuine non-fixture branch; no mapping/score is adopted.
    diagnostic=replay['mapping_diagnostic'] if synthetic else old.p.dimensions.diagnostic(
        old.p.dimensions.build_mapping(policy.shared.runner.panel()),replay['criterion_records'],fixture_only=False)
    for key in ('planned','protocol','measurement_sources_sha256','mapping_sha256'):
        expected=binding['original_plan' if key=='planned' else key]
        p.require(replay[key]==expected,'Existing report projection differs from pre-claim binding: '+key)
    units=coverage.policy.m.inventory(binding['original_plan'],replay['comparison_records'],binding['protocol'])
    aggregation=coverage.policy.aggregate(units,binding['config'])
    closed=p.read(folder/'closure.json')
    return {'version':VERSION,'run_id':uid,'scenario':('full' if uid==op.NAMES[0] else 'interval-and-unknown') if synthetic else 'saved-admitted-run',
        'fixture_only':synthetic,'measured_model_scores':not synthetic,'closed_verified':True,'known_operator_closure':True,
        'terminal_reason':closed['terminal_reason'],'planned_requests':272,'dispatches':replay['archive']['dispatches'],
        'request_states':replay['archive']['original_request_states'],'aggregation':aggregation,'policy_binding':binding,
        'source_sha256':registration['source_sha256'],'canonical_scorecard':replay['canonical_scorecard'],'stage_safety':replay['stage_safety'],
        'criterion_diagnostic':diagnostic,'request_coverage':replay['request_coverage'],'request_outcomes':replay['request_outcomes'],
        'missing_reasons':dict(sorted(Counter(reason for u in aggregation['units'] if not u['complete'] for reason in u['reasons']).items())),
        'original_admission_budget':owned._load(registration['metadata_json'])['baseline_snapshot']['cost'],
        'archive':replay['archive'],'plan_sha256':p.sha(plan),'account_binding_sha256':p.sha(plan['accounts']),
        'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'zero_new_cost_scope':'read_only_report_generation_not_original_execution',
        'saved_provider_dispatches':0 if synthetic else replay['archive']['dispatches'],
        'runtime_reenrolled':False,'historical_scores_changed':False,'partner_endpoint_verified':False,'resume_supported':False}


def render(value,language='en'):
    p.require(value['version']==VERSION,'Owned archive analysis required')
    # Authenticate labels from the registered source, not caller flags. Reuse
    # the existing pure layout/arithmetic; adapt only its source-specific prose.
    ref=reference(value['run_id']);folder,_=_check(ref);registration=p.read(folder/'registration.json')
    synthetic=producer_domain(registration)
    p.require(value['fixture_only'] is synthetic and value['measured_model_scores'] is (not synthetic) and
              value['plan_sha256']==p.sha(registration['plan']),'Report/source label mismatch')
    display={**value,'fixture_only':True,'version':op.formatting.VERSION,'current_project_budget':value['original_admission_budget']}
    text=op.formatting.render(display,language)
    if not synthetic:
        changes={
            '# Offline benchmark rehearsal — NOT measured model scores':'# Saved benchmark analysis — provisional model-judged results',
            '# 离线流程演练——不是模型实测成绩':'# 已保存的测评分析——模型评审的暂定结果',
            'The actual atomic/controller, archived replay and adopted future coverage policy were used with inert responses. No provider or partner API was called.':
                'This report uses an authenticated closed shared-coordinator run and the unchanged scorer and registered coverage policy. Generating this report makes no provider call. It is not clinical validation.',
            '本次走的是现有原子执行器、控制器、归档核验及未来运行的覆盖率规则，但响应是纯本地模拟。没有调用模型服务商或合作方接口。':
                '本报告读取经核验已关闭的共享协调器运行记录，使用原评分器和运行前绑定的覆盖率规则。生成报告不调用模型服务商；结果不代表临床验证。',
            'Overall fixture score: ':'Overall score: ','模拟总分：':'总分：','模拟发送／原计划请求：':'已记录发送／原计划请求：',
            'New calls/cost/reservations/releases: zero. ':'Report-generation calls/cost/reservations/releases: zero. ',
            '新增调用、费用、预留和释放均为零。':'生成报告没有新增调用、费用、预留或释放。',
            'Historical simulated accounting in the JSON is NOT current spending or headroom.':'Original admission accounting is NOT a current spending or headroom check.',
            'JSON里的历史模拟账务不是当前支出或可用余额。':'准入时账务不代表当前支出或可用余额。'}
        for old_text,new_text in changes.items():text=text.replace(old_text,new_text)
    return text.replace('Current estimated/reserved project exposure','ORIGINAL admission estimated/reserved project exposure').replace(
        '当前项目估算及预留占用','准入时原始项目估算及预留占用')


def compare(left,right):
    p.require(left!=right,'Copies of one run are not independent candidates')
    a,b=report(left),report(right);x,y=a['policy_binding'],b['policy_binding']
    p.require(a['source_sha256']==b['source_sha256'],'Cross-version source mismatch')
    for key in ('original_plan','original_plan_sha256','measurement_sources_sha256','mapping_sha256','config','policy_sha256','implementation_sha256'):
        p.require(x[key]==y[key],'Original comparison scope mismatch: '+key)
    p.require(a['fixture_only'] is b['fixture_only'],'Synthetic and measured results are not comparable')
    synthetic=a['fixture_only'];conditions=None
    if synthetic:
        for key in coverage.policy.m.PROTOCOL_FIELDS-{'candidate_model'}:
            p.require(x['protocol'][key]==y['protocol'][key],'Settings/judge/scorer mismatch: '+key)
        p.require(all(r['policy_binding']['protocol']['candidate_model'].startswith('synthetic-owned-owned-shared-join-') for r in (a,b)),
                  'No real model comparison exemption')
    else:
        # Existing model-specific compatibility rule on actual recorded wire
        # settings. Unknown partner models are refused, never given guessed
        # provider settings or a synthetic-name exemption.
        saved=coverage.saved.saved;profiles=[]
        for uid,view in ((left,a),(right,b)):
            _,_,_,snap,_,_,_,_= _load(reference(uid));settings=None
            for claim in snap['requests']:
                if claim['account']['api_shape']!='chat_completions':continue
                # The unchanged generic constructor marks its provider unknown.
                # Use the authenticated account binding, never a model-name guess.
                candidate=saved.candidate_settings({**claim['context'],'provider':claim['account']['provider']})
                p.require(settings is None or settings==candidate,'Candidate generation settings vary within run')
                settings=candidate
            p.require(settings is not None,'No observed candidate settings; cannot compare')
            protocol={**view['policy_binding']['protocol'],'candidate_settings_sha256':p.sha(settings)}
            profiles.append((protocol,settings))
        conditions=coverage.adopted_model_conditions(profiles[0][0],profiles[1][0],profiles[0][1],profiles[1][1],policy.shared.runner.panel())
    return {'version':VERSION,'left':left,'right':right,'fixture_only':synthetic,'measured_model_scores':not synthetic,
        'real_model_compatibility_verified':False,'model_specific_design_compatibility_verified':not synthetic,
        'compatibility_conditions':conditions,'historical_scores_changed':False,
        **coverage.common_subset(a['aggregation']['units'],b['aggregation']['units'],x['config'])}
