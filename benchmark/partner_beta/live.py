"""Prospective single-step live orchestration. No CLI auto-launch or credential storage.

Preparation proceeds offline. Each step needs a complete exact-request billing
proof; missing proof returns a blocked status without reading a credential or
reserving/sending. Historical writers and results are never resumed or replaced.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from . import runner,adapter,bounds,transport
from .budget import Ledger,require,sha,utc


def initialize(directory,candidate,*,root=runner.ROOT,simulation=False,mock_faults=None):
    root=Path(root);directory=Path(directory).absolute();runner.safe(directory/'manifest.json')
    require(not directory.exists(),'Fresh prospective run required')
    require(candidate.get('provider') in ('gemini','minimax','partner'),'Unsupported candidate provider')
    require(set(candidate)==({'provider','model','adapter'} if candidate['provider']=='partner' else {'provider','model'}),
            'Unknown or secret-bearing candidate fields')
    require(isinstance(candidate.get('model'),str) and candidate['model'] and '__' not in candidate['model'],'Candidate model required')
    if candidate['provider']=='partner':
        adapter.configuration(candidate['adapter'])
        require(candidate['adapter']['model']==candidate['model'],'Partner adapter/model mismatch')
    bundle=runner.panel(root);cells,rows=runner.schedule(bundle,candidate['model'])
    sources=deepcopy(bundle['source_sha256'])
    for p in ('benchmark/partner_beta/live.py','benchmark/partner_beta/bounds.py','benchmark/partner_beta/transport.py'):
        sources[p]=runner.digest(root/p)
    require(type(simulation) is bool and (simulation or not mock_faults),'Mock faults forbidden on live runs')
    manifest={'version':'partner-beta-prospective-run-v2','mode':'mock_http' if simulation else 'live_pending_admission','created_at':utc(),
              'candidate':candidate,'cells':cells,'rows':rows,'source_sha256':sources,
              'scope_sha256':runner.digest(root/runner.reporting.scope.DECISION),'clinical_validation':False,
              'old_results_replaced':False,'automatic_retries':False,'untouched_confirmation':False,
              'simulation_only':simulation,'mock_faults':mock_faults or {}}
    directory.mkdir(mode=0o700);(directory/'jobs').mkdir(mode=0o700);runner.write(directory/'manifest.json',manifest)
    if simulation:Ledger.create(directory/'simulation-budget.sqlite',baseline={'reconciled':True,
        'ambiguous_liability_usd':'0','note':'Mock HTTP only, not real USD50 accounting'},simulation=True)
    return manifest


def decode(row,ctx,raw,manifest):
    if row['kind']=='candidate':
        if ctx['provider']=='partner-unverified':
            return adapter.response(manifest['candidate']['adapter'],runner.encoded(raw).encode())
        return runner.wire.workflow.decode_candidate(raw,ctx['provider'],ctx['model'])
    return runner.wire.decode_judge(raw,ctx['provider'],ctx['model'],ctx['packet'])


def capture_options(ctx,manifest):
    if ctx['provider']=='partner-unverified':
        c=manifest['candidate']['adapter']
        return {'timeout':c['timeout_seconds'],'max_bytes':c['max_response_bytes']}
    return {'timeout':240,'max_bytes':2097152}


def inspect(directory,root=runner.ROOT):
    """Replay saved evidence before preparing any dependent request or score."""
    root=Path(root);directory=Path(directory);manifest=runner.read(directory/'manifest.json')
    require(manifest['mode'] in ('live_pending_admission','mock_http'),'Not a prospective manifest')
    for path,want in manifest['source_sha256'].items():require(runner.digest(root/path)==want,'Prospective frozen input changed')
    outcomes={};answers={};bundle=runner.panel(root)
    cells,rows=runner.schedule(bundle,manifest['candidate']['model'])
    require(cells==manifest['cells'] and rows==manifest['rows'],'Frozen schedule changed')
    bundle['models'][manifest['candidate']['model']]={'provider':manifest['candidate']['provider']}
    current=None
    for ix,row in enumerate(manifest['rows']):
        job=directory/'jobs'/f'{ix:04d}'
        a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
        def context():
            if row['kind']=='candidate' and manifest['candidate']['provider']=='partner':
                return runner.context(root,bundle,manifest['cells'],row,a,manifest['candidate']['adapter'])
            return runner.wire.context(root,bundle,manifest['cells'],row,a)
        request_id=sha({'run_manifest':runner.digest(directory/'manifest.json'),'job_id':row['id']})
        if (job/'outcome.json').exists():
            out=runner.read(job/'outcome.json');require(out['job_id']==row['id'],'Outcome identity drift')
            require(out['status'] in ('accepted','rejected','skipped','unknown'),'Unknown outcome status')
            if out['status']=='unknown':
                outcomes[row['id']]=out
                current={'status':'reconciliation_required','job_id':row['id'],'reason':'uncertain_attempt_never_resend'};break
            if out['status']=='skipped':
                require(any(outcomes[d]['status']!='accepted' for d in row['dependencies']),'Unjustified dependency skip')
            else:
                require(all(outcomes[d]['status']=='accepted' for d in row['dependencies']),'Accepted dependency missing')
                saved=runner.read(job/'request.json');ctx=context();billing=runner.read(job/'billing.json')
                capture=runner.read(job/'transport/capture.json');raw_path=job/'transport/raw.bin'
                try:raw=adapter.strict_json(raw_path.read_bytes(),capture_options(ctx,manifest)['max_bytes'])
                except (ValueError,TypeError):raw=None
                require(saved['row']==row and saved['request_id']==request_id and saved['context']==ctx,'Saved request/context drift')
                require(out['raw_sha256']==capture['raw_sha256']==runner.digest(raw_path)
                        and out['context_sha256']==sha(ctx) and out['billing_sha256']==sha(billing)
                        and billing['raw_sha256']==(sha(raw) if raw is not None else None),'Captured response/billing drift')
                require(capture['complete_body'] is True and capture['simulation_only']==manifest.get('simulation_only',False),'Capture mode/closure mismatch')
                value=None
                if capture['http_status']==200:
                    try:value=decode(row,ctx,raw,manifest)
                    except (ValueError,KeyError,TypeError,IndexError):pass
                require((out['status']=='accepted')==(value is not None) and out['result']==value,'Saved parsed result drift')
            outcomes[row['id']]=out
            if out['status']=='accepted' and row['kind']=='candidate':answers[row['cell_id'],row['stage']]=out['result']['text']
            continue
        if job.exists():
            current={'status':'reconciliation_required','job_id':row['id'],'reason':'incomplete_attempt_never_resend'};break
        if (directory/'stop.json').exists():
            stop=runner.read(directory/'stop.json')
            current={'status':'reconciliation_required' if stop['reason']=='billing_reconciliation_required' else 'stopped_provider_access_or_rate_limit',
                     'reason':stop['reason']};break
        if any(outcomes[d]['status']!='accepted' for d in row['dependencies']):
            current={'status':'dependency_skip','row':row,'job_directory':str(job)};break
        current={'status':'prepared_not_admitted','row':row,'context':context(),'job_directory':str(job),'request_id':request_id};break
    current=current or {'status':'complete_traversal','planned_jobs':len(manifest['rows']),'outcomes':dict(Counter(x['status'] for x in outcomes.values()))}
    # A gap must not conceal a later dispatched record.
    if current['status']!='complete_traversal':
        require(not any((directory/'jobs'/f'{i:04d}').exists() for i in range(ix+1,len(rows))), 'Non-contiguous journal requires reconciliation')
    return manifest,bundle,outcomes,current


def prepare(directory,root=runner.ROOT):
    return inspect(directory,root)[3]


def report(directory,root=runner.ROOT):
    """Read-only prospective report; missing observations never become zero."""
    root=Path(root);manifest,bundle,outcomes,current=inspect(directory,root)
    counts=dict(Counter(x['status'] for x in outcomes.values()))
    cards=runner.scorecards(manifest['cells'],outcomes,bundle,manifest['candidate']['model'])
    history=runner.read(root/runner.reporting.REPORT)
    from .analysis import diagnostics
    simulation=manifest.get('simulation_only',False)
    return {'version':'partner-beta-prospective-analysis-v2','simulation_only':simulation,
        'candidate':manifest['candidate']['model'],'measured_model_scores':None if simulation else cards,
        'fixture_arithmetic_only':cards if simulation else None,'diagnostics':diagnostics(cards),
        'status':{'planned_jobs':len(manifest['rows']),'recorded_jobs':len(outcomes),'outcomes':counts,
                  'unreached_jobs':len(manifest['rows'])-len(outcomes),'next_action':current['status'],
                  'simulation_only':simulation,
                  'process_liveness':'not_inferred_from_saved_state'},
        'clinical_validation':False,'rankings':None,'confirmation_is_untouched':False,
        'history_comparison':{'mode':'separate_descriptive_not_like_for_like',
            'source':runner.reporting.REPORT,'source_sha256':runner.digest(root/runner.reporting.REPORT),
            'historical_counts':history['counts'],'historical_scorecards_unchanged':history['scorecards'],
            'historical_16_family_usable_planned':[293,320],
            'warning':'Different times/settings/coverage; no pooling or full-score comparison where a headline is missing'},
        'limitations':['Internal engineering beta; unadjudicated clinical and language labels.',
                      'Judges remain separate; no average-80 fitting, judge averaging or model pass threshold.',
                      'A complete overall requires all68 qualified points for that judge; category coverage is explicit.',
                      'Actual API snapshots, vendor drift, self-judging and prior exposure limit inference.']}


def step(directory,profile,credential_supplier,*,bucket='reference',root=runner.ROOT,
         ledger_path=None,authority_path='data/audit/partner_beta_authority_v1.json'):
    root=Path(root);directory=Path(directory).absolute()
    simulation=runner.read(directory/'manifest.json').get('simulation_only',False)
    ledger_path=ledger_path or (directory/'simulation-budget.sqlite' if simulation else root/'work/partner-beta-v1/budget.sqlite')
    with runner.writer_lock(directory):
        return _step_locked(directory,profile,credential_supplier,bucket=bucket,root=root,
                            ledger_path=ledger_path,authority_path=authority_path)


def _step_locked(directory,profile,credential_supplier,*,bucket,root,ledger_path,authority_path,
                 request_timeout=None):
    """Caller must hold the run writer lock; budget/transport guards still apply."""
    current=prepare(directory,root)
    if current['status']=='dependency_skip':
        job=Path(current['job_directory']);job.mkdir(mode=0o700)
        runner.write(job/'outcome.json',{'job_id':current['row']['id'],'status':'skipped','reason':'accepted_dependency_missing'})
        return {'status':'dependency_skipped','paid_calls':0}
    if current['status']!='prepared_not_admitted':return current
    row,ctx=current['row'],current['context']
    try:quote=bounds.quote(ctx['payload'],profile)
    except (ValueError,KeyError,TypeError):
        return {'status':'billing_proof_required','request_id':current['request_id'],'payload_sha256':sha(ctx['payload']),
                'paid_calls':0,'reason':'Complete exact-payload input/output/thinking/fee proof is required; no authority renewal requested'}
    require(profile['provider']==ctx['provider'] or ctx['provider']=='partner-unverified' and profile['provider']=='partner','Provider/price mismatch')
    if ctx['provider']=='partner-unverified':
        require(profile['endpoint']==runner.read(directory/'manifest.json')['candidate']['adapter']['endpoint'], 'Partner endpoint differs from frozen adapter')
    manifest=runner.read(directory/'manifest.json');simulation=manifest.get('simulation_only',False)
    ledger=Ledger(ledger_path);authority=runner.read(root/authority_path)
    require(ledger.snapshot()['simulation']==simulation,'Live/mock ledger mismatch')
    # Action-time access and exact billing proof precede any credential lookup.
    if simulation:
        require(Path(ledger_path).absolute()==directory/'simulation-budget.sqlite' and profile.get('fixture_only') is True,'Wrong fixture accounting/proof')
        credential='OFFLINE_FIXTURE_NO_REAL_KEY'
        from .mock_http import factory
        channel=transport.HTTPSAttempt(ledger,connection_factory=factory(current,manifest))
    else:
        try:
            admitted=ledger.admit_quote(current['request_id'],ctx['payload'],profile,authority)
        except (ValueError,KeyError,TypeError):
            return {'status':'blocked_not_sent','paid_calls':0,'job_unconsumed':True,'reason':'authority_or_admission_refused'}
        try:credential=credential_supplier(profile['provider'])
        except (ValueError,KeyError,TypeError,OSError):credential=None
        if not isinstance(credential,str) or not credential:
            return {'status':'blocked_not_sent','paid_calls':0,'job_unconsumed':True,'reason':'credential_unavailable'}
        require(admitted==quote,'Admitted quote changed')
        channel=transport.HTTPSAttempt(ledger)
    job=Path(current['job_directory'])
    options=capture_options(ctx,runner.read(directory/'manifest.json'))
    if request_timeout is not None:options['timeout']=min(options['timeout'],request_timeout)
    try:
        result=channel.exchange(current['request_id'],bucket,ctx['payload'],profile,job/'transport',credential=credential,**options)
    except transport.PreSendRefusal:
        return {'status':'blocked_not_sent','paid_calls':0,'job_unconsumed':True}
    except ValueError:
        if job.exists():runner.write(job/'outcome.json',{'job_id':row['id'],'status':'unknown','reason':'transport_or_capture_failure','numeric_score':None})
        return {'status':'stopped_unknown_delivery_or_charge','paid_calls_at_most':0 if simulation else 1,'automatic_retry':False}
    runner.write(job/'request.json',{'row':row,'context':ctx,'request_id':current['request_id'],'quote':quote})
    raw_path=job/'transport/raw.bin'
    try:raw=adapter.strict_json(raw_path.read_bytes(),options['max_bytes'])
    except (ValueError,TypeError):raw=None
    settlement={'billing_status':'full_maximum_retained','retained_maximum_usd':quote['maximum_usd'],
                'raw_sha256':sha(raw) if raw is not None else None,'profile_sha256':sha(profile),'provider_invoice_verified':False}
    unexpected_usage_failure=False
    if profile.get('usage_semantics_verified') is True:
        try:settlement=bounds.usage_upper(raw,ctx['payload'],profile)
        except (ValueError,KeyError,TypeError):unexpected_usage_failure=True
    runner.write(job/'billing.json',settlement)
    if 'conservative_charge_upper_usd' in settlement:
        ledger.settle(current['request_id'],settlement['conservative_charge_upper_usd'],reconciliation_sha256=sha(settlement))
    parsed=None
    try:
        require(result['http_status']==200,'Provider HTTP failure')
        parsed=decode(row,ctx,raw,runner.read(directory/'manifest.json'))
    except (ValueError,KeyError,TypeError,IndexError):
        pass
    outcome={'job_id':row['id'],'status':'accepted' if parsed is not None else 'rejected','result':parsed,
             'raw_sha256':runner.digest(raw_path),'context_sha256':sha(ctx),'billing_sha256':sha(settlement)}
    runner.write(job/'outcome.json',outcome)
    if result['http_status'] in (401,402,403,429):
        runner.write(directory/'stop.json',{'reason':'provider_access_or_rate_limit','request_id':current['request_id'],
                                           'http_status':result['http_status'],'automatic_resume':False})
        return {'status':'stopped_provider_access_or_rate_limit','paid_calls':0 if simulation else 1}
    if unexpected_usage_failure:
        runner.write(directory/'stop.json',{'reason':'billing_reconciliation_required','request_id':current['request_id'],'automatic_resume':False})
        return {'status':'stopped_unknown_charge','paid_calls':0 if simulation else 1,'full_reservation_retained':True,'captured_outcome':outcome['status']}
    return {'status':outcome['status'],'paid_calls':0 if simulation else 1,'simulated_calls':1 if simulation else 0,
            'score_recomputed':False,'full_reservation_retained':'conservative_charge_upper_usd' not in settlement}
