from . import plan
from companions.broader_wave_reporting_v1 import report as shared
def build(c):return shared.build(c,plan.build(),plan.reporting_bank())
def render(r,c):return shared.render(r,c)
