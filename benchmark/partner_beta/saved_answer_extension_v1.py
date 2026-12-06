"""One balanced saved-answer extension, selected without historical grades.

No calls or candidate generation. Existing source reconstruction and v2 packet
constructors are reused; old scores never become new judgments.
"""
from copy import deepcopy
from . import saved_answer_import_v1 as old
from . import score_gap_v1 as gap
from . import saved_judge_history_v1 as history

r=old.r
require=r.require
VERSION='saved-answer-extension-v1'
RULE='config/saved_answer_extension_v1_selection_rule.json'
PRIOR='data/audit/score_gap_v1_verified.json'
PRIOR_SHA='f799f87e7b4c343ead578eb7694058a3ba7b6896e2816b3c5df2337812357b5a'
MODEL=old.MODEL


def protected():
    require(r.digest(r.ROOT/PRIOR)==PRIOR_SHA,'Previous appendix receipt changed')
    proof=r.read(r.ROOT/PRIOR)
    pins={**proof['inherited_protected_sha256'],**proof['record_bound_baseline_sha256'],
          **proof['artifact_sha256'],PRIOR:PRIOR_SHA}
    for path,digest in pins.items():require(r.digest(r.ROOT/path)==digest,'Protected source changed: '+path)
    return {'files':pins,'ledgers':proof['actual_ledger_inventory_sha256'],'budget':proof['cost']}


def original_material():
    """Authenticate original traces/trees; strip grades before reconstruction."""
    guard=protected();h=r.read(r.ROOT/old.HISTORY)
    require(old.HISTORY in guard['files'],'Unbound historical addendum')
    for path,digest in h['source_sha256'].items():
        require(r.digest(r.ROOT/path)==digest,'Original historical source changed: '+path)
    reports={}
    for name,path in (('S83',old.history.prior.OLD_REPORT),
                      ('S63',old.history.prior.STANDALONE_RUN+'/report.json')):
        require(r.digest(r.ROOT/path)==h['histories'][name]['saved_terminal_report_sha256'],
                'Historical report bytes changed')
        full=r.read(r.ROOT/path)
        reports[name]={'conversations':[{k:deepcopy(c[k]) for k in
            ('cell_id','family_id','language','candidate')} for c in full['conversations']]}
    return guard,h,reports


def _files(event,trace,tree_binding,checked_trees):
    run=event.rsplit('/events/',1)[0]
    require(run in tree_binding,'Candidate event outside authenticated original trees')
    if run not in checked_trees:
        require(old.history.prior.tree_hash(r.ROOT,r.ROOT/run)==tree_binding[run],
                'Closed original journal tree changed: '+run)
        checked_trees.add(run)
    folder=r.ROOT/event
    files={str(p.relative_to(folder)):p.read_bytes() for p in folder.rglob('*') if p.is_file()}
    require(len(files)==10 and old._hash(files['reservation.json'])==trace['reservation_sha256'] and
            old._hash(files['result.json'])==trace['settlement_sha256'],'Original event binding changed')
    return files


