"""Additive read-only report correction; no scoring or execution-policy change."""
from copy import deepcopy
import json
from . import saved_extension_report_v1 as prior

e=prior.e;r=prior.r
VERSION='saved-extension-v2-ordered-consistent-report'
CATEGORY_ORDER=tuple(r.reporting.CATEGORIES)


def consistent_accepted(execution):
    for row in execution['snapshot']['requests']:
        if row['state']=='accepted':
            r.require('failure' in row and row['failure'] is None,
                'Accepted result must explicitly have no failure')


def ordered(value):
    """JSON objects may be reordered by storage; the catalog list is durable."""
    r.require(value['version']==VERSION and value['category_order']==list(CATEGORY_ORDER),
        'Exact report version and catalog order required')
    result=deepcopy(value)
    for scope in ('extension','cumulative','full_panel'):
        bank=result[scope]['categories']
        r.require(type(bank) is dict and set(bank)==set(CATEGORY_ORDER),'Exact category set required')
        result[scope]['categories']={cat:bank[cat] for cat in CATEGORY_ORDER}
    return result


def upgrade(value):
    r.require(value['version']==prior.VERSION,'Original authenticated report version required')
    return ordered({**value,'version':VERSION,'category_order':list(CATEGORY_ORDER)})


def accepted_outcomes(plan,execution):
    consistent_accepted(execution)
    return prior.accepted_outcomes(plan,execution)


def analyze(plan,terminal,baseline,old_plan,old_terminal):
    consistent_accepted(terminal);consistent_accepted(old_terminal)
    return upgrade(prior.analyze(plan,terminal,baseline,old_plan,old_terminal))


def replay():
    """Retain the original closed journal/source replay; do not enroll or send."""
    from . import saved_extension_live_v1 as live
    paths=(live.TERMINAL,'data/audit/saved_judge_live_v3_terminal.json')
    before={path:e.p.digest(e.p.ROOT/path) for path in paths}
    for path in paths:consistent_accepted(e.p.read(e.p.ROOT/path))
    value=live.replay()  # All original frozen-source, closed-store and grade checks.
    r.require(before=={path:e.p.digest(e.p.ROOT/path) for path in paths} and
        value['terminal_sha256']==before[live.TERMINAL],'Closed records changed during replay')
    return upgrade(value)


def dumps(value):
    # This serializer writes catalog order, not alphabetical category keys.
    return json.dumps(ordered(value),ensure_ascii=False,sort_keys=False,indent=2)+'\n'


def render(value,language='en'):
    return prior.render(ordered(value),language)
