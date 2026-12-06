"""R1 contract choice uses delivery/format only; R2 grades are descriptive."""
import base64
from collections import Counter
import json
import re
from .common import WORK,read,require,sha,digest
from .requests import wire


def classify_failure(row,taxonomy):
    if not row['format_reject'] or not row.get('validation_error'):return 'new_failure'
    error=row['validation_error'];kind=taxonomy['exact_errors'].get(error)
    if error.startswith('Exact positional ') and kind:
        shape=row.get('positional_shape',{})
        if not shape.get('list_rows_with_width_error'):return 'new_failure'
    if kind:return kind
    if re.fullmatch(taxonomy['syntax_regex'],error):return taxonomy['syntax_category']
    return 'new_failure'


def choose(records,planned_slots,taxonomy):
    """Do not accept grades or agreement counts as input to the decision."""
    first=[r for r in records if not r['replacement']]
    complete=len(first)==24 and {r['slot'] for r in first}==set(planned_slots)
    rejected=[r for r in first if r['outcome']=='rejected']
    uncertain=[r for r in records if r['outcome'] in ('unknown','provider_content_block','transport_unknown')]
    failures=[{k:r.get(k) for k in ('slot','request_id','replacement','validation_error')}|{'category':classify_failure(r,taxonomy)}
              for r in records if r['outcome']=='rejected']
    new=[r for r in failures if r['category']=='new_failure']
    reasons=[]
    if not complete:reasons.append('fewer_than_24_completed_first_attempts')
    if len(rejected)>1:reasons.append('more_than_one_first_attempt_reject')
    if uncertain:reasons.append('unknown_or_terminal_event')
    if new:reasons.append('new_failure_type')
    # Other unexpected outcomes cannot qualify as successful first attempts.
    if any(r['outcome'] not in ('accepted','rejected') for r in first) and not uncertain:reasons.append('unclassified_first_outcome')
    return {'version':'round2-contract-selection-r1','selected_variant':'original' if reasons else 'positional',
        'planned_first_attempts':24,'completed_first_attempts':len(first),'first_rejects':len(rejected),
        'unknown_or_terminal_attempts':len(uncertain),'new_failure_count':len(new),'reasons':reasons,
        'failure_inventory':failures,'grade_agreement_used':False,
        'pilot_action':'Proceed with the selected sealed variant after Claude check and a separate owner go; existing safety stops remain in force.',
        'failed_contract_action':'M5 output-contract work; no new paid repair loop now.'}


def agreement(controls,accepted,records):
    require(len(controls)==11,'Exactly 11 preselected accepted-first controls')
    rows=[]
    for c in controls:
        selected=accepted.get(c['slot']);new=selected['review']['level'] if selected else None
        attempt=next((r for r in records if selected and r.get('request_id')==selected['request_id']),None)
        first=next((r for r in records if r['slot']==c['slot'] and not r['replacement']),None)
        numeric=type(new) is int and 0<=new<=4
        rows.append({'slot':c['slot'],'language':c['language'],'lane':c['lane'],
            'source_request_id':c['source_request_id'],'original_accepted_level':c['original_accepted_level'],
            'selected_request_id':selected['request_id'] if selected else None,'remeasure_level':new,
            'selected_from_replacement':bool(attempt and attempt['replacement']),
            'first_attempt_outcome':first['outcome'] if first else 'missing',
            'status':'numeric' if numeric else 'reviewed_null' if selected else 'missing',
            'exact_level_agreement':new==c['original_accepted_level'] if numeric else None,
            'absolute_level_difference':abs(new-c['original_accepted_level']) if numeric else None})
    comparable=[r for r in rows if r['status']=='numeric'];changed=sum(r['absolute_level_difference']>=1 for r in comparable)
    def counts(subset):
        numeric=[r for r in subset if r['status']=='numeric']
        return {'planned':len(subset),'comparable':len(numeric),'exact':sum(r['exact_level_agreement'] for r in numeric),
            'different_by_at_least_one_level':sum(r['absolute_level_difference']>=1 for r in numeric),
            'missing':sum(r['status']=='missing' for r in subset),'reviewed_null':sum(r['status']=='reviewed_null' for r in subset)}
    first_available=[r for r in rows if not r['selected_from_replacement'] and r['status']=='numeric']
    return {'version':'descriptive-control-agreement-r1',**counts(rows),'rows':rows,
        'by_language':{lang:counts([r for r in rows if r['language']==lang]) for lang in ('en','zh-Hans')},
        'accepted_first_attempt_comparison':{'planned':11,'available':len(first_available),'exact':sum(r['exact_level_agreement'] for r in first_available)},
        'claude_flag_before_pilot_go':changed>=3,'flag_threshold':'At least 3 of 11 differ by >=1 level.',
        'descriptive_only':True,'changes_contract_selection':False,'historical_results_changed':False,
        'pilot_results_imported_or_pooled':False}


def analyze_closed(directory,audit):
    """Read only independently verified captures; never extract rejected levels."""
    details=[]
    # Verifier records carry the actual attempt identity, including replacements.
    for row in audit['records']:
        r=dict(row);r['validation_error']=None
        if r['outcome']=='rejected':
            cap=read(directory/'attempts'/r['request_id']/'CAPTURE.json')
            r['validation_error']=cap['result']['saved'].get('evaluation',{}).get('validation_error')
            if (r['validation_error'] or '').startswith('Exact positional '):
                saved=cap['result']['saved'];data=json.loads(base64.b64decode(saved['raw_base64']))
                try:
                    value=wire.strict_json(wire.usage.original_wire._text('minimax',data).encode(),wire.LIMIT)
                    index,width=(1,7) if 'observations' in r['validation_error'] else (2,4)
                    rows=value[index] if type(value) is list and len(value)==5 else None
                    r['positional_shape']={'list_rows_with_width_error':type(rows) is list and all(type(x) is list for x in rows) and any(len(x)!=width for x in rows)}
                except (ValueError,TypeError,KeyError):r['positional_shape']={'list_rows_with_width_error':False}
        details.append(r)
    plan=read(WORK/'REMEASURE_PLAN.json');taxonomy=read(WORK/'FAILURE_TAXONOMY.json')
    selected=choose(details,[s['id'] for s in plan['slots']],taxonomy)
    selected.update(closed_book_sha256=audit['book_sha256'],failure_taxonomy_sha256=digest(WORK/'FAILURE_TAXONOMY.json'))
    controls=agreement(read(WORK/'CONTROL_BASELINES.json')['controls'],audit['accepted'],details)
    report={'selection':selected,'control_agreement':controls,'closed_book_sha256':audit['book_sha256'],
        'remeasure_stop':audit['stop'],'paid_calls_by_reporter':0}
    return {**report,'analysis_sha256':sha(report)}