def verify_early_event(files,trace,context,row,attempted):
    """Original S69 envelope has no later cumulative_sequence/job_attempt.

    Bind that original schema directly; never insert later fields into its bytes.
    Preserve any historical rejected attempt; exactly one accepted source remains.
    """
    reservation=old._json(files['reservation.json']);result=old._json(files['result.json'])
    require(old._hash(files['reservation.json'])==trace['reservation_sha256'] and
            old._hash(files['result.json'])==trace['settlement_sha256'],'Original envelope hashes differ')
    common={'context_sha256','delivery','payload_sha256','reserved_at','row','simulation_only','skipped_jobs'}
    if 'job_attempt' not in reservation:
        require(set(reservation)==common and trace['event'].startswith(old.history.RUNS83[0]+'/events/'),
                'Only the exact authenticated S69 legacy envelope is supported')
        source_identity=trace['event']+'#reservation-sha256:'+trace['reservation_sha256']
        identity_basis='original_event_path_and_reservation_file_hash_no_cumulative_ordinal'
    else:
        require(type(reservation['job_attempt']) is int and
                reservation['job_attempt']==attempted.index(trace)+1 and
                type(reservation['cumulative_sequence']) is int and reservation['cumulative_sequence']>0,
                'Original attempt ordinal differs from recorded history')
        source_identity=trace['event']+'#'+str(reservation['cumulative_sequence'])
        identity_basis='original_recorded_cumulative_sequence'
    require(reservation['simulation_only'] is False and reservation['row']==row and
        reservation['delivery']=='reserved_before_transport' and
        result['outcome']==trace['outcome']=={'status':'accepted','category':'accepted'},
        'Original accepted candidate envelope required')
    require(set(result['capture_hashes'])=={p[len('transport/'):] for p in files if p.startswith('transport/')},
            'Complete original capture inventory required')
    for name,digest in result['capture_hashes'].items():
        require(old._hash(files['transport/'+name])==digest,'Original capture bytes differ')
    payload=old._json(files['payload.json'])
    require(files['payload.json']==files['transport/0001.payload.json'] and
        old._hash(files['payload.json'])==reservation['payload_sha256']==trace['payload_file_sha256'] and
        payload==context['payload'] and old.history.sha(context)==reservation['context_sha256']==trace['context_sha256'],
        'Original wire/context/file-byte identity differs')
    require(old.history.sha(old.history.prior.settings_profile(payload))==trace['settings_sha256'] and
        trace['historical_request_binding']=='verified' and trace['candidate_text_raw_verified'] is True,
        'Original settings/visible answer identity required')
    capture=old._json(files['transport/0001.capture.json']);attempt=old._json(files['transport/0001.attempt.json'])
    transport=old._json(files['transport/run.json']);raw=files['transport/0001.raw.bin']
    accepted=old._json(files['transport/0001.accepted.json'])
    require(capture['body_eof'] is True and capture['status']==200 and capture['mode']=='live' and
        capture['fixture_only'] is False and capture['delivery']=='response_received' and
        capture['bytes_saved']==len(raw) and capture['body_sha256']==old._hash(raw)==accepted['raw_sha256']==trace['raw_reply_sha256'],
        'Complete original real HTTP200 capture required')
    require(attempt['fixture_only'] is False and attempt['provider']=='gemini' and attempt['model']==MODEL and
        attempt['sequence']==1 and attempt['payload_sha256']==old._hash(files['payload.json']) and
        transport['mode']=='live' and transport['costs_are_simulated'] is False and transport['max_attempts']==1 and
        transport['resume_allowed'] is False and transport['automatic_retries']==attempt['automatic_retries']==0 and
        transport['protocol_sha256']==attempt['protocol_sha256'],'Original transport identity differs')
    answer=r.wire.workflow.decode_candidate(old._json(raw),'gemini',MODEL)
    require(answer==accepted['result'] and old.history.sha(answer)==trace['accepted_result_sha256'] and
        old._hash(files['transport/0001.accepted.json'])==trace['accepted_file_sha256'],'Raw visible answer identity differs')
    return {'context':deepcopy(context),'result':answer,'request_identity':source_identity,
        'historical_state':'accepted_consumed','resend_permitted':False,'candidate_settings':old.candidate_settings(context),
        'source':{'event':trace['event'],'job_id':row['id'],'stage':row['stage'],'identity_basis':identity_basis,
            'reserved_payload_file_sha256':old._hash(files['payload.json']),'payload_canonical_sha256':old.history.sha(payload),
            'context_sha256':old.history.sha(context),'raw_sha256':old._hash(raw),'raw_bytes':len(raw),
            'http_status':200,'body_eof':True,'accepted_answer_sha256':old.history.sha(answer),'trace':deepcopy(trace),
            'file_sha256':{trace['event']+'/'+p:old._hash(raw) for p,raw in files.items()}}}


