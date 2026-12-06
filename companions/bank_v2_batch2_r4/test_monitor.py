import sqlite3
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from . import test_runtime as fixture
from . import monitor_copy
from .common import file_hash


class Monitor(unittest.TestCase):
    setUp=fixture.RuntimeTests.setUp

    def test_copy_only_sqlite_and_runner_rss(self):
        real_run=subprocess.run;real_connect=sqlite3.connect;scratch=self.root/'scratch';connections=[]
        before=file_hash(self.run/'book.sqlite')
        def run(args,**kw):
            if args[0]=='/bin/ps':return SimpleNamespace(returncode=0,stdout='100 1 S 12345 Python\n101 100 S 500 caffeinate\n',stderr='')
            self.assertEqual(args[:2],['/bin/cp','-f']);return real_run(args,**kw)
        def connect(database,*a,**kw):
            connections.append(database);self.assertIn('/scratch/book.latest.sqlite?mode=ro&immutable=1',database)
            self.assertNotIn(str(self.run/'book.sqlite'),database);return real_connect(database,*a,**kw)
        with patch.object(monitor_copy.subprocess,'run',side_effect=run),patch.object(monitor_copy.sqlite3,'connect',side_effect=connect):
            row=monitor_copy.snapshot(self.run,scratch,[100,101])
        self.assertEqual(row['runner_rss_bytes'],12345*1024);self.assertEqual(row['copy_state'],'INTEGRITY_OK')
        self.assertEqual(len(connections),1);self.assertEqual(file_hash(self.run/'book.sqlite'),before)

if __name__=='__main__':unittest.main()
