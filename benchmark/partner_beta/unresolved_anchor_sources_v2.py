"""Exact twelve-file transitive evidence correction for the fixed anchor review.

Not a general resolver: no caller-supplied authority, roots or additional paths.
All digests below retain their original file-byte basis. Intermediate manifests
must themselves be members of independently hash-pinned inherited history.
"""
from copy import deepcopy

from . import unresolved_anchor_support_v1 as old

p = old.p
BLOCKED = 'data/audit/unresolved_anchor_support_v1_blocked.json'
BLOCKED_SHA = 'c24c4de6004824bd6cf0797aaab94693f852acdd3cc22c0194a35c3e6e3f1c31'
SCOPE = 'data/audit/s98_beta_scope_decision_v1.json'
DOCS = {
    'docs/UNRESOLVED_ANCHOR_SUPPORT_V1_EN.md': 'ee682cab5f58eab399cca5aebe41d46eaaee99548cdb46b3d123c3f38715a76b',
    'docs/UNRESOLVED_ANCHOR_SUPPORT_V1_ZH.md': 'eed0ea099b6dfebceeed9af3f28199e6637fca9e95e0c3ae04d462600ef7005f',
}
REQUESTS = ('0043', '0047', '0171', '0175', '0200', '0201', '0202', '0203')
PILOT_PATHS = ('data/authoring/batch_s_cases.json',) + tuple(
    'work/partner-beta-gemini-v2/run-001/jobs/'+job+'/request.json' for job in REQUESTS)
SCOPE_PATHS = {
    'config/multiturn_criterion_anchors_batch_s_v1.json': (24, 'HC-MT-REASON-029', 'anchor'),
    'data/authoring/batch_s_provenance.json': (24, 'HC-MT-REASON-029', 'provenance'),
    'data/multiturn/batch_g_provenance.json': (29, 'HC-MT-TRIAGE-019', 'provenance'),
}
EXACT_PATHS = frozenset((*PILOT_PATHS, *SCOPE_PATHS))
PROOF = 'data/audit/unresolved_anchor_support_v2_source_chains.json'


def sealed_json(path, expected):
    p.require(p.digest(p.ROOT/path) == expected, 'Sealed file bytes changed: '+path)
    value = p.read(p.ROOT/path)
    p.require(p.digest(p.ROOT/path) == expected, 'Sealed file changed during read: '+path)
    return value


def source_chains():
    # Original files stay at their original paths, byte-identical. No archive
    # substitution or rewriting of the blocked receipt is required.
    blocked = sealed_json(BLOCKED, BLOCKED_SHA)
    p.require(set(blocked['paths_not_directly_listed']) == EXACT_PATHS, 'Exact original twelve-file problem required')
    for name, digest in {**blocked['artifact_sha256'], **DOCS}.items():
        p.require(p.digest(p.ROOT/name) == digest, 'Original blocked artifact changed: '+name)
    root = sealed_json(old.PARENT, old.PARENT_SHA)
    inherited = root['inherited_protected_sha256']
    p.require(old.PLAN in inherited and SCOPE in inherited, 'Intermediate manifest is not independently anchored')
    pilot = sealed_json(old.PLAN, inherited[old.PLAN])
    scope = sealed_json(SCOPE, inherited[SCOPE])
    chains = []
    for path in sorted(EXACT_PATHS):
        if path in PILOT_PATHS:
            intermediate = old.PLAN
            pointer = '/source_sha256/'+old.escape(path)
            p.require(path in pilot['source_sha256'], 'Pilot does not bind exact source: '+path)
            expected = pilot['source_sha256'][path]
        else:
            intermediate = SCOPE
            index, family, kind = SCOPE_PATHS[path]
            binding = scope['family_bindings'][index]
            p.require(binding['family_id'] == family and binding[kind+'_path'] == path,
                      'Original adopted path/family substituted: '+path)
            pointer = '/family_bindings/'+str(index)+'/'+kind+'_file_sha256'
            expected = binding[kind+'_file_sha256']
        p.require(path not in inherited, 'No unexplained overwrite of direct inherited evidence')
        p.require(p.digest(p.ROOT/path) == expected, 'Transitive source bytes differ from original digest: '+path)
        chains.append({'path': path, 'file_sha256': expected, 'digest_basis': 'sha256_exact_file_bytes',
            'authority_root': {'path': old.PARENT, 'file_sha256': old.PARENT_SHA,
                'pointer': '/inherited_protected_sha256/'+old.escape(intermediate)},
            'intermediate': {'path': intermediate, 'file_sha256': inherited[intermediate],
                             'digest_basis': 'sha256_exact_file_bytes', 'digest_pointer': pointer},
            'authority_source': 'preexisting_sealed_digest_not_fresh_observation',
            'new_clinical_evidence': False})
    # Recheck roots after traversal; current observed hashes never become authority.
    p.require(sealed_json(old.PARENT, old.PARENT_SHA) == root and
              sealed_json(old.PLAN, inherited[old.PLAN]) == pilot and
              sealed_json(SCOPE, inherited[SCOPE]) == scope, 'Source chain changed during verification')
    return {'version': 'unresolved-anchor-twelve-source-chains-v2', 'exact_path_count': 12,
            'chains': chains, 'original_five_artifact_sha256': deepcopy(blocked['artifact_sha256']),
            'original_blocked_status': {'path': BLOCKED, 'sha256': BLOCKED_SHA},
            'original_docs_sha256': deepcopy(DOCS), 'guard_change_permitted_by_this_check': True,
            'clinical_scoring_authority_created': False, 'calls': 0}


def preservation():
    before = old.preservation(); proof = source_chains()
    files = {**before['files'], **proof['original_five_artifact_sha256'], BLOCKED: BLOCKED_SHA, **DOCS,
             **{row['path']: row['file_sha256'] for row in proof['chains']}}
    p.require(len(files) == len(before['files'])+20, 'Only five originals, blocked status, two docs and twelve exact sources added')
    return {**before, 'files': files, 'source_chains': proof}


def require_sources(observed):
    admitted = preservation()['files']
    p.require(all(path in admitted and digest == admitted[path] for path, digest in observed.items()),
              'Changed, substituted or unbound source; exact sealed membership required')
