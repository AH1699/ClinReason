"""One authorized corrected entry for the proven never-dispatched packet.

Reuse the existing runner and the tested transaction binding. Keep original
sources/origin unchanged; new attempt naming never resets request identities.
"""
from contextlib import contextmanager,ExitStack
from functools import lru_cache
from unittest.mock import patch

from . import calibration_transactions as correction

n=correction.native
UID='fresh-interpretation-calibration-v1-corrected-entry'
OLD_UID='fresh-interpretation-calibration-v1'
SELF='benchmark/partner_beta/calibration_recovery.py'
AUTH='data/audit/calibration_corrected_activation_authority.json'
STOP='data/audit/fresh_calibration_activation_stop.json'
STOP_SHA='f4e6e5d3dfc60936d59dd6a63d21be4aef662b9aabd0d5d5ec3ea318d0e09bab'
FIX='data/audit/calibration_transaction_correction.json'
FIX_SHA='682192a7d1ed8792ba494fe5ec41c43ecdc1f06a1009b657f0f563b59b68a252'
_sources=n.sources;_build=n.build;_installed=n.installed
_active=False


@lru_cache(maxsize=1)
def evidence():
    n.p.require(n.p.digest(n.p.ROOT/STOP)==STOP_SHA and n.p.digest(n.p.ROOT/FIX)==FIX_SHA,'Known-unsent correction evidence changed')
    stopped=n.p.read(n.p.ROOT/STOP);fixed=n.p.read(n.p.ROOT/FIX)
    n.p.require(stopped['read_only_audit_verified'] and stopped['outcome']=='activation_stopped_before_admission' and
        stopped['admitted_units']==stopped['dispatched_requests']==stopped['unknown_delivery_or_charge']==0 and
        stopped['not_dispatched']==96 and stopped['real_ledger_sha256_unchanged']==n.PARENT_SHA and
        fixed['tests']['count']==2 and fixed['tests']['failures']==fixed['tests']['errors']==0,
        'Only the verified no-admission/no-send mechanical failure is eligible')
    pins={STOP:STOP_SHA,FIX:FIX_SHA,**stopped['activation_artifact_sha256'],
          'benchmark/partner_beta/calibration_transactions.py':fixed['correction_sources_sha256']['benchmark/partner_beta/calibration_transactions.py']}
    for name,sha in pins.items():n.p.require(n.p.digest(n.p.ROOT/name)==sha,'Preserved failed generation changed')
    old=n.p.read(n.p.ROOT/('data/fixtures/shared_operator_v1/'+OLD_UID+'/registration.json'))['plan']
    return old,pins


def authority():
    a=n.p.read(n.p.ROOT/AUTH)
    n.p.require(a['previous_attempt']==OLD_UID and a['corrected_attempt']==UID and
        a['design_sha256']==n.local.SOURCE_SHA and a['maximum_requests']==a['known_never_dispatched_requests']==96 and
        a['maximum_seconds']==3600 and a['maximum_outer_reservation_usd']=='30.870000' and
        a['additional_project_cap_usd']=='50.000000' and a['starting_estimated_reserved_usd']=='5.180000' and
        a['prior_increment_no_replacement_boundary_superseded_for_this_known_unsent_mechanical_correction_only'] is True and
        a['same_scientific_packet_and_job_identities'] is True and a['original_attempt_must_remain_unchanged'] is True and
        all(a[k] is False for k in ('scientific_successor','retry_consumed_or_uncertain_calls',
            'automatic_resume','refill','further_correction_or_successor_authorized')),
        'Only the exact authorized known-unsent mechanical correction')
    return a


def sources():
    authority();_,pins=evidence()
    for path,sha in pins.items():n.p.require(n.p.digest(n.p.ROOT/path)==sha,'Old attempt/correction source changed')
    return {**_sources(),**pins,SELF:n.p.digest(n.p.ROOT/SELF),AUTH:n.p.digest(n.p.ROOT/AUTH)}


def build(at):
    old,_=evidence();plan=_build(at)
    for key in ('rows','measurement_sha256','semantic_settings','semantic_accounts','operator_config'):
        n.p.require(plan['manifest'][key]==old['manifest'][key], 'Scientific packet/settings/identity/envelope changed')
    n.p.require(plan['calibration_design_sha256']==old['calibration_design_sha256'],'Scientific design changed')
    plan['known_unsent_mechanical_correction']={'previous_attempt':OLD_UID,'stop_proof_sha256':STOP_SHA,
        'correction_verification_sha256':FIX_SHA,'same_request_identities':True,'scientific_successor':False}
    return plan


@contextmanager
def installed(plan,*,live=False,replay=False):
    with _installed(plan,live=live,replay=replay) as scope:
        if live:
            with correction.bind_writer(scope):yield scope
        else:yield scope


@contextmanager
def binding():
    global _active
    n.p.require(not _active and n._scope is None and n.UID==OLD_UID,'No nested/replaced correction binding')
    authority();evidence();_active=True
    try:
        with ExitStack() as stack:
            for name,value in (('UID',UID),('sources',sources),('build',build),('installed',installed)):
                stack.enter_context(patch.object(n,name,value))
            yield
    finally:_active=False


def check():
    with binding():return n.check()


def activate():
    with binding():return n.activate()


def replay():
    with binding():return n.replay()


if __name__=='__main__':
    import argparse,json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',nargs='?',default='check',choices=('check','activate','replay'))
    args=parser.parse_args()
    print(json.dumps(globals()[args.command](),ensure_ascii=False,sort_keys=True))
