"""Targeted allocation transaction tests in disposable copies; no model calls."""
from pathlib import Path
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from .common import ROOT,M1,read,save,digest,sha
from .release import M2Lease,apply,reconcile,proof

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.proposal=self.root/'proposal.json';self.protocol=self.root/'protocol.json'
        shutil.copyfile(M1/'HOLD_RELEASE_PROPOSAL.json',self.proposal);shutil.copyfile(M1/'HOLD_RELEASE_PROTOCOL.json',self.protocol)
        p=read(self.proposal);t=read(self.protocol)
        for name in p['proof_sources']:
            dest=self.root/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
        self.paths=[str(self.root/'writer.lock'),str(self.root/'aggregate.lock')]
        self.auth={'disposition':'release','unpaid_M2_authorized':True,'paid_go':False,'proposal_sha256':digest(self.proposal),'protocol_sha256':digest(self.protocol),'shared_lock_paths':sorted(self.paths),'source_hashes':{}}
        self.receipt=self.root/'receipt.json';self.intent=self.root/t['exclusive_intent_path'];self.registry=self.root/t['future_allocation_registry_path'];self.book=self.root/p['donor_book_path'];self.bookhash=digest(self.book)
    def run_release(self,fault=lambda stage:None):
        with M2Lease(self.paths) as lease:return apply(self.root,self.proposal,self.protocol,self.auth,self.receipt,lease,fault)
    def crash_at(self,target):
        def fault(stage):
            if stage==target:raise RuntimeError('Injected '+target)
        return fault
    def test_exact_release_conserves_protection_and_donor(self):
        r=self.run_release();self.assertEqual(r['amount_micro'],39244548)
        self.assertEqual(r,reconcile(self.root,self.proposal,self.protocol));self.assertEqual(digest(self.book),self.bookhash)
        self.assertEqual(r['budget_micro']['uncommitted_after_release_if_applied'],95347347)
        self.assertEqual(r['retained']['donor_unproven_full_reserves_micro'],153770)
        with sqlite3.connect(self.registry) as db:
            self.assertEqual(db.execute('SELECT COUNT(*),SUM(amount) FROM reservations').fetchone(),(117,39244548))
            self.assertEqual(db.execute('SELECT SUM(delta) FROM entries').fetchone()[0],0)
    def test_duplicate_application_and_alternative_transfer_are_blocked(self):
        self.run_release();before=digest(self.registry);intent=digest(self.intent)
        with self.assertRaises(ValueError):self.run_release()
        self.auth['disposition']='transfer'
        with self.assertRaises(ValueError):self.run_release()
        self.assertEqual(digest(self.registry),before);self.assertEqual(digest(self.intent),intent)
    def test_sql_uniqueness_on_claim_and_reservation(self):
        self.run_release()
        with sqlite3.connect(self.registry) as db:
            for statement in ('INSERT INTO claims SELECT * FROM claims','INSERT INTO reservations SELECT * FROM reservations','INSERT INTO entries SELECT * FROM entries'):
                with self.assertRaises(sqlite3.IntegrityError):db.execute(statement)
                db.rollback()
        self.assertEqual(reconcile(self.root,self.proposal,self.protocol)['amount_micro'],39244548)
    def test_crash_after_intent_credits_zero_and_blocks_retry(self):
        with self.assertRaises(RuntimeError):self.run_release(self.crash_at('after_intent'))
        self.assertEqual(reconcile(self.root,self.proposal,self.protocol),{'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0})
        with self.assertRaises(ValueError):self.run_release()
    def test_crash_before_commit_rolls_back_allocation_and_blocks_retry(self):
        with self.assertRaises(RuntimeError):self.run_release(self.crash_at('before_commit'))
        self.assertEqual(reconcile(self.root,self.proposal,self.protocol)['amount_micro'],0)
        with self.assertRaises(ValueError):self.run_release()
        self.assertEqual(digest(self.book),self.bookhash)
    def test_uncertain_commit_reconciles_readonly_and_never_credits_twice(self):
        for stage in ('after_commit','before_receipt'):
            with self.subTest(stage=stage):
                # Fresh independent fixture for each commit uncertainty location.
                with tempfile.TemporaryDirectory() as name:
                    root=Path(name)/'copy';shutil.copytree(self.root,root)
                    paths=[str(root/'writer.lock'),str(root/'aggregate.lock')];auth={**self.auth,'shared_lock_paths':sorted(paths)}
                    with M2Lease(paths) as lease,self.assertRaises(RuntimeError):
                        apply(root,root/'proposal.json',root/'protocol.json',auth,root/'receipt.json',lease,self.crash_at(stage))
                    registry=root/read(root/'protocol.json')['future_allocation_registry_path'];before=digest(registry)
                    a=reconcile(root,root/'proposal.json',root/'protocol.json');b=reconcile(root,root/'proposal.json',root/'protocol.json')
                    self.assertEqual(a,b);self.assertEqual(a['amount_micro'],39244548);self.assertEqual(digest(registry),before)
                    self.assertFalse((root/'receipt.json').exists())
                    with M2Lease(paths) as lease,self.assertRaises(ValueError):apply(root,root/'proposal.json',root/'protocol.json',auth,root/'receipt.json',lease)
    def test_existing_legacy_intent_blocks_before_registry_creation(self):
        save(self.intent,{'legacy_transfer_claim':True})
        with self.assertRaises(ValueError):self.run_release()
        self.assertFalse(self.registry.exists())
    def test_process_death_at_intent_transaction_and_commit_boundaries(self):
        code='''from pathlib import Path
import os,sys
from companions.bank_v2_round3_m2.common import read
from companions.bank_v2_round3_m2.release import M2Lease,apply
root=Path(sys.argv[1]);stage=sys.argv[2];auth=read(root/'auth.json')
def crash(where):
    if where==stage:os._exit(79)
with M2Lease(auth['shared_lock_paths']) as lease:
    apply(root,root/'proposal.json',root/'protocol.json',auth,root/'receipt.json',lease,crash)
'''
        for stage in ('after_intent','before_commit','after_commit'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as name:
                root=Path(name)/'copy';shutil.copytree(self.root,root)
                paths=[str(root/'writer.lock'),str(root/'aggregate.lock')]
                auth={**self.auth,'shared_lock_paths':sorted(paths)};save(root/'auth.json',auth)
                result=subprocess.run([sys.executable,'-c',code,str(root),stage],cwd=ROOT,capture_output=True,text=True)
                self.assertEqual(result.returncode,79,result.stderr)
                self.assertFalse((root/'receipt.json').exists())
                if stage=='after_commit':self.assertEqual(reconcile(root,root/'proposal.json',root/'protocol.json')['amount_micro'],39244548)
                elif stage=='after_intent':self.assertEqual(reconcile(root,root/'proposal.json',root/'protocol.json')['amount_micro'],0)
                else:
                    # A hard crash can leave a hot rollback journal. Do not perform
                    # implicit write recovery; reconciliation must fail closed.
                    try:state=reconcile(root,root/'proposal.json',root/'protocol.json')
                    except (ValueError,sqlite3.OperationalError):pass
                    else:self.assertEqual(state['amount_micro'],0)
                with M2Lease(paths) as lease,self.assertRaises(ValueError):
                    apply(root,root/'proposal.json',root/'protocol.json',auth,root/'receipt.json',lease)
                self.assertEqual(digest(root/read(root/'proposal.json')['donor_book_path']),self.bookhash)
    def test_lease_and_immutable_source_required(self):
        lease=M2Lease(self.paths)
        with self.assertRaises(ValueError):apply(self.root,self.proposal,self.protocol,self.auth,self.receipt,lease)
        with M2Lease(self.paths),self.assertRaises(BlockingIOError):
            with M2Lease(self.paths):pass
        with self.book.open('ab') as f:f.write(b'tamper')
        with self.assertRaises(ValueError):self.run_release()
        self.assertFalse(self.intent.exists())

if __name__=='__main__':unittest.main()
