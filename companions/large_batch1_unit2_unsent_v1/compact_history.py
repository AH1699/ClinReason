"""Exact event-prefix binding without embedding every old event in each manifest.

All original rows stay in the book. The complete prefix is hashed every check;
full chain validation occurs when the read-only prior snapshot is created.
"""
from pathlib import Path
import hashlib,json,sqlite3
from benchmark.partner_beta.unified_epoch_store_v1 import require,sha
from .source_verification import digest


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()


def state(tables):
    value=json.loads(json.dumps(tables))
    for row in value['epoch']:row['authority']=sha(json.loads(row['authority']))
    return value


def prefix(db,limit=None,validate=False):
    h=hashlib.sha256();count=0;previous='0'*64;last_state=None
    query='SELECT * FROM events'+(' WHERE seq<=?' if limit is not None else '')+' ORDER BY seq'
    for raw in db.execute(query,() if limit is None else (limit,)):
        row=dict(raw);count+=1
        require(row['seq']==count,'Event sequence gap')
        if validate:
            require(row['previous']==previous and row['digest']==sha({'previous':previous,'body':row['body']}),'Audit chain mismatch')
            last_state=json.loads(row['body'])['state']
        previous=row['digest'];h.update(canonical(row));h.update(b'\n')
    result={'count':count,'sha256':h.hexdigest(),'last_digest':previous}
    if validate:result['last_state']=last_state
    return result


def snapshot(book):
    path=Path(book).resolve()
    require(not any(Path(str(path)+s).exists() for s in ('-wal','-journal')),'Unclosed book journal')
    before=digest(path)
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        tables={t:[dict(r) for r in db.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in ('epoch','units','requests')}
        p=prefix(db,validate=True);current=state(tables);last=p.pop('last_state')
        require(last==current if p['count'] else not tables['units'] and not tables['requests'],'Prior state differs from complete audit')
        p['state_sha256']=sha(current);db.rollback()
    require(digest(path)==before,'Book changed during read-only snapshot')
    return {'format':'compact-exact-event-prefix-v1','book_sha256':before,'tables':tables,'event_prefix':p}


def verify_prefix(db,expected):
    got=prefix(db,expected['count'])
    require(got=={k:expected[k] for k in ('count','sha256','last_digest')},'Prior event prefix changed')


def audit_tail(db,expected,current_state):
    verify_prefix(db,expected);previous=expected['last_digest'];last=None;seq=expected['count']
    for raw in db.execute('SELECT * FROM events WHERE seq>? ORDER BY seq',(seq,)):
        row=dict(raw);seq+=1
        require(row['seq']==seq and row['previous']==previous and row['digest']==sha({'previous':previous,'body':row['body']}),'New audit tail mismatch')
        previous=row['digest'];last=json.loads(row['body'])['state']
    require(last==current_state if last is not None else expected['state_sha256']==sha(current_state),'State differs from append-only audit')
