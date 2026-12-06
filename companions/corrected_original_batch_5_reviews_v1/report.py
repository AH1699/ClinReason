"""Additive view of original plus previously unsent grades, never a regrade."""
from copy import deepcopy
from companions.corrected_original_batch_5_unsent_v1 import report as original
from . import native as n
def build(c):
 old=n.read(n.preceding.WORK/'CLOSEOUT.json');combined=deepcopy(old)
 assert not {r['slot']['id'] for r in old['records']}&{r['slot']['id'] for r in c['records']}
 combined['records']+=c['records'];combined['review_outcomes']+=c['review_outcomes']
 out=original.build(combined);out.update(original_scores_unchanged=True,original_closeout_sha256=n.old.binding.digest(n.preceding.WORK/'CLOSEOUT.json'),continuation_only_outcomes=c['request_outcomes'],same_original_answers_and_payloads=True)
 return out
def render(r,c):return original.render(r,c)
