"""Owner-approved R2/R3; first-attempt P6 remains separate from residual E7."""
from .common import require


def completed_review_slots(records,provider):
    """Ordered by terminal completion, once per slot; pending retries excluded."""
    seen={};completed=[]
    for r in records:
        if r['kind']!='judge' or r['provider']!=provider:continue
        slot=r['slot'];previous=seen.get(slot)
        if r['replacement']:
            require(previous is not None and not previous['replacement'] and previous['outcome']=='rejected'
                and previous['format_reject'] and previous['cost'] is not None,'One replacement after known format rejection')
        else:require(previous is None,'Repeated first attempt')
        seen[slot]=r
        if r['outcome']=='unknown' or r['cost'] is None and r['outcome'] not in ('provider_content_block','transport_unknown'):continue
        if not r['replacement'] and r['format_reject']:continue
        completed.append({**r,'residual_failure':bool(r['replacement'] and r['outcome']=='rejected')})
    return completed


def format_summary(records):
    summary={}
    for provider in ('google','minimax'):
        rows=[r for r in records if r['provider']==provider and r['kind']=='judge']
        completed=completed_review_slots(records,provider);window=completed[-50:]
        groups={}
        for language in ('en','zh-Hans'):
            first=[r for r in rows if r.get('language')==language and not r['replacement']
                and r['cost'] is not None and not r['transport_error']]
            replacements=[r for r in rows if r.get('language')==language and r['replacement']]
            groups[language]={'first_attempt_completed':len(first),
                'first_attempt_format_rejects':sum(bool(r['format_reject']) for r in first),
                'replacement_attempts':len(replacements),
                'replacement_accepted':sum(r['outcome']=='accepted' for r in replacements),
                'replacement_known_cost_micro':sum(r['cost'] or 0 for r in replacements)}
        summary[provider]={'completed_slots':len(completed),'E7_window_slots':len(window),
            'transport_unknowns_excluded_from_P6':sum(r['outcome']=='transport_unknown' for r in rows),
            'provider_content_blocks_excluded_from_P6':sum(r['outcome']=='provider_content_block' for r in rows),
            'E7_residual_failures':sum(r['residual_failure'] for r in window),
            'by_language':groups,'P6_uses_first_attempts':True}
    return summary


def decision(criteria):
    require(set(criteria)=={f'P{i}' for i in range(1,7)} and all(v in ('pass','fail','inconclusive') for v in criteria.values()),'Six explicit criterion outcomes required')
    if all(criteria[f'P{i}']=='pass' for i in range(1,6)):
        if criteria['P6']=='pass':return 'adopt_authoring_rules'
        if criteria['P6']=='fail':return 'adopt_authoring_rules_fix_and_remeasure_output_contract_before_M5'
    return 'Claude_review_under_section_4_3_no_automatic_adoption'
