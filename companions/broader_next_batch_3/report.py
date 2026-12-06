from . import plan
from companions.broader_next_reporting_v3 import report as common
import json
def build(closeout):
    panel=json.loads((plan.ROOT/'work/broader-next-v3/PANEL.json').read_bytes())
    return common.build(panel,[closeout])
def render(report,closeout):
    return common.render(report)
