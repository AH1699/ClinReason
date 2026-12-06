"""Two sealed variants, one selected pilot, and fresh approval per phase."""
import sqlite3
from .common import ROOT,WORK,FIELDS,read,digest,sha,require
from .selection import analyze_closed


def phase_directory(phase):
    require(phase in ('remeasure','pilot'),'Known phase')
    return WORK/'execution'/phase


def remeasure_gate(directory=None):
    """Verify a closed book and SELECT a contract, including stopped re-measures."""
    from .verify import verify
    directory=directory or phase_directory('remeasure')
    handoff=read(directory/'HANDOFF.json')
    require(handoff['verified'],'Independently verified re-measure required, including a stopped run')
    require(not any((directory/('authority.sqlite'+s)).exists() for s in ('-wal','-journal')),'Closed re-measure book')
    artifacts=read(directory/'ADMISSION_ARTIFACTS.json')
    require(artifacts==load_artifacts('remeasure',for_native=True),'Re-measure admission artifact drift')
    audit=verify(directory,artifacts);report=analyze_closed(directory,audit)
    return {'closed_book_sha256':digest(directory/'authority.sqlite'),'running_digest':audit['running_digest'],
        'records':audit['records'],'audit':audit,'source_path':str(directory.relative_to(ROOT)),**report}


def authorize(phase,approval):
    require(approval.get('phase')==phase and approval.get('seal_sha256')==digest(WORK/'SEAL.json'),'Fresh phase go must bind this exact revision seal')
    require(approval.get('owner_go') is True and approval.get('claude_check') is True
        and approval.get('owner_evidence') and approval.get('claude_evidence'),'Explicit owner go and Claude check required')
    if phase=='pilot':
        gate=remeasure_gate()
        require(approval.get('remeasure_closed_book_sha256')==gate['closed_book_sha256']
            and approval.get('remeasure_analysis_approved') is True,'Review the closed re-measure before either pilot variant')
        require(approval.get('selected_variant')==gate['selection']['selected_variant']
            and approval.get('remeasure_analysis_sha256')==gate['analysis_sha256'],'Go must bind selected variant and descriptive R2 analysis')


def load_artifacts(phase='pilot',for_native=False,variant=None):
    require(phase in ('remeasure','pilot'),'Known phase')
    authority=read(WORK/'AUTHORITY_PROPOSAL.json');main=read(WORK/'variants/positional/PLAN.json')
    if phase=='pilot':
        gate=remeasure_gate() if for_native else None
        selected=gate['selection']['selected_variant'] if gate else variant or 'positional'
        require(selected in ('positional','original'),'Sealed variant only')
        require(not for_native or variant is None or variant==selected,'Cannot override the selected contract')
        a={n+'.json':read(WORK/(n+'.json')) for n in ('BANK','ANCHOR_INPUTS','CANDIDATE_REQUESTS')}
        a.update({n+'.json':read(WORK/'variants'/selected/(n+'.json')) for n in ('PLAN','ANCHOR_REQUESTS')})
        ceiling=read(WORK/'REMEASURE_PLAN.json')['maximum_hold_micro']
        authority['protected_current_micro']+=ceiling
        a['PLAN.json']['prior_retained_capacity_by_provider_micro']={'google':0,'minimax':ceiling,'openrouter':0}
        if gate:
            book=phase_directory('remeasure')/'authority.sqlite'
            with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
                for row in db.execute('SELECT id,logical,semantic,payload_sha256 FROM attempts'):
                    for key,value in zip(FIELDS,row):authority['blocked'][key].append(value)
            authority['blocked']={k:sorted(set(v)) for k,v in authority['blocked'].items()}
            authority['predecessor_summary_hash']=sha({'C2_parent':read(WORK/'PARENT_SUMMARY.json'),
                'remeasure_closed_book_sha256':gate['closed_book_sha256'],'remeasure_running_digest':gate['running_digest'],
                'retained_remeasure_ceiling_micro':ceiling,'selected_variant':selected,'analysis_sha256':gate['analysis_sha256']})
            a['PLAN.json']['prior_content_blocks']=gate['audit']['cumulative_provider_content_blocks']
            a['PLAN.json']['prior_transport_unknowns']=gate['audit']['cumulative_transport_unknowns']
            a['PLAN.json']['prior_transport_error_tail']={p:[r['transport_error'] for r in gate['records'] if r['provider']==p][-3:]
                for p in ('google','minimax','openrouter')}
    else:
        plan=read(WORK/'REMEASURE_PLAN.json');rr=read(WORK/'REMEASURE_REQUESTS.json');answers={}
        for slot in plan['slots']:
            r=rr[slot['id']];host=r['compiled_review']['compact_packet']['parent']['host']
            answers[slot['answer_slot']]={'text':host['answer'],**r['compiled_review']['host_map'][slot['answer_slot']]}
        plan.update(units=1,execution_units=[1],prior_content_blocks=main['prior_content_blocks'],
            prior_transport_unknowns=main['prior_transport_unknowns'],prior_retained_capacity_by_provider_micro=main['maximum_hold_by_provider_micro'])
        a={'BANK.json':read(ROOT/'work/bank-v2-pilot-m2-r1/BANK.json'),'ANCHOR_INPUTS.json':answers,
            'PLAN.json':plan,'CANDIDATE_REQUESTS.json':{},'ANCHOR_REQUESTS.json':rr}
    a['AUTHORITY_PROPOSAL.json']=authority
    a['prices']=read(WORK/'FUTURE_PRICE_FORECAST.json');a['profiles']=read(WORK/'CANDIDATE_PROFILES.json');a['simulation_only']=not for_native
    a['PLAN.json'].update(finish_before_epoch=1798761600,finish_before_local='2026-12-31 19:00 EST (next published price transition)',
        closeout_margin_seconds=720,protected_current_micro=authority['protected_current_micro'])
    return a
