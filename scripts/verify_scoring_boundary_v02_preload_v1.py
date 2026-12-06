"""Final declared-stdlib preparation correction; unchanged fourteen checks once."""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import sys
import time
import types
import unittest
import unittest.mock

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/scoring_boundary_v02_'
OUTPUTS = {k:PREFIX+v for k,v in {
    'started':'preload_v1_started.json','log':'preload_v1_test_log.txt',
    'readout':'readout.json','completion':'preload_v1_completion.json'}.items()}
CORRECTION = PREFIX+'correction.json'
PRELOAD_PLAN = PREFIX+'preload_v1_plan.json'
OLD_COMPLETION = PREFIX+'completion.json'
OLD_COMPLETION_SHA = '845193786d216a8fed438f5827d21fd242858b272cbb3bd926fde7355121360e'
OLD_VERIFIER = 'scripts/verify_scoring_boundary_v02.py'
OLD_VERIFIER_SHA = '0e8a8d1c518db886e19b80face34534726ee1d05c02bde79f3d0aeb778ee93d9'
RETAINED_VERIFIER = PREFIX+'preload_v1_failed_verifier.py'
DECLARED = ('collections','copy','hashlib','json','pathlib','re','unittest','unittest.mock')
PARENT = 'reports/score_gap_v2_appendix_v1/verification.json'
PARENT_SHA = '5d2f51ef101afd4d5f31addc29a62d5ecbf9c713414265837722f6ceafe4b967'
PRIOR = {
    PREFIX+'verified.json':'2076a09cfb38c212bdafba4d43756158d626353d078473c991c1596fa6bad226',
    PREFIX+'plan.json':'adfd15412bfdb802daf01e24866a1279057bf17f9e71df5468538efe10a14630',
    'data/proposals/scoring_boundary_v02/provenance.json':'207df79de64a2144807f42f908fc9bfd1d2bfcd33aea0a4abf83293353b41160',
    'data/proposals/scoring_boundary_v02/next_validation_plan.json':'f5bb2db1ffbef79329c9acad95cd7e32b0af24558af021604d53f31ee07e10c3'}
NEW = ('benchmark/partner_beta/scoring_boundary_v02.py','tests/test_scoring_boundary_v02.py',
    'scripts/verify_scoring_boundary_v02_preload_v1.py','docs/SCORING_BOUNDARIES_V02_EN.md',
    'docs/SCORING_BOUNDARIES_V02_ZH.md',CORRECTION)
ORIGINAL_PATHS = {'/tmp/clinreason_boundary_v02_'+name+'.json' for name in
                  ('review','expected','review_result','comparison')}
BOUNDS = {'unique_files':240,'single_file_bytes':33554432,'total_file_size_bytes':134217728,
          'elapsed_seconds':120,'focused_test_methods':14,'acceptance_passes':1}
NATIVE = '01a1c46c-8026-7a42-883b-8ad3852e6d8f'
ORIGINAL_NATIVE = '01a1c45b-8ce5-7c12-b985-19b40196c492'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exclusive(name, value):
    text = value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)+'\n'
    with (ROOT/name).open('x',encoding='utf-8') as stream:
        stream.write(text)


