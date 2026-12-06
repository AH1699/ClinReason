"""Offline-only schema correction for a future distinct review protocol.

Never apply to v1 receipts: its rejected review remains rejected and consumed.
No provider, admission, retry, resume or activation functions are exposed here.
"""
from copy import deepcopy
from . import unified_draft_review_bridge_v1 as v1

VERSION='unified-draft-review-contract-v2-offline'
INSTRUCTION=v1.INSTRUCTION+''' Each example may have at most four distinct exact-substring quotes. Combine adjacent support into a longer single exact quote where needed; do not omit a contradiction merely to fit four quotes. An empty list is permitted for absence. Review the whole packet and return whole_packet_reviewed=true. Use status=unresolved exactly when level=null; otherwise use resolved. Do not add fields. Grade evidence and critique independently; a numeric example grade does not endorse the rubric.'''


def schema(token):
    result=deepcopy(v1.schema(token))
    result['properties']['whole_packet_reviewed']['enum']=[True]
    for item in result['properties']['examples']['properties'].values():
        p=item['properties'];p['quotes'].update(maxItems=4,uniqueItems=True)
        p['quotes']['items'].update(minLength=1)
        p['rationale'].update(minLength=1,maxLength=1200)
    for item in result['properties']['critique']['properties'].values():
        item['properties']['rationale'].update(minLength=1,maxLength=1200)
    return result


def declaration():
    return {'format':VERSION,'offline_only':True,'dispatch_ready':False,'provider_calls':0,'new_hold_micro':0,
        'closed_v1_unchanged':True,'prior_rejected_request_excluded':True,'automatic_successor':False,
        'change':'Communicate existing local evidence/completeness bounds in the future wire schema and instructions; no scoring rule changes.',
        'remaining_gates':['Build distinct fixed seven-unsent protocol with exact old-position proof and same consumed semantic exclusions.',
                           'Verify provider schema compatibility and re-run native admission/usage/no-resend tests offline before any future call.',
                           'Never reinterpret, replay under this parser, repair or resend the closed v1 rejected request.']}
