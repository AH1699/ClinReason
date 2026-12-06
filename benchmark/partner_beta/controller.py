"""Bounded foreground controller; one writer, no retries, no automatic resume."""
from collections import Counter
from datetime import datetime,timedelta,timezone
import os
from pathlib import Path
import time
from . import live,runner,proofs,mock_http
from .budget import Ledger,require,sha,utc,ticks

AUTHORITY='data/audit/partner_beta_authority_v1.json'
STOP_RECONCILE={'interrupted','executor_error','reconciliation_required','stopped_unknown_charge',
                'stopped_unknown_delivery_or_charge','stopped_provider_access_or_rate_limit','unclean_previous_invocation'}


def credentials(manifest):
    def lookup(provider):
        key={'gemini':'GEMINI_API_KEY','minimax':'MINIMAX_API_KEY'}.get(provider)
        if provider=='partner':key=manifest['candidate']['adapter']['credentials_env']
        require(key is not None,'No authorized credential name')
        value=os.environ.get(key)
        require(isinstance(value,str) and value,'Credential unavailable in environment')
        return value
    return lookup


def check_budget_evidence(directory,snapshot,current):
    rows={r['id']:r for r in snapshot['requests']}
    if current.get('request_id') in rows:raise ValueError('Unattempted job has an existing commitment; reconcile')
    for path in (directory/'jobs').glob('*/request.json'):
        request=runner.read(path);entry=rows.get(request['request_id'])
        require(entry is not None and entry['payload_hash']==sha(request['context']['payload'])
                and entry['bound']==ticks(request['quote']['maximum_usd']),'Saved attempt/ledger mismatch')
        billing=path.parent/'billing.json'
        if billing.exists():
            charge=runner.read(billing)
            if 'conservative_charge_upper_usd' in charge:
                require(entry['state']=='settled' and entry['actual']==ticks(charge['conservative_charge_upper_usd']),'Settlement record mismatch')
            else:require(entry['state']=='unknown' and entry['actual'] is None,'Full captured bound not retained')


def status(directory):
    folder=Path(directory)/'invocations';records=sorted(p for p in folder.iterdir() if p.is_dir()) if folder.exists() else []
    if not records:return {'invocations':0,'process_liveness':'not_inferred_from_saved_state'}
    last=records[-1];terminal=last/'terminal.json';events=sorted((last/'events').glob('*.json'))
    return {'invocations':len(records),'latest':str(last),'closed':terminal.exists(),
            'terminal':runner.read(terminal) if terminal.exists() else None,
            'recorded_progress_events':len(events),'last_event':runner.read(events[-1]) if events else None,
            'process_liveness':'not_inferred_from_saved_state'}


