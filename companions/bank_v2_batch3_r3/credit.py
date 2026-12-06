"""Advisory account observations; price freshness remains an independent hard check."""
import time
from .common import require,save

def price_freshness(prices,now):
    require(prices['observed_at']<=now<prices['expires_at'],'price_evidence_expired')

def compare(observation,required_micro,now):
    b=observation if isinstance(observation,dict) else {};warnings=[]
    valid=b.get('provider')=='openrouter' and b.get('state')=='observed' and type(b.get('remaining_micro')) is int
    if not valid:warnings.append('openrouter_credit_unavailable')
    else:
        try:fresh=b['observed_at']<=now<b['expires_at']<=b['observed_at']+900
        except (KeyError,TypeError):fresh=False
        if not fresh:warnings.append('openrouter_credit_expired_or_invalid_time')
        if b['remaining_micro']<required_micro:warnings.append('openrouter_credit_below_reserve')
    return {'mode':'advisory','required_reserve_micro':required_micro,'observed_remaining_micro':b.get('remaining_micro') if valid else None,'warnings':warnings,'continue':True,'checked_at':now}

def observe_and_save(observer,path,required_micro,now=None):
    try:b=observer()
    except Exception as exc:
        b={'provider':'openrouter','state':'unavailable','error_class':type(exc).__name__,'observed_at':time.time(),'paid_calls':0}
    if not isinstance(b,dict):b={'provider':'openrouter','state':'unavailable','error_class':'InvalidObservation','paid_calls':0}
    check=compare(b,required_micro,time.time() if now is None else now)
    save(path,{'observation':b,'comparison':check})
    return b,check
