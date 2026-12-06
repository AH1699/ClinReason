"""Twelve mechanics checks only; no runtime/claims or new observed outcomes."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from benchmark.partner_beta import local_producer_witness_v1 as w

BASE=w.p.ROOT/'data/fixtures/local_producer_witness_v1_corrected_mechanics'


class WitnessMechanicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        w.p.require(not BASE.exists(),'Retain any previous mechanics attempt')
        BASE.mkdir(mode=0o700)
        cls.sources=w.sources()
        # Original IDs retained; these are pure contract inputs, not a claim
        # that this older run was witnessed by the new producer.
        folder=w.p.ROOT/'data/fixtures/offline_operator_v1/acceptance-v1-interval'
        record=w.p.read(folder/'registration.json')
        cls.fixture_run_id=record['unit_id']
        cls.start={'run_id':cls.fixture_run_id,'fixture_only':True,'producer_sources':cls.sources,'registration':record,
            'registration_file_sha256':w.p.digest(folder/'registration.json'),
            'registration_canonical_sha256':w.p.sha(record),'observed_before_requests':True}
        root=w.event(0,None,'root',cls.sources);start=w.event(1,root['event_canonical_sha256'],'start',cls.start)
        cls.closed={'run_id':cls.fixture_run_id,'fixture_only':True,'closure_verified':True,'producer_sources':cls.sources,
            'registration_canonical_sha256':w.p.sha(record),'start_event_canonical_sha256':start['event_canonical_sha256'],
            'receipt_file_sha256':'a'*64,'artifact_sha256':{'receipt.json':'a'*64,'stored-scores.json':'b'*64,
                'registration.json':cls.start['registration_file_sha256']},
            'stored_scores_file_sha256':'b'*64,'request_states':{'accepted':4},
            'request_state_counts_canonical_sha256':w.p.sha({'accepted':4}),
            'request_outcomes_canonical_sha256':'c'*64,'complete_conversations':1,'missing_conversations':67,
            'planned_conversations':68,'observed_before_cleanup':True,'original_inert_dispatches':4}
        cls.events=[root,start,w.event(2,start['event_canonical_sha256'],'closed',cls.closed)]
        cls.checkpoint=cls.cp(cls.events)
        w.new_text(BASE/'MECHANICAL_ONLY.txt','Pure validation inputs. No producer runtime observed; NOT production witness authority.\n')

    @staticmethod
    def cp(events):return {'version':w.VERSION,'sequence':len(events)-1,'canonical_tip_sha256':events[-1]['event_canonical_sha256']}

    def chain(self,start=None,closed=None):
        root=w.event(0,None,'root',self.sources)
        s=w.event(1,root['event_canonical_sha256'],'start',self.start if start is None else start)
        body=deepcopy(self.closed if closed is None else closed);body['start_event_canonical_sha256']=s['event_canonical_sha256']
        events=[root,s,w.event(2,s['event_canonical_sha256'],'closed',body)]
        return events,self.cp(events)

    def test_01_exact_chain_and_hash_types(self):
        value=w.validate_chain(self.events,self.checkpoint,self.sources)
        self.assertEqual(set(value['closed']),{self.fixture_run_id})
        self.assertNotEqual(self.start['registration_file_sha256'],self.start['registration_canonical_sha256'])
        changed=deepcopy(self.closed);changed['receipt_file_sha256']='d'*64
        events,cp=self.chain(closed=changed)
        with self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)

    def test_02_source_and_version_mismatch(self):
        source=deepcopy(self.sources);source['producer_version']='unapproved'
        with self.assertRaises(ValueError):w.validate_chain(self.events,self.checkpoint,source)
        start=deepcopy(self.start);start['producer_sources']=source
        events,cp=self.chain(start=start)
        with self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)

    def test_03_policy_settings_judge_scorer_rejections(self):
        for key in ('candidate_settings_sha256','judge_settings_sha256','scorer_sha256'):
            start=deepcopy(self.start);record=start['registration']
            record['policy_binding']['protocol'][key]='0'*64;start['registration_canonical_sha256']=w.p.sha(record)
            events,cp=self.chain(start=start)
            with self.subTest(key=key),self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)
        start=deepcopy(self.start);start['registration']['policy_binding']['policy_sha256']='0'*64
        start['registration_canonical_sha256']=w.p.sha(start['registration'])
        events,cp=self.chain(start=start)
        with self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)

    def test_04_closed_partial_unknown_is_not_unknown_closure(self):
        body=deepcopy(self.closed);body.update(request_states={'accepted':3,'unknown':1},
            request_state_counts_canonical_sha256=w.p.sha({'accepted':3,'unknown':1}),complete_conversations=0,missing_conversations=68)
        events,cp=self.chain(closed=body)
        self.assertEqual(w.validate_chain(events,cp,self.sources)['closed'][self.fixture_run_id]['payload']['request_states']['unknown'],1)
        body['closure_verified']=False;events,cp=self.chain(closed=body)
        with self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)

    def test_05_original_denominator_and_interval_arithmetic(self):
        original=w.p.read(w.p.ROOT/'data/fixtures/offline_operator_v1/acceptance-v1-interval/analysis.json')
        units=original['aggregation']['units'];config=self.start['registration']['policy_binding']['config']
        self.assertEqual(w.g.policy.aggregate(units,config),original['aggregation'])
        score=next(x['score'] for x in units if x['complete'])
        self.assertEqual(score['criterion_score_interval'],[45.0,55.0]);self.assertIsNone(score['point_score'])
        body=deepcopy(self.closed);body.update(planned_conversations=1,missing_conversations=0)
        events,cp=self.chain(closed=body)
        with self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)

    def test_06_duplicate_start_and_replayed_close(self):
        for kind,payload in (('start',self.start),('closed',self.closed)):
            extra=w.event(3,self.events[-1]['event_canonical_sha256'],kind,payload)
            events=self.events+[extra]
            with self.subTest(kind=kind),self.assertRaises(ValueError):w.validate_chain(events,self.cp(events),self.sources)

    def test_07_same_run_copy_and_no_current_runtime(self):
        with self.assertRaises(ValueError):w.compare(self.fixture_run_id,self.fixture_run_id)
        with self.assertRaises(ValueError):w._current({'runtime':object()},self.fixture_run_id)
        with self.assertRaises(ValueError):w._append('closed',self.closed,{'runtime':object()})
        self.assertEqual(w.g._FIXTURES,{})

    def test_08_tampered_torn_and_uncheckpointed_chains(self):
        mutated=deepcopy(self.events);mutated[2]['payload']['fixture_only']=False
        with self.assertRaises(ValueError):w.validate_chain(mutated,self.checkpoint,self.sources)
        with self.assertRaises(ValueError):w.validate_chain(self.events[:-1],self.checkpoint,self.sources)
        with self.assertRaises(ValueError):w.validate_chain(self.events,self.cp(self.events[:-1]),self.sources)

    def test_09_observed_checkpoint_regression_and_conflict(self):
        tip=(2,self.events[2]['event_canonical_sha256'])
        with self.assertRaises(ValueError):w.validate_chain(self.events[:-1],self.cp(self.events[:-1]),self.sources,tip)
        with self.assertRaises(ValueError):w.validate_chain(self.events,self.checkpoint,self.sources,(1,'a'*64))
        self.assertEqual(w.validate_chain(self.events,self.checkpoint,self.sources,(1,self.events[1]['event_canonical_sha256']))['checkpoint'],self.checkpoint)

    def test_10_concurrent_lock_denied_and_torn_publication(self):
        folder=BASE/'lock-contract';folder.mkdir();w.new_text(folder/'writer.lock','mechanical-lock\n')
        with patch.object(w,'AUTHORITY',folder):
            with w._lock(writer=True):
                with self.assertRaises(ValueError):
                    with w._lock(writer=True):pass
            with self.assertRaises(ValueError):w._read_locked()
        self.assertFalse(w.AUTHORITY.exists())

    def test_11_consistent_snapshot_concurrent_mutation(self):
        folder=BASE/'read-contract';folder.mkdir();(folder/'events').mkdir()
        w.new_text(folder/'writer.lock','mechanical-lock\n')
        for i,event in enumerate(self.events):w.write_new(folder/'events'/f'{i:06d}.json',event)
        w.write_new(folder/'checkpoint.json',self.checkpoint)
        digest=w.p.digest;count=0
        def changing(path):
            nonlocal count
            if Path(path)==folder/'events/000001.json':
                count+=1
                if count>1:return 'a'*64
            return digest(path)
        with patch.object(w,'AUTHORITY',folder),patch.object(w,'_OBSERVED',None),patch.object(w.p,'digest',side_effect=changing):
            with self.assertRaises(ValueError):w._read_locked()

    def test_12_no_retroactive_witness_or_historical_source_relabelling(self):
        body=deepcopy(self.closed);body['observed_before_cleanup']=False
        events,cp=self.chain(closed=body)
        with self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)
        body=deepcopy(self.closed);body['fixture_only']=False
        events,cp=self.chain(closed=body)
        with self.assertRaises(ValueError):w.validate_chain(events,cp,self.sources)
        self.assertFalse(w.AUTHORITY.exists())
