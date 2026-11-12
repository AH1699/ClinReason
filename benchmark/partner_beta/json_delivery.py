"""Prospective Google review formatting only; not installed in any sender.

Uses the documented Interactions Api-Revision 2026-05-20 shape. JSON schema
constrains structure, never clinical truth or quotation validity. Existing
decoders/evidence checks remain mandatory. No response repair or run identity.
"""
from copy import deepcopy

from . import anchored_components_v1 as evidence
from .submission_preview import decode

REFERENCE='https://aistudio.google.com/docs/structured-output'


def _object(properties):
    return {'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}


def google_review_format(blank):
    """Build a structural schema from an existing blank model-review template."""
    evidence.require(type(blank) is dict and type(blank.get('annotations')) is list,'Blank review template required')
    features=[r.get('feature') for r in blank['annotations'] if type(r) is dict]
    evidence.require(features and len(features)==len(blank['annotations']) and
        all(type(f) is str and f for f in features) and len(set(features))==len(features),
        'Exact distinct feature inventory required')
    expected=evidence.review_template({'definition':{'features':features}},blank.get('reviewer_id'),'model')
    evidence.require(blank==expected,'Only an unchanged blank model-review template; never repair a response')
    span=_object({'start':{'type':'integer','minimum':0},'end':{'type':'integer','minimum':1},
                  'quote':{'type':'string'},'stance':{'type':'string','enum':sorted(evidence.SPAN_STANCES)}})
    annotation=_object({'feature':{'type':'string','enum':features},
        'state':{'type':'string','enum':sorted(evidence.STATES)},
        'possible_states':{'type':'array','items':{'type':'string','enum':['conflicting','not_observed','opposed','supported']},'maxItems':4},
        'evidence':{'type':'array','items':span},'rationale':{'type':'string'}})
    schema=_object({'reviewer_id':{'type':'string','enum':[blank['reviewer_id']]},
        'reviewer_kind':{'type':'string','enum':['model']},'whole_answer_reviewed':{'type':'boolean'},
        'context_and_equivalents_checked':{'type':'boolean'},'applicability':{'type':'string','enum':['applicable','unclear']},
        'boundary_concern':{'type':['string','null']},
        'annotations':{'type':'array','items':annotation,'minItems':len(features),'maxItems':len(features)}})
    return {'type':'text','mime_type':'application/json','schema':schema}


def prospective_google_review(payload,*,api_revision):
    """Return an in-memory format-only variant; no grant, identity, file or I/O."""
    evidence.require(api_revision=='2026-05-20','Only the documented Interactions revision')
    evidence.exact(payload,('model','system_instruction','input','store','stream','generation_config'),'Google review payload')
    evidence.require(payload['model']=='gemini-3.8-flash' and payload['store'] is False and
                     payload['stream'] is False and type(payload['input']) is str,'Unsupported review transport')
    body=decode(payload['input'].encode('utf-8'));blank=body['review_template']
    evidence.require(blank['reviewer_id']==payload['model'],'Review/model identity differs')
    result=deepcopy(payload);result['response_format']=google_review_format(blank)
    return result
