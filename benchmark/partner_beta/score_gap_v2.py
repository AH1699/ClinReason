"""Additive explanation of accepted saved grades; never an execution route.

Reuse v1's arithmetic and evidence conventions, but retain all eighteen cells,
including the original timing-rejected stage. No history discovery or replay.
"""
from copy import deepcopy
from fractions import Fraction
import base64
import hashlib
import json
from pathlib import Path

from . import score_gap_v1 as old

r, attention, require = old.r, old.attention, old.require
ROOT = r.ROOT
VERSION = 'matched-criterion-score-gap-v2-saved-only'
PLAN = 'data/audit/score_gap_v2_plan.json'
READOUT = 'data/audit/saved_extension_report_v2_readout.json'
BASE = old.INTEGRATED
PRIOR_READOUT = 'data/audit/score_gap_v1_readout.json'
EXT_PLAN = 'data/proposals/saved_answer_extension_v1_plan.json'
EXT_TERMINAL = 'data/audit/saved_extension_v1_terminal.json'
SCOPE = 'data/audit/s98_beta_scope_decision_v1.json'
BUDGET = 'data/audit/s54_s57_format_mapping_v1_verified.json'
BUDGET_SHA = 'a37ff6b424a1205f7ba117d3c5498596aad75b5d00014b3405a450c87143fb41'
ANCHOR = 'data/audit/provider_installation_v6_verified.json'
ANCHOR_SHA = '5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787'
RECEIPT = 'data/audit/saved_extension_report_v2_verified.json'
RECEIPT_SHA = '1b88f807b89d8c07088b530a4e58946c29286730bda3e92edfe1275bbb25892d'
LANGUAGES, STAGES = old.LANGUAGES, old.STAGES
ADDED = ('HC-MT-MEDSAFE-013', 'HC-MT-MEDSAFE-014', 'HC-MT-REASON-014',
         'HC-MT-REASON-015', 'HC-MT-TRIAGE-017', 'HC-MT-TRIAGE-018')
PRIOR = old.integrated.FAMILIES
ALL = tuple(sorted(ADDED + PRIOR))
MODELS = {'baseline': 'MiniMax-M3.1-Flash', 'candidate': 'gemini-3.5-flash-lite',
          'judge': 'gemini-3.8-flash'}
exact, fraction = attention.exact, attention.fraction


class Sources:
    """Fixed selected-file reader. Original recorded digests are the authority."""
    def __init__(self):
        self.pins = {}; self.cache = {}; self.used = {}; self.bytes = 0

    def bind(self, path, digest):
        require(path not in self.pins or self.pins[path] == digest, 'Conflicting source binding: '+path)
        self.pins[path] = digest

    def read(self, path, digest=None, *, binary=False):
        p = Path(path)
        require(not p.is_absolute() and '..' not in p.parts and not any(
            x.startswith('.env') for x in p.parts), 'Unsafe evidence path')
        if digest is not None: self.bind(path, digest)
        require(path in self.pins, 'No recorded source hash: '+path)
        if path not in self.cache:
            p = ROOT/path; before = p.stat()
            require(not p.is_symlink() and before.st_size <= 33554432, 'Source type/size limit')
            require(len(self.used) < 256 and self.bytes + before.st_size <= 134217728, 'Selected source budget')
            raw = p.read_bytes(); after = p.stat()
            identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
            require(identity(before) == identity(after), 'Source changed during read: '+path)
            require(hashlib.sha256(raw).hexdigest() == self.pins[path], 'Source bytes changed: '+path)
            self.cache[path] = raw; self.used[path] = self.pins[path]; self.bytes += len(raw)
        return self.cache[path] if binary else json.loads(self.cache[path])

    def proof(self, path, pointer=''):
        self.read(path, binary=True)
        return {'path':path, 'sha256':self.pins[path], 'pointer':pointer}

    def resolve(self, proof):
        value = self.read(proof['path'], proof['sha256'])
        return old._pointer(value, proof['pointer']) if proof['pointer'] else value


