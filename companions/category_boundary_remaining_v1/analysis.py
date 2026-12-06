"""Derived canonical four-review view; parent results remain unchanged."""
from companions.category_boundary_v1 import analysis as original_analysis
from . import native as n

def analyze(closeout):
    n.require(closeout['planned_requests']==3 and not closeout['historical_scores_changed'],'Fixed three-call continuation')
    parent=n.read(n.preceding.WORK/'CLOSEOUT.json')
    view={'planned_requests':4,'historical_scores_changed':False,'groups':parent['groups']+closeout['groups']}
    result=original_analysis.analyze(view)
    result.update(version='category-boundary-remaining-v1-analysis',
        source_closeouts={'original_sha256':n.sha(parent),'continuation_sha256':n.sha(closeout)},
        original_uncertain_position_excluded=0,canonical_planned_reviews=4,
        continuation_planned_reviews=3,parent_report_unchanged=True)
    return result
