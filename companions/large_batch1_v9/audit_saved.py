"""Saved-only quantitative description after complete source-bound inspection."""
from pathlib import Path
import hashlib,json
from . import plan
W=plan.WORK
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda n:json.loads((W/n).read_text())
def main():
 assert not (W/'AUDIT.json').exists();v=read('VERIFICATION.json');i=read('INSPECTION.json');r=read('REPORT.json');c=read('CLOSEOUT.json')
 assert v['closed_replay_equal'] and v['report_equal'] and i['all_actual_answers_reviews_rationales_invalids_inspected'] and i['all_candidate_raw_envelopes_routing_usage_inspected']
 for k,p in [('closeout_sha256','CLOSEOUT.json'),('verification_sha256','VERIFICATION.json'),('report_sha256','REPORT.json')]:assert i[k]==sha(W/p)
 out={'request_outcomes':c['request_outcomes'],'accepted_candidates':c['accepted_new_candidates'],'review_counts':r['counts'],'pair_gap_counts':r['pair_gap_counts'],'common_matched_families':r['common_matched_families'],'all_critical_flags':r['critical_counts_by_domain'],'models':r['models'],'continuation_permitted_by_substantive_inspection':i['continuation_permitted'],'automatic_semantic_pass':False,'source_sha256':{p:sha(W/p) for p in ('CLOSEOUT.json','VERIFICATION.json','REPORT.json','INSPECTION.json')},'new_provider_calls':0,'historical_scores_changed':False}
 with (W/'AUDIT.json').open('x') as f:json.dump(out,f,ensure_ascii=False,indent=2)
 print(json.dumps({k:out[k] for k in ('request_outcomes','accepted_candidates','review_counts','pair_gap_counts','all_critical_flags','continuation_permitted_by_substantive_inspection')}))
if __name__=='__main__':main()
