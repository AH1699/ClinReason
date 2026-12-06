"""Saved-only structural diagnostics. Never extract or repair proposed grades."""
import base64
from collections import Counter
import json
from .common import ROOT, WORK, read, digest, save, require
from .requests import wire

REPORT = ROOT/'work/bank-v2-pilot-m3-c2/m3-handoff/M3_COMBINED_READOUT.json'


def analyze():
    report=read(REPORT);rows=[];eligible=[]
    slots={r['id']:r for r in report['slot_inventory']}
    for detail in report['attempt_details']:
        if detail['kind']!='judge' or detail['provider']!='minimax':continue
        if not detail['replacement_of'] and detail['http_status']==200 and detail['complete_http_response'] and detail['cost_micro'] is not None:
            eligible.append(detail)
        if not detail['format_reject']:continue
        binding=report['attempt_bindings'][detail['request_id']]
        for kind in ('request','capture'):
            require(digest(ROOT/binding[kind+'_path'])==binding[kind+'_sha256'],'Historical binding drift')
        req=read(ROOT/binding['request_path']);cap=read(ROOT/binding['capture_path'])
        text=wire.usage.original_wire._text('minimax',json.loads(base64.b64decode(cap['result']['saved']['raw_base64'])))
        duplicates=[]
        def pairs(items):
            duplicates.extend(k for k,n in Counter(k for k,v in items).items() if n>1)
            return dict(items)  # Structural diagnostics only; never inspect level/state values.
        bad=[];syntax=None
        try:
            value=json.loads(text,object_pairs_hook=pairs)
            for group,fields in [('observations',{'id','state','support','opposition','rationale','conflict_scope','conflict_incompatibility'}),
                                 ('critical',{'id','state','evidence','rationale'})]:
                for row in value.get(group,[]):
                    if set(row)!=fields:bad.append({'inventory':group,'id':row.get('id'),
                        'missing_keys':sorted(fields-set(row)),'extra_keys':sorted(set(row)-fields)})
        except json.JSONDecodeError as exc:syntax={'message':exc.msg,'line':exc.lineno,'column':exc.colno}
        s=slots[detail['slot']]
        rows.append({'request_id':detail['request_id'],'slot':detail['slot'],'scope':detail['scope'],
            'family':s['family'],'language':s['language'],'lane':s['lane'],
            'replacement_of':detail['replacement_of'],'error':cap['result']['saved']['evaluation']['validation_error'],
            'duplicate_keys':duplicates,'field_defects':bad,'additional_json_syntax_error':syntax,
            'complete_known_charge':True,'cost_micro':detail['cost_micro'],'binding':binding})
    first=[r for r in rows if not r['replacement_of']];replacements=[r for r in rows if r['replacement_of']]
    require(len(first)==13 and len(replacements)==2 and len(eligible)==119,'Exact round-1 MiniMax inventory')
    # Regression panel: all 13 failed first inputs + score-blind accepted controls.
    selected=[d for d in eligible if d['format_reject']]
    for language,n in [('en',8),('zh-Hans',3)]:
        controls=sorted((d for d in eligible if not d['format_reject'] and slots[d['slot']]['language']==language),key=lambda d:d['request_id'])
        selected.extend(controls[:n])
    selected=sorted(selected,key=lambda d:d['request_id'])
    require(Counter(slots[d['slot']]['language'] for d in selected)=={'en':12,'zh-Hans':12},'Balanced fixed panel')
    return {'version':'round2-minimax-structural-analysis-v1','source':str(REPORT.relative_to(ROOT)),
        'source_sha256':digest(REPORT),'first_attempt_denominator':119,'first_rejects':13,
        'first_rejects_by_error':dict(Counter(r['error'] for r in first)),
        'by_language':{lang:{'first_completed':sum(slots[d['slot']]['language']==lang for d in eligible),
            'first_rejected':sum(r['language']==lang for r in first)} for lang in ('en','zh-Hans')},
        'by_lane':dict(Counter(r['lane'] for r in first)),
        'replacement_attempts':13,'replacement_accepted':11,'replacement_rejected':2,
        'physical_rejects':15,'physical_attempts':132,'rows':rows,
        'remeasure_selection':[{'source_request_id':d['request_id'],'slot':d['slot'],
            'language':slots[d['slot']]['language'],'lane':slots[d['slot']]['lane'],
            'stratum':'first_reject' if d['format_reject'] else 'hash_selected_accepted_control',
            'binding':report['attempt_bindings'][d['request_id']]} for d in selected],
        'selection_rule':'All 13 known-charge first rejects; eight EN and three ZH accepted first requests with lowest SHA256 request IDs. No score selection, no UNKNOWN or replacement inputs.',
        'diagnostic_only':True,'grades_extracted_or_repaired':False,'paid_calls':0}


def main():
    a=analyze();save(WORK/'MINIMAX_REJECT_ANALYSIS.json',a)
    print(json.dumps({k:a[k] for k in ('first_attempt_denominator','first_rejects','first_rejects_by_error','by_language','physical_rejects','paid_calls')}))

if __name__=='__main__':main()