class Guard:
    def __init__(self):
        self.active = False; self.allowed = set(); self.sizes = {}; self.violations = []
        self.network = 0; self.sql = 0; self.started = time.monotonic()

    def check_time(self):
        require(time.monotonic()-self.started < 120,'Elapsed bound reached')

    def register(self, path):
        self.check_time()
        path = Path(path).absolute()
        require(not path.is_symlink(),'Symlink source refused')
        resolved = path.resolve()
        # macOS /tmp is the standard /private/tmp alias; only these four admitted assets may use it.
        require(resolved==path or str(path) in ORIGINAL_PATHS,'Indirect source path refused')
        path = resolved
        stat = path.stat()
        require(stat.st_size <= BOUNDS['single_file_bytes'],'Single-file size bound')
        self.allowed.add(str(path)); self.sizes[str(path)] = stat.st_size
        require(len(self.sizes)<=BOUNDS['unique_files'],'File-count bound')
        require(sum(self.sizes.values())<=BOUNDS['total_file_size_bytes'],'Total file-size bound')
        return path

    def deny(self, message):
        self.violations.append(message)
        raise RuntimeError(message)

    def audit(self, event, args):
        if not self.active:
            return
        self.check_time()
        if event.startswith('socket.'):
            self.network += 1; self.deny('Network forbidden')
        if event.startswith('sqlite3.'):
            self.sql += 1; self.deny('SQL forbidden')
        if event.startswith(('subprocess.','os.exec','os.spawn','os.fork')) or event=='os.system':
            self.deny('Process launch forbidden')
        if event in {'os.remove','os.rename','os.rmdir','os.mkdir','os.link','os.symlink',
                     'os.chmod','os.chown','os.truncate','os.utime','os.listdir','os.scandir',
                     'os.putenv','os.unsetenv','os.chdir'}:
            self.deny('Mutation/discovery forbidden: '+event)
        if event=='open':
            path,mode,flags = args
            if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or (
                isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
                self.deny('File write forbidden during acceptance')
            if isinstance(path,int):
                self.deny('Unbound file descriptor')
            full = str(Path(os.fsdecode(path)).absolute())
            if full not in self.allowed:
                base = str(Path(sys.base_prefix).resolve())+os.sep
                if not full.startswith(base):
                    self.deny('Unbound file read: '+full)

    def read(self, path):
        path = self.register(path)
        before = path.stat(); raw = path.read_bytes(); after = path.stat()
        signature = lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
        require(signature(before)==signature(after),'Source changed during read')
        return raw


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def preload(guard, raw_sources):
    """Only trusted declared stdlib, before activation; Guard is unchanged."""
    imports = set()
    for name,raw in raw_sources.items():
        for node in ast.walk(ast.parse(raw,filename=name)):
            if isinstance(node,ast.Import):
                imports.update(a.name for a in node.names)
            elif isinstance(node,ast.ImportFrom):
                require(node.level==0,'Relative dependency refused')
                imports.add(node.module)
    require(imports==set(DECLARED),'Declared checker/test dependencies differ')
    stdlib = (Path(sys.base_prefix)/'lib'/('python%d.%d'%sys.version_info[:2])).resolve()
    package_modules = {'collections','json','unittest'}
    evidence = []; phase = {'active':False,'reads':[],'permitted':set()}
    def observe(event,args):
        if not phase['active']:
            return
        guard.check_time()
        if event.startswith(('socket.','sqlite3.','subprocess.','os.exec','os.spawn','os.fork')) or event=='os.system':
            guard.deny('Forbidden action during stdlib preload: '+event)
        if event in {'os.remove','os.rename','os.rmdir','os.mkdir','os.link','os.symlink','os.chmod',
                     'os.chown','os.truncate','os.utime','os.putenv','os.unsetenv','os.chdir'}:
            guard.deny('Mutation during stdlib preload: '+event)
        if event=='open':
            path,mode,flags=args
            if isinstance(path,int) or (isinstance(mode,str) and any(c in mode for c in 'wax+')) or (
                isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
                guard.deny('Write/unbound descriptor during stdlib preload')
            full = str(Path(os.fsdecode(path)).absolute())
            require(full in phase['permitted'],'Unexpected stdlib preload read: '+full)
            # Count an existing cache without adding it to the active guard allowlist.
            p=Path(full)
            if p.exists():
                require(not p.is_symlink() and p.resolve()==p,'Indirect runtime file refused')
                guard.sizes[full]=p.stat().st_size
                require(guard.sizes[full]<=BOUNDS['single_file_bytes'] and len(guard.sizes)<=240 and
                        sum(guard.sizes.values())<=BOUNDS['total_file_size_bytes'],'Preload inventory bound')
            phase['reads'].append(full)
    sys.addaudithook(observe)
    for name in DECLARED:
        relative = name.replace('.', '/')+('/__init__.py' if name in package_modules else '.py')
        expected = stdlib/relative
        spec = importlib.util.find_spec(name)
        require(spec is not None and spec.origin is not None and Path(spec.origin).resolve()==expected,
                'Untrusted stdlib origin: '+name)
        before = guard.read(expected); was_loaded = name in sys.modules
        phase['permitted']={str(expected)}
        if spec.cached:
            phase['permitted'].add(str(Path(spec.cached).absolute()))
        phase['active']=True
        try:
            module=importlib.import_module(name)
        finally:
            phase['active']=False
        require(module is sys.modules[name] and Path(module.__spec__.origin).resolve()==expected and
                Path(module.__file__).resolve()==expected,'Loaded stdlib identity differs: '+name)
        require(guard.read(expected)==before,'Stdlib source changed during preload: '+name)
        evidence.append({'module':name,'origin':str(expected),'source_sha256':digest(before),
                         'already_loaded':was_loaded})
    return {'modules':evidence,'actual_preload_reads':phase['reads'],
            'cache_directory_allowance_added':False,'guard_class_changed':False}


def main():
    require(all(not (ROOT/p).exists() and not (ROOT/p).is_symlink() for p in OUTPUTS.values()),
            'Acceptance already started or sealed; read existing records, do not rerun')
    guard = Guard(); sys.addaudithook(guard.audit)
    pins = {}; originals = {}; result = None; value = None; parent = None
    source_sha = {}; failure = None; preflight = False; preservation = False; preload_evidence = None
    stream = io.StringIO(); invocations = 0; report_generations = 0
    started = {'version':'scoring-boundary-v02-preload-v1-first-mechanical-acceptance','native_turn':NATIVE,
        'started_at':datetime.now(timezone.utc).isoformat(),'bounds':BOUNDS,
        'preserved_failed_preparation':PREFIX+'verified.json','correction':CORRECTION,
        'preload_plan':PRELOAD_PLAN,'preserved_stopped_completion':OLD_COMPLETION,
        'new_completion':OUTPUTS['completion'],'no_retry_or_successor':True}
    exclusive(OUTPUTS['started'],started)
    old_handler = signal.getsignal(signal.SIGALRM)
    def timed_out(signum, frame):
        raise TimeoutError('120-second acceptance bound')
    signal.signal(signal.SIGALRM,timed_out); signal.alarm(120)
    try:
        def pinned(name, expected=None):
            raw = guard.read(ROOT/name); actual = digest(raw)
            if expected is not None:
                require(actual==expected,'Preservation hash mismatch: '+name)
            require(name not in pins or pins[name]==actual,'Conflicting pinned source: '+name)
            pins[name]=actual
            return raw
        old_receipt = json.loads(pinned(OLD_COMPLETION,OLD_COMPLETION_SHA))
        old_verifier = pinned(OLD_VERIFIER,OLD_VERIFIER_SHA)
        require(pinned(RETAINED_VERIFIER,OLD_VERIFIER_SHA)==old_verifier,'Failed verifier retention differs')
        plan = json.loads(pinned(PRELOAD_PLAN))
        require(plan['native_turn']==NATIVE and plan['bounds']==BOUNDS and plan['outputs']==OUTPUTS and
                plan['preload']==list(DECLARED),'Preload correction scope differs')
        for name,sha in plan['prior_markers'].items():
            pinned(name,sha)
        require(old_receipt['tests_run']==0 and old_receipt['test_invocations']==0 and old_receipt['verified'] is False,
                'Previous acceptance was not unexecuted')
        prep = {name:pinned(name,old_receipt['source_sha256'].get(name)) for name in NEW[:3]}
        old_tree,new_tree = ast.parse(old_verifier),ast.parse(prep[NEW[2]])
        guard_ast = lambda tree:ast.dump(next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Guard'),include_attributes=False)
        require(guard_ast(old_tree)==guard_ast(new_tree),'Guard controls changed')
        checker_tree,tests_tree = ast.parse(prep[NEW[0]]),ast.parse(prep[NEW[1]])
        require({'sources','availability','compare_records','source_bindings','build'}<=
                {n.name for n in checker_tree.body if isinstance(n,ast.FunctionDef)},'Checker interface differs')
        case = next(n for n in tests_tree.body if isinstance(n,ast.ClassDef) and n.name=='BoundaryRecords')
        require(len([n for n in case.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')])==14,
                'Test interface differs')
        preload_evidence = preload(guard,{name:prep[name] for name in NEW[:2]})
        guard.active = True
        for name,sha in old_receipt['preserved_sha256'].items():
            pinned(name,sha)
        parent = json.loads(pinned(PARENT,PARENT_SHA))
        inherited = dict(parent['preserved_sha256'])
        for name,sha in parent['source_sha256'].items():
            require(name not in inherited or inherited[name]==sha,'Conflicting inherited pin')
            inherited[name]=sha
        for name,sha in parent['artifact_sha256'].items():
            inherited['reports/score_gap_v2_appendix_v1/'+name]=sha
        for name,sha in {**inherited,**PRIOR}.items():
            pinned(name,sha)
        provenance = json.loads(pinned('data/proposals/scoring_boundary_v02/provenance.json'))
        for entry in provenance['files']:
            original = guard.read(Path(entry['original_path']))
            copied = pinned(entry['project_path'],entry['sha256'])
            require(digest(original)==entry['sha256'] and original==copied and len(copied)==entry['bytes'],
                    'Frozen source/copy differs')
            originals[entry['original_path']]=original
        new_raw = {name:pinned(name) for name in NEW}
        source_sha = {name:pins[name] for name in NEW}
        correction = json.loads(new_raw[CORRECTION])
        require(correction['native_turn']==ORIGINAL_NATIVE and correction['preserved_prior_files']==PRIOR and
                correction['unchanged_bounds']==BOUNDS,'Correction scope differs')
        require(correction['receipt_mapping']['new_terminal_receipt']==OLD_COMPLETION, 'Original receipt mapping differs')
        require(len(parent['known_ledger_sha256'])==24 and all(pins.get(n)==h for n,h in parent['known_ledger_sha256'].items()),
                'Known ledger pins differ')
        failed = json.loads(pinned(PREFIX+'verified.json'))
        require(failed['status']=='STOPPED_PREPARATION_BEFORE_ACCEPTANCE' and failed['verified'] is False,
                'Prior failure no longer preserved')
        # Parse only new code. Historical source files are hashed but never imported.
        allowed_imports = {'collections','copy','hashlib','json','pathlib','re','unittest','ast','datetime',
                           'io','os','signal','sys','time','types','importlib'}
        for name in NEW[:3]:
            tree = ast.parse(new_raw[name],filename=name)
            for node in ast.walk(tree):
                if isinstance(node,(ast.Import,ast.ImportFrom)):
                    roots = [a.name.split('.')[0] for a in node.names] if isinstance(node,ast.Import) else [node.module.split('.')[0]]
                    require(set(roots)<=allowed_imports,'Non-stdlib/new-module import')
        def load(name,module_name):
            module = types.ModuleType(module_name); module.__file__ = str(ROOT/name)
            exec(compile(new_raw[name],str(ROOT/name),'exec'),module.__dict__)
            return module
        checker = load(NEW[0],'boundary_v02_mechanical')
        tests = load(NEW[1],'boundary_v02_tests')
        sources,source_provenance,source_parent = checker.sources()
        require(source_provenance==provenance and source_parent==parent,'Source registry differs')
        require(all(pins.get(n)==h for n,h in sources.pins.items()),'Uninventoried checker pin')
        preflight = True
        value = checker.build(sources); report_generations = 1
        docs = {name:new_raw[name].decode('utf-8') for name in NEW[3:5]}
        inputs = [sources.read(checker.BASE+n) for n in ('review.json','expected.json','review_result.json','comparison.json')]
        tests.__dict__.update(M=checker,S=sources,PROVENANCE=provenance,PARENT=parent,VALUE=value,
            PACKAGE=inputs[0],KEY=inputs[1],REVIEW=inputs[2],COMPARISON=inputs[3],PINS=pins,
            DOCS=docs,ORIGINALS=originals,GENERATED=set(OUTPUTS.values()),PRESERVATION_BEFORE=True)
        names = unittest.TestLoader().getTestCaseNames(tests.BoundaryRecords)
        require(len(names)==14 and [n.split('_',2)[2] for n in names]==correction['focused_methods'],
                'Declared fourteen-method inventory differs')
        suite = unittest.TestSuite(tests.BoundaryRecords(n) for n in names)
        invocations = 1
        result = unittest.TextTestRunner(stream=stream,verbosity=2,failfast=True).run(suite)
        require(result.wasSuccessful() and result.testsRun==14,'Focused acceptance failed')
        # Fresh reads, not cached proofs: retain all historical and new frozen bytes.
        for name,sha in tuple(pins.items()):
            require(digest(guard.read(ROOT/name))==sha,'Post-check preservation mismatch: '+name)
        for name,raw in originals.items():
            require(guard.read(Path(name))==raw,'Original input changed during acceptance')
        for origin in preload_evidence['modules']:
            require(digest(guard.read(Path(origin['origin'])))==origin['source_sha256'],'Stdlib source changed after preload')
        require(not guard.violations and not guard.network and not guard.sql,'Guard violation')
        preservation = True
    except Exception as exc:
        failure = {'type':type(exc).__name__,'message':str(exc)}
        stream.write('\nSTOPPED: '+type(exc).__name__+': '+str(exc)+'\n')
    finally:
        signal.alarm(0); signal.signal(signal.SIGALRM,old_handler); guard.active = False
    count = result.testsRun if result else 0
    errors = len(result.failures)+len(result.errors) if result else 0
    success = failure is None and preservation and count==14
    exclusive(OUTPUTS['log'],stream.getvalue())
    artifacts = {OUTPUTS['log']:digest((ROOT/OUTPUTS['log']).read_bytes())}
    if success:
        exclusive(OUTPUTS['readout'],value)
        artifacts[OUTPUTS['readout']]=digest((ROOT/OUTPUTS['readout']).read_bytes())
    receipt = {'version':'scoring-boundary-v02-preload-v1-mechanical-completion','native_turn':NATIVE,
        'status':'VERIFIED_MECHANICAL_ONLY' if success else 'STOPPED_FIRST_UNEXPECTED_FAILURE',
        'verified':success,'failure':failure,'finished_at':datetime.now(timezone.utc).isoformat(),
        'preserved_failed_preparation':PREFIX+'verified.json','correction':CORRECTION,
        'preload_plan':PRELOAD_PLAN,'preload_evidence':preload_evidence,
        'preserved_stopped_completion':OLD_COMPLETION,'retained_failed_verifier':RETAINED_VERIFIER,
        'static_guarded_preflight_passed':preflight,'test_invocations':invocations,'report_generations':report_generations,
        'tests_planned':14,'tests_run':count,'tests_passed':count-errors,'tests_failed':errors,'tests_unrun':14-count,
        'bounds':BOUNDS,'selected_files':len(guard.sizes),'selected_file_size_bytes':sum(guard.sizes.values()),
        'elapsed_seconds':round(time.monotonic()-guard.started,6),'network_attempts':guard.network,
        'sql_connections':guard.sql,'guard_violations':guard.violations,'preservation_verified':preservation,
        'preserved_sha256':pins,'known_ledger_sha256':parent['known_ledger_sha256'] if parent and preservation else {},
        'source_sha256':source_sha,'artifact_sha256':artifacts,
        'counts':value['comparison']['counts'] if success else None,
        'source_gaps':value['source_bindings']['source_gaps'] if success else 'not_verified',
        'claim':'Internal saved-record consistency only, not semantic, clinical, bilingual or scoring validation.',
        'adopted':False,'c24_semantic_boundary_resolved':False,'semantic_interpretation_passes':0,
        'new_numeric_scores':None,'historical_regrades':0,'independent_holdout_labels_read':False,
        'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'recorded_budget':{'same_cap_usd':'50.000000','estimated_reserved_usd':'39.923258',
            'remaining_usd':'10.076742','fresh_accounting_or_authority':False},
        'next_proposal_started':False,'no_retry_or_automatic_successor':True}
    exclusive(OUTPUTS['completion'],receipt)
    print(json.dumps({k:receipt[k] for k in ('status','tests_passed','tests_failed','tests_unrun',
        'selected_files','selected_file_size_bytes','elapsed_seconds','failure')},indent=2))
    return 0 if success else 1


if __name__=='__main__':
    raise SystemExit(main())
