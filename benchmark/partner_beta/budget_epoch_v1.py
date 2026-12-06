"""Prospective allowance registry, separate from all closed execution ledgers.

This registers a grant only. It has no provider transport, dispatch or release
operation. A future bounded runner must implement tested atomic reservations and
no-resend checks against both epochs before it can use this allowance.
"""
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
import fcntl,hashlib,json,os,sqlite3,tempfile


def require(ok,message):
    if not ok:raise ValueError(message)


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(manifest,root):
    require(manifest['format']=='prospective-budget-epoch-v1' and manifest['fresh_allowance_usd']=='100.00','Exact refreshed grant')
    require(manifest['unused_old_balance_rolled_over_usd']=='0.00' and manifest['prior_holds_released'] is False,'No rollover or release')
    require(manifest['actual_charges_unknown'] is True and manifest['paid_runner_installed'] is False,'Registration is not payment authority for an unbounded runner')
    require(bool(manifest['effective_at']) and bool(manifest['owner_authority']['quote']) and bool(manifest['owner_authority']['source_chat']),'Prospective authority boundary')
    inv=manifest['preceding_hold_inventory']
    require(all(type(x['held_micro']) is int and x['held_micro']>0 for x in inv),'Nonnegative protected inventory')
    require(sum(x['held_micro'] for x in inv)==67420000,'Preserve every preceding hold')
    require(manifest['preceding_retained_usd']=='67.42' and manifest['older_separate_liabilities_usd']=='81.253258','Separate old exposures')
    require(Decimal(manifest['combined_preceding_exposure_usd'])==Decimal('67.42')+Decimal('81.253258'),'No double-counting or erased liability')
    for name,sha in manifest['protected_source_hashes'].items():
        path=(Path(root)/name).resolve();require(path.is_relative_to(Path(root).resolve()),'Local source path')
        require(digest(path)==sha,'Protected source changed: '+name)
    return manifest


def install(path,manifest,root,lock_paths,*,before_publish=lambda:None):
    """Exclusive, durable, no-overwrite publication. Never edits an old database."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with ExitStack() as stack:
        for name in sorted(map(str,lock_paths)):
            lock=stack.enter_context(open(name,'rb'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        validate(manifest,root);require(not path.exists(),'Epoch already installed; never replace it')
        fd,temp=tempfile.mkstemp(prefix='.epoch-',suffix='.sqlite',dir=path.parent);os.close(fd)
        try:
            with sqlite3.connect(temp) as db:
                db.execute('PRAGMA synchronous=FULL')
                db.execute('CREATE TABLE grant (id TEXT PRIMARY KEY, manifest TEXT NOT NULL, sha256 TEXT NOT NULL)')
                raw=json.dumps(manifest,sort_keys=True,separators=(',',':'))
                db.execute('INSERT INTO grant VALUES (?,?,?)',(manifest['epoch_id'],raw,hashlib.sha256(raw.encode()).hexdigest()))
                db.commit()
            before_publish();validate(manifest,root)
            os.link(temp,path)  # Atomic and refuses an existing target.
            directory=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(directory)
            finally:os.close(directory)
        finally:
            if os.path.exists(temp):os.unlink(temp)
    return snapshot(path,root)


def snapshot(path,root):
    path=Path(path).resolve()
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
        rows=db.execute('SELECT id,manifest,sha256 FROM grant').fetchall()
    require(len(rows)==1,'One grant per epoch')
    ident,raw,sha=rows[0];require(hashlib.sha256(raw.encode()).hexdigest()==sha,'Grant record changed')
    m=validate(json.loads(raw),root);require(ident==m['epoch_id'],'Epoch identity changed')
    return {'format':'budget-epoch-registration-snapshot-v1','epoch_id':ident,'effective_at':m['effective_at'],
            'fresh_allowance_usd':'100.00','new_reservations_usd':'0.00','available_usd':'100.00',
            'preceding_retained_usd':'67.42','older_separate_liabilities_usd':'81.253258',
            'combined_retained_exposure_usd':'148.673258','unused_old_balance_rolled_over_usd':'0.00',
            'actual_charges_unknown':True,'prior_holds_released':False,'paid_runner_installed':False,
            'registration_only':True,'source_manifest':m,'manifest_sha256':sha,'ledger_sha256':digest(path)}
