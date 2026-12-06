"""Temporary fictional enrollment; only lower storage evidence/HTTP/key seams."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import http.client
import json
import os
import sqlite3
import tempfile
from unittest.mock import patch

from benchmark.partner_beta import saved_judge_v1 as s


class RecordingHistory(s.history.DiskHistory):
    def __init__(self): self.data = {}; self.tables = {}; self.inventory = super().ledgers()
    def read(self, rel):
        result = super().read(rel); self.data[rel] = result; return result
    def rows(self, rel, expected):
        result = super().rows(rel, expected); self.tables[rel] = result; return result


class MemoryHistory:
    def __init__(self, source):
        self.data = dict(source.data); self.tables = source.tables; self.inventory = source.inventory
        self.extra = (); self.bad = None
    def read(self, rel):
        raw, mark = self.data[rel]
        return (raw+b' ' if rel == self.bad else raw), mark
    def rows(self, rel, expected): return self.tables[rel]
    def ledgers(self): return self.inventory+self.extra


def prices(at):
    return {'model': s.refs.MODEL, 'endpoint': s.ENDPOINT, 'service_tier': 'standard', 'tools': False,
            'output_includes_thinking': True, 'input_usd_per_million': '0.75', 'output_usd_per_million': '3.75',
            'observed_at': (at-timedelta(minutes=5)).isoformat(),
            'valid_until': (at+timedelta(hours=2)).isoformat(), 'fixture_only': True}


class Harness:
    def __init__(self, plan, source, *, real_history=False):
        self.plan = deepcopy(plan); self.reader = s.history.DiskHistory() if real_history else MemoryHistory(source)
        self.clock = lambda: datetime.now(timezone.utc); self.time = self.clock()
        self.real_history = real_history; self.fail = {}; self.sent = []; self.constructed = []; self.lookups = 0
        self.after_response = None; self.after_constructor = None
    def __enter__(self):
        self.stack = ExitStack(); self.directory = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.directory.chmod(0o700); lock = self.directory/'project.lock'
        fd = os.open(lock, os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600); os.close(fd)
        st = self.directory.stat()
        self.plan['price'] = prices(self.time)
        for job in self.plan['requests']: job['proposed_cost'] = s.request_cost(job['payload'], self.plan['price'])
        self.record = {'version': s.VERSION, 'plan': self.plan, 'unit_id': 'fictional-judge-only-unit',
            'implementation': s.sources(), 'test_only': True,
            'storage': {'directory': str(self.directory), 'device': st.st_dev, 'inode': st.st_ino,
                        'owner_uid': st.st_uid, 'lock_path': str(lock), 'lock_inode': list(s.file_identity(lock))},
            'authorization': {'max_calls': 12, 'reserve_usd': '2.000000', 'cap_usd': '50.000000',
                'unit_seconds': 3600, 'local_work_room_seconds': 180, 'no_successor': True,
                'not_before': (self.time-timedelta(minutes=1)).isoformat(), 'valid_until': (self.time+timedelta(hours=1)).isoformat()},
            'account': {'endpoint': s.ENDPOINT, 'auth_style': 'google_api_key', 'model': s.refs.MODEL}}
        self.identity = s.p.sha(self.record)
        self.stack.enter_context(patch.object(s, 'trusted_registration', side_effect=self.registration))
        self.stack.enter_context(patch.object(s, 'evidence_reader', return_value=self.reader))
        self.stack.enter_context(patch.object(s, 'secure_credential', side_effect=self.credential))
        self.stack.enter_context(patch.object(s, 'now', side_effect=lambda:self.clock() if self.real_history else self.time))
        self.stack.enter_context(patch('http.client.HTTPSConnection', side_effect=self.connection))
        self.stack.enter_context(patch('socket.create_connection', side_effect=AssertionError('Real network forbidden')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting', side_effect=AssertionError('Real key forbidden')))
        return self
    def __exit__(self, *args): return self.stack.__exit__(*args)
    def registration(self, identity):
        s.p.require(identity == self.identity, 'Wrong fixture registration')
        return deepcopy(self.record)
    def credential(self, profile):
        self.lookups += 1
        if self.fail.get(len(self.sent)) == 'credential': raise ValueError('secret-fixture-do-not-log')
        return 'fictional-key-not-real'
    def connection(self, host, **kwargs):
        pos = len(self.constructed); self.constructed.append(pos)
        if self.fail.get(pos) == 'constructor': raise OSError('secret-fixture-do-not-log')
        if self.after_constructor: self.after_constructor()
        owner = self
        class Conn:
            def request(self, method, path, body, headers):
                assert (host, kwargs, method, path) == ('generativelanguage.googleapis.com', {'port':443,'timeout':240}, 'POST', '/v1beta/interactions')
                assert body == s.p.encoded(owner.plan['requests'][pos]['payload']).encode()
                assert headers['x-goog-api-key'] == 'fictional-key-not-real'
                owner.sent.append(pos)
                if owner.fail.get(pos) == 'request': raise TimeoutError('secret-fixture-do-not-log')
            def getresponse(self):
                if owner.fail.get(pos) == 'getresponse': raise ConnectionError('secret-fixture-do-not-log')
                job = owner.plan['requests'][pos]
                output = s.refs.fixture(job['packet'])
                raw = {'model': s.refs.MODEL, 'status': 'completed',
                       'usage': {'total_input_tokens':1000,'total_output_tokens':200,'total_thought_tokens':50,'total_tokens':1250},
                       'steps':[{'type':'model_output','content':[{'type':'text','text':json.dumps(output)}]}]}
                fault = owner.fail.get(pos)
                if fault == 'usage': raw['usage']['total_tokens'] = 42
                if fault == 'wrong_model': raw['model'] = 'wrong-model'
                if fault == 'schema': raw['steps'][0]['content'][0]['text'] = '{}'
                if fault == 'overspend': raw['usage'] = {'total_input_tokens':9999999,'total_output_tokens':0,'total_thought_tokens':0,'total_tokens':9999999}
                data = json.dumps(raw).encode()
                class Response:
                    status = 200; length = 0
                    def read(self, limit):
                        assert limit == 2097153
                        if fault == 'partial': raise http.client.IncompleteRead(data[:32],100)
                        if owner.after_response: owner.after_response()
                        return data
                return Response()
            def close(self):
                if owner.fail.get(pos) == 'close': raise RuntimeError('secret-fixture-do-not-log')
        return Conn()
    def run(self): return s.run_authorized(self.identity)
    def rows(self):
        with sqlite3.connect((self.directory/'judge-execution.sqlite').as_uri()+'?mode=ro',uri=True) as db:
            return [json.loads(x[0]) for x in db.execute('SELECT data FROM requests ORDER BY pos')]
