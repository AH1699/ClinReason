from copy import deepcopy
import unittest

from scripts import gemini_primary_v2_closeout as c


class CloseoutTests(unittest.TestCase):
    def event(self, action, rid=None, **details):
        return {'action': action, 'request_id': rid, 'details': details}

    def ledger(self):
        return [self.event('reserved', 'a', maximum_usd='0.500000', phase='pilot'),
                self.event('dispatch_intent', 'a'),
                self.event('usage_accounted_not_settled', 'a', exposure_usd='0.100000'),
                self.event('reserved', 'b', maximum_usd='1.000000', phase='completion'),
                self.event('dispatch_intent', 'b')]

    def budget(self):
        return {'version_exposure_usd': '1.100000', 'base_exposure_usd': '24.571483', 'dispatches': 2}

    def test_retains_unknown_full_reserve_and_peak(self):
        r=c.exposure_history(self.ledger(),self.budget())
        self.assertEqual(r['project_exposure_peak_usd'],'25.671483')
        self.assertEqual(r['pilot_exposure_peak_usd'],'0.500000')
        self.assertFalse(r['invoice_verified'])

    def test_final_reduction_does_not_erase_peak(self):
        events=self.ledger()+[self.event('usage_accounted_not_settled','b',exposure_usd='0.010000')]
        b=self.budget();b['version_exposure_usd']='0.110000'
        self.assertEqual(c.exposure_history(events,b)['version_exposure_peak_usd'],'1.100000')

    def test_duplicate_dispatch_fails(self):
        with self.assertRaises(ValueError):
            c.exposure_history(self.ledger()+[self.event('dispatch_intent','b')],self.budget())

    def test_duplicate_reservation_fails(self):
        with self.assertRaises(ValueError):
            c.exposure_history(self.ledger()+[self.event('reserved','b',maximum_usd='0',phase='completion')],self.budget())

    def test_usage_without_prior_reservation_fails(self):
        with self.assertRaises(ValueError):
            c.exposure_history([self.event('usage_accounted_not_settled','c',exposure_usd='0')],self.budget())

    def test_changed_baseline_fails(self):
        b=self.budget();b['base_exposure_usd']='0'
        with self.assertRaises(ValueError):c.exposure_history(self.ledger(),b)

    def test_unexpected_peak_is_reported_not_clamped(self):
        events=self.ledger()+[self.event('usage_accounted_not_settled','b',exposure_usd='30.000000')]
        b=self.budget();b['version_exposure_usd']='30.100000'
        r=c.exposure_history(events,b)
        self.assertFalse(r['project_estimated_reserved_cap_respected'])
        self.assertEqual(r['project_exposure_peak_usd'],'54.671483')

    def test_final_amount_or_dispatch_count_mismatch_fails(self):
        for field,value in [('version_exposure_usd','0'),('dispatches',1)]:
            b=self.budget();b[field]=value
            with self.assertRaises(ValueError):c.exposure_history(self.ledger(),b)

    def test_does_not_mutate_inputs(self):
        events,b=self.ledger(),self.budget();before=deepcopy((events,b))
        c.exposure_history(events,b);self.assertEqual((events,b),before)

    def report(self):
        return {'fixture_only':False,'terminal_reason':'uncertain_usage_stop',
            'budget':{'meta':{'closed':'true'}},'gemini_primary_scorecard':{},
            'physical_calls':1,'primary_calls':1,'recoveries':0,'counts':{},
            'dispatched_without_validated_outcome':1,'never_dispatched_primary_slots':235,
            'saved_candidates_reused_without_resend':36}

    def test_unknown_outcome_is_counted_not_silently_accepted(self):
        r=self.report();out=c.validate_closed(r,deepcopy(r))
        self.assertEqual(out['dispatched_without_validated_outcome'],1)
        self.assertEqual(out['accepted_malformed_rejected_counts'],{})

    def test_active_or_fixture_evidence_is_not_a_closeout(self):
        for field,value in [('terminal_reason',None),('fixture_only',True)]:
            r=self.report();r[field]=value
            with self.assertRaises(ValueError):c.validate_closed(r,deepcopy(r))
        r=self.report();r['budget']['meta']['closed']='false'
        with self.assertRaises(ValueError):c.validate_closed(r,deepcopy(r))

    def test_saved_report_must_match_replay(self):
        r=self.report();saved=deepcopy(r);saved['terminal_reason']='different'
        with self.assertRaises(ValueError):c.validate_closed(r,saved)

    def test_uncalled_recovery_reservation_is_not_a_sent_call(self):
        r=self.report();r.update(recoveries=1,counts={'malformed':1},dispatched_without_validated_outcome=0)
        out=c.validate_closed(r,deepcopy(r))
        self.assertEqual(out['recovery_calls_dispatched'],0)
        self.assertEqual(out['recovery_reservations_including_any_unsent'],1)

    def test_outcome_and_unsent_counts_cannot_change_denominators(self):
        for field,value in [('counts',{'accepted':1}),('never_dispatched_primary_slots',0),
                            ('saved_candidates_reused_without_resend',35),('recoveries',7)]:
            r=self.report();r[field]=value
            with self.assertRaises(ValueError):c.validate_closed(r,deepcopy(r))

    def test_unknown_phase_and_negative_exposure_fail(self):
        for event in [self.event('reserved','a',maximum_usd='1',phase='not_pilot'),
                      self.event('reserved','a',maximum_usd='-1',phase='pilot')]:
            with self.assertRaises(ValueError):c.exposure_history([event],self.budget())


if __name__=='__main__':unittest.main()