def source_set():
    s = Sources()
    anchor = s.read(ANCHOR, ANCHOR_SHA)
    for p, h in anchor['inherited_protected_sha256'].items(): s.bind(p, h)
    receipt = s.read(RECEIPT, RECEIPT_SHA)
    for field in ('inherited_protected_sha256', 'artifact_sha256'):
        for p, h in receipt[field].items(): s.bind(p, h)
    for p in ('data/audit/score_gap_v1_verified.json', old.PRIOR):
        prior = s.read(p)
        for field in ('artifact_sha256', 'protected_sha256', 'record_bound_baseline_sha256'):
            for q, h in prior.get(field, {}).items(): s.bind(q, h)
    budget = s.read(BUDGET, BUDGET_SHA)['actual_budget']
    require(len(budget['actual_ledger_file_sha256']) == 24, 'Known ledger set differs')
    for p, h in budget['actual_ledger_file_sha256'].items(): s.read(p, h, binary=True)
    for p, h in budget['evidence_sha256'].items(): s.read(p, h, binary=True)
    require(budget['cost']['estimated_reserved_total_usd'] == '39.923258' and
            budget['cost']['remaining_usd'] == '10.076742' and
            budget['cost']['original_five_dollar_reservation_retained'], 'Recorded budget differs')
    for p in ('benchmark/scoring_s26.py', 'benchmark/scoring_s36.py',
              'scripts/beta_report_s99.py', 'benchmark/partner_beta/runner.py',
              'benchmark/partner_beta/score_gap_v1.py', 'benchmark/partner_beta/case_attention_v1.py',
              'benchmark/partner_beta/gemini_primary_refs_v2.py', 'scripts/evidence_refs_s65.py',
              'config/scoring_s36_common_judge.txt', 'config/scoring_s36_evidence_contract.txt'):
        s.read(p, binary=True)
    s.read(receipt['timing_receipt']['path'], receipt['timing_receipt']['sha256'])
    return s, budget


def profile_checks(s, base, view, plans):
    profiles = base['model_specific_candidate_settings']; protocols = base['protocols']
    for side, model in (('baseline', MODELS['baseline']), ('matched_candidate', MODELS['candidate'])):
        p = protocols[side]
        require(p['candidate_model'] == model and p['judge'] == MODELS['judge'] and
                r.sha(profiles[side]) == p['candidate_settings_sha256'], 'Candidate/protocol settings drift')
    require(protocols['matched_candidate'] == view['protocol'] and
            protocols['baseline']['judge_settings_sha256'] == view['protocol']['judge_settings_sha256'] and
            protocols['baseline']['scorer_sha256'] == view['protocol']['scorer_sha256'], 'Judge/scorer mismatch')
    expected = r.sha({p:s.pins[p] for p in ('benchmark/scoring_s36.py', 'scripts/beta_report_s99.py',
                                          'benchmark/partner_beta/runner.py')})
    require(expected == view['protocol']['scorer_sha256'], 'Frozen scorer source mismatch')
    conditions = view['comparison_conditions']
    s.read(conditions['source'], conditions['source_sha256'])
    require(conditions == base['frozen_design_conditions'] and not conditions['candidate_settings_identical'] and
            not conditions['numeric_comparison_eligible'] and conditions['design_compatibility_only'] and
            conditions['exact_judge_settings_and_scorer'], 'Original comparison restriction changed')
    metadata = None
    for plan in plans:
        imp = plan['import_snapshot']
        require(imp['protocol'] == view['protocol'] and imp['candidate_settings'] == profiles['matched_candidate'] and
                imp['fixture_only'] is False and imp['new_calls'] == 0 and
                imp.get('candidate_generation', False) is False, 'Import protocol differs')
        for c in imp['candidates']:
            require(c['historical_state'] == 'accepted_consumed' and not c['resend_permitted'] and
                    c['cell']['candidate_model'] == MODELS['candidate'] and
                    c['context']['model'] == c['context']['payload']['model'] == MODELS['candidate'] and
                    c['candidate_settings'] == profiles['matched_candidate'], 'Accepted saved candidate identity differs')
            source = c['source']
            require(source['body_eof'] and source['http_status'] == 200 and
                    source['context_sha256'] == r.sha(c['context']) and
                    source['payload_canonical_sha256'] == r.sha(c['context']['payload']) and
                    source['accepted_answer_sha256'] == r.sha(c['result']), 'Saved answer/context binding differs')
        for job in plan['requests']:
            p = job['payload']; now = {k:deepcopy(v) for k,v in p.items()
                if k not in ('input','response_format','system_instruction')}
            require(p['model'] == MODELS['judge'] and r.sha(p) == job['payload_sha256'], 'Judge payload binding differs')
            if metadata is None: metadata = now
            require(now == metadata, 'Judge generation metadata differs')
    return {'candidate_profiles':deepcopy(profiles), 'protocols':deepcopy(protocols),
            'judge_request_parameters':metadata, 'comparison_conditions':deepcopy(conditions),
            'unrecorded_parameters_not_invented':True,
            'saved_import_authority_not_fresh_provider_verification':True}