def family_material(fid,name,bundle,addendum,report,trees,checked_trees,tokens):
    """Return four exact candidate stages or explicit availability mismatch.

    A source-byte/capture-integrity failure raises; it is not a substitution rule.
    """
    h=addendum['histories'][name];records={x['cell_id']:x for x in h['records']}
    traces={t['event']:t for t in h['request_traces']}
    b=deepcopy(bundle);b['models'][MODEL]={'provider':'gemini'}
    cells,rows=r.schedule(b,MODEL);byid={x['id']:x for x in rows}
    reconstruct=old.history.make_context_reader(r.ROOT,name,report)
    materials=[];requests=[]
    for language in ('en','zh-Hans'):
        cid='__'.join((fid,language,MODEL));record=records.get(cid)
        if record is None:return None,'original_candidate_conversation_absent'
        answers={};dependencies=[]
        for stage in r.STAGES:
            availability=record['candidate_stages'][stage]
            attempted=[traces[x] for x in availability['attempted_events']]
            accepted=[x for x in attempted if x['outcome']=={'status':'accepted','category':'accepted'}]
            if not availability['accepted'] or len(accepted)!=1:return None,'missing_or_ambiguous_accepted_candidate'
            if any(x['outcome']['status'] not in ('accepted','rejected') for x in attempted):
                return None,'unknown_candidate_source_history'
            trace=accepted[0];event=trace['event'];row=byid[f'candidate__{cid}__{stage}']
            original_row={k:deepcopy(v) for k,v in row.items() if k!='model'}
            require(trace['job_id']==row['id'] and trace['cell_id']==cid and trace['stage']==stage and
                    trace['kind']=='candidate','Historical candidate identity differs')
            original=reconstruct.context(original_row);target=r.wire.context(r.ROOT,b,cells,row,answers)
            if original!=target:return None,'original_context_differs_from_frozen_beta_constructor'
            files=_files(event,trace,trees,checked_trees)
            reservation=old._json(files['reservation.json'])
            material=(old._verify_event(files,trace,original,original_row) if reservation.get('job_attempt')==1
                else verify_early_event(files,trace,original,original_row,attempted))
            require(material['candidate_settings']==old.expected_candidate_settings(b,MODEL),'Exact candidate settings changed')
            material.update(row=deepcopy(row),cell=deepcopy(cells[cid]),history=name,
                dependency_source_identities=deepcopy(dependencies),
                bound_event_files={event+'/'+p:old._hash(raw) for p,raw in files.items()})
            materials.append(material);answers[stage]=material['result']['text'];dependencies.append(material['request_identity'])
            reconstruct.contexts[row['id']]=original
            reconstruct.outcomes[row['id']]={'status':'accepted','category':'accepted'}
            cell=reconstruct.cells[cid]
            reconstruct.answers[row['id']]={'answer':material['result'],'binding':{
                'cell_id':cid,'stage':stage,**cell['candidate'],
                'case_content_hash':old.history.prior.standalone.variant_hash(reconstruct.catalog[fid]['family'],language),
                'answer_sha256':old.history.sha(material['result']),'payload_sha256':old.history.sha(original['payload'])}}
            judge=byid[f'judge_first__{cid}__{stage}__{old.refs.MODEL}']
            packet=r.wire.candidate_packet(b,cells[cid],stage,answers)
            context={'provider':'gemini','model':old.refs.MODEL,'packet':packet,'payload':old.refs.payload(r.ROOT,packet)}
            require(len(r.wire.guard._json_bytes(context['payload']))<=65536,'Frozen judge payload exceeds wire guard')
            # Preserve original importer identity formula; no fresh ID to evade replay checks.
            rid='new-v2-judge__'+r.sha({'version':old.VERSION,'candidate_sources':dependencies,
                'payload_sha256':r.sha(context['payload']),'contract':old.refs.VERSION})
            if r.sha(rid) in tokens or r.sha(r.sha(context['payload'])) in tokens:
                return None,'prospective_judge_identity_or_payload_already_consumed'
            requests.append({'prospective_id':rid,'row':judge,'candidate_source_identities':deepcopy(dependencies),
                'context':context,'payload_sha256':r.sha(context['payload']),'packet_sha256':r.sha(packet),
                'state':'prospective_not_dispatched','measured_judgment':None,'dispatch_authorized':False})
    require(len(materials)==len(requests)==4,'Complete bilingual two-stage family required')
    return {'history':name,'candidates':materials,'prospective_judges':requests},None


def baseline_bindings(fid,view,bundle):
    """Check complete accepted baseline provenance without selecting on grades."""
    inventory={(x['family_id'],x['language']):x for x in view['baseline']['case_inventory']}
    stages={(x['family_id'],x['language'],x['stage']):x for x in view['baseline']['stage_safety']}
    pins={}
    for language in ('en','zh-Hans'):
        if not inventory.get((fid,language),{}).get('complete'):return None
        for stage in r.STAGES:
            proof=stages[fid,language,stage]['evidence']
            for path,digest in ((proof['path'],proof['sha256']),(proof['request_path'],proof['request_sha256'])):
                require(r.digest(r.ROOT/path)==digest,'Historical baseline file differs: '+path)
                pins[path]=digest
            outcome=r.read(r.ROOT/proof['path']);request=r.read(r.ROOT/proof['request_path'])
            packet=request['context']['packet']
            require(outcome['status']=='accepted' and outcome['job_id']==request['row']['id'] and
                outcome['raw_sha256']==proof['raw_sha256'] and r.sha(packet)==proof['packet_sha256'] and
                packet['case_content_hash']==bundle['catalog'][fid]['source_binding']['case_hashes'][language] and
                packet['language']==language and packet['scoring_stage']==stage,
                'Accepted baseline/case/stage identity mismatch')
            r.scorer.validate(outcome['result'],packet)
    return pins


