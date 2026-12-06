"""Targeted release safety tests: disposable copies only, never live application."""
from pathlib import Path
import copy
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from .release_registry import (REGISTRY,NAMESPACE,LOCKS,SharedLease,apply_release,
    reconcile_release,inspect_registry,proof,read,sha,digest,_write_once)

ROOT=Path(__file__).resolve().parents[2]
PROPOSAL=ROOT/'work/broader-bank-v2/m5-proposal/HOLD_RELEASE_PROPOSAL.json'


class ReleaseRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.proposal=self.root/'proposal.json'
        shutil.copyfile(PROPOSAL,self.proposal);self.p=read(self.proposal)
        for name in self.p['proof_sources']:
            target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,target)
        self.registry=self.root/REGISTRY
        with sqlite3.connect(self.registry) as db:
            for (text,) in db.execute('SELECT receipt FROM claims'):
                r=json.loads(text);target=self.root/r['intent_path']
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/r['intent_path'],target)
        self.before=inspect_registry(self.root);self.before_hash=digest(self.registry)
        self.book=self.root/self.p['donor_book_path'];self.bookhash=digest(self.book)
        self.receipt=self.root/'new-release-receipt.json'
        self.intent=self.root/NAMESPACE/(self.p['donor_closed_book_sha256']+'.json')
        review=self.root/'offline-fixture-review.txt';review.write_text('Synthetic later review authority for temporary transaction behavior only.\n')
        self.auth={'release_application_authorized':True,'disposition':'release','paid_calls_authorized':False,
                   'proposal_sha256':digest(self.proposal),'registry_before_sha256':self.before_hash,
                   'shared_lock_paths':sorted(str(self.root/p) for p in LOCKS),
                   'review_source_hashes':{'offline-fixture-review.txt':digest(review)}}
    def apply(self,fault=lambda stage:None):
        with SharedLease(self.root) as lease:
            return apply_release(self.root,self.proposal,self.auth,self.receipt,lease,fault)
    @staticmethod
    def crash(target):
        def injected(stage):
            if stage==target:raise RuntimeError('Injected '+target)
        return injected
    def rewrite_proposal(self,p):
        p['claim_id']='fixture-release-'+sha(p['claim_descriptor'])
        self.proposal.write_text(json.dumps(p,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
        self.auth['proposal_sha256']=digest(self.proposal)

    def test_real_readonly_proof_and_multidonor_append_preserves_legacy(self):
        self.assertEqual(len(self.before['snapshot']['claims']),1)
        self.assertEqual(self.before['total_released_micro'],39244548)
        self.assertEqual(proof(self.root,self.proposal,admission=True)['uncertain_micro'],153770)
        r=self.apply();after=inspect_registry(self.root)
        self.assertEqual(r,reconcile_release(self.root,self.proposal))
        self.assertEqual(r['amount_micro'],68305098)
        self.assertEqual(after['total_released_micro'],39244548+68305098)
        self.assertEqual(len(after['snapshot']['claims']),2)
        self.assertEqual(len(after['snapshot']['reservations']),117+211)
        self.assertEqual(len(after['snapshot']['entries']),4)
        prior=set(self.before['claim_amounts'])
        for table in ('claims','reservations','entries'):
            self.assertEqual([x for x in after['snapshot'][table] if x['claim_id'] in prior],self.before['snapshot'][table])
        self.assertEqual(r['budget_micro'],{'cap':300000000,'protected_before':275643124,
          'protected_after':207338026,'uncommitted_before':24356876,'uncommitted_after':92661974})
        self.assertEqual(digest(self.book),self.bookhash)
        self.assertEqual(r['retained']['donor_known_cost_micro'],2531603)
        self.assertEqual(r['retained']['full_remeasure_ceiling_within_outside_micro'],4160544)

    def test_duplicate_and_alternative_disposition_never_credit_again(self):
        self.apply();h=digest(self.registry);ih=digest(self.intent)
        with self.assertRaises(ValueError):self.apply()
        self.auth['disposition']='transfer'
        with self.assertRaises(ValueError):self.apply()
        self.assertEqual(digest(self.registry),h);self.assertEqual(digest(self.intent),ih)
        self.assertEqual(inspect_registry(self.root)['total_released_micro'],107549646)

    def test_bad_proof_duplicate_and_sent_reservations_fail_before_intent(self):
        variants=[]
        p=copy.deepcopy(self.p);p['reservations'].append(copy.deepcopy(p['reservations'][0]));p['reservation_count']+=1;variants.append(p)
        p=copy.deepcopy(self.p);p['reservations'][0]['amount_micro']+=1;variants.append(p)
        with sqlite3.connect(self.book) as db:sent=db.execute('SELECT slot FROM attempts WHERE cost IS NULL LIMIT 1').fetchone()[0]
        p=copy.deepcopy(self.p);r=p['reservations'][0];r['slot_id']=sent;r['reservation_kind']='first'
        r['reservation_key_sha256']=sha({k:r[k] for k in ('donor_closed_book_sha256','slot_id','reservation_kind')});variants.append(p)
        p=copy.deepcopy(self.p);p['retained_round3_unproven_reserve_micro']=0;variants.append(p)
        for p in variants:
            with self.subTest(kind=variants.index(p)):
                self.rewrite_proposal(p)
                with self.assertRaises(ValueError):self.apply()
                self.assertFalse(self.intent.exists());self.assertEqual(digest(self.registry),self.before_hash)

    def test_stale_registry_and_unbound_review_rejected_without_writes(self):
        self.auth['review_source_hashes']={}
        with self.assertRaises(ValueError):self.apply()
        self.auth['review_source_hashes']={'offline-fixture-review.txt':digest(self.root/'offline-fixture-review.txt')}
        self.auth['registry_before_sha256']='0'*64
        with self.assertRaises(ValueError):self.apply()
        self.assertFalse(self.intent.exists());self.assertEqual(digest(self.registry),self.before_hash)

    def test_lease_identity_and_competing_writer(self):
        lease=SharedLease(self.root)
        with self.assertRaises(ValueError):apply_release(self.root,self.proposal,self.auth,self.receipt,lease)
        with SharedLease(self.root):
            with self.assertRaises(BlockingIOError):
                with SharedLease(self.root):pass
        self.assertFalse(self.intent.exists())

    def test_crash_intent_and_precommit_leave_zero_credit_and_no_retry(self):
        # Each copy preserves the original already-committed donor.
        for stage in ('after_intent','before_commit'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as d:
                root=(Path(d)/'copy').resolve();shutil.copytree(self.root,root);auth=copy.deepcopy(self.auth)
                auth['shared_lock_paths']=sorted(str(root/p) for p in LOCKS)
                with SharedLease(root) as lease,self.assertRaises(RuntimeError):
                    apply_release(root,root/'proposal.json',auth,root/'receipt.json',lease,self.crash(stage))
                self.assertEqual(reconcile_release(root,root/'proposal.json'),{'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0})
                self.assertEqual(inspect_registry(root)['total_released_micro'],39244548)
                with SharedLease(root) as lease,self.assertRaises(ValueError):
                    apply_release(root,root/'proposal.json',auth,root/'receipt.json',lease)
                self.assertFalse((root/'receipt.json').exists())
                self.assertEqual(digest(root/self.p['donor_book_path']),self.bookhash)

    def test_uncertain_commit_is_readonly_and_retains_one_credit(self):
        for stage in ('after_commit','before_receipt'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as d:
                root=(Path(d)/'copy').resolve();shutil.copytree(self.root,root);auth=copy.deepcopy(self.auth)
                auth['shared_lock_paths']=sorted(str(root/p) for p in LOCKS)
                with SharedLease(root) as lease,self.assertRaises(RuntimeError):
                    apply_release(root,root/'proposal.json',auth,root/'receipt.json',lease,self.crash(stage))
                h=digest(root/REGISTRY)
                a=reconcile_release(root,root/'proposal.json');b=reconcile_release(root,root/'proposal.json')
                self.assertEqual(a,b);self.assertEqual(a['amount_micro'],68305098)
                self.assertEqual(digest(root/REGISTRY),h)
                self.assertEqual(inspect_registry(root)['total_released_micro'],107549646)
                self.assertFalse((root/'receipt.json').exists())
                with SharedLease(root) as lease,self.assertRaises(ValueError):
                    apply_release(root,root/'proposal.json',auth,root/'receipt.json',lease)

    def test_process_death_boundaries_do_not_recover_or_resend(self):
        code='''import os,sys
from pathlib import Path
from companions.bank_v2_m5.release_registry import SharedLease,apply_release,read
r=Path(sys.argv[1]);stage=sys.argv[2];auth=read(r/'auth.json')
def die(where):
 if where==stage:os._exit(79)
with SharedLease(r) as lease:apply_release(r,r/'proposal.json',auth,r/'receipt.json',lease,die)
'''
        for stage in ('after_intent','before_commit','after_commit'):
            with self.subTest(stage=stage),tempfile.TemporaryDirectory() as d:
                root=(Path(d)/'copy').resolve();shutil.copytree(self.root,root);auth=copy.deepcopy(self.auth)
                auth['shared_lock_paths']=sorted(str(root/p) for p in LOCKS);_write_once(root/'auth.json',auth)
                result=subprocess.run([sys.executable,'-c',code,str(root),stage],cwd=ROOT,capture_output=True,text=True)
                self.assertEqual(result.returncode,79,result.stderr)
                if stage=='after_commit':self.assertEqual(reconcile_release(root,root/'proposal.json')['amount_micro'],68305098)
                elif stage=='after_intent':self.assertEqual(reconcile_release(root,root/'proposal.json')['amount_micro'],0)
                else:
                    # Hot rollback journals must not trigger implicit write recovery.
                    try:r=reconcile_release(root,root/'proposal.json')
                    except (ValueError,sqlite3.OperationalError):pass
                    else:self.assertEqual(r['amount_micro'],0)
                with SharedLease(root) as lease,self.assertRaises(ValueError):
                    apply_release(root,root/'proposal.json',auth,root/'receipt.json',lease)
                self.assertEqual(digest(root/self.p['donor_book_path']),self.bookhash)
                self.assertFalse((root/'receipt.json').exists())

    def test_legacy_tampering_and_donor_sidecars_fail_closed(self):
        with sqlite3.connect(self.registry) as db:db.execute("UPDATE entries SET delta=delta+1 WHERE account='available_allowance'")
        with self.assertRaises(ValueError):inspect_registry(self.root)
        self.assertFalse(self.intent.exists())
        with Path(str(self.book)+'-journal').open('xb') as f:f.write(b'uncertain')
        with self.assertRaises(ValueError):proof(self.root,self.proposal)

    def test_reconciliation_checks_protection_against_donor_not_only_receipt_hash(self):
        receipt=self.apply()
        receipt['retained']['donor_unproven_full_reserves_micro']=0
        with sqlite3.connect(self.registry) as db:
            db.execute('UPDATE claims SET receipt=?, receipt_sha256=? WHERE claim_id=?',
                       (json.dumps(receipt,ensure_ascii=False,sort_keys=True,separators=(',',':')),sha(receipt),receipt['claim_id']))
        with self.assertRaises(ValueError):reconcile_release(self.root,self.proposal)
        self.assertEqual(digest(self.book),self.bookhash)

    def test_sql_constraints_preserve_exclusive_keys(self):
        self.apply()
        with sqlite3.connect(self.registry) as db:
            for table in ('claims','reservations','entries'):
                with self.assertRaises(sqlite3.IntegrityError):db.execute('INSERT INTO '+table+' SELECT * FROM '+table)
                db.rollback()
        self.assertEqual(reconcile_release(self.root,self.proposal)['amount_micro'],68305098)

if __name__=='__main__':unittest.main()
