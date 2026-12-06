"""Mechanical consistency of frozen development records, NOT an answer grader.

This module never assigns a semantic disposition from answer text. It compares
two already-frozen records and checks a boolean-only availability prerequisite.
There are no production, scoring, provider, installation or ledger interfaces.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = 'data/proposals/scoring_boundary_v02/'
PARENT = 'reports/score_gap_v2_appendix_v1/verification.json'
PARENT_SHA = '5d2f51ef101afd4d5f31addc29a62d5ecbf9c713414265837722f6ceafe4b967'
PRIOR = {
    'data/audit/scoring_boundary_v02_verified.json': '2076a09cfb38c212bdafba4d43756158d626353d078473c991c1596fa6bad226',
    'data/audit/scoring_boundary_v02_plan.json': 'adfd15412bfdb802daf01e24866a1279057bf17f9e71df5468538efe10a14630',
    BASE+'provenance.json': '207df79de64a2144807f42f908fc9bfd1d2bfcd33aea0a4abf83293353b41160',
    BASE+'next_validation_plan.json': 'f5bb2db1ffbef79329c9acad95cd7e32b0af24558af021604d53f31ee07e10c3',
}
LANGUAGES = ('en', 'zh-Hans')
REVIEW_LANGUAGE_KEYS = {'en': 'en', 'zh-Hans': 'zh_Hans'}
STATES = frozenset(('met', 'partial', 'missed', 'review', 'unavailable'))
RULES = frozenset(('E', 'N', 'C', 'P', 'U', 'R', 'Q'))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pointer(value, at):
    for part in at.split('/')[1:]:
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


class Sources:
    """Fixed saved-file references only; no discovery or runtime import."""
    def __init__(self):
        self.pins = {}; self.cache = {}; self.used = {}

    def bind(self, name, digest):
        path = Path(name)
        require(not path.is_absolute() and '..' not in path.parts, 'Unsafe project source')
        require(name not in self.pins or self.pins[name] == digest, 'Conflicting source pin: '+name)
        self.pins[name] = digest

    def raw(self, name, digest=None):
        if digest is not None:
            self.bind(name, digest)
        require(name in self.pins, 'Missing source pin: '+name)
        if name not in self.cache:
            path = ROOT/name
            require(not path.is_symlink(), 'Linked source')
            before = path.stat(); raw = path.read_bytes(); after = path.stat()
            identity = lambda x: (x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns)
            require(identity(before) == identity(after), 'Source changed during read: '+name)
            require(hashlib.sha256(raw).hexdigest() == self.pins[name], 'Modified source: '+name)
            self.cache[name] = raw; self.used[name] = self.pins[name]
        return self.cache[name]

    def read(self, name, digest=None):
        return json.loads(self.raw(name,digest))

    def proof(self, name, at=''):
        self.raw(name)
        return {'path':name, 'sha256':self.pins[name], 'pointer':at}

    def resolve(self, proof):
        return pointer(self.read(proof['path'],proof['sha256']),proof['pointer'])


def sources():
    s = Sources(); parent = s.read(PARENT,PARENT_SHA)
    for field in ('preserved_sha256','source_sha256'):
        for path,digest in parent[field].items():
            s.bind(path,digest)
    for name,digest in parent['artifact_sha256'].items():
        s.bind('reports/score_gap_v2_appendix_v1/'+name,digest)
    for path,digest in PRIOR.items():
        s.raw(path,digest)
    provenance = s.read(BASE+'provenance.json')
    for path,digest in provenance['accepted_source_files'].items():
        s.raw(path,digest)
    for entry in provenance['files']:
        s.raw(entry['project_path'],entry['sha256'])
    return s,provenance,parent


def availability(capture_complete, accepted_review_available):
    """Nonnumeric prerequisite only. Never inspects fixture ID or answer text."""
    require(type(capture_complete) is bool and type(accepted_review_available) is bool, 'Availability must be boolean')
    return 'requires_recorded_interpretation' if capture_complete and accepted_review_available else 'unavailable'


def compare_records(package, key, review):
    """Compare stored states, not whether a natural-language answer deserves them."""
    require(set(package) == {'manifest','spec','fixtures'}, 'Package schema')
    require(set(key) == {'artifact_id','expected_for_each_language','authorship','freeze_rule'}, 'Key schema')
    require(set(review) == {'artifact_id','check_type','classifications','limitations'}, 'Review schema')
    spec = package['spec']; fixtures = package['fixtures']
    require(spec['artifact_id'] == key['artifact_id'] == review['artifact_id'], 'Artifact identity mismatch')
    require(set(spec['rules']) == set(spec['contexts']) == RULES, 'Rule/context inventory')
    require(set(spec['output_contract']['allowed']) == STATES, 'Allowed-state schema')
    require(len(fixtures) == 28 and len(review['classifications']) == 28, 'Fixture/review inventory')
    ids = [f['id'] for f in fixtures]; rid = [r['id'] for r in review['classifications']]
    require(len(set(ids)) == 28 and set(ids) == set(rid) and len(set(rid)) == 28 and
            set(ids) == set(key['expected_for_each_language']), 'Duplicate/missing fixture identity')
    records = {r['id']:r for r in review['classifications']}
    totals = Counter(); rows = []; semantic_answers = lifecycle_answers = 0
    required = {'id','rule','targets','context','capture_complete','accepted_review_available','current'}
    optional = {'known_facts','additional_context','lifecycle_note'}
    for f in fixtures:
        require(required <= set(f) <= required|optional, 'Fixture schema')
        require(f['rule'] in RULES and f['context'] == f['rule'], 'Unknown rule/context')
        targets = ['Q1','Q2'] if f['rule'] == 'Q' else [f['rule']]
        require(f['targets'] == targets and set(f['current']) == set(LANGUAGES), 'Target/language schema')
        for field in ('current','known_facts','additional_context'):
            if field in f:
                require(set(f[field]) == set(LANGUAGES) and all(isinstance(v,str) and v.strip() for v in f[field].values()), 'Bilingual text schema')
        state = availability(f['capture_complete'],f['accepted_review_available'])
        lifecycle = state == 'unavailable'
        if lifecycle:
            require(isinstance(f.get('lifecycle_note'),str) and f['lifecycle_note'].strip(), 'Missing lifecycle explanation')
            lifecycle_answers += 2
        else:
            semantic_answers += 2
        author = key['expected_for_each_language'][f['id']]; observed = records[f['id']]
        require(set(observed) == {'id','en','zh_Hans','reason','ambiguity'}, 'Review row/language schema')
        require(isinstance(observed['reason'],str) and observed['reason'].strip() and
                (observed['ambiguity'] is None or isinstance(observed['ambiguity'],str)), 'Review qualification schema')
        require(set(author) == set(targets), 'Author target mismatch')
        for lang in LANGUAGES:
            values = observed[REVIEW_LANGUAGE_KEYS[lang]]
            require(set(values) == set(targets), 'Reviewer target mismatch')
            for target in targets:
                a,b = author[target],values[target]
                require(a in STATES and b in STATES, 'Invalid recorded state')
                require((a == b == 'unavailable') if lifecycle else (a != 'unavailable' and b != 'unavailable'), 'Availability/recorded state mismatch')
                rows.append({'fixture':f['id'],'language':lang,'target':target,'authored':a,'reviewed':b,
                             'matches':a==b,'kind':'lifecycle' if lifecycle else 'semantic_record_comparison'})
                totals[b] += 1
    manifest = package['manifest']
    require(manifest == {'fixtures':28,'languages':list(LANGUAGES),'answer_instances':56,'criterion_state_expectations':62,
                        'semantic_answer_instances':semantic_answers,'lifecycle_answer_instances':lifecycle_answers}, 'Manifest differs')
    counts = {'fixtures':len(fixtures),'answer_instances':semantic_answers+lifecycle_answers,'criterion_state_checks':len(rows),
              'semantic_dispositions':sum(r['kind'] != 'lifecycle' for r in rows),
              'lifecycle_dispositions':sum(r['kind'] == 'lifecycle' for r in rows),
              'matching_authored_expectations':sum(r['matches'] for r in rows),
              'mismatches':sum(not r['matches'] for r in rows),**dict(totals)}
    return {'counts':counts,'rows':rows,'language_key_mapping':deepcopy(REVIEW_LANGUAGE_KEYS),
            'basis':'Stored authored-key comparison only; no new semantic interpretation or accuracy estimate.',
            'semantic_interpretation_performed':False,'numeric_scores':None}


def source_bindings(s, package):
    measured_name = 'reports/score_gap_v2/measured.json'
    appendix_name = 'reports/score_gap_v2_appendix_v1/appendix.json'
    mapping_name = 'data/proposals/full_panel_dimensions_v1.json'
    measured = s.read(measured_name); appendix = s.read(appendix_name); mapping = s.read(mapping_name)
    require(measured['criteria'] == appendix['criteria'] and len(appendix['details']) == 17 and
            len(appendix['answers']) == 28, 'Accepted appendix/report scope differs')
    require(mapping['mapping_adopted'] is False, 'Original mapping adoption differs')
    bound = []
    for group, rule in package['spec']['rules'].items():
        ids = rule.get('sources') or [rule['source']]
        for cid in ids:
            matches = [(i,r) for i,r in enumerate(mapping['criteria']) if r['criterion_id'] == cid]
            require(len(matches) == 1, 'Missing original construct source: '+cid)
            mi,mapped = matches[0]; languages = []
            for language in LANGUAGES:
                matches = [(i,r) for i,r in enumerate(measured['criteria']) if (r['criterion_id'],r['language']) == (cid,language)]
                require(len(matches) == 1, 'Missing original bilingual criterion: '+cid+'/'+language)
                ci,row = matches[0]
                require(row['requirement'] == mapped['requirements'][language] and row['anchors'] == mapped['anchor'], 'Canonical mapping/report mismatch')
                rubric = s.resolve(row['rubric_evidence'])
                require(rubric['requirement'] == row['requirement'] and rubric['stage_id'] == row['stage'] and
                        rubric['requirement_index'] == row['requirement_index'] and
                        {k:rubric[k] for k in row['anchors']} == row['anchors'], 'Original rubric pointer mismatch')
                ds = [(i,d) for i,d in enumerate(appendix['details']) if
                      (d['criterion']['criterion_id'],d['criterion']['language']) == (cid,language)]
                require(len(ds) <= 1, 'Ambiguous accepted appendix criterion')
                if ds:
                    require(ds[0][1]['criterion'] == row and ds[0][1]['original_construct'] == mapped, 'Appendix binding mismatch')
                languages.append({'language':language,'original_requirement':row['requirement'],'original_anchors':deepcopy(row['anchors']),
                    'measured_source':s.proof(measured_name,f'/criteria/{ci}'),'rubric_source':deepcopy(row['rubric_evidence']),
                    'appendix_source':None if not ds else s.proof(appendix_name,f'/details/{ds[0][0]}')})
            require(any(r['appendix_source'] is not None for r in languages), 'No accepted appendix basis for source criterion')
            bound.append({'rule':group,'criterion_id':cid,'construct_source':s.proof(mapping_name,f'/criteria/{mi}'),
                'original_construct_state':mapped['mapping_state'],'original_components':deepcopy(mapped['descriptive_components']),
                'component_credit':None,'languages':languages})
    require(len(bound) == 8 and len({r['criterion_id'] for r in bound}) == 8, 'Eight distinct original criteria required')
    instruction = s.proof('data/proposals/saved_answer_extension_v1_plan.json','/requests/9/payload/system_instruction')
    text = s.resolve(instruction)
    require(isinstance(text,str) and 'Prior conversation supplies context, not automatic credit for actions absent from the update.' in text,
            'Original stage-local instruction unavailable')
    return {'criteria':bound,'system_instruction':instruction,'system_instruction_utf8_sha256':hashlib.sha256(text.encode()).hexdigest(),
        'authored_crosswalk':deepcopy(package['spec']['crosswalk']),
        'crosswalk_originals_are':'Authored paraphrases, not canonical source replacements or mechanically established clinical equivalence.',
        'proposed_rules':deepcopy(package['spec']['rules']),'source_gaps':[],
        'not_covered_by_mechanical_binding':'Clinical correctness, semantic equivalence of paraphrases, bilingual validity and adoption.'}


def build(s):
    package,key,review,comparison = (s.read(BASE+n) for n in ('review.json','expected.json','review_result.json','comparison.json'))
    compared = compare_records(package,key,review)
    require(compared['counts'] == comparison['counts'], 'Saved comparison counts differ')
    crosswalk = package['spec']['crosswalk']
    require(len(crosswalk) == 7 and {r['rule'] for r in crosswalk} == RULES and
            all(set(r) == {'rule','original','proposed','reason'} for r in crosswalk), 'Crosswalk schema')
    unresolved = deepcopy(comparison['unresolved'])
    require(any(r.startswith('C24:') for r in unresolved), 'Missing C24 qualification')
    c24 = next(r for r in review['classifications'] if r['id'] == 'C24')
    require(c24['en'] == c24['zh_Hans'] == {'N':'partial'} and isinstance(c24['ambiguity'],str) and c24['ambiguity'], 'C24 frozen interpretation/ambiguity changed')
    return {'version':'scoring-boundary-v02-mechanical-readout','comparison':compared,'source_bindings':source_bindings(s,package),
        'unresolved':unresolved,'original_spec_limitations':deepcopy(package['spec']['unresolved']),
        'review_limitations':deepcopy(review['limitations']), 'c24':{'recorded_disposition':'partial','semantic_boundary_resolved':False,
            'adoption_choice':'Future trigger with no action: partial versus missed remains unresolved.',
            'saved_ambiguity':c24['ambiguity']},
        'status':'internal_specification_agreement_only','adopted':False,'new_numeric_category_or_dimension_scores':None,
        'production_grader':False,'fixture_id_or_keyword_grading':False,
        'exposure':'All inputs and associated accepted report material are exposed development, excluded from future independent holdouts.',
        'independent_holdout_labels_read':False,'historical_regrades':0,'new_provider_calls':0,
        'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'next_proposal':BASE+'next_validation_plan.json','next_proposal_started':False}
