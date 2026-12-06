"""One full offline operator rehearsal or fail-closed production entrypoint."""
import argparse
from contextlib import ExitStack
from datetime import datetime,timezone
import http.client
import json
from pathlib import Path
import shutil
import socket
import sqlite3
import tempfile
from unittest.mock import patch
from urllib.parse import unquote,urlparse

from benchmark.partner_beta import atomic_operator_v1 as o
from scripts.atomic_admission_v1 import CachedFixtureEvidence,verify as previous_verify

SOURCES = ('benchmark/partner_beta/atomic_operator_v1.py','tests/test_atomic_operator_v1.py',
           'scripts/atomic_operator_v1.py')
RECEIPTS = ('data/audit/atomic_admission_v1_verified.json',
            'data/audit/backlog_provenance_addendum_v1_verified.json',
            'data/audit/post_beta_existing_families_review_v1_verified.json')


def preservation():
    result=previous_verify()
    bindings={}
    for rel in RECEIPTS:
        value=o.p.shared.runner.read(o.p.ROOT/rel)
        bindings[rel]=o.p.shared.runner.digest(o.p.ROOT/rel)
        for path,want in value['artifact_sha256'].items():
            o.require(o.p.shared.runner.digest(o.p.ROOT/path)==want,'Preserved artifact changed: '+path)
            bindings[path]=want
    return {'prior':result,'additional_bindings':bindings}


def rehearse():
    before=preservation();reader=CachedFixtureEvidence()
    sources={p:o.p.shared.runner.digest(o.p.ROOT/p) for p in SOURCES}
    cfg=o.p.shared.runner.read(o.p.ROOT/o.shared.EXAMPLE)
    cfg.update(unit_cap_usd='8.000000',unit_max_calls=272,intent_max_calls=272)
    instant=datetime(2026,11,7,3,30,tzinfo=timezone.utc)  # Fixture clock only.
    output=Path(tempfile.mkdtemp(prefix='clinreason-atomic-operator-final-')).resolve()
    phases=[]; connect=sqlite3.connect
    def safe_connect(database,*args,**kwargs):
        raw=str(database);path=Path(unquote(urlparse(raw).path) if raw.startswith('file:') else raw).resolve()
        o.require(path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not path.is_relative_to(o.p.ROOT),
                  'Only temporary SQLite in fixture rehearsal')
        return connect(database,*args,**kwargs)
    with ExitStack() as stack:
        for obj,name in ((socket,'socket'),(http.client,'HTTPSConnection')):
            stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No network')))
        stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
        stack.enter_context(patch.object(sqlite3,'connect',side_effect=safe_connect))
        resolver,rt=stack.enter_context(o.fixture_enrollment(reader,lambda:instant,cfg))
        # Substitute only the resolved FICTIONAL binding; exercise the public
        # default facade and its common atomic/controller route, not a demo fork.
        with patch.object(o.ProductionResolver,'resolve',return_value=rt):
            report=o.run_authorized(rt.digest,'full34-operator-final',
                fault=lambda phase,db:phases.append({'phase':phase,'transaction':bool(db and db.in_transaction)}))
        o.require(report['terminal_reason']=='complete_intent' and report['states']=={'accepted':272},'Full rehearsal incomplete')
        card=report['scorecards'][0]['fixture_scorecard']
        o.require(card['headline']['point_cells']==68 and len(card['case_cells'])==68,'Incomplete stage/cell scoring')
        # Saved copies for inspection, never enrolled/writable recovery stores.
        shutil.copyfile(rt.store.path,output/'admission.sqlite')
        shutil.copyfile(rt.path,output/'execution.sqlite')
        o.p.shared.runner.write(output/'manifest.json',rt.manifest)
        o.p.shared.runner.write(output/'report.json',report)
        o.p.shared.runner.write(output/'evidence-binding.json',rt.binding)
    after=preservation();o.require(before==after,'Historical evidence changed')
    o.require(sources=={p:o.p.shared.runner.digest(o.p.ROOT/p) for p in SOURCES},'Implementation changed mid-rehearsal')
    artifacts={path.name:o.p.shared.runner.digest(path) for path in sorted(output.iterdir())}
    summary={**o.shared.compact(report),'artifact_directory':str(output), 'artifact_sha256':artifacts,
        'source_sha256':sources,'source_and_historical_preservation_equal':True,
        'historical_preservation_sha256':o.sha(after),'real_ledger_sha256':after['prior']['historical_preservation']['preserved_run_trees'],
        'phase_trace':phases,'families':34,'languages':['en','zh-Hans'],'candidate_stages':136,'judge_stages':136,
        'production_live_tested':False,'external_uncooperative_writers_controlled':False,'power_loss_tested':False}
    o.p.shared.runner.write(output/'summary.json',summary)
    return summary


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('command',choices=('rehearse','run'))
    ap.add_argument('--intent-digest');ap.add_argument('--unit');args=ap.parse_args()
    result=rehearse() if args.command=='rehearse' else o.run_authorized(args.intent_digest,args.unit)
    print(json.dumps(result,indent=2,ensure_ascii=False,sort_keys=True))


if __name__=='__main__':main()
