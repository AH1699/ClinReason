"""Isolated fictional enrollment. Only credential and HTTPS boundaries mocked."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote,urlparse
import http.client
import socket
import sqlite3
import tempfile
from unittest.mock import patch

from benchmark.partner_beta import finer_production_v2 as n
from tests.finer_production_fixtures_v1 import BoundaryHarness as Base
from tests.test_atomic_admission_v1 import REAL_CONNECT


class BoundaryHarness(Base):
    def __enter__(self):
        self.stack=ExitStack()
        fixture=self.stack.enter_context(n.atomic.temporary_store());self.directory=fixture.directory;st=self.directory.stat()
        self.storage={'store_id':n.PROJECT_STORE_ID,'directory':str(self.directory),'device':st.st_dev,'inode':st.st_ino,
            'owner_uid':st.st_uid,'files':{name:[(self.directory/name).stat().st_dev,(self.directory/name).stat().st_ino]
                for name in ('claims.sqlite','project.lock')}}
        with REAL_CONNECT(fixture.path) as db:
            db.execute("UPDATE meta SET value=? WHERE key='fixture_key'",(n.p.sha({'project_store_id':n.PROJECT_STORE_ID}),))
            db.execute('CREATE TABLE coordinator_identity(binding_sha256 TEXT NOT NULL)')
            db.execute('INSERT INTO coordinator_identity VALUES (?)',(n.p.sha(self.storage),))
            db.execute('CREATE TABLE own_files(name TEXT PRIMARY KEY,device INTEGER,inode INTEGER,UNIQUE(device,inode))')
            db.execute('INSERT INTO own_files VALUES (?,?,?)',('claims.sqlite',*self.storage['files']['claims.sqlite']))
        self.record={'version':n.VERSION,'plan_sha256':n.prior.PLAN_SHA,'public_evidence_sha256':n.prior.EVIDENCE_SHA,
            'implementation_sha256':n.sources(),'test_only':False,'storage':deepcopy(self.storage),
            'authorization':{'scope':'single_fixed_schema_acceptance_validation_unit','not_before':self.now.isoformat(),
                'valid_until':(self.now+timedelta(hours=2)).isoformat(),'unit_seconds':3600,'max_calls':16,
                'reserve_usd':'7.100000','cap_usd':'50.000000'},
            'account':{'provider':'google','model':'gemini-3.8-flash','endpoint':'https://generativelanguage.googleapis.com/v1beta/interactions',
                'auth_style':'google_api_key','credential_ref':'fictional_google_account'},
            'acceptance_contract':n.acceptance_contract(self.plan)}
        self.identity=n.p.sha(self.record)
        self.stack.enter_context(patch.object(n,'trusted_registration',side_effect=lambda identity:deepcopy(self.record)))
        self.stack.enter_context(patch.object(n,'trusted_storage',side_effect=lambda identity:deepcopy(self.storage)))
        self.stack.enter_context(patch.object(n,'evidence_reader',return_value=self.reader))
        self.stack.enter_context(patch.object(n,'utc_now',side_effect=lambda:self.now))
        self.stack.enter_context(patch.object(n,'secure_credential',side_effect=self.credential))
        self.stack.enter_context(patch.object(http.client,'HTTPSConnection',side_effect=self.connection))
        # Include the actual temporary own-ledger inventory, not just the frozen
        # historical 18. This exercises the new public reader partition.
        self.reader.ledgers=lambda:tuple(sorted((*self.reader.inventory,*(str(f) for f in self.directory.iterdir()
            if n.atomic.liability.LEDGER_NAME.search(f.name)))))
        for name in ('socket','create_connection'):
            self.stack.enter_context(patch.object(socket,name,side_effect=AssertionError('No network')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
        def connect(database,*args,**kwargs):
            raw=str(database);path=Path(unquote(urlparse(raw).path) if raw.startswith('file:') else raw).resolve()
            n.p.require(path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not path.is_relative_to(n.p.ROOT),
                'Only isolated temporary SQLite permitted')
            return REAL_CONNECT(database,*args,**kwargs)
        self.stack.enter_context(patch.object(sqlite3,'connect',side_effect=connect))
        return self

    def run(self):return n.run_authorized(self.identity,'boundary-unit')
