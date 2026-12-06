"""Separate sealed phase gates; no implicit approval or old-go reuse."""
from copy import deepcopy
import sqlite3
from .common import ROOT, WORK, FIELDS, read, digest, sha, require


def phase_directory(phase):
    require(phase in ('remeasure','pilot'),'Known phase')
    return WORK/'execution'/phase


def remeasure_gate(directory=None):
    from .verify import verify
    directory=directory or phase_directory('remeasure')
    handoff=read(directory/'HANDOFF.json')
    require(handoff['verified'] and handoff['stop'] is None,'Re-measure must finish without a stop')
    require(not any((directory/('authority.sqlite'+suffix)).exists() for suffix in ('-wal','-journal')),'Closed re-measure book')
    artifacts=read(directory/'ADMISSION_ARTIFACTS.json')
    # Admission proposal must still match the pre-call seal, not just itself.
    require(artifacts==load_artifacts('remeasure',for_native=True),'Re-measure admission artifact drift')
    audit=verify(directory,artifacts)
    first=[r for r in audit['records'] if not r['replacement']]
    require(len(first)==24 and all(r['outcome']=='accepted' and r['cost'] is not None and not r['format_reject'] for r in first),
        'Re-measure gate requires 24/24 accepted first reviews, no missing or reject')
    require(len(audit['records'])==24,'Replacements cannot rescue the re-measure gate')
    return {'closed_book_sha256':digest(directory/'authority.sqlite'),
        'running_digest':audit['running_digest'],'records':first,'audit':audit,
        'source_path':str(directory.relative_to(ROOT))}


def authorize(phase,approval):
    require(approval.get('phase')==phase and approval.get('seal_sha256')==digest(WORK/'SEAL.json'),
        'Fresh phase go must bind this exact seal')
    require(approval.get('owner_go') is True and approval.get('claude_check') is True
        and bool(approval.get('owner_evidence')) and bool(approval.get('claude_evidence')),
        'Explicit owner go and Claude check required')
    if phase=='pilot':
        gate=remeasure_gate()
        require(approval.get('remeasure_closed_book_sha256')==gate['closed_book_sha256']
            and approval.get('remeasure_analysis_approved') is True,'Separate reviewed re-measure gate required')


def load_artifacts(phase='pilot',for_native=False):
    require(phase in ('remeasure','pilot'),'Known phase')
    authority=read(WORK/'AUTHORITY_PROPOSAL.json');main=read(WORK/'PLAN.json')
    if phase=='pilot':
        names=('BANK','ANCHOR_INPUTS','PLAN','CANDIDATE_REQUESTS','ANCHOR_REQUESTS')
        a={n+'.json':read(WORK/(n+'.json')) for n in names}
        # Retain the full re-measure ceiling, not merely its settled spend.
        ceiling=read(WORK/'REMEASURE_PLAN.json')['maximum_hold_micro']
        authority['protected_current_micro']+=ceiling
        a['PLAN.json']['prior_retained_capacity_by_provider_micro']={'google':0,'minimax':ceiling,'openrouter':0}
        if for_native:
            gate=remeasure_gate();book=phase_directory('remeasure')/'authority.sqlite'
            with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
                for row in db.execute('SELECT id,logical,semantic,payload_sha256 FROM attempts'):
                    for k,v in zip(FIELDS,row):authority['blocked'][k].append(v)
            authority['blocked']={k:sorted(set(v)) for k,v in authority['blocked'].items()}
            authority['predecessor_summary_hash']=sha({'C2_parent':read(WORK/'PARENT_SUMMARY.json'),
                'remeasure_closed_book_sha256':gate['closed_book_sha256'],'remeasure_running_digest':gate['running_digest'],
                'retained_remeasure_ceiling_micro':ceiling})
    else:
        plan=read(WORK/'REMEASURE_PLAN.json');rr=read(WORK/'REMEASURE_REQUESTS.json')
        answers={}
        for slot in plan['slots']:
            r=rr[slot['id']];h=r['compiled_review']['compact_packet']['parent']['host']
            answers[slot['answer_slot']]={'text':h['answer'],'answer_sha256':r['compiled_review']['host_map'][slot['answer_slot']]['answer_sha256'],
                'candidate_request_id':r['compiled_review']['host_map'][slot['answer_slot']]['candidate_request_id']}
        plan.update(units=1,execution_units=[1],prior_content_blocks=main['prior_content_blocks'],
            prior_transport_unknowns=main['prior_transport_unknowns'],
            prior_retained_capacity_by_provider_micro=main['maximum_hold_by_provider_micro'])
        a={'BANK.json':read(ROOT/'work/bank-v2-pilot-m2-r1/BANK.json'),'ANCHOR_INPUTS.json':answers,
           'PLAN.json':plan,'CANDIDATE_REQUESTS.json':{},'ANCHOR_REQUESTS.json':rr}
    a['AUTHORITY_PROPOSAL.json']=authority
    a['prices']=read(WORK/'FUTURE_PRICE_FORECAST.json');a['profiles']=read(WORK/'CANDIDATE_PROFILES.json')
    a['simulation_only']=not for_native
    # Rate schedule limit, not the historical Nov30 deadline or a launch date.
    a['PLAN.json'].update(finish_before_epoch=1798761600,finish_before_local='2026-12-31 19:00 EST (next published price transition)',
        closeout_margin_seconds=720,protected_current_micro=authority['protected_current_micro'])
    return a
