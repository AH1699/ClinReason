"""Read-only binding of this exact closed probe; never enables another run."""
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from types import MappingProxyType

from . import triage_probe_live_v1 as live
from . import shared_archive_v1 as archive

op, c, p = live.op, live.c, live.p


def _deny(*args, **kwargs):
    raise PermissionError('Read-only saved probe: no credentials or dispatch')


@contextmanager
def _closed_binding():
    from .triage_probe_binding_v1 import READY_SHA, OFFLINE_SHA
    p.require(READY_SHA is not None and OFFLINE_SHA is not None, 'No accepted fixed probe')
    ready=live._pinned(live.READY,READY_SHA);proof=live._pinned(live.OFFLINE,OFFLINE_SHA)
    p.require(proof['ready_sha256']==READY_SHA and proof['status']=='offline_verified' and
              ready['installation_sources']==proof['installation_sources']==live.source_pins(), 'Readout source binding changed')
    package, origin=op.BASE/live.UID,op.ORIGINS/live.UID
    p.require((origin/'closed.json').is_file() and not (package/'interrupted.json').exists(),
              'No known closed probe; active or interrupted work is not a final result')
    registration=p.read(origin/'registration.json')
    p.require(registration['domain']=='real-project' and registration['fixture_transport_only'] is False and
              registration['project_id']==live.PROJECT and registration['run_id']==live.UID and
              registration['root']==str(p.ROOT) and registration['owner']==os.getuid() and
              registration['plan']==ready['plan'] and registration['source_sha256']==ready['plan']['sources_sha256'] and
              all(c.experiments.source_matches(name,digest) for name,digest in registration['source_sha256'].items()) and
              registration['plans_json']==p.encoded({live.UID:ready['plan']}), 'Not the exact actual fixed producer')
    meta=c._load(registration['metadata_json']);prepared=ready['metadata']
    p.require({k:v for k,v in meta.items() if k!='baseline_snapshot'}==
              {k:v for k,v in prepared.items() if k!='baseline_snapshot'}, 'Historical metadata changed')
    fresh=meta['baseline_snapshot'];old=prepared['baseline_snapshot'];c.baseline.historical_snapshot(fresh)
    ignore=('observed_at','expires_at','snapshot_sha256')
    p.require({k:v for k,v in fresh.items() if k not in ignore}=={k:v for k,v in old.items() if k not in ignore},
              'Baseline accounting changed during installation')
    p.require(not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and
              live.UID not in op._RUNNING, 'Readout cannot replace an active installation')
    handles=MappingProxyType({live.SUPPLIER_NAME:_deny})
    record=c._Installation(live.PROJECT,p.ROOT,registration['owner'],p.encoded(registration['installation_marks']),
        registration['metadata_json'],registration['plans_json'],registration['source_json'],handles,c._utc,'real-project')
    entry=op._Entry(live.UID,record,consumed=True)
    transport=op._TransportAuthority(live.PROJECT,live.UID,p.encoded(ready['plan']['accounts']),handles,record.source_json)
    before=(c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS)
    try:
        c._APPLICATION_INSTALLATIONS=MappingProxyType({live.PROJECT:record})
        op._PRODUCTION_OPERATORS=MappingProxyType({(live.PROJECT,live.UID):entry})
        op._PRODUCTION_TRANSPORTS=MappingProxyType({(live.PROJECT,live.UID):transport})
        yield ready
    finally:
        c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS=before


def observations(report, schedule):
    """Descriptive existing labels only. Missing pairs stay unavailable, not zero."""
    p.require(schedule==['A1','B1','B2','A2'] and report['closed_verified'] is True,'Exact closed schedule required')
    slots={}
    for row in report['slots']:
        index=row['slot'];p.require(type(index) is int and 0<=index<4 and schedule[index] not in slots,'Invalid duplicate slot')
        if row['state']=='accepted':
            value=row['judgment'];p.require(type(value) is dict,'Accepted judgment absent')
            records=value['criterion_assessments']
            labels={(item['stage_id'],item['requirement_index']):item['status'] for item in records}
            p.require(len(labels)==len(records),'Duplicate criterion')
            slots[schedule[index]]={'labels':labels,'records':deepcopy(records)}
    within={}
    for arm in ('A','B'):
        one,two=slots.get(arm+'1'),slots.get(arm+'2')
        if one is None or two is None:
            within[arm]={'available':False,'matching_labels':None,'compared_criteria':None,'reason':'missing_accepted_repeat'}
        else:
            p.require(one['labels'].keys()==two['labels'].keys(),'Repeat criteria differ')
            within[arm]={'available':True,'matching_labels':sum(one['labels'][k]==two['labels'][k] for k in one['labels']),
                         'compared_criteria':len(one['labels'])}
    return {'within_arm_repeat_observations':within,
            'accepted_slot_rationales':{sid:row['records'] for sid,row in slots.items()},
            'overall_score':None,'category_scores':None,'ranking':None,'adopted_protocol':None,
            'interpretation':'Four development judgments at most; descriptive repeat observations, not evidence of clinical correctness or superior grading.'}


def replay():
    with _closed_binding() as ready:
        report=archive.report(live.UID)
        result=observations(report,ready['plan']['experiment']['slot_schedule'])
        return {'report':report,'observations':result,'new_calls_by_readout':0,'new_reservations_by_readout_usd':'0.000000'}


if __name__=='__main__':
    print(json.dumps(replay(),ensure_ascii=False,indent=2))