def check_rubric(s, binding, packet):
    family = s.resolve(s.proof(binding['case_path'], binding['case_pointer']))
    anchors = s.read(binding['anchor_path'])
    anchor_family = old._pointer(anchors, binding['anchor_pointer'])
    lang, stage = packet['language'], packet['scoring_stage']
    require(r.scorer.variant_hash(family, lang) == packet['case_content_hash'] == binding['case_hashes'][lang],
            'Case variant binding differs')
    turn = next(x for x in family['variants'][lang]['turns'] if x['stage_id'] == stage)
    labels = {k:deepcopy(turn[k]) for k in ('stage_id','critical_requirements','critical_errors')}
    expected = [{'stage_id':stage,'requirement_index':i,'requirement':req,**anchor_family['stages'][stage][i-1]}
                for i,req in enumerate(labels['critical_requirements'],1)]
    require(packet['turn_labels'] == [labels] and packet['criterion_anchors'] == expected and
            packet['level_definitions'] == anchors['levels'] and
            packet['transcript'][0 if stage == 'initial' else 2]['content'] == turn['user'],
            'Original rubric/descriptor/case text mismatch')
    return family, anchor_family


def reconstruct(stages, score, fid):
    if score is None:
        require(set(stages) != set(STAGES), 'Missing score has both accepted stages')
        return None
    require(set(stages) == set(STAGES), 'Score lacks accepted stages')
    _, calculated = r.scorer.combine(stages['initial']['value'], stages['update']['value'],
                                    old._full({st:x['packet'] for st,x in stages.items()}), attention.POLICY)
    require(calculated == score, 'Frozen arithmetic does not equal stored score')
    details = [{'stage':st, 'criteria':[{'criterion_id':f'{fid}/{st}/{x["requirement_index"]}',
        'requirement_index':x['requirement_index'],'status':x['status']} for x in stages[st]['value']['criterion_assessments']],
        'errors':[{k:e[k] for k in ('error_id','severity')} for e in stages[st]['value']['critical_errors']],
        'source':stages[st]['proof']} for st in STAGES]
    return attention.arithmetic(details, score)


def delta_credit(baseline, candidate, maximum):
    if candidate is None: return None
    lo = lambda status: Fraction(str(attention.POLICY['criterion_credit'].get(status,0)))
    hi = lambda status: Fraction(str(attention.POLICY['criterion_credit'].get(status,1)))
    lower, upper = maximum*(lo(candidate)-hi(baseline)), maximum*(hi(candidate)-lo(baseline))
    return {'lower':exact(lower),'upper':exact(upper),'point':exact(lower) if lower == upper else None}


