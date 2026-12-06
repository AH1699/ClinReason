"""Prepare ONE separately authorized leaf, keeping exact metadata inside Python.

No credentials, provider calls, registration, paid claim or executor. Existing
failed artifacts and the original fixed deadline are preserved. Run only once.
"""
from copy import deepcopy
from datetime import datetime, timedelta

from benchmark.partner_beta import saved_judge_v2 as v
from benchmark.partner_beta import exact_file_metadata_v1 as exact
from benchmark.partner_beta.finer_pilot_live_v1 import write_new

UNIT = 'bccc8246-66ab-4898-8016-d198a37294b0'
LEAF = 'data/audit/saved_judge_live_v3_leaf.json'
DIRECTORY = 'work/saved-judge-v3-'+UNIT
PROOF = 'data/audit/exact_file_metadata_v1_verified.json'
PROOF_SHA = '0ed7925a9fc9dd523576c0796313be63910ec3200a76e2134fd258ccfcc63b4e'
OLD_LEAF = 'data/audit/saved_judge_live_v2_leaf.json'
OLD_LEAF_SHA = '54405b25141a266a1dbb716237a4c02f41f13baf3d18ee8f95d381fa11428277'
SOURCE = 'scripts/prepare_saved_judge_live_v3.py'


def main():
    p=v.p
    for rel in (LEAF,DIRECTORY,'data/audit/saved_judge_live_v3_ready.json',
                'data/audit/saved_judge_live_v3_terminal.json'):
        p.require(not (p.ROOT/rel).exists(), 'Existing new preparation; no replacement or retry')
    p.require(p.digest(p.ROOT/PROOF)==PROOF_SHA and p.digest(p.ROOT/OLD_LEAF)==OLD_LEAF_SHA,
              'Offline correction or failed leaf changed')
    proof=p.read(p.ROOT/PROOF)
    for rel,want in {**proof['artifact_sha256'],**proof['protected_sha256']}.items():
        p.require(p.digest(p.ROOT/rel)==want, 'Protected artifact changed: '+rel)
    preserved=v.reconcile();_,plan=v.sealed_inputs()
    anchor,binding=v.prior.history.inspect(v.prior.history.DiskHistory(),v.now)
    v.prior.history.check_jobs(anchor,plan['requests'])
    p.require(anchor['budget']==preserved['budget']==proof['budget'], 'Current liability derivation changed')
    p.require(preserved['actual_ledger_inventory_sha256']==proof['historical_ledger_inventory_sha256'],
              'Actual historical inventory changed')
    leaf=deepcopy(p.read(p.ROOT/OLD_LEAF));deadline=datetime.fromisoformat(leaf['authorization']['valid_until'])
    p.require(deadline.isoformat()=='2026-11-07T23:46:46.596217+00:00' and
              v.now()+timedelta(seconds=420)<=deadline, 'Insufficient unchanged deadline room')
    price=p.read(p.ROOT/leaf['price_path'])
    p.require(p.digest(p.ROOT/leaf['price_path'])==leaf['price_sha256'], 'Public evidence changed')
    v.prior.price_guard(price,v.now);v.prior.price_guard(plan['price'],v.now)
    old_directory=v.canonical_path(leaf['storage']['directory'])
    p.require(not list(old_directory.iterdir()) and not (p.ROOT/'data/audit/saved_judge_live_v2_ready.json').exists()
              and not (p.ROOT/'data/audit/saved_judge_live_v2_terminal.json').exists(), 'Failed preparation state changed')
    metadata_bytes=exact.capture(p.ROOT/'.env.local')
    native=exact.verify(p.ROOT/'.env.local',metadata_bytes)
    lock=v.canonical_path(leaf['storage']['lock_path'])
    p.require(list(v.prior.file_identity(lock))==leaf['storage']['lock_inode'], 'Shared lock identity changed')
    directory=p.ROOT/DIRECTORY
    directory.mkdir(mode=0o700)
    st=directory.stat()
    leaf.update(version='saved-judge-live-v3-exact-metadata-leaf',unit_id=UNIT,
        credential_file=native,exact_metadata_proof_path=PROOF,exact_metadata_proof_sha256=PROOF_SHA,
        exact_metadata_helper='benchmark/partner_beta/exact_file_metadata_v1.py',
        preparation_source=SOURCE,preparation_source_sha256=p.digest(p.ROOT/SOURCE),
        failed_v2_leaf_path=OLD_LEAF,failed_v2_leaf_sha256=OLD_LEAF_SHA,
        prepared_at=v.now().isoformat(),starting_derived_budget=anchor['budget'],
        historical_ledger_inventory_sha256=preserved['actual_ledger_inventory_sha256'])
    leaf['storage'].update(directory=str(directory),device=st.st_dev,inode=st.st_ino,owner_uid=st.st_uid)
    leaf['authorization']['scope']='One explicitly assigned separate saved-answer comparison unit; preserve failed v1 and v2 preparations.'
    write_new(p.ROOT/LEAF,leaf)
    stored=p.read(p.ROOT/LEAF)
    p.require(stored==leaf and stored['credential_file']==exact.verify(p.ROOT/'.env.local',metadata_bytes),
              'Persisted exact metadata differs')
    print(p.encoded({'event':'separate_leaf_prepared_not_enrolled','unit_id':UNIT,'leaf':LEAF,
        'leaf_sha256':p.digest(p.ROOT/LEAF),'budget':anchor['budget'],
        'request_identities_unconsumed':True,'request_count':len(plan['requests']),
        'metadata_exact_persisted':True,'fixed_deadline':deadline.isoformat(),
        'real_claims':0,'provider_requests':0}),flush=True)


if __name__=='__main__':main()
