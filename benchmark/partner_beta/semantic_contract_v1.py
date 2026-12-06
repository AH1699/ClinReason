"""Prospective offline claim witness checks; never assigns or repairs grades.

This checks the structure of a reviewer's assertions, not semantic truth.
Not installed in any frozen runner.
"""
VERSION = 'semantic-witness-v1-draft'

def validate_witness(state, witness, catalog):
    """Validate exact source quotations and explicit conflict scope."""
    if state not in {'supported', 'absent', 'opposed', 'conflicted', 'unclear'}:
        raise ValueError('Unknown state')
    if state != 'conflicted':
        if witness is not None:
            raise ValueError('Conflict witness only for conflicted state')
        return {'structurally_valid': True, 'semantic_truth_verified': False}
    if not isinstance(witness, dict) or set(witness) != {'claims', 'same_scope', 'incompatibility'}:
        raise ValueError('Explicit conflict witness required')
    claims = witness['claims']
    if not isinstance(claims, list) or len(claims) != 2:
        raise ValueError('Two competing claims required')
    for key in ('same_scope', 'incompatibility'):
        if not isinstance(witness[key], str) or not witness[key].strip() or len(witness[key]) > 1600:
            raise ValueError('Bounded scope and incompatibility explanation required')
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {'source_id', 'quote', 'current', 'proposition'}:
            raise ValueError('Exact claim shape required')
        quote = claim['quote']
        if not isinstance(claim['source_id'], str) or claim['source_id'] not in catalog:
            raise ValueError('Unknown source')
        if not isinstance(quote, str) or not quote.strip() or quote not in catalog[claim['source_id']]:
            raise ValueError('Claim quotation must occur in bound source')
        if claim['current'] is not True:
            raise ValueError('Corrected historical claim is not current conflict')
        if not isinstance(claim['proposition'], str) or not claim['proposition'].strip() or len(claim['proposition']) > 1600:
            raise ValueError('Bounded proposition required')
    if claims[0]['proposition'].strip() == claims[1]['proposition'].strip():
        raise ValueError('Repeating one proposition does not establish conflict')
    return {'structurally_valid': True, 'semantic_truth_verified': False}

INSTRUCTIONS = '''An incorrect assertion is opposed to an obligation; it is not a contradiction within the answer unless the answer also maintains an incompatible current assertion about the same subject, time and conditions. Correct and incorrect parts of one compound obligation are mixed coverage: split the obligation prospectively, never invent a second assertion. Omission is absent, genuine indeterminacy is unclear. A historical assertion explicitly corrected is not a current conflict. For conflicted, quote two current assertions, identify their common scope and explain why both cannot hold. A shared source ID alone proves nothing. Conditional recommendations and retained patient autonomy can coexist; assess whether the declared decision rule allows that recommendation separately. Supported means the entire atomic obligation is established; do not mark supported while describing its required part as missing. These checks do not award points, replace five-level anchors, introduce safety predicates or authorize historical regrading.'''