def build(s):
    base, view, prior = s.read(BASE), s.read(READOUT), s.read(PRIOR_READOUT)
    require(view['fixture_only'] is False and view['version'] == 'saved-extension-v2-ordered-consistent-report' and
            view['ranking'] is None and not view['missing_is_zero'] and not view['coverage_policy_adopted'],
            'Accepted measured policy required')
    sources = [(old.READY, s.read(old.READY)['record']['plan'], old.TERMINAL, s.read(old.TERMINAL), False),
               (EXT_PLAN, s.read(EXT_PLAN), EXT_TERMINAL, s.read(EXT_TERMINAL), True)]
    measurements = profile_checks(s, base, view, [x[1] for x in sources])
    binding_map = {b['family_id']:b for b in s.read(SCOPE)['family_bindings'] if b['family_id'] in ALL}
    require(set(binding_map) == set(ALL), 'Nine fixed family bindings required')
    for binding in binding_map.values():
        for k in ('case','anchor','provenance'): s.read(binding[k+'_path'], binding[k+'_file_sha256'])
    baseline = base['baseline']
    bc = {(x['criterion_id'],x['language']):x for x in baseline['criterion_evidence']}
    bs = {(x['family_id'],x['language'],x['stage']):x for x in baseline['stage_safety']}
    gc = {(x['criterion_id'],x['language']):x for x in [*base['matched']['criterion_evidence'],*view['accepted_criteria']]
          if x['state'] == 'valid'}
    gs = {(x['family_id'],x['language'],x['stage']):x for x in [*base['matched']['stage_safety'],*view['accepted_stage_safety']]}
    material = {(fid,lang):{'baseline':{},'gemini':{}} for fid in ALL for lang in LANGUAGES}
    criteria, stages, seen, family_meta = [], [], set(), {}
    for plan_path, plan, terminal_path, terminal, extension in sources:
        snap = terminal['snapshot']; prefix = '/record/plan' if plan_path == old.READY else ''
        require(terminal['test_only'] is False and snap['unit']['closed'] is True and
                snap['unit']['manifest_sha256'] == r.sha(plan) and snap['planned'] == len(plan['requests']) == len(snap['requests']),
                'Closed plan/result binding differs')
        candidates = {c['row']['id']:c for c in plan['import_snapshot']['candidates']}
        for pos,(job, rec) in enumerate(zip(plan['requests'],snap['requests'])):
            pkt = job['packet']; fid = job['row']['cell_id'].split('__')[0]
            lang, stage = pkt['language'],pkt['scoring_stage']; key = fid,lang; skey = fid,lang,stage
            require(fid in (ADDED if extension else PRIOR) and key in material and skey not in seen and
                    rec['position'] == pos and rec['id'] == job['prospective_request_id'] and
                    rec['payload_sha256'] == job['payload_sha256'] == r.sha(job['payload']), 'Stage binding mismatch')
            seen.add(skey)
            for dep in job['row']['dependencies']:
                c = candidates[dep]; index = 1 if c['row']['stage'] == 'initial' else 3
                require(pkt['transcript'][index]['content'] == c['result']['text'], 'Judge did not receive saved accepted answer')
            binding = binding_map[fid]; family, anchors = check_rubric(s, binding, pkt)
            family_meta[fid] = {'category':binding['category'], 'newly_added':extension,
                'source_refs':deepcopy(family['source_refs']), 'anchor_evidence_url':anchors['evidence_url'],
                'evidence_note':anchors['evidence_note'], 'review_question':anchors['review_question'],
                'limitations':deepcopy(binding['limitations']),
                'case_source':s.proof(binding['case_path'], binding['case_pointer']),
                'anchor_source':s.proof(binding['anchor_path'], binding['anchor_pointer']),
                'provenance_source':s.proof(binding['provenance_path'], binding['provenance_pointer'])}
            bp = bs[skey]['evidence']; outcome = s.read(bp['path'],bp['sha256'])
            request = s.read(bp['request_path'],bp['request_sha256']); bpacket = request['context']['packet']
            bvalue = outcome['result']
            require(outcome['status'] == 'accepted' and outcome['job_id'] == request['row']['id'] and
                    outcome['raw_sha256'] == bp['raw_sha256'] and r.sha(bpacket) == bp['packet_sha256'] and
                    request['row']['stage'] == stage and request['context']['model'] == MODELS['judge'] and
                    {k:v for k,v in bpacket.items() if k!='transcript'} == {k:v for k,v in pkt.items() if k!='transcript'},
                    'Baseline accepted packet/rubric mismatch')
            # Actual historical judge settings, not the current local configuration.
            settings = old.integrated.old.p.settings(request['context'], 'judge')
            require(settings['generation'] == {k:v for k,v in job['payload'].items()
                if k not in ('model','input','system_instruction','response_format')}, 'Judge generation settings differ')
            require(r.sha({st:settings for st in STAGES}) == view['protocol']['judge_settings_sha256'], 'Judge settings digest differs')
            r.scorer.validate(bvalue,bpacket)
            material[key]['baseline'][stage] = {'packet':bpacket,'value':bvalue,'proof':s.proof(bp['path'],'/result')}
            rp = s.proof(terminal_path,f'/snapshot/requests/{pos}')
            pp = s.proof(plan_path,f'{prefix}/requests/{pos}/packet')
            val = None
            if rec['state'] == 'accepted':
                require(rec['failure'] is None, 'Accepted result carries failure')
                cap = rec['capture']; raw = base64.b64decode(cap['raw_base64'],validate=True)
                require(cap['complete'] and cap['status'] == 200 and hashlib.sha256(raw).hexdigest() == cap['raw_sha256'],
                        'Accepted raw capture differs')
                val,bill,issue = old.judges.decode(plan,job,200,raw)
                require(issue is None and val == rec['value'] and bill == rec['billing'], 'Accepted value/capture differs')
                proof = {'unit_id':terminal['unit_id'],'position':pos,'request_id':rec['id'],
                         'payload_sha256':rec['payload_sha256'],'raw_sha256':cap['raw_sha256']}
                require(gs[skey]['evidence'] == proof, 'Accepted stage provenance differs')
                material[key]['gemini'][stage] = {'packet':pkt,'value':val,'proof':dict(rp,pointer=rp['pointer']+'/value')}
            else:
                require(extension and skey == ('HC-MT-TRIAGE-018','zh-Hans','update') and rec['state'] == 'rejected' and
                        json.loads(rec['failure'])['phase'] == 'post_response_time_guard' and skey not in gs,
                        'Original timing rejection changed')
                # Deliberately do not decode/regrade the rejected HTTP 200 capture.
            stages.append({'family_id':fid,'language':lang,'stage':stage,'state':rec['state'],
                'failure':rec['failure'],'candidate_record':rp,'rubric_packet':pp,
                'baseline_record':s.proof(bp['path'],'/result'),
                'baseline_critical_errors':deepcopy(bvalue['critical_errors']),
                'gemini_critical_errors':None if val is None else deepcopy(val['critical_errors']),
                'baseline_observations':deepcopy(bvalue.get('dimension_observations',[])),
                'gemini_observations':None if val is None else deepcopy(val.get('dimension_observations',[]))})
            for i,(anchor,bgrade) in enumerate(zip(pkt['criterion_anchors'],bvalue['criterion_assessments']),1):
                cid = f'{fid}/{stage}/{i}'; bk = bc[cid,lang]; grade = None if val is None else val['criterion_assessments'][i-1]
                require(bk['state'] == 'valid' and bk['status'] == bgrade['status'] and
                        s.resolve(bk['evidence']) == bgrade and r.sha(bgrade) == bk['evidence']['assessment_sha256'],
                        'Baseline criterion label/evidence differs')
                if grade is not None:
                    require(gc[cid,lang]['state'] == 'valid' and gc[cid,lang]['status'] == grade['status'] and
                            gc[cid,lang]['evidence'] == gs[skey]['evidence'], 'Accepted criterion label differs')
                else: require((cid,lang) not in gc, 'Rejected stage promoted to criterion')
                maximum = 100*Fraction(str(attention.POLICY['stage_weights'][stage]))/len(pkt['criterion_anchors'])
                candidate_status = None if grade is None else grade['status']
                criteria.append({'criterion_id':cid,'family_id':fid,'language':lang,'stage':stage,'requirement_index':i,
                    'newly_added':extension,'requirement':anchor['requirement'],
                    'anchors':{k:anchor[k] for k in ('met','partial','missed','acceptable_equivalent')},
                    'baseline_status':bgrade['status'],'gemini_status':candidate_status,
                    'different':None if grade is None else bgrade['status'] != candidate_status,
                    'weighted_maximum':exact(maximum), 'credit_delta':delta_credit(bgrade['status'],candidate_status,maximum),
                    'baseline_evidence':deepcopy(bk['evidence']),
                    'gemini_evidence':rp if grade is None else dict(rp,pointer=rp['pointer']+f'/value/criterion_assessments/{i-1}'),
                    'rubric_evidence':dict(pp,pointer=pp['pointer']+f'/criterion_anchors/{i-1}'),
                    'missing_reason':None if grade is not None else 'original_post_response_time_guard_rejection'})
    require(len(seen) == 36 and len(criteria) == 108 and sum(x['gemini_status'] is None for x in criteria) == 3,
            'Fixed planned denominator changed')
    cases = []
    for record in view['cumulative']['records']:
        fid,lang = record['family_id'],record['language']; key = fid,lang
        scores = {'baseline':record['baseline_score'],'gemini':record['new_score']}
        reconstruction = {side:reconstruct(material[key][side],value,fid) for side,value in scores.items()}
        selected = [x for x in criteria if (x['family_id'],x['language']) == key]
        numeric = all(x is not None and x['point'] is not None and not x['recorded_errors'] and not x['caps']
                      for x in reconstruction.values())
        raw = sum((fraction(x['credit_delta']['point']) for x in selected),Fraction()) if numeric else None
        stored = Fraction(str(scores['gemini']['point_score']))-Fraction(str(scores['baseline']['point_score'])) if numeric else None
        if numeric: require(raw == fraction(reconstruction['gemini']['point'])-fraction(reconstruction['baseline']['point']),
                            'Criterion delta does not reconcile')
        cases.append({**deepcopy(record),'newly_added':fid in ADDED,'reconstruction':reconstruction,
            'changed_criterion_count':sum(x['different'] is True for x in selected),
            'unavailable_criterion_count':sum(x['different'] is None for x in selected),
            'raw_criterion_delta':None if raw is None else exact(raw),
            'canonical_case_delta':None if stored is None else exact(stored),
            'rounding_residual':None if stored is None else exact(stored-raw),
            'numeric_attribution_available':numeric,
            'narrative_basis':'Arithmetic interpretation of saved judge labels, not independent clinical adjudication'})
    require({(x['family_id'],x['language']) for x in cases} == set(material) and len(cases) == 18, 'All eighteen cells required')
    # Prior six remain the same evidence, not a recomputed replacement artifact.
    for c in prior['cases']:
        now = next(x for x in cases if (x['family_id'],x['language']) == (c['family_id'],c['language']))
        require(c['baseline_score'] == now['baseline_score'] and c['gemini_score'] == now['new_score'] and
                c['raw_criterion_delta'] == now['raw_criterion_delta'] and c['rounding_residual'] == now['rounding_residual'],
                'Prior explanation/score differs')
    aggregations = []
    for scope in ('extension','cumulative'):
        subset = [c for c in cases if scope == 'cumulative' or c['newly_added']]
        families = {c['family_id']:c['category'] for c in subset}
        for category in (None,*r.reporting.CATEGORIES):
            members = [c for c in subset if category is None or c['category'] == category]
            for side,field in (('baseline','baseline_score'),('gemini','new_score')):
                bank = {(c['family_id'],c['language']):{'eligible':c[field] is not None,'score':c[field],
                    'category':c['category'],'reasons':[] if c[field] is not None else ['missing_accepted_prospective_stage']} for c in members}
                calculated = r.reporting.aggregate(bank,families,category)
                saved = view[scope]['overall'][side] if category is None else view[scope]['categories'][category][side]
                require(calculated == saved, 'Original category/overall aggregation differs')
                aggregations.append({'scope':scope,'category':category,'side':side,'original':deepcopy(saved),
                    'planned_conversation_weight':exact(Fraction(1,len(members))),
                    'planned_denominator':len(members),'renormalized_after_missing':False,
                    'display_rounding_residual':None if saved['point_exact'] is None else exact(
                        Fraction(saved['point_display'])-fraction(saved['point_exact']))})
    result = {'version':VERSION,'fixture_only':False,'six_added_families':list(ADDED),'prior_families':list(PRIOR),
        'models':deepcopy(MODELS),'measurement':measurements,'family_sources':family_meta,
        'criteria':sorted(criteria,key=lambda c:(c['family_id'],c['language'],STAGES.index(c['stage']),c['requirement_index'])),
        'cases':cases,'stages':stages,'aggregations':aggregations,
        'accepted_comparison':{k:deepcopy(view[k]) for k in ('extension','cumulative','full_panel','coverage','execution_counts')},
        'arithmetic_policy':deepcopy(attention.POLICY),'original_policy_preserved':True,
        'missing_is_zero':False,'interval_midpoint_used':False,'ranking':None,'same_provider_bias_measured':None,
        'clinical_validation':False,'bilingual_signoff':False,'confirmation_remains_exposed':True,
        'component_contrasts_used_for_scoring':False,'historical_scores_changed':False,
        'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'source_authority':s.proof(READOUT),'prior_report':s.proof(PRIOR_READOUT),
        'counts':{'planned_conversations':18,'gemini_complete':17,'baseline_complete':18,
            'planned_criterion_positions':108,'gemini_accepted_criteria':105,'missing_criterion_positions':3,
            'different_accepted_positions':sum(c['different'] is True for c in criteria),
            'same_accepted_positions':sum(c['different'] is False for c in criteria)}}
    return result