def run(directory,bundle,*,max_jobs,max_seconds,bucket='reference',dry_run=False,fixture=False,
        root=runner.ROOT,credential_supplier=None,clock=time.monotonic,ledger_path=None):
    require(type(max_jobs) is int and 1<=max_jobs<=408,'max-jobs must be1..408')
    require(type(max_seconds) is int and 1<=max_seconds<=3600,'max-seconds must be1..3600')
    require(bucket in ('partner','reference','calibration','contingency'),'Unknown bucket')
    root=Path(root);directory=Path(directory).absolute()
    manifest=runner.read(directory/'manifest.json')
    require(manifest.get('simulation_only',False)==fixture,'Explicit live/fixture command mismatch')
    if fixture:
        require(ledger_path is None or Path(ledger_path).absolute()==directory/'simulation-budget.sqlite','Fixture ledger path fixed')
        ledger_path=directory/'simulation-budget.sqlite'
    else:ledger_path=Path(ledger_path or root/'work/partner-beta-v1/budget.sqlite')
    ledger=Ledger(ledger_path)
    require(ledger.snapshot()['simulation']==fixture,'Wrong accounting ledger')
    supplier=credential_supplier or credentials(manifest)
    with runner.writer_lock(directory):
        folder=directory/'invocations';folder.mkdir(mode=0o700,exist_ok=True)
        prior=sorted(p for p in folder.iterdir() if p.is_dir())
        prior_stop=None
        if prior:
            terminal=prior[-1]/'terminal.json'
            if not terminal.exists():prior_stop='unclean_previous_invocation'
            elif runner.read(terminal)['disposition'] in STOP_RECONCILE:prior_stop='reconciliation_required'
        record=folder/f'{len(prior)+1:04d}';record.mkdir(mode=0o700);(record/'events').mkdir(mode=0o700)
        started=clock();deadline=started+max_seconds
        before=ledger.snapshot();before_ids={r['id'] for r in before['requests']}
        runner.write(record/'manifest.json',{'version':'partner-beta-command-v1','started_at':utc(),
            'between_request_deadline_at':(datetime.now(timezone.utc)+timedelta(seconds=max_seconds)).isoformat(),
            'max_jobs':max_jobs,'max_seconds':max_seconds,'bucket':bucket,'dry_run':dry_run,'simulation_only':fixture,
            'profile_bundle_sha256':sha(bundle),'run_manifest_sha256':runner.digest(directory/'manifest.json'),
            'automatic_resume':False,'retries':0,'ledger':str(ledger_path)})
        visited=0;counts=Counter();disposition=prior_stop;next_job=None
        try:
            while disposition is None:
                if visited>=max_jobs:disposition='job_limit';break
                remaining=int(deadline-clock())
                if remaining<1:disposition='time_limit';break
                current=live.prepare(directory,root);next_job=current.get('row',{}).get('id') or current.get('job_id')
                if current['status'] not in ('prepared_not_admitted','dependency_skip'):
                    disposition=current['status'];break
                try:check_budget_evidence(directory,ledger.snapshot(),current)
                except (ValueError,KeyError,TypeError):disposition='reconciliation_required';break
                profile={}
                if current['status']=='prepared_not_admitted':
                    if fixture:profile=mock_http.profile(current,manifest)
                    else:
                        try:profile=proofs.select(bundle,current['context'])
                        except (ValueError,KeyError,TypeError):disposition='billing_proof_required';break
                if dry_run:disposition='dry_prepared_no_dispatch';break
                result=live._step_locked(directory,profile,supplier,bucket=bucket,root=root,ledger_path=ledger_path,
                    authority_path=AUTHORITY,request_timeout=remaining)
                outcome=result['status'];counts[outcome]+=1
                runner.write(record/'events'/f'{visited:04d}.json',{'at':utc(),'job_id':next_job,'status':outcome,
                    'simulation_only':fixture,'full_reservation_retained':result.get('full_reservation_retained',False)})
                if outcome not in ('accepted','rejected','dependency_skipped'):
                    disposition=outcome;break
                visited+=1
        except KeyboardInterrupt:
            disposition='interrupted'
        except (ValueError,KeyError,TypeError,OSError):
            # Never serialize raw exceptions: they may contain credentials/provider bodies.
            disposition='executor_error'
        if disposition in ('job_limit','time_limit') and live.prepare(directory,root)['status']=='complete_traversal':
            disposition='complete_traversal'
        after=ledger.snapshot()
        permitted_ids={sha({'run_manifest':runner.digest(directory/'manifest.json'),'job_id':r['id']}) for r in manifest['rows']}
        new=[r for r in after['requests'] if r['id'] not in before_ids and r['id'] in permitted_ids]
        with ledger.transaction() as db:
            dispatched={row[0] for row in db.execute("SELECT request_id FROM events WHERE action='dispatch_intent'")}
        sent=[r for r in new if r['id'] in dispatched]
        terminal={'version':'partner-beta-command-terminal-v1','closed_at':utc(),'disposition':disposition,
            'visited_jobs':visited,'max_jobs':max_jobs,'outcomes':dict(counts),'next_or_last_job':next_job,
            'simulation_only':fixture,'new_paid_requests':0 if fixture else len(sent),
            'new_simulated_requests':len(sent) if fixture else 0,'new_reservations':len(new),
            'dispatch_count_note':'Conservative reservation/dispatch identities, not proof of vendor receipt or invoice',
            'budget_committed_usd':after['committed_usd'],'budget_remaining_usd':after['remaining_usd'],
            'full_open_bounds_usd':after['unresolved_reserved_usd'],'automatic_resume':False,
            'explicit_continuation_allowed':disposition in ('job_limit','time_limit','billing_proof_required','blocked_not_sent','dry_prepared_no_dispatch'),
            'process_liveness':'not_inferred_from_saved_state','invocation_directory':str(record)}
        runner.write(record/'terminal.json',terminal)
        return terminal
