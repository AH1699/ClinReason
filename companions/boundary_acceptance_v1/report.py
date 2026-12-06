from collections import Counter
import json
def build(c):
 return {'rows':[{'slot_id':r['slot']['id'],'level':r['assessment']['level'],'assessment':r['assessment']} for r in c['records']], 'counts':dict(Counter('numeric' if r['assessment']['level'] is not None else 'reviewed_null' for r in c['records'])),'semantic_pass':False,'historical_scores_changed':False}
def render(r,c):return json.dumps(r,ensure_ascii=False,indent=2)+'\n'