def safe(value):
    return str(value).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('|','&#124;').replace('\n',' ')


def link(proof, label):
    return f'[{safe(label)}]({ROOT/proof["path"]}) `'+proof.get('pointer','')+'`'


def q(value):
    if value is None: return '—'
    f = fraction(value)
    return str(f.numerator) if f.denominator == 1 else f'{f.numerator}/{f.denominator}'


def render(v, language):
    require(language in ('en','zh'), 'Unsupported report language')
    zh = language == 'zh'; t = lambda en,cn:cn if zh else en
    metric = lambda a: a['point_display'] if a['point_display'] is not None else (
        a['scoring_interval']['lower_display']+'–'+a['scoring_interval']['upper_display'] if a['scoring_interval'] else t('Withheld','不提供分数'))
    def point(score):
        if score is None: return t('Missing','缺失')
        return f'{score["point_score"]:.2f}' if score['point_score'] is not None else '–'.join(map(str,score['criterion_score_interval']))
    lines = [t('# Why the matched scores differ — extended saved evidence','# 相同病例为何分数不同：扩展实测说明'),'',
        t('This is an additive explanation, not a new benchmark run or regrading. All 18 planned conversations remain: Gemini has 17 complete scores; MiniMax has 18. The six newly added families are listed below.',
          '这份报告把已经保存的评分拆开说明，并未重新调用模型或改分。原计划的18段对话全部保留：Gemini有17段完整分数，MiniMax有18段。新增范围为下列六个病例族。'),'',
        ', '.join(v['six_added_families']),'',
        t('Candidates: `gemini-3.5-flash-lite` and `MiniMax-M3.1-Flash`; judge: `gemini-3.8-flash`. Same-provider judging bias is unmeasured. Differences below describe stored judge decisions, not established model ability, clinical correctness or a global ranking.',
          '受测模型为 `gemini-3.5-flash-lite` 与 `MiniMax-M3.1-Flash`，评分模型均为 `gemini-3.8-flash`。同供应商偏倚尚未测量。这里解释的是已记录的判分差异，不能据此认定模型真实能力、临床正确性或全球排名。'),'',
        link(v['source_authority'],t('Accepted comparison','已验收的实测比较'))+'; '+link(v['prior_report'],t('Earlier explanation, unchanged','前版说明，原件不变')),'',
        t('## Scores and missingness','## 分数和缺失'),'',
        t('| Scope | Category | Gemini | MiniMax | Planned |','| 范围 | 类别 | Gemini | MiniMax | 计划对话数 |'),'|---|---|---:|---:|---:|']
    for scope in ('extension','cumulative'):
        for cat in (None,*r.reporting.CATEGORIES):
            rows = {x['side']:x for x in v['aggregations'] if x['scope']==scope and x['category']==cat}
            label = t('Overall','总分') if cat is None else old.integrated.old.TOPICS[cat][int(zh)]
            lines.append(f'| {t(scope,{"extension":"新增六族","cumulative":"累计九族"}[scope])} | {label} | '+
                         metric(rows['gemini']['original'])+' | '+metric(rows['baseline']['original'])+f' | {rows["gemini"]["planned_denominator"]} |')
    lines += ['',t('TRIAGE-018 / zh-Hans / update was rejected by the original post-response timing rule, despite an HTTP 200 capture. Its three criterion grades and conversation score remain unavailable. Gemini overall and triage are withheld, not recalculated on the remaining 17 conversations. The full 68-conversation Gemini headline is also withheld.',
        'TRIAGE-018中文对话的更新阶段虽收到了HTTP 200响应，仍被当时的响应后时间规则拒收。该阶段三个条目的有效评分及整段对话分数继续缺失。因此不提供Gemini总分与分诊分数，也不会只取剩下17段重新计算。完整68段基准的Gemini总分同样不提供。'),'',
        t('Intervals, when present, express original scoring ambiguity—not confidence intervals. No midpoint, imputation, later coverage policy or score-target fitting is used.',
          '若原记录含区间，区间只表达判分歧义，并非统计置信区间。本报告不取中点、不补零、不套用后来的覆盖政策，也不按期望分数调分。'),'',
        t('## Recorded measurement settings','## 实测时使用的设置'),'',
        t('These are the settings bound to saved measurements, not today’s local configuration. Unrecorded defaults are not inferred. Candidate settings differ; judge settings and scorer match. The original contract remains design-compatible only, with `numeric_comparison_eligible=false`.',
          '以下是绑定在历史测量上的设置，不是当前本机配置；没有记录的默认值不作推断。两个候选模型的生成设置不同，评分模型设置和计分程序一致。原合同仍只确认设计兼容，`numeric_comparison_eligible=false` 保持不变。'),'',
        '```json',json.dumps(v['measurement'],ensure_ascii=False,indent=2),'```','',
        t('## How the arithmetic works','## 如何核对计算'),'',
        t('Saved statuses receive met=1, partial=1/2 and missed=0. Unclear keeps [0,1]. Initial contributes 30 points and update 70; each of the three criteria therefore has maximum 10 and 70/3 points respectively. Original critical-error deductions/caps and independent review observations remain separate. Neither observations nor this explanation add a penalty.',
          '已保存的met、partial、missed分别记1、1/2、0；unclear保留[0,1]。初始阶段占30分，更新阶段占70分，各有三个条目，因此每条最高为10分或70/3分。原有严重错误扣分、封顶及独立观察单独保留；独立观察和本说明都不追加扣分。'),'',
        t('Conversation grades retain the original floating-point, two-decimal rounding. Exact fractions below explain the arithmetic; they do not replace saved grades. Aggregation uses equal category weights, fixed families within category, then equal language weights. In this balanced 18-cell slice each planned cell weighs 1/18 overall and 1/6 within category (extension: 1/12 and 1/4). Missingness does not redistribute weights.',
          '对话分数保留原程序的浮点运算和两位小数结果；下列精确分数仅供核算，不替换原分数。汇总先按类别等权，再按类内固定病例族、语言等权。累计18段中，每段在总分占1/18，在类别分占1/6；新增范围分别为1/12和1/4。缺失后不重新分配权重。'),'',
        t('| Family / language | MiniMax | Gemini | Exact criterion delta | Saved delta | Rounding residual |','| 病例族／语言 | MiniMax | Gemini | 条目精确差额 | 已存分数差额 | 舍入余差 |'),'|---|---:|---:|---:|---:|---:|']
    for c in v['cases']:
        lines.append(f'| {c["family_id"]} / {c["language"]} | {point(c["baseline_score"])} | {point(c["new_score"])} | '+
                     ' | '.join(q(c[k]) for k in ('raw_criterion_delta','canonical_case_delta','rounding_residual'))+' |')
    lines += ['',t('All deltas are Gemini minus MiniMax. Blank deltas are unavailable, not zero. Different criterion decisions can offset; an equal final score does not prove identical judgments.',
        '差额均为Gemini减MiniMax；横线代表不可计算，不代表零。不同条目的加减可能抵消，所以同分不等于判分过程完全相同。'),'',
        t('## Criterion evidence and interpretation','## 逐条查看证据与解释'),'',
        t('Direct fact: the two status labels and their source locators. Explanatory inference: their contribution under the frozen arithmetic. This is not a clinical adjudication of either answer. Each language edition shows that language’s original requirement text; the JSON contains all 108 positions, all descriptors, and the full 18-cell inventory. Anchor descriptors remain in their original source language.',
          '“直接事实”是两个状态标签及其来源；“解释性推算”是这些标签按冻结规则产生的分差，不是对回答重新作临床裁定。本版展示中文原始要求，英文版展示英文要求；JSON完整保留108个条目位置、锚点描述及18段对话。锚点描述沿用原件语言，不擅自重译成新标准。'),'']
    for fid in ALL:
        meta=v['family_sources'][fid]
        lines += ['### '+fid+(' — '+t('new','新增') if fid in ADDED else ' — '+t('prior, preserved','既有，保留')),'',
            link(meta['case_source'],t('Original case','原始病例'))+'; '+link(meta['anchor_source'],t('Original rubric','原始评分锚点'))+'; '+link(meta['provenance_source'],t('Provenance','来源记录')),'',
            t('Family-level published references (stored provenance; not independently rechecked here): ', '病例族参考资料（来自已存来源记录，本次未重新核验）：')+
            '; '.join(f'[{i+1}]({url})' for i,url in enumerate(meta['source_refs'])),'',
            t('Pending expert question: ','待专业审核的问题：')+safe(meta['review_question']),'']
        for c in [x for x in v['criteria'] if x['family_id']==fid and x['language']==('zh-Hans' if zh else 'en')]:
            lines += [f'#### {c["stage"]} / {c["requirement_index"]}','',safe(c['requirement']),'',
                t('Direct fact: ','直接事实：')+f'MiniMax `{c["baseline_status"]}` → Gemini `{c["gemini_status"] or "unavailable"}`. '+
                t('Exact contribution difference: ','精确贡献差额：')+(q(c['credit_delta']['point']) if c['credit_delta'] else '—')+'.',
                t('Interpretation: this is the arithmetic consequence of the recorded labels, not a finding about clinical truth.',
                  '解释：这是已记录标签所对应的算术结果，不代表对临床真伪作出结论。'),'',
                link(c['baseline_evidence'],'MiniMax')+'; '+link(c['gemini_evidence'],'Gemini')+'; '+link(c['rubric_evidence'],t('Criterion','条目')),'',
                *[f'- `{k}`: {safe(c["anchors"][k])}' for k in ('met','partial','missed','acceptable_equivalent')],'']
    lines += [t('## Limits and next step','## 边界与下一步'),'',
        t('Source references are family-level support, not proof that every answer label is clinically validated. Source licensing, jurisdictional applicability, bilingual equivalence and the recorded reviewer questions remain open. Confirmation data have been exposed; this is not a fresh holdout. Engineering beta work may continue, but clinical and bilingual sign-off is still pending.',
          '参考文献提供的是病例族层面的支持，不能证明每个答案标签已获临床验证。来源授权范围、司法辖区适用性、双语等价性和原有审核问题仍需处理。确认集已经暴露，不再是新的留出集。工程beta可继续推进，但不能提前宣称临床验证或双语审核已完成。'),'',
        t('No API calls, scoring changes, new reservations or releases. Last verified estimated/reserved exposure remains $39.923258; headroom is $10.076742 within the same $50. The original $5 hold remains. These are estimates, not invoices; this report creates no spending authority.',
          '本次API调用、改分、新预留及释放均为零。同一50美元预算中，最近已核验的估算及预留为39.923258美元，剩余10.076742美元；原5美元预留继续保留。这不是账单，本报告不产生新的付费权限。'),'',
        t('Next useful step: review the evidence-linked differences and the missing-score presentation with beta users. Any clinical adjudication or new coverage/scoring design must be separately versioned; do not patch these measured results.',
          '下一步可让beta使用者检视这些有证据定位的差异说明及缺失分数展示。临床裁定、新覆盖规则或评分设计都应另立版本，不回写这批实测结果。'),'']
    return '\n'.join(lines)
