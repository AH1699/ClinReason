# S54/S57 reservation mapping — completed offline

November 9, 2026, Los Angeles. This is a targeted extension of saved-history
interpretation, not a new runner, a re-extraction of the accepted 50 sources, or
a repeat of the 289-entry inventory audit. The earlier 10/10 coverage result is
preserved. This document records a later, additive resolution of one format gap.

## Assessment and result

The old S54/S57 producer writes `row`, `skips`, `context_sha256`,
`payload_sha256`, `delivery` and `retry`. It does not write the later
`simulation_only` field expected by the previous bounded reader. The producer
also writes a final null-row reservation before returning without transport.
Treating all reservation files as calls would therefore overcount.

| Source | Exact metadata files | Declared request reservations | Null-row markers | Source-local skip references |
| --- | ---: | ---: | ---: | ---: |
| S54 | 265 | 264: 128 candidate, 136 judge | 1 | 188 |
| S57 | 325 | 324 judge | 1 | 0 |
| Total | 590 | 588 | 2 | 188 |

All 590 paths are exactly those already listed in the accepted coverage manifest.
No extra run, payload, response, answer bank or account was inspected. There are
420 distinct declared payload hashes and 420 distinct declared context hashes
within these records. Neither 588 nor 420 is a count of newly established unique
paid calls: reservation does not prove delivery, success, charge or independence.

The null markers are:

- S54 `events/0265/reservation.json`, with 188 saved `model_lane_closed` skips.
- S57 `events/0325/reservation.json`, with no skips.

Their local writer semantics explain why that event has no transport request.
They do **not** establish that the corresponding work was never sent elsewhere.
Every original skip sequence, reason and status is preserved; global send
eligibility remains false. Response outcomes were not read, inferred or changed.

## What was implemented

`benchmark/partner_beta/saved_reservation_format_v1.py` is a pure metadata adapter.
It has no filesystem, provider, score, account, catalogue or transport interface.
It produces an additive supplement using the existing saved-history concepts:
source-qualified identity, declared fingerprints, original state, unresolved
qualifications and conservative exclusions. Existing hash-bound reader code was
not edited. The adapter is not wired into dispatch or runtime admission.

All 588 non-null rows retain their exact saved family, language, stage, role,
provider/model, candidate model, control/development block, profile, repeat flag
and schedule sequence. No global request IDs or aliases are manufactured. Account
identity remains unknown; exclusions remain cross-account.

The hash domains remain explicit:

- **Declared serialized request hash:** the original writer applies SHA-256 to
  UTF-8, sorted-key JSON with indentation 2, `ensure_ascii=False`,
  `allow_nan=False`, and a trailing newline. This is not compact canonical JSON.
- **Raw saved payload bytes:** not read or verified in this task.
- **Canonical request payload:** not recomputed, inferred or substituted.
- **Declared context hash:** retained separately; its serialization chain was
  not independently expanded. It is not a request-payload hash.

The S52 reservation helper, JSON-byte serializer and supporting definitions
match inherited accepted pins. S54/S57 wrappers and connecting definitions match
their saved local freezes. This supports the inspected format semantics, not a
new independent attestation of entire source history, account or wire delivery.

## Verification and preserved state

One guarded preflight passed **4/4**. One bounded verification passed **10/10**,
including nine rejected negative cases: extra schema field, retry, altered
delivery declaration, null row with request hashes, missing hash, invented
account, a skip relabelled eligible, invalid sequence and new namespace.

Scope used: 590 unique metadata paths; 609 total read operations including the
13 interactive representative reads and six preflight reads; 439,582 charged
metadata bytes including conservative assessment overhead. Nine producer and
eight gate definitions were inspected. No payload/response body or ledger SQL
query was read. All declared limits were respected. Preserved artifact hashing
was not a rerun of any old extraction, replay or stopped harness.

Four import guards, 25 forbidden runtime callbacks, SQL connection counts and
audit violations were all zero. All 2,416 protected files, 24 actual ledger
hashes, prior coverage outputs, both failed-source archives, accepted scoring
contrasts and old exclusions remained unchanged. UNKNOWN470, five quarantined
rows/three declared hashes/two payload gaps, v5 blocks and all holds remain.

