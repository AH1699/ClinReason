"""Exercise release transactions only on disposable donor and registry copies."""
import json
import shutil
import sqlite3
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from .common import *
from . import releases
from companions.bank_v2_m5 import release_registry as reg


class Releases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.proposal=self.root/'proposal.json';shutil.copyfile(WORK/'RELEASE_PROPOSAL.json',self.proposal);p=read(self.proposal)
        for rel in [p['donor_source_book_path'],p['donor_book_path'],reg.REGISTRY]:
            dst=self.root/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(WORK/'registry-copy.sqlite' if rel==reg.REGISTRY else ROOT/rel,dst)
        shutil.copytree(DONOR/'objects',(self.root/p['donor_book_path']).parent/'objects')
        for rel in p['proof_sources']:
            target=self.root/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,target)
        with reg._ro(WORK/'registry-copy.sqlite') as db:before=reg._verify_db(ROOT,db)
        for receipt in before['receipts'].values():
            path=self.root/receipt['intent_path'];path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/receipt['intent_path'],path)
        (self.root/'review.txt').write_text('Synthetic temporary authority only')

    def apply(self,fault=lambda stage:None):
        with reg.SharedLease(self.root) as lease:
            authorization={'release_application_authorized':True,'paid_calls_authorized':False,'disposition':'release',
               'proposal_sha256':file_hash(self.proposal),'shared_lock_paths':lease.paths,
               'registry_before_sha256':file_hash(self.root/reg.REGISTRY),'review_source_hashes':{'review.txt':file_hash(self.root/'review.txt')}}
            return releases.apply(self.root,self.proposal,authorization,self.root/'receipt.json',lease,fault)

    def test_exact_append_duplicate_and_donor_unchanged(self):
        donor=self.root/read(self.proposal)['donor_book_path'];before=file_hash(donor);old=reg.inspect_registry(self.root)
        receipt=self.apply();self.assertEqual(receipt['amount_micro'],685469313);self.assertEqual(file_hash(donor),before)
        after=reg.inspect_registry(self.root);self.assertEqual(after['total_released_micro']-old['total_released_micro'],685469313)
        for table,rows in old['snapshot'].items():self.assertEqual(rows,[r for r in after['snapshot'][table] if r['claim_id'] in old['claim_amounts']])
        hashed=file_hash(self.root/reg.REGISTRY)
        with self.assertRaises(ValueError):self.apply()
        self.assertEqual(file_hash(self.root/reg.REGISTRY),hashed)

    def test_crash_before_commit_never_retried(self):
        before=file_hash(self.root/reg.REGISTRY)
        def fault(stage):
            if stage=='before_commit':raise OSError('Synthetic crash')
        with self.assertRaises(OSError):self.apply(fault)
        self.assertEqual(file_hash(self.root/reg.REGISTRY),before)
        self.assertEqual(releases.reconcile(self.root,self.proposal)['amount_micro'],0)
        with self.assertRaises(ValueError):self.apply()

    def test_uncertain_commit_reconcile_only(self):
        def fault(stage):
            if stage=='after_commit':raise OSError('Synthetic uncertain commit')
        with self.assertRaises(OSError):self.apply(fault)
        self.assertFalse((self.root/'receipt.json').exists())
        r=releases.reconcile(self.root,self.proposal);self.assertEqual(r['amount_micro'],685469313)
        with self.assertRaises(ValueError):self.apply()

    def test_no_sent_margin_unknown_or_duplicate_units(self):
        p=read(self.proposal)
        bad=deepcopy(p);bad['reservations'].append(bad['reservations'][0]);path=self.root/'bad.json';save(path,bad)
        with self.assertRaises(ValueError):releases.proof(self.root,path)
        bad=deepcopy(p);bad['reservations'][0]['amount_micro']-=1;path=self.root/'margin.json';save(path,bad)
        with self.assertRaises(ValueError):releases.proof(self.root,path)

if __name__=='__main__':unittest.main()
