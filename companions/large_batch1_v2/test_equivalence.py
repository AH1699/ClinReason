import unittest
from . import native as new
from companions.large_batch1_v1 import native as old

class RequestEquivalenceTests(unittest.TestCase):
    def test_all_selected_unit_bodies_identities_quotes_captures_unchanged(self):
        self.assertEqual(old.FIXED_PLAN,new.FIXED_PLAN)
        prices=new.read(new.design.BASE/'PRICE_EVIDENCE.json')
        now=prices['observed_at']+100
        old_accepted={};new_accepted={}
        for template in new.templates(new.FIXED_PLAN,prices,now):
            left=old.collection.request(old.FIXED_PLAN,template,old_accepted,prices,now)
            right=new.collection.request(new.FIXED_PLAN,template,new_accepted,prices,now)
            self.assertEqual(left,right)
            raw=new.bridge.encoded(new.collection.software_envelope(right,level=3))
            lcap=old.collection.capture(left,200,raw,True);rcap=new.collection.capture(right,200,raw,True)
            self.assertEqual(lcap,rcap)
            if template['kind']=='candidate':
                old_accepted[left['slot_id']]=lcap['evaluation']['answer']
                new_accepted[right['slot_id']]=rcap['evaluation']['answer']

if __name__=='__main__':unittest.main()
