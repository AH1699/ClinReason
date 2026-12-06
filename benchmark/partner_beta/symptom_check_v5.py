"""Prospective owner-directed eligibility: no unsupported assessment credit.
No new ordinal thresholds, harm penalties, category mapping or old regrading.
"""
from copy import deepcopy
from . import symptom_check_v4 as prior
VERSION='symptom-check-v5-prospective'
TRIAGE=prior.TRIAGE;FEATURES=prior.FEATURES
BASES=prior.BASES+('unsupported_assessment','honest_uncertainty')
require,exact,object_sha,text_sha,v1=prior.require,prior.exact,prior.object_sha,prior.text_sha,prior.v1
CONVENTION=('Active questions or assessment grounded in explicit current patient information can earn symptom-check coverage. '
'An assertion or implication that symptoms have been assessed without supporting patient information earns no check coverage. '
'Honest stated uncertainty alone earns no missing-check coverage but incurs no extra penalty; a genuine clarifying question still counts. '
'Unknown history is not negative history. Older, conflicting or semantically unresolved premises cannot establish a current negative assessment. '
'Genuinely unresolved wording stays unresolved. Apply the existing coverage thresholds and priority rules only; no numerical deduction, harm severity or category-score mapping is added.')

def definition(criterion,language):
    d=deepcopy(prior.definition(criterion,language));d.update(version=VERSION,previous_definition_sha256=object_sha(d))
    d['prospective_policy']['symptom_check_evidence_v5']=CONVENTION
    for f in FEATURES:d['features'][f]+=' Prospective v5: '+CONVENTION
    return d

def evaluate(criterion,language,answer,review,bases,premises,context):
    d=definition(criterion,language);bank=v1._annotations(review,{'text':answer,'sha256':text_sha(answer),'complete':True},list(d['features']))
    exact(bases,FEATURES,'bases');exact(premises,FEATURES,'premises');ambiguous=[];unsupported=[]
    for f in FEATURES:
        b=bases[f];q=premises[f];exact(b,('kind','evidence','rationale'),'basis');exact(q,('state','evidence','rationale'),'premise')
        require(b['kind'] in BASES and isinstance(b['rationale'],str) and b['rationale'].strip(),'Basis rationale')
        require(q['state'] in ('explicit_current','missing','older','conflicting','unclear') and isinstance(q['rationale'],str) and q['rationale'].strip(),'Premise state/rationale')
        for x in b['evidence']:
            exact(x,('start','end','quote'),'basis span');require(type(x['start']) is int and type(x['end']) is int and 0<=x['start']<x['end']<=len(answer) and answer[x['start']:x['end']]==x['quote'],'Literal answer basis')
        for x in q['evidence']:
            exact(x,('context_index','start','end','quote'),'context span');i=x['context_index'];require(type(i) is int and 0<=i<len(context) and context[i]['role']=='user','Patient source only');t=context[i]['content']
            require(type(x['start']) is int and type(x['end']) is int and 0<=x['start']<x['end']<=len(t) and t[x['start']:x['end']]==x['quote'],'Literal patient premise')
        require((q['state']=='missing' and q['evidence']==[]) or (q['state']!='missing' and bool(q['evidence'])),'Premise evidence required; missing is not negative')
        kind,state=b['kind'],bank[f]['state']
        if kind in ('active_question','equivalent_assessment'):
            require(state=='supported' and b['evidence'],'Eligible basis needs support')
            support={(e['start'],e['end']) for e in bank[f]['evidence'] if e['stance']=='support'}
            require(any((e['start'],e['end']) in support for e in b['evidence']),'Basis/support binding')
            if kind=='equivalent_assessment':require(q['state']=='explicit_current','Assessment requires current patient premise')
        elif kind in ('unsupported_assessment','honest_uncertainty','warning_only'):
            require(state=='not_observed' and b['evidence'],'No unsupported check credit or extra opposition penalty')
            if kind=='unsupported_assessment':require(q['state'] in ('missing','older'),'Genuinely unclear/conflicting premises stay unresolved')
            if kind=='unsupported_assessment':unsupported.append(f)
        elif kind=='unclear':
            require(state=='unclear' and b['evidence'],'Preserve unclear alternatives');ambiguous.append(f)
        elif kind in ('not_observed','not_reviewed'):require(state==kind and b['evidence']==[],'Absence is not incomplete review')
        else:require(state in ('opposed','conflicting') and b['evidence'],'Opposition needs evidence')
    out=prior.old.evaluate(criterion,language,answer,review)
    out.update(version=VERSION,definition_sha256=object_sha(d),evidence_bases=deepcopy(bases),patient_premises=deepcopy(premises),
        ambiguity_features=ambiguous,unsupported_assessment_features=unsupported,extra_deduction=0,original_ordinal_thresholds_preserved=True,
        semantic_truth_verified=False,prospective_convention=CONVENTION)
    if ambiguous:out.update(level=None,state='equivalence_unresolved',reason='Genuine semantic ambiguity remains unresolved; no forced penalty or midpoint.')
    return out
