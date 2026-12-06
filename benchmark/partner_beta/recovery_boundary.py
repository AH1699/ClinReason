"""Read-only prospective recovery evidence, not an admission or send capability."""
from collections import Counter
from decimal import Decimal
from . import saved_assessment_unsent as unsent

CONTINUATION = 'saved-assessment-unsent-continuation-v1'


def inspect(proposal, units, requests, operations, history, original_exchange, continuation_exchange):
    """Use the existing exact exclusions; never remint identities or reuse a hold."""
    continuation = units[CONTINUATION]
    if (continuation['state'] != 'running' or continuation['closure'] is not None
        or continuation['reserve'] != 2660000):
        raise ValueError('Interrupted continuation/hold changed')
    if continuation_exchange or any(r['unit'] == CONTINUATION for r in requests):
        raise ValueError('Continuation has claimed or wire evidence; no unsent recovery inference')
    rows = unsent.select(proposal, units[unsent.UID], requests, operations, history, original_exchange)
    total = sum((Decimal(r['frozen_estimated_request_exposure_usd']) for r in rows), Decimal(0))
    if total != Decimal('2.402239'):
        raise ValueError('Frozen quote changed')
    return {'state':'evidence_only_no_execution_authority', 'exact_unsent_rows':rows,
        'judge_counts':dict(Counter(r['reviewer'] for r in rows)),
        'frozen_estimated_total_usd':str(total), 'original_accepted_slot_excluded':0,
        'preserve_interrupted_units':[unsent.UID,CONTINUATION],
        'existing_fresh_holds_usd':'5.86','remaining_fresh_allowance_usd':'44.14',
        'new_reservation_authorized_by_this_artifact':False,
        'hold_reuse_authorized_by_this_artifact':False,
        'runtime_permit':False,'paid_calls':0,'ledger_mutations':0,
        'required_before_execution':[
            'Explicit prospective recovery scope; never restart either consumed entry.',
            'Supported atomic admission on the actual 468-event parent and exclusive live ownership.',
            'Resolve funding explicitly: retained holds cannot silently fund another unit; no extra reservation is made here.',
            'Recheck all identities and exchange evidence atomically, unchanged payload/settings/order and finite deadline.',
            'One supervised launch with terminal observation and no automatic restart or successor.'],
        'minimal_test_exit':'One focused offline admission/claim test proving exact exclusions, unchanged history and correct reservation; no broad lifecycle loop.'}
