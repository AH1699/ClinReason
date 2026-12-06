import json
from companions.comparable_panel_v1 import report as parent
build=parent.build
def render(r,c):
 r=json.loads(json.dumps(r,sort_keys=True));c=json.loads(json.dumps(c,sort_keys=True));r['cohorts']={k:r['cohorts'][k] for k in ('full10','predeclared_common7')}
 return parent.render(r,c)+'\nOriginal first Argon request remains unknown and excluded; current unit contains only75 verified-unsent positions. Its earlier25dollar hold remains protected separately within the fresh allowance.\n'
