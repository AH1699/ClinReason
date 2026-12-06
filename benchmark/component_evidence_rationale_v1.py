"""Opt-in explanation-format experiment; not an adopted judge protocol.

Explicit use (no default or live registration)::

    from benchmark import component_evidence_rationale_v1 as variant
    prompt = variant.instruction(root, stage_packet, protocol=variant.VERSION)

Keep using scoring_s36.schema(stage_packet) and scoring_s36.validate. Record
VERSION separately as the judge protocol; the arithmetic version remains S36.
Do not relabel a historical S36 request as this protocol or compare them as
identical-payload repeats. Prompt composition alone grants no execution authority.

The existing rationale STRING carries the explanation. Its clinical adequacy is
not machine-validated beyond the existing nonempty-string contract. More visible
reasoning does not demonstrate consistency, accuracy or calibration improvement.
No anchors, labels, evidence rules, grades, default selection or scores are edited.
"""

from pathlib import Path

from . import scoring_s36 as s36

VERSION = "s36-component-evidence-rationale-v1-unadopted"
SUPPLEMENT = "config/component_evidence_rationale_v1.txt"


def instruction(root, packet, *, protocol):
    """Append the variant only after explicit selection of its exact protocol ID.

    There is deliberately no default protocol and no automatic fallback. This
    function composes text only; it neither changes the packet nor runs a judge.
    """
    if protocol != VERSION:
        raise ValueError("Explicit component-evidence rationale protocol required")
    root = Path(root)
    original = s36.instruction(root, packet)
    supplement = (root / SUPPLEMENT).read_text(encoding="utf-8").strip()
    if not supplement:
        raise ValueError("Component-evidence rationale supplement is empty")
    return original + "\n" + supplement + "\n"