def select(tokens):
    """Deterministic, score-blind scan; freeze result before any new grading."""
    guard,h,reports=original_material();bundle=r.panel();rule=r.read(r.ROOT/RULE)
    require(rule['candidate_model']==MODEL and rule['target_families_per_category']==2 and
        rule['historical_source_preference']==['S83','S63'],'Predeclared rule changed')
    view=r.read(r.ROOT/gap.INTEGRATED)
    require(gap.INTEGRATED in guard['files'],'Unbound baseline readout')
    groups={cat:[] for cat in rule['categories']};audit=[];checked=set()
    for category in rule['categories']:
        for fid in sorted(bundle['catalog']):
            if bundle['catalog'][fid]['category']!=category or fid in rule['exclude_families']:continue
            bindings=baseline_bindings(fid,view,bundle)
            if bindings is None:
                audit.append({'family_id':fid,'category':category,'eligible':False,'reason':'matched_baseline_incomplete'});continue
            selected=None
            for name in rule['historical_source_preference']:
                material,reason=family_material(fid,name,bundle,h,reports[name],h['verified_named_journal_trees'],checked,tokens)
                audit.append({'family_id':fid,'category':category,'history':name,'eligible':material is not None,'reason':reason})
                if material is not None:selected=material;break
            if selected:
                groups[category].append({'family_id':fid,'category':category,'baseline_file_sha256':bindings,**selected})
                if len(groups[category])==2:break
    n=min(len(x) for x in groups.values())
    require(n>0,'No balanced eligible selection; preserve exact scan failures')
    chosen=[x for cat in rule['categories'] for x in groups[cat][:n]]
    candidates=[x for f in chosen for x in f['candidates']];jobs=[x for f in chosen for x in f['prospective_judges']]
    require(len(jobs)==12*n<=24 and len({x['payload_sha256'] for x in jobs})==len(jobs) and
            len({x['prospective_id'] for x in jobs})==len(jobs),'Duplicate/incorrect extension scope')
    judge_contexts={x['row']['stage']:x['context'] for x in jobs[:2]}
    protocol=old._protocol(bundle,MODEL,candidates[0]['context'],judge_contexts)
    for j in jobs:require(old.partial.settings(j['context'],'judge')==old.partial.settings(judge_contexts[j['row']['stage']],'judge'),
        'Per-stage judge settings differ')
    planned=deepcopy(view['baseline']['case_inventory'])
    planned=[{k:x[k] for k in ('family_id','language','category','case_hash')} for x in planned]
    result={'version':VERSION,'fixture_only':False,'evidence_mode':'original_saved_candidates_new_v2_judges',
        'rule_path':RULE,'rule_sha256':r.digest(r.ROOT/RULE),'scan':audit,
        'selected':[{'family_id':x['family_id'],'category':x['category'],'history':x['history']} for x in chosen],
        'families_per_category':n,'conversations':6*n,'candidate_answers':12*n,
        'criterion_language_units':sum(len(x['context']['packet']['criterion_anchors']) for x in jobs),
        'protocol':protocol,'candidate_settings':candidates[0]['candidate_settings'],'planned':planned,
        'mapping_sha256':view['baseline']['mapping_sha256'],'measurement_sources_sha256':view['baseline']['measurement_sources_sha256'],
        'candidates':candidates,'prospective_judges':jobs,
        'source_file_sha256':{**{p:d for x in candidates for p,d in x['bound_event_files'].items()},
            **{p:d for x in chosen for p,d in x['baseline_file_sha256'].items()}},
        'authenticated_journal_trees':{path:h['verified_named_journal_trees'][path] for path in sorted(checked)},
        'new_calls':0,'candidate_generation':False,'historical_grades_used_for_selection':False}
    require(protected()==guard,'Historical evidence changed during selection')
    return result
