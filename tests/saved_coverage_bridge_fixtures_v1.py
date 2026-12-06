"""Private persisted enrollment and inert transport; no real bridge enrollment."""
from copy import deepcopy
import json
from unittest.mock import patch

from benchmark.partner_beta import saved_coverage_bridge_v1 as b
from tests.saved_answer_timing_fixtures_v1 import Harness as TimingHarness, history_fixture, OBSERVATIONS
from scripts.verify_coverage_policy_v1 import preserved as prior_preserved

PARENT = 'data/audit/coverage_policy_v1_verified.json'
PARENT_SHA = '3f83eac65289a0b43eb2f1d98db3231debf2b4968b96c4379b5dd95473ddfab1'


def preservation():
    value = prior_preserved(); p = b.p
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Coverage policy seal changed')
    parent = p.read(p.ROOT/PARENT)
    p.require(value['files'] == parent['inherited_protected_sha256'] and value['ledgers'] == parent['actual_ledger_inventory_sha256']
              and value['cost'] == parent['cost'], 'Current actual history differs')
    pins = {**value['files'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/name) == sha for name, sha in pins.items()), 'Protected artifact changed')
    return {**value, 'files': pins}


class Harness(TimingHarness):
    def __init__(self, plan, recording, guard, *, allow=2, interval=False):
        super().__init__(plan, recording, guard, allow=allow)
        self.interval = interval; self.run_id = 'coverage-controller-fixture'; self.wire_policy_checks = []

    def __enter__(self):
        super().__enter__()
        prepared = b.prepare_fixture(self.run_id, self.identity)
        self.binding.clear(); self.binding.update(prepared['controller_enrollment'])
        self.identity = self.binding['registration_sha256']; self.record = prepared['record']
        self.registrations = {self.run_id: prepared['bridge_enrollment']}
        self.stack.enter_context(patch.object(b, 'TRUSTED_FIXTURES', self.registrations))
        return self

    def profile(self, model='MiniMax-M3.1-Flash', run_id='minimax-profile'):
        root = self.root/run_id; root.mkdir(mode=0o700)
        planned = b.load_registration(self.run_id)['policy_binding']['original_plan']
        self.registrations[run_id] = b.prepare_profile_fixture(root, run_id, model, planned)
        return run_id

    def connection(self, *args, **kwargs):
        connection = super().connection(*args, **kwargs); request = connection.request; getresponse = connection.getresponse
        def before_request(*args, **kwargs):
            registration = b.load_registration(self.run_id)
            assert self.record['coverage_bridge']['policy_binding_sha256'] == b.p.sha(registration['policy_binding'])
            self.wire_policy_checks.append({'sent_before': len(self.sent), 'persisted_policy': registration['policy_binding']['policy_sha256']})
            return request(*args, **kwargs)
        def response():
            result = getresponse(); read = result.read
            def raw(limit):
                value = read(limit)
                if not self.interval: return value
                decoded = json.loads(value); item = decoded['steps'][0]['content'][0]
                grade = json.loads(item['text']); grade['criterion_assessments'][0].update(status='unclear', response_evidence_ref=None)
                item['text'] = json.dumps(grade)
                return json.dumps(decoded).encode()
            result.read = raw
            return result
        connection.request = before_request; connection.getresponse = response
        return connection

    def run(self): return b.run_fixture(self.run_id)

    def changed_registration(self, run_id, transform, suffix):
        entry = self.registrations[run_id]; original = deepcopy(entry['registration'])
        value = b.read_pin(original, b.private_root(entry['root'])); transform(value)
        path = self.root/('changed-'+suffix+'.json'); b.write_new(path, value)
        # Keep changed profile artifacts under their own registered root.
        if str(path.parent) != entry['root']:
            path = b.Path(entry['root'])/('changed-'+suffix+'.json'); b.write_new(path, value)
        entry['registration'] = b.pin(path)
        return original