Fresh budget observation: **2026-11-10 03:28:26 UTC**. Estimated/reserved exposure
is still **$39.923258**, remaining **$10.076742** of the same $50. Original $5 hold
retained; the $1.636413 child is counted within the $2 outer hold once. New paid
calls, costs, claims, reservations and releases: **zero**. Not an invoice.

`project_history_complete=false`; `runtime_adopted=false`. The old coverage
manifest's unresolved entries remain an archival record, not silently rewritten.
This supplement resolves their S54/S57 **format interpretation**, not all
project-history, delivery, account, outcome or novelty questions.

## Current production gate: what actually blocks a partner run

| Code boundary | Current behavior |
| --- | --- |
| `shared_operator_v1.run` | Empty code-owned production operator/transport catalogues; rejects before storage or credentials. |
| `owned_coordinator_v1._history` / resolver | Requires authenticated `real-project` history with `complete=true` and pinned exclusion sources before obtaining the store. |
| `owned_coordinator_v1.claim` | Checks exact plan/context/account; excludes consumed or uncertain logical IDs, canonical payload hashes and semantic identities across units. |
| `provider_installation_v6.ApplicationInstallationResolver` | Always denies production installation, even if a caller's draft has all fields. |

The semantic identity includes measurement contract, family, language, stage,
role, candidate model identity and, for first judgments, judge model identity.
Account identity is not a novelty escape. Logical IDs are independent of run
directory, window, prices, expiry and spending cap. A fresh UUID or project name
does not create new benchmark work.

No gate, installation catalogue or production source was changed. The current
code does not implement an accepted scoped-novelty alternative to its history
requirement. Setting `complete=true` on this supplement would be false and would
not constitute application-owned authority.

## Smallest defensible exit toward a real partner beta

No partner endpoint/model/account details are available. Do not invent or test a
route. Once supplied, the minimum evidence is:

1. **An actual execution target:** verify provider, resolved model/version and
   endpoint routing, including whether a new name or endpoint is an alias/proxy
   for an already-tested upstream model. Bind the ordinary request codec and
   credential/account through the application; supplied readiness flags are not
   evidence. A genuinely different model can represent a new measurement, but
   a changed label, account or unverified endpoint alone cannot establish this.
2. **The intended measurement, not a new namespace:** specify the frozen cases,
   roles/stages, candidate/judge identities and exact request serialization.
   Check it against all relevant logical, semantic and typed payload exclusions.
   Retain ambiguous historical overlap as blocked across accounts. A fresh model
   name does not repair a reused logical ID or an uncertain prior request.
3. **Enough relevant history to support that comparison:** identifying every old
   account is unnecessary when exclusions apply across accounts. Reconstructing
   old answers, raw responses or private clinical media is also unnecessary for
   the metadata mapping just completed. A future narrowly scoped novelty proof
   may establish that a demonstrably distinct measurement is disjoint, but only
   if the remaining ambiguous sources cannot overlap it or are conservatively
   blocked. This is an evidence/design proposal, not an existing enabled path.
4. **Retained liabilities and a bounded executable plan:** use a fresh practical
   estimate based on published prices/usage, fees and uncertainty within the same
   budget; retain all existing holds. No billing export or historical account
   reconstruction is proposed as a prerequisite for offline progress.
5. **Reviewed code adoption and applicable authority:** the code-owned production
   installation/transport and history adoption remain unimplemented or disabled.
   They need a separately reviewed change using the existing coordinator, not a
   bypass runner. Current routine provider authority names Google/MiniMax;
   disclosure to an unspecified third-party partner is not assumed authorized.
   This task authorizes neither activation nor calls.

Thus the remaining blockers are concrete: missing partner route/model evidence;
unresolved relevant history/alias overlap; no accepted production installation or
scoped-novelty adoption path; and any disclosure authority needed for a provider
outside the existing scope. They do **not** block the offline scoring, category
and missing-score beta already available. No follow-on is started automatically.

## Artifacts

- [Assessment and finite decision](../data/audit/s54_s57_format_mapping_v1_assessment.json)
- [Metadata/exclusion supplement](../data/audit/s54_s57_format_mapping_v1_supplement.json)
- [Preflight](../data/audit/s54_s57_format_mapping_v1_preflight.json)
- [Verification](../data/audit/s54_s57_format_mapping_v1_verified.json)
- [Previous coverage result, preserved](SOURCE_COVERAGE_RECONCILIATION_V1_EN.md)
