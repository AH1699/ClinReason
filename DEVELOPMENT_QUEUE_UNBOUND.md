# Active beta engineering queue — unbound working note

This note is deliberately outside frozen run manifests and verification receipts.
It records work and links explicit decisions; this note does not itself create
paid authority or adopt a scoring policy.

## Naming-correction continuation — November 9, stopped during static review

CC authorized one narrow naming correction and then one mechanics set, with the
single original four-request `beta-witness-001` lifecycle conditional on full
pass. The supported native owner remained `01a1bf92-da36-7b92-91f2-41f735d7e831`;
this distinct increment is `local-producer-witness-v1-corrected`, not a second
owner or concurrent operation. The original failure was first reconciled and
[sealed](data/audit/local_producer_witness_v1_failure_closeout.json).

An additive test file renames only the test run-ID attribute to `fixture_run_id`
and uses a separate fixture directory. Its checks and expectations are unchanged.
The additive verifier preserves the original failed files and uses separate
evidence/output names. However, its new evidence-file tuple contains an extra
closing parenthesis at line 32. Static parsing confirmed `SyntaxError: unmatched
')'`. **The corrected verifier was not invoked: zero suite invocations, zero test
methods, zero fresh inert requests.** This error was introduced in this
continuation; it is not a provider or partner API problem.

Per the explicit stop-on-any-further-error instruction, no syntax repair, test
run, fresh lifecycle or successor followed. The unvalidated files are preserved.
[Current failure record](data/audit/local_producer_witness_v1_corrected_failed.json)
has SHA256 `ed2f8539e9f2e73462621fb7e2735d67ca8c62c3c3a8a7957ce21f1b586562a4`.
All five original source/policy hashes, original failure/traceback, 1,506 protected
history files, exact 24-ledger inventory, 1,659-file candidate tree and recovered
13-file package remain unchanged. Authority, fresh archive, execution intent and
success receipt remain absent. No financial action: $39.923258 estimated/reserved,
$10.076742 remaining, all holds retained. CC received the exact error and evidence.

**Actual blocker:** additive verifier syntax error, before acceptance. Further
correction needs separate bounded direction under CC's stop condition. Do not
bypass this gate with the public producer entry point or advertise it as ready.

## Local producer witness — November 9, implemented; harness stopped before acceptance

Native turn `01a1bf92-da36-7b92-91f2-41f735d7e831` received explicit approval for
the trusted-local-host witness design, one mechanics set and exactly one fresh
inert run. The earlier design-only stop was lifted for that bounded increment;
the historical decision record itself remains unchanged.

Added `local_producer_witness_v1` producer/reader/CLI, fixed application source
manifest (19 source files), mechanics tests and verifier. Witness location is
fixed under `data/provenance`, separate from imported archive paths. Publication
checks the exact current concrete runtime and closed report before cleanup.
Records distinguish file-byte receipt hashes from canonical identities. Reader
requires committed witnessed output, immutable replay and original policy/settings;
same-run copies are not independent observations. No hostile-host authentication,
signing secrets, privilege boundary or external service is claimed. The product
implementation and new runtime handoff are **not yet accepted/tested end to end**.

Predeclared run was `beta-witness-001`: four inert requests, two candidate/two
judge, one interval-producing judge response, original 68-conversation plan.
It was **not entered**. The one verifier invocation aborted before the first
test method: `WitnessMechanicsTests.setUpClass` assigns `cls.run` a run-ID string,
shadowing `unittest.TestCase.run`. The framework raised
`TypeError: 'str' object is not callable`. No test result/log returned; no method
passed or ran. The outer verifier captured the failure and source hashes in
[local_producer_witness_v1_failed.json](data/audit/local_producer_witness_v1_failed.json).
[Command traceback](data/audit/local_producer_witness_v1_execution_error.txt).

Read-only reconciliation confirms the witness authority directory, fresh archive,
execution intent and success receipt are all absent. No private runtime remains.
All 1,506 protected files, original 24 actual ledgers, 1,659-file candidate tree,
recovered 13-file package and previous failed/qualified histories remain unchanged.
No fixture/provider dispatch, enrollment, claim, new cost, reservation or release.
Current exposure $39.923258; remaining $10.076742 of the same $50, holds unchanged.

**Actual blocker:** test-harness name collision, not a new trust or clinical
decision. CC has the exact diagnosis. No fix or rerun followed the bounded stop.
Proposed separately authorized correction: preserve all failed source/evidence,
use a separately versioned harness with a nonreserved run-ID attribute and matching
references, then the same acceptance set before any fresh lifecycle. Do not
advertise `run-inert` as ready or run it manually around the failed verifier.

## New producer authority — November 9, material trust decision required

Native turn `01a1bf87-5ad5-7f10-8d37-e1eb2a4f7c8a` inspected the existing
registration → runtime → closure/stored scores → exported receipt chain. No
durable producer-authority successor was present. Private enrollment capabilities
are removed on context exit. Exported source/artifact hashes and the archived
fixture key establish consistency, but not independent origin of an unanchored
new run. The current portable reader correctly continues to require a receipt
bound by prior independent delivery.

**Decision needed before implementation:** which durable trusted producer or
admission authority, separate from imported archive metadata, independently
anchors the original run-start/plan/source binding and its final output across
process cleanup and restart? Its ownership/protection, concurrency and rollback
semantics must be explicit. A caller-writable file, label, fresh hash, or trusted
source-code hash alone does not solve this. A local trusted-producer boundary is
a possible beta scope, not adopted here; no new keys/access or external service
was created. An old anchored archive cannot be renamed into fresh-run evidence.

No product code, admission rule, scoring rule or catalogue was changed. No new
producer acceptance suite or future execution wiring was exercised. Eight
read-only reconciliation checks passed: latest corrected anchor, ten latest
artifacts, 1,486 inherited files, eight failure/recovery bindings, exact 24 ledgers,
original 1,659-file candidate tree, recovered 13-file identities and three closed
original receipt IDs. This is inspection/preservation evidence, not a new
producer-handoff verification receipt. Existing validated portable reporting and
comparison remain usable. CC received the concrete decision; no successor.

[Decision evidence](data/audit/producer_authority_decision_v1.json).
New execution/calls/cost/reservations/releases: zero. Exposure $39.923258 and
remaining $10.076742 of the same $50; original $5 and all holds retained once.

## Portable saved-input correction — November 9, verified once

Native turn `01a1bf7c-c1c8-7021-94f0-1675e780964b` executed the separately
authorized narrow recovery/harness correction. Failed product source, original
harness/verifier/log and closeout SHA
`3611e15a0ab40ad45e7fc7ec08ca3a54e8f0806456b035508d361eb9581ef111`
remain unchanged. No product, scorer, trust, scanner or compatibility adjustment.

Before testing, all 13 copied artifacts were checked against the independently
pinned original delivery. The inventory was exactly the original 24 plus the
two known copied databases. Only
`work/portable-saved-v1-inputs/relocated-offline-acceptance-v1-complete` was renamed
to `data/fixtures/portable_saved_v1_corrected_inputs/relocated-offline-acceptance-v1-complete`.
Bytes, device/inode, size and mtime stayed identical; originals were untouched,
nothing was deleted, and the move is recoverable. Original/destination evidence:
`data/audit/portable_saved_v1_relocation_verified.json`, SHA
`c3e76f68e9f3b543e7662db758446ae1bd4074986a6f9f8b5d5fbece7a16b9f4`.
The unchanged scanner and normal preservation checks then passed exact original
24-ledger inventory before the corrected suite began.

Separate corrected setup/verifier reused that recovered full copy and placed
remaining inert copies under `data/fixtures`. The same twelve inherited test
bodies ran **once: 12 passed, 0 errors/failures/skips, 129.155 seconds**. No prior
fixture run was repeated. All 23 forbidden execution/network/credential callbacks
were zero; SQLite accesses were restricted to exact immutable archive copies.

Verified outcomes: complete fixture 68/68; unknown and interval fixtures 1/68
each with 67 missing, original [45,55] interval intact. Portable common comparison
has only 1/68, so overall/topic differences remain withheld under original
per-topic/language floors. The distinct measured path reproduces the sealed
17/18 paired-conversation readout with its missing score and source-authenticated
model-specific settings contract. It is **not** new measured-journal replay or
rescoring and does not apply the future 90% policy retroactively.

Verified public measured JSON CLI; fixture EN/ZH CLI formatting routes and direct
public archive/compare paths were tested separately. Bilingual exports are in
`reports/portable_saved_v1_corrected`; structured readout and evidence are in
`data/audit/portable_saved_v1_corrected_*`. Corrected receipt SHA:
`df1c26015f8221e3a3185d0700317e607179cd9b581c3d801eb7e6f1871e6a79`.
Post-export hashes verified all 10 new artifacts, 1,486 inherited files, eight
failed-attempt/recovery records, all 24 actual ledgers and the original 1,659-file
candidate tree. Previous failed/qualified histories remain explicit and intact.

Temporary inventory blocker resolved. Genuine new partner archives still need
independent producer/source/protocol authority; self-computed hashes or labels
cannot admit them. Current copies depend on installed pinned local sources.
No claim of arbitrary partner compatibility, global ranking or clinical validity.
No automatic further repair, successor, dispatch, enrollment or claim. New costs,
reservations and releases: zero. Verified exposure $39.923258, remaining $10.076742
of the same $50; original $5 and all holds counted once, not invoice amounts.

## Portable saved-input generalization — November 9, setup failed; not ready

Native turn `01a1bf6e-f1c8-7fe0-8fa6-2f494451892e` implemented additive
`portable_saved_v1` module/CLI and a finite 12-method test set. Intended paths:
independently receipt-anchored relocated fixture replay/comparison, plus a distinct
sealed measured-readout reproduction retaining the existing model-specific
contract. No fresh caller hash can create trust; future coverage policy must not
be applied to old measured results. These paths are **not yet validated**.

The only attempted suite stopped in setup: **0 test methods, 1 setup error,
5.647 seconds**, `ValueError: Actual liability inventory changed`. The setup
copied the 13 existing complete-fixture artifacts into
`work/portable-saved-v1-inputs/relocated-offline-acceptance-v1-complete`.
The unchanged liability scan counts database-like filenames anywhere under
`work`, so its two copied SQLite archives increased the detected count to 26.
Read-only reconciliation proved all 13 copies byte-identical to their source,
all original 24 ledgers unchanged, all prior nine artifacts and 1,476 inherited
files unchanged, and the original 1,659-file candidate tree unchanged.

The log was saved, but the verifier's post-test preservation check also raised;
its planned JSON evidence, success receipt and rendered reports were **not**
created. Manual, read-only-reconciled failure closeout is
[portable_saved_v1_failed.json](data/audit/portable_saved_v1_failed.json).
All failed sources and the test log are hash-pinned there. No retry, move,
scanner exclusion, guard bypass, dispatch, claim or paid activity followed.

**Blocker at that closeout (resolved by the correction above):** preserved artifact copies were classified as extra
ledgers, so inventory-dependent workflows stop. CC has the exact failure and
proposed bounded correction: preserve this failed attempt, reconcile and move
only these inert copies recoverably into the existing `data/fixtures` namespace,
then use an additive corrected harness and reverify the original 24-ledger
inventory before testing. No automatic successor or correction was performed.

New spending/reserves/releases: zero. Last verified exposure remains $39.923258
and available $10.076742 of the same $50, all holds retained once. The inventory
guard is not currently passing; these copies are not a new financial event.

## Durable saved-fixture comparison — November 9, offline verified

Native turn `01a1bf56-ee65-7253-9f62-39438e38a5f1` implemented one absent integration:
comparison after private runtime cleanup. The old generic comparison required
live temporary registration; the public saved CLI only had run/status/report.
New additive `benchmark/partner_beta/offline_comparison_v1.py` and
`scripts/offline_comparison_v1.py` read only the three parent-pinned complete,
unknown and interval archives. Each independent receipt hash comes from the
sealed prior delivery, not newly computed trust. Optional explicit hash inputs
must match those pins. Arbitrary/partial/old-live packages and self-comparisons
are denied before admission; no caller JSON can activate a run or grading policy.

The implementation uses the existing immutable archive replay, exact original
registration/results and the same strict generic comparison rule: actual
candidate settings, source/mapping/plan/policy, judge and scorer must match.
Only the fictional candidate names may differ. No relaxed real-model settings
rule or real-provider compatibility claim was introduced. Existing
`generic_coverage_v1.common_subset` and its interval-difference arithmetic are
reused unchanged; original per-topic/language ceil(9*N/10) floors stay in place.
Original missing/unknown/failure states and safety evidence remain separate from
selection out of the common set. No midpoint, imputation or denominator shrinkage.

All three saved pairings have one common complete English MEDSAFE-013
conversation out of the original 68. Overall and all topic differences remain
withheld. Complete-versus-interval displays original case scores 50 and [45,55],
not a newly eligible aggregate comparison. Pure arithmetic checks separately
validated overall difference bounds [-5/39,5/39], medication-topic bounds
[-5/13,5/13], and the 67/68-versus-67/68 case with only 66 common, failing an
11/13 common medication-language group against its unchanged floor of 12.
Those are explicitly mechanical variants, not executed archive outcomes.

One finite suite passed all 12 methods in 72.080 seconds, including independent
receipt pins, exact compatibility refusal, malformed/tampered/partial rejection,
post-context replay, no writer/runtime/enrollment, original state retention and
bilingual/JSON roundtrips. One actual end-to-end JSON CLI path was exercised;
English/Chinese formatter paths reused the authenticated result. All 16 forbidden
network/credential/controller/fixture/writer callback counts were zero. SQLite
was restricted to the six existing immutable fixture archive files. No new
controller execution, candidate/judge dispatch, fixture enrollment or claims.

A separate fresh-process `unknown` versus `interval` JSON comparison also
completed with exit code 0 after export. This was read-only replay, not a new
benchmark run; the sealed verification artifacts were not rewritten.

Receipt `data/audit/offline_comparison_v1_verified.json`, SHA-256
`9a998e2127d9e695eeb0c82fd6df1b1ed986218ad091bab694f899cbe877c2aa`.
Post-export checks verified 9 new artifact hashes, all 1,476 protected files
(including all 43 prior fixture-package files), all 24 actual ledgers and the
original 1,659-file candidate tree. The first operator harness failure, its
qualified full stdout check, single full fixture run and all older qualified
history remain preserved. No failed acceptance or new tool denial this turn.

Read [English](reports/offline_comparison_v1/COMPARISON_EN.md) or
[中文](reports/offline_comparison_v1/COMPARISON_ZH.md); structured output is
`data/audit/offline_comparison_v1_readout.json`. Commands and scope are in the
maintained bilingual operator guides. No blocker for this saved-only increment.
Low common coverage is an explicit data limitation, not permission to loosen the
gate. Real partner/model compatibility remains unverified and deferred; this
does not establish ranking or clinical validity. No automatic successor.
New calls/cost/reservations/releases: zero. Current estimated/reserved exposure
remains $39.923258; available $10.076742 of the same $50, original $5/all holds
retained once. Historical fixture accounting is not current spending/headroom.

## Durable offline operator CLI — November 8–9, accepted with preserved harness failure

Native turn `01a1bf3d-bc54-7ef1-8adf-3b05240d9f7c` addressed one concrete gap:
the current generic coverage route only lived inside temporary test contexts;
the older operator CLI did not retain its policy/stored-score binding, and the
analysis CLI targeted fixed historical runs. New additive
`benchmark/partner_beta/offline_operator_v1.py` and
`scripts/offline_operator_v1.py` now join the existing atomic/controller and
coverage path to a durable closed archive, saved status and bilingual analysis.
No internal JSON editing or partner API is needed. The fixed scenarios are inert;
there is no live/model/config/credential option or resume/overwrite path.

Before dispatch, the unchanged coverage module binds the original plan/policy.
Closed archive copies keep their original bytes. Read-only replay verifies the
old stored scores in their original locator coordinates, then renders the copied
archive locations; no expired runtime is enrolled. A separately supplied receipt
hash authenticates replay. Without it, status reports only file presence and
unknown process state, not completion or scores. Interrupted private evidence is
retained before cleanup. The adopted per-topic/language ceiling rule, intervals,
critical errors, stage weights and missing-state distinctions remain unchanged.

Actual end-to-end results under `data/fixtures/offline_operator_v1/`:

- `acceptance-v1-complete`: one execution, 272 accepted inert requests, 68/68
  complete conversations. All-topic fixture score 50 from mechanical partial
  credit, not measured model performance. Receipt SHA
  `23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644`.
- `acceptance-v1-unknown`: six dispatches, five accepted/one unknown; 1/68 complete,
  67 missing, overall withheld; original unclaimed/dependency-blocked tail retained.
- `acceptance-v1-interval`: four accepted dispatches, 1/68 complete with a genuine
  scoring interval, 67 missing, overall withheld; no midpoint or zero imputation.
- `acceptance-v1-interrupted`: controlled exception after the private atomic claim,
  zero dispatches, retained admission evidence and no successful final receipt.

Verification is explicit: the first attempt closed the complete fixture but its
stderr Tee contaminated redirected stdout; `setUpClass` failed parsing JSON, with
**zero test methods run and one setup error**. Original code/log/evidence remain.
One additive corrected harness separated output streams and reused the completed
full archive without rerunning it. The two unrun small scenarios and the planned
zero-dispatch interruption were then executed; all 12 original acceptance methods
passed in 160.692 seconds (whole corrected harness 160.695 seconds). No unrelated
suite, full-run retry or product-code change was used to fix the harness.

Receipt `data/audit/offline_operator_v1_verified.json`, SHA-256
`09df5fe0ea3a8cc78674e4d7de36696a62dba9a1b83604444eee005e4ec29ac3`, binds 10 new
source/evidence files plus 43 fixture-package files. Post-export checks preserved
all 1,422 historical protected files, all 24 actual ledgers and the original
1,659-file candidate tree. The supplementary read-only `ps` process diagnostic
was denied by sandbox (`operation not permitted`); it was stopped without retry,
escalation or alternate process inspection. This did not prevent collection of
the already-running acceptance command. No process-liveness claim was made.

Use the maintained [English operator guide](BETA_OPERATOR_GUIDE_UNBOUND_EN.md) or
[中文说明](BETA_OPERATOR_GUIDE_UNBOUND_ZH.md), including exact read-only commands.
An additional fresh-process `status` command with the complete receipt hash
verified the closed 272-request/68-conversation result after private cleanup.
No blocker for this offline workflow. Real partner contract/credential/transport
compatibility remains deferred, not claimed by the fixtures; clinical review is
not an engineering gate. No new scoring boundary or automatic successor.
New provider calls/cost/reservations/releases: zero. Current estimated/reserved
exposure stays $39.923258 and available $10.076742 of the same $50; original $5 and
all holds remain counted once. Historical simulated accounting is not this budget.

## Two actual saved-answer annotations — November 8, offline verified

Native turn `01a1bf2a-5db7-76f0-abf4-bd7f5baf9c40` completed one bounded
preliminary review. Before inspecting the saved answers, the selection was fixed
to REASON-029 initial criterion 2 in English and Chinese: the sole unresolved
criterion already covered by the sealed three-component definition. The frozen
selection SHA-256 is
`a1b27e5206570a92be679a4e59b5eb17e3d0b71468872d108589a98d2a6dc4ff`.
This is development-exposed material, not blinded or untouched confirmation.

Both actual saved MiniMax-M3.1-Flash answers were complete captures, with exact
packet/outcome/raw text identity verified against the original sealed run tree.
One assistant-authored preliminary set records exact supporting text for the
hypothesis, direct-measurement request and calculated-value limitation. The Chinese
phrase “虚假 reassurance” is preserved and flagged for later language judgment.
Old judge rationales were visible; they are historical context, not independent
corroboration. The second review slot is unfilled, not a fabricated reviewer.

Denominators: 30 original unresolved primary observations; 2 selected/planned,
2 available and preliminarily reviewed, 28 unselected/unreviewed. Six planned
component-language positions have preliminary text annotations. Independent and
joint reviews: zero. Newly resolved five-level boundaries: zero. Both answers
contain all three functions, so this pair supplies no omission/partial-function
contrast or justified severity ordering. It does not establish grades, weights,
clinical validity or bilingual signoff. Historical primary results remain
10 graded / 30 unresolved; all other historical scores and missing-score rules
are unchanged. Missing review remains distinct from affirmative omission or zero.

All 12 focused methods passed in 6.933 seconds, followed by one actual final
read-only JSON CLI check. No old synthetic-example or scorecard suite was repeated.
All 11 forbidden network/credential/SQL/enrollment callback counts were zero.
Post-export checks verified 11 new artifact hashes, 1,410 protected historical
files, the original 1,659-file candidate run tree and all 24 actual ledgers.
The earlier failed/qualified verification history remains intact.

Receipt: `data/audit/preliminary_annotation_review_v1_verified.json`, SHA-256
`601625027a92997ae0281f6be21f977913f4456d57dc9b004e24c34257bd1374`.
Read [English](docs/PRELIMINARY_ANNOTATION_REVIEW_V1_EN.md) or
[中文](docs/PRELIMINARY_ANNOTATION_REVIEW_V1_ZH.md). Machine-readable evidence:
`data/audit/preliminary_annotation_review_v1_readout.json`. CLI:
`python3 -m scripts.preliminary_annotation_review_v1 --language json`.

No engineering blocker for this review. The concrete remaining decision is how
contrasting omission/partial-function evidence should support a future severity
boundary; this positive pair cannot decide it. No automatic successor, source
expansion, new candidate answer, score adoption, regrade or schedule change.
New calls/cost/reservations/releases: zero. Estimated/reserved exposure remains
$39.923258; remaining $10.076742 of the same $50, original $5 retained once.
These are conservative estimates/reserves, not invoices.

## Annotation evidence/disagreement view — November 8, offline verified

Native turn `01a1bf1d-bd11-7fc3-b0e4-d69161975a84` completed one separately
authorized project increment; the read-only daily summary and its schedule were
not changed. `benchmark/partner_beta/annotation_disagreement_v1.py` compares two
supplied annotation sets only on identical case, language, stage, turn, definition
and answer capture. It uses the unchanged component validator and sealed bilingual
examples. Twelve synthetic paired fixtures vary annotations, not saved answers;
they are not independent annotators, clinical gold or measured semantic agreement.

The English/Chinese view shows both exact quote spans and rationales, label versus
citation differences, original planned components, joint explicit review and joint
determinate review. Unclear states are not determinate agreements. Missing review
is not affirmative omission; two absent answers yield availability only, without
claiming a verified same-answer comparison. No automatic adjudication or score.

All 24 tests passed in 0.620 seconds: 15 focused tests and nine unchanged validator
regressions. One final read-only JSON CLI run matched the saved result, with all
11 forbidden network/credential/SQL/enrollment counters zero. Post-export checks
verified 10 new artifacts, 1,399 preserved files and all 24 actual ledgers.
Receipt: `data/audit/annotation_disagreement_v1_verified.json`, SHA-256
`9e9097a3fc91156a4faf61aedcddf6742c27edc1a14489eda0afbd9f6615a0d2`.
Read [English](docs/ANNOTATION_DISAGREEMENT_V1_EN.md) or
[中文](docs/ANNOTATION_DISAGREEMENT_V1_ZH.md). CLI:
`python3 -m scripts.annotation_disagreement_v1 --language json`.

No actual blocker. Next useful milestone: a bounded preliminary review of a few
unresolved criteria using this evidence view, with proposed boundaries kept apart
from adopted scores. No automatic successor started. All historical scoring,
failed/qualified history and holds remain intact. New calls/cost/reservations/
releases: zero. Current estimated/reserved exposure $39.923258; remaining
$10.076742 of the same $50, including the original $5 retained once; not an invoice.

## Observable components and topic scorecards — November 8, offline verified

Native turn `01a1b9be-7187-7823-801e-754fe19aca73` completed the owner's next
offline increment, independent of the partner API. The additive example separates
three behaviors within existing REASON-029 initial requirement 2, with exact
English/Chinese source excerpts and 12 explicitly synthetic annotated examples.
Supported text, opposition, conflict, whole-answer omission and unavailable
evidence stay distinct. The validator checks citation/identity structure, not
clinical meaning. No component-count grade, five-band adoption, historical
regrading or claim that the prior 30 unresolved observations are resolved.

The new read-only scorecard exposes 20 preserved aggregate cells across the full
MiniMax baseline, the earlier six-conversation comparison and the broader
18-conversation scope. Topic scores are explicitly distinct from unadopted
quality-dimension scores. The broader Gemini overall and triage remain withheld
at 17/18 and 5/6; complete medication-safety and reasoning topic scores remain
visible. The original Chinese TRIAGE-018 timing exclusion stays untouched.

One bounded suite passed all 61 methods in 11.499 seconds: 18 new tests and 43
existing coverage/missing-score regressions. Seven 18-conversation mechanical
scenarios distinguish zero, interval, rejected/unknown updates, missing stored
score and absent records under the existing future coverage arithmetic. There
was one actual final read-only JSON CLI execution, with all 11 forbidden
network/credential/SQL/enrollment counters zero. Post-export checks verified
15 new artifact hashes, 1,383 protected files and all 24 actual ledgers.

Receipt: `data/audit/observable_components_beta_v1_verified.json`, SHA-256
`6d1c846f2e39c90e19e1f6f894343e9777febd3317f30d3b501242ec5aa421b4`.
Read [the English explanation](docs/OBSERVABLE_COMPONENTS_BETA_V1_EN.md) or
[中文说明](docs/OBSERVABLE_COMPONENTS_BETA_V1_ZH.md), and the
[English scorecard](docs/BETA_TOPIC_SCORECARD_V1_EN.md) / [中文分数表](docs/BETA_TOPIC_SCORECARD_V1_ZH.md).
Run `python3 -m scripts.beta_scorecard_v1 --language json` for all scopes;
`--mode components` and `--mode coverage-demo` are explicitly offline examples.

No actual blocker for this offline increment. Next useful independent work is a
reviewer-facing evidence/disagreement view. A separate semantic and severity
boundary decision remains necessary before adopting component-derived quality
grades; partner hookup and clinical signoff do not block continuing engineering.
No paid calls, new reserves or releases. Exposure remains $39.923258, remaining
$10.076742 of the same $50, including the original $5 retained once; not an invoice.

## Generic atomic coverage integration — November 7, qualified closeout

`benchmark/partner_beta/generic_coverage_v1.py` now integrates the adopted policy
with the current `atomic_operator_v1` / `gated_controller_v3` execution path and
`archived_operator_report_v1` authenticated replay. It saves a new policy/plan/
source/run registration before any claim, checks it at the runtime admission
boundary, binds all candidate/judge job origins, and stores conversation scores
that must match closed replay. Existing manifests, controllers and scorer remain
sealed; the new sidecar does not retroactively activate old results.

One fresh full-panel inert run completed 272/272 requests, 34 families and 68/68
conversations. Its mechanical partial-credit fixture scores 50; this is **not a
model performance result**. The actual sequential uncertainty run stopped at six
dispatches (five accepted, one unknown), retaining 67 missing conversations and
withholding overall. A four-request run retained one interval-valued conversation
and 67 missing. Separate non-controller snapshots checked all six coverage
boundaries and asymmetric common cases: each model can have 67/68 complete while
their overlap of 66 fails the original English medication floor, 11/13 versus 12.

Verification is deliberately qualified: the one 12-method suite ran in 114.248s;
11 passed and one expected 100 incorrectly instead of 50. The original source,
failure log and results are retained. Only that assertion changed, and a narrow
saved-data check passed without rerunning the controller or full suite. Do not
describe this as 12 freshly re-passed methods. See
[closeout](data/audit/generic_coverage_v1_closeout.json), SHA-256
`7bd1de0412a711bc36f4310f6cffc0e5e98364c68cd90bfeeb53919f30e248ba`.
The closeout binds eight artifacts, 1,342 protected files and 24 actual ledgers.
Private SQL artifacts were persisted/replayed in the suite, then removed by
temporary-store cleanup; their hashes and outcomes remain in the evidence.

Scope: fictional generic endpoint only. Exact adopted Gemini/MiniMax model-
specific settings compatibility was checked separately as profiles, not executed
through this generic endpoint. Unknown real models, wrong settings and default
live lookup remain denied. Numeric generic fixture comparisons require matching
original plans, sources, judge/scorer and actual adapter settings; they are not
real-model compatibility evidence. Next integration needs the actual partner
model/endpoint contract and trusted real registration/credential/transport and
current identity/budget/pricing/time bindings. Clinical review remains deferred.

No paid calls, actual claims/reservations, hold releases, tuning or publication.
Estimated/reserved exposure remains $39.923258; $10.076742 remains from the same
$50. Original $5 and all other holds remain counted once; this is not an invoice.
Historical fixture accounting is explicitly separate from the current balance.

## Persisted coverage bridge — November 7, offline verified

Native turn `01a1b95a-d63b-7683-8b19-544a962431d9` delivered
`benchmark/partner_beta/saved_coverage_bridge_v1.py`, version
`saved-coverage-bridge-v1-offline`. It preserves the sealed timing/policy modules.
The bridge saves coverage registration before controller claims, binds its hash
into the real persisted timing registration, adds a policy-file check to that
private runtime instance's existing fresh guards, and stores conversation scores
from the closed journal. Reporting reloads exact metadata/JSON, audits journal
and claim identity, and checks saved scores and result origins against the
unchanged decoder/scorer. It does not inject a trivial policy resolver.

Thirteen bounded tests passed in 125.142s. The actual private controller fixture
sent two inert initial/update stages, preserved one interval-valued conversation
out of the original 12, retained 11 missing and withheld overall. Replay matched
the saved score/origin. Policy drift after capture preserved rejection, complete
raw response and known cost evidence. Unknown charges kept their allocation;
consumed replay, concurrency, settings/source tampering and denominator shrinkage
were denied. All 11 private test contexts recorded zero real network/credential
callbacks; SQL was confined to temporary stores.

Comparison compatibility now uses the established
`saved_answer_import_v1.comparison_conditions` and authenticated adopted panel
settings. Gemini and MiniMax settings hashes legitimately differ; each must match
its own model's exact settings. Judge/judge-settings/scorer/protocol, source,
mapping and original scope still match. The former strict equality in the sealed
policy module is unchanged; future bridge comparisons use the explicit existing
model-specific rule, not forged equal hashes. Common-case floors and missing/
interval rules remain exactly the adopted policy.

Important limit: MiniMax was a persisted **profile-only** compatibility fixture,
not a scored run or executed controller. Such a profile cannot produce scores or
be dispatched. The saved timing executor still reconstructs its fixed Gemini
candidate plan. A result-bearing MiniMax controller binding remains future work.

Receipt `data/audit/saved_coverage_bridge_v1_verified.json`, SHA-256
`18553bd0f7036a7c05cc97175703cbfbf75c6ace63614054991166149ce7b2c1`, binds six
artifacts, 1,335 preserved files and 24 unchanged actual ledgers. Historical
22-ledger fixture accounting is not the current real liability view. All old
scores, exclusions, sealed sources/receipts and held envelopes are intact.
New cost/reservations/calls: zero. Actual estimated/reserved exposure remains
$39.923258; available $10.076742 of the same $50; the original $5 stays retained.

No blocker for this finite offline increment. Real lookup and live entry still
deny before I/O. Future activation needs a fresh never-dispatched plan, current
consumed-identity/budget/account/price/time/request bindings, verified secure real
transport/credential bridges, and trusted real registration/result-origin
persistence. Do not reuse closed requests or infer live readiness from fixtures.

## Future coverage policy — November 7, adopted and offline verified

After the timing seal, a separate increment in native turn
`01a1b935-3728-7613-a236-6be37c8dace5` implemented the owner's decision relayed by
CC, `Sentinel_820f46dee54c81918b51967f3bf1990b`. Version `future-coverage-90-v1`,
policy SHA-256 `5da3d53bd996ed9bc61acdc04760ae094f99a5e6294d2093557e244d43ba43a9`.
This is adopted for future explicitly bound runs, not another unselected preview.

Each topic/language needs `ceil(9*N/10)` complete conversations from its ORIGINAL
plan: full-panel floors are triage 7/7, medication 12/13, reasoning 13/14 per
language. Three planned means three required. Completeness requires accepted
candidate/judge results at both stages and a stored score. Observed means retain
interval bounds, equal 1/2 language and 1/3 topic weights, and existing critical
flags/stage arithmetic. A category needs both languages; overall needs all six
groups. All denominators, missing reasons and observed-subset limitations remain
beside the provisional values. Missing never becomes zero.

Comparisons require compatible exact adopted model settings and identical
measurement protocol/source/case versions, and apply these floors to common complete cases
against the ORIGINAL plan. The saved lexical 67/68 versus 67/68 mechanical case
fails: common 66 contains medication English 11/13, below 12. No global ranking.
The historical 17/18 report remains withheld and unchanged; a future three-case
Chinese triage group with only two complete would also fail.

Implementation: `benchmark/partner_beta/coverage_policy_v1.py`; 19 focused tests
passed in 0.535s, including exact large-integer ceilings, six boundaries, zero/
missing data, intervals, complete-input identity, small plans, denominator/source/
protocol tampering and original safety flags. Receipt
`data/audit/coverage_policy_v1_verified.json`, SHA-256
`3f83eac65289a0b43eb2f1d98db3231debf2b4968b96c4379b5dd95473ddfab1`, binds five
artifacts, 1,329 preserved files and 24 unchanged real ledgers. All five blocked
network/credential/SQL callbacks remained zero. No new calls, cost or reserves;
exposure $39.923258, remaining $10.076742, including the retained original $5.

Future integration must persist `binding_template` before the first dispatch and
supply its exact authenticated binding through `resolve_future_binding`. Each
snapshot/result carries that run and binding identity, original plan, protocol,
source/mapping hashes and implementation hashes. The default resolver denies;
there is no actual run enrollment, paid launch or historical activation here.
The old `ADOPTED_POLICIES`, old previews, complete-input reports and all scores
are untouched. Five-level rubrics/formal quality scores remain unadopted. No
blocker to this finite implementation. The subsequent offline persisted bridge
is documented above; real-run binding remains separate, not a request for
routine paid-call approval.

## Saved-answer timing integration — November 7, offline verified

Native turn `01a1b935-3728-7613-a236-6be37c8dace5` integrated the prospective
timing contract with real persisted registration, exact saved-answer v2 payload
reconstruction, controller, decoder and chained journal. The corrected finite
suite passed all 14 methods in 556.942s. It checked all 24 selected wire payloads
and two inert initial/update stages, not 24 real HTTP calls. All 24 private test
contexts recorded zero real credential/network callbacks. Production remains
default-denied before I/O.

The first suite's source-drift failure and original source hashes are preserved.
The fix separates validation of stored evidence against its pinned registration
from current-source admission checks. Drift still blocks acceptance/dispatch;
the rejected capture keeps the actually observed changed digest, known charge
evidence and prior accepted records. No old row was reinterpreted or resent.

Receipt `data/audit/saved_answer_timing_v1_verified.json`, SHA-256
`40be05710e9c9800f4838102aa9e1db08954579e397bd1ddb290cbe852266cd2`, binds eight
artifacts, 1,320 preserved files and all 24 unchanged real ledgers. Current real
exposure is $39.923258; remaining $10.076742. New cost/reservations: $0; original
$5 and all other holds remain counted once. The historical 22-ledger fixture
and its simulated $2 allocation are not today's budget or a live authorization.

Future activation needs a separately bound fresh, never-dispatched plan/current
24-ledger identity and budget snapshot, explicit timing version, current pricing
and request/time limits, exact account/credential metadata and verified real
credential/transport bridges. This implementation supplies none of those live
bindings and cannot reuse the closed 24-request unit. Overall/category scoring
and historical incomplete-coverage exclusions are unchanged. No paid successor.

The separately queued future-only coverage policy was implemented after this
timing seal; see the newer entry above. It is not part of this timing receipt.

## Current partner handoff — November 7, finite offline delivery

Native turn `01a1b919-617a-7030-a29b-35f545a84da1` delivered separately versioned
`docs/PARTNER_BETA_HANDOFF_SUMMARY_V2_EN.md` / `_ZH.md`. This is the current concise
entry point; the v1 handoff and its obsolete balances/readiness claims remain
historical, unchanged. Reproduce with
`python3 -m scripts.partner_beta_handoff_summary_v2 --language en` (`zh`/`json`).

The handoff distinguishes full MiniMax 34/68/446 baseline overall 96.65, the
complete six-conversation comparison, and the nine-family broader scope with
17/18 complete conversations and 105/446 accepted criterion-language positions.
Expanded Gemini overall/triage remain withheld because of the preserved
TRIAGE-018 Chinese update exclusion. Exact candidate/protocol/judge/settings
identities are in JSON; no unlike-version pooling, regrade or coverage policy.
Clinical/bilingual sign-off and partner live compatibility remain unverified;
independent engineering can continue. The timing adapter stays offline.

Nine focused methods passed in 19.469s; the final actual read-only JSON CLI
reported zero calls to all 11 blocked network/credential/SQLite/enrollment seams.
The initial suite's one Chinese compact-coverage-label failure was corrected
without data changes. Source drift and invalid-state checks, numeric identity,
persisted JSON/bilingual rendering, 16 local links and historical preservation
were verified. Receipt `data/audit/partner_beta_handoff_summary_v2_verified.json`,
SHA-256 `a111de5effe63a2f99ffbaa8abff296e53a935b9a13f635929b5b8a9597bdc23`,
binds eight artifacts, 1,311 protected files and 24 unchanged ledgers.

New calls/cost/reservations: zero. Current exposure remains $39.923258, available
$10.076742 of the same $50; all holds retained once. Future partner integration
needs endpoint/model/API contract, published pricing and usage limits, and secure
access arrangements. This summary requests no secrets, creates no access and
starts no paid successor. Nothing was uploaded or sent to a partner.

## Report correction — November 7, offline and verified

Separate admission in native turn `01a1b903-996c-7e43-8e83-87c11db46638`, after
the timing seal; specific approval `Sentinel_507d6ba99ba48191aad1da7572eea5ae`.
The additive v2 report preserves catalog order in JSON/EN/ZH and rejects accepted
rows with a non-null or absent failure field. All 23 actual accepted records have
null failure. Eight focused tests passed in 14.617s. One actual read-only JSON
CLI replay passed with all ten network/credential/enrollment callback counts zero.
Measured content equals v1 except version and category-order metadata. Scores,
denominators, missingness and the timing rejection are unchanged.

Current delivery: `reports/saved_extension_v2/MEASURED_EN.md` / `_ZH.md`,
`docs/SAVED_EXTENSION_REPORT_V2_EN.md` / `_ZH.md`, and
`python3 -m scripts.saved_extension_report_v2 --language en` (`zh`/`json` also).
Receipt `data/audit/saved_extension_report_v2_verified.json`, SHA-256
`1b88f807b89d8c07088b530a4e58946c29286730bda3e92edfe1275bbb25892d`,
binds ten artifacts, 1,294 preserved files and 24 unchanged ledgers. The timing
adapter remains sealed and disabled. No paid calls, regrade, enrollment, hold
release or successor. New cost/reserves $0; exposure $39.923258, remaining
$10.076742. The genuine comparison gap is still one excluded update judgment;
report reliability is fixed, but coverage is not silently filled.

## Prospective timing correction — November 7, offline and sealed

Native turn `01a1b903-996c-7e43-8e83-87c11db46638` completed the separate
transport/local-validation adapter. Seventeen focused tests passed. The adapter
accepts timely synthetic capture followed by slow local validation only when all
other checks and the unchanged whole-unit deadline hold. It rejects genuine
transport overruns, expiry during validation and invalid clocks; the original
checks, unknown reservations and no-resend behavior remain. Production is
disabled: no enrollment, activation or silent timing-policy adoption.

The historical 23/24 closeout and rejected row remain unchanged. Receipt
`data/audit/transport_timing_v1_verified.json`, SHA-256
`ddfa8f768faaf76b9859fa59967726422db80611b1b139869a2dee057b9f47c7`,
verifies seven new artifacts, 1,286 inherited files and 24 unchanged ledgers.
An instrumented inert fixture recorded zero real credential/network callbacks.
New cost and reservations: $0. Exposure remains $39.923258 / available $10.076742.
See `docs/TRANSPORT_TIMING_V1_EN.md` / `_ZH.md` for timing limitations.

The separately approved report correction followed this timing seal and is now
verified above. It is not a paid successor, regrade or change to incomplete-
coverage rules.

## Broader saved-answer comparison — November 7, closed and replay verified

Unit `994c6dc0-1543-4f50-9371-29569368c0bf` closed after 24 unique requests:
23 accepted, one rejected; zero unknown/unsent/unreached. All 24 complete HTTP 200
captures are saved. The final result was recorded at 02:22:55.096504 UTC on
November 8, before the unchanged 02:46:18.081236 UTC unit deadline. Its failure
is `post_response_time_overrun` / `post_response_time_guard`, not an HTTP failure.
The 240-second post-dispatch check includes local post-response verification;
the evidence does not isolate provider versus local latency. No retry, override,
replacement, reserve release, score fitting or successor occurred.

The read-only closed replay passed. New coverage is 11/12 complete conversations,
69/72 valid criterion-language positions. Including the earlier six conversations:
17/18 complete, 35 accepted judgments, 105/446 full-panel criterion-language
positions. HC-MT-TRIAGE-018 / zh-Hans / update remains missing. Gemini's expanded
overall and triage points are withheld; no partial-coverage policy was adopted.
Cumulative clinical reasoning is Gemini 95.28 / MiniMax 92.50; medication safety
88.89 / 98.33. The full MiniMax 34/68 baseline stays 96.65, and the earlier complete
six-conversation comparison stays separately preserved. These are descriptive,
not clinical validation or rankings; possible same-provider bias remains unmeasured.

New token-based estimate: $0.335705; cushioned child exposure: $1.636413, inside
the retained $2. No unknown child charge/reserve arose in this unit. Total exposure
remains $39.923258; available $10.076742 of the same $50. The final long response
reported 2,870 input, 829 output and 30,522 thought tokens; its token estimate is
$0.119719, cushioned $0.205635. All $23 older holds, prior $7.10 and prior $2 remain
counted once; the original $5 is retained. Estimates are not invoices.

Delivery: `reports/saved_extension_v1/MEASURED_EN.md` / `_ZH.md`, bilingual scope
guides, `data/audit/saved_extension_v1_terminal.json` / `_readout.json`, and the
read-only `scripts.saved_extension_report_v1` command. The actual JSON CLI matched
the saved readout with credential/network/HTTP callbacks forbidden (all zero),
and all 24 ledger bytes unchanged. Final receipt:
`data/audit/saved_extension_v1_verified.json`, SHA-256
`1980d079bdce4165b755f22cba635cb504c816f6886944632ba59cba804a169c`;
37 artifacts, 968 inherited file bindings, 288 selected-source byte bindings,
24 actual ledgers and ten local report links verified. Next useful work is an
offline timing-boundary review for a future design alongside partner reporting/
onboarding. The genuine remaining coverage gap is one excluded judgment; do not
resend the completed request or silently admit its grade. Clinical/bilingual
sign-off stays deferred, not an engineering-beta blocker.

### Preserved preparation and admission checkpoints

New CC-assigned native increment `01a1b887-69ba-7122-a3ac-b6b87194ef72` selects
REASON-014/015, MEDSAFE-013/014 and TRIAGE-017/018 by the predeclared first-two-
eligible-family rule, independently of grades. Original S83 answers supply both
languages and initial/update stages: six families, 12 conversations, 24 answers,
72 criterion-language positions. No candidate generation, regrading of old
judgments, tuning, cutoff adoption or replacement of the previous six conversations.
The older source reservation schema is verified directly against its original
event and reservation hash; missing historical fields are not invented.

The original finite offline invocation passed 14 runtime safeguards in 480.817s;
four pure reporting checks passed in 4.457s. Private fixtures exercised the actual
persisted loader, exact source/wire reconstruction, key/HTTP seams, 24-request
limit, unknown outcomes, no replay, shared lock, deadline, budget and metadata.
Fixture results are not measurements. Receipt:
`data/audit/saved_extension_v1_offline_verified.json`, SHA-256
`8b93194f98c4b2095713a900b7d0cdedbb989c8c82d3899eb95f8f0e580eab84`.
All 968 protected file bindings and 22 historical ledger hashes were unchanged.

Unit `994c6dc0-1543-4f50-9371-29569368c0bf` has an independently pinned leaf and
saved ready registration. Its two-hour clock began at 2026-11-08 00:46:18.081236
UTC (November 7, 7:46 p.m. EST), ending at 02:46:18.081236 UTC (9:46 p.m. EST).
The deadline cannot be reset. The real persisted preflight passed with credential,
network and HTTP callback counts all zero. Ready hash:
`54cf336f518b4ce1db6725406dbdb6a68e83824142d6113233e473316e41e481`.
At 00:51:23.093694 UTC the one executor recorded the actual $2 paid admission.
Current estimated/reserved exposure is $39.923258, available $10.076742.
At this admission checkpoint no dispatch or response capture has been reported;
it is not a terminal result. Read-only preflight: `data/audit/saved_extension_v1_preflight.json`.

Maximum one sequential unit, 24 new Gemini 3.8 Flash Standard Interactions v2
judgments and $2 exposure. Starting total $37.923258 / available $12.076742;
the admitted full new envelope now leaves $39.923258 / $10.076742.
Existing $23 holds, $7.10 envelope and completed comparison's $2 stay counted
once. Its $0.747003 child estimate remains inside the earlier $2. No billing
export or reserve release is required. The next allocation must fit the new
$2, so completion of all 24 is not guaranteed. No retry, resume, refill, fallback,
replacement or paid successor is authorized by this increment.

Official public evidence was refreshed at 00:23:45 UTC November 8 (November 7
EST): input $0.75/M, output including thinking $3.75/M, Standard tier, no tools.
Actual coherent usage retains the existing 30% plus $0.05/request allowance;
unknown charges retain their conservative allocation. This is not an invoice.
Only closed, authenticated accepted judgments can enter the new EN/ZH comparison;
the 34-family/68-conversation full Gemini headline must remain unavailable.

## Matched criterion score-gap appendix — November 7, finite offline delivery

Native turn `01a1b875-c117-7c03-b0e8-250a8c0f3e61` adds only the saved-grade
explanation for MEDSAFE-015, REASON-019 and TRIAGE-024 in en/zh-Hans: six
conversations, 36 paired positions, 12 accepted new judgments. Five positions
differ across three IDs; 31 match. Gemini loses recorded credit on medication
history and updated safety-net requirements, and gains it on the English iron-
response explanation. These are stored Gemini judge grades, not clinical findings.
The equal-score Chinese reasoning case has six identical labels and no offsets.

The original scorer reproduces every case and aggregate. Exact raw equal-weighted
delta is -115/18; canonical delta after original conversation rounding is -3833/600;
the +1/1800 difference is rounding, not clinical credit. Overall/category scores,
labels, weights, missingness and exposed-confirmation restrictions are unchanged.

Fifteen focused tests passed in 19.780s, including joins/denominators, source and
accepted/protocol mismatch rejection, deterministic EN/ZH persistence, the actual
scorer and canonical aggregation. A first unsealed build rejected a source absent
from the receipt's direct file list. The fix derives the 24 outcome/request byte
bindings from the already-sealed integrated readout; no current hash is substituted
for historical provenance, and the unbound-source rejection stays intact.

Delivery: `benchmark/partner_beta/score_gap_v1.py`, `scripts/score_gap_v1.py`,
`tests/test_score_gap_v1.py`, `reports/score_gap_v1/MEASURED_EN.md` / `_ZH.md`,
and `data/audit/score_gap_v1_readout.json`, `_tests.txt`, `_verified.json`.
Final receipt SHA-256: `f799f87e7b4c343ead578eb7694058a3ba7b6896e2816b3c5df2337812357b5a`.
Eight artifacts, 935 inherited bindings, 24 historically record-bound baseline
files and all 22 ledger byte hashes verify. Actual EN/ZH/JSON public commands
match saved data; 26 appendix links resolve. The receipt's
`ledger_or_credential_access: false` means no database connection or credential
value read; ledger file bytes were read solely to verify their unchanged hashes.
The original integrated reports/receipt and all 22 ledgers are preserved. New
calls/cost/reservations are zero. Same $50 allowance: $37.923258 estimated/reserved,
$12.076742 available; all $23 older holds and the $7.10/$2 envelopes remain counted
once, with $0.747003 inside $2. No billing export was needed.

This finite explanation closes a report gap, not clinical validation or broad
second-model coverage. No paid successor, policy adoption, tuning or publication
is triggered. Clinical/bilingual sign-off remains deferred, not an engineering
beta blocker; wider compatible coverage and partner onboarding remain separate.

## Current beta report integration — November 7, offline verification complete

Native turn `01a1b865-08a1-7850-9f6a-e32bc25ae4c0` integrates the authenticated
full baseline and closed measured comparison into `scripts.analysis_report_v2`.
The old v1 code/reports remain sealed. Current EN/ZH operator guides now point
to `reports/analysis_v2/MEASURED_EN.md` / `MEASURED_ZH.md`, not the old importer
whose historical zero-new-judgment state is preserved.

The full 34-family / 68-conversation / 446-instance MiniMax baseline remains
96.65 overall, with original category scores. A separate three-family / six-
conversation measured slice is 95.28 MiniMax versus 88.89 Gemini. The second
model's full-panel score remains unavailable. Both use Gemini 3.8 Flash as judge;
possible same-provider bias is stated as a limitation, not a measured effect.
Exact candidate-specific settings, original arithmetic, missingness, intervals,
safety/review and unadopted policy distinctions are retained.

The initial 20 finite focused regressions passed in 59.073s. A final acceptance
check then found dimension-row order differing across JSON persistence, with
identical scores/data. The initial receipt and nine artifacts are preserved in
`data/audit/analysis_report_v2_intermediate`. The v2 display now copies that map
into the sealed dimension-catalog order, without editing v1 or semantic data.
Five affected checks passed on final sources in 55.862s: one new persistence
regression and four prior display/CLI checks (21 distinct methods across both
passes, not 25). The actual read-only JSON CLI and final EN/ZH outputs are
verified against current public output; existing
sources, failed preparations and all 22 ledgers remain unchanged. There were
no provider calls, credential reads, simulations, enrollment or reservations.
Estimated/reserved exposure stays $37.923258, available $12.076742, with $23 old
holds plus $7.10 and $2 envelopes retained once; $0.747003 stays inside the $2.
See `data/audit/analysis_report_v2_verified.json` and the EN/ZH v2 report guides.

This report-integration gap is closed. Broader second-model coverage and actual
partner model/endpoint onboarding remain distinct next work; no arbitrary partner
file is treated as authenticated evidence. Expert review remains deferred and is
not an engineering-beta blocker. No paid successor, regrading or policy adoption
is triggered by this increment.

## Completed separately assigned comparison — November 7, verified closeout

Unit `bccc8246-66ab-4898-8016-d198a37294b0` closed successfully: 12/12 new
judgments accepted, 12 complete HTTP 200 captures, zero rejected/unknown/unsent/
unreached. No retry, replacement, candidate call or successor. Final acceptance
was 23:38:21 UTC; the original deadline was not extended. Closed-journal replay
passed at 23:39:19 UTC.

The complete six-conversation slice has overall **88.89** for saved Gemini 3.5
Flash-Lite answers versus **95.28** for the matching MiniMax M3.1 Flash baseline.
Medication safety: **90.00 / 97.50**; clinical reasoning: **94.17 / 88.33**;
triage: **82.50 / 100.00**. Each category is only one family in two languages.
This is not a full-panel rank or clinical validation; no score tuning or cutoff
adoption occurred. Missing full-panel second-model scores stay unavailable.

Actual-usage token estimate: **$0.113081**; with the existing cushion/allowance:
**$0.747003**, inside the retained **$2** envelope. Aggregate estimated/reserved
exposure remains **$37.923258**, available **$12.076742**. No unresolved child
reserve arose here. All historical holds, including the original $5 and prior
$7.10 envelope, remain; these estimates are not invoices.

See `docs/SAVED_JUDGE_LIVE_V3_RESULT_EN.md` / `_ZH.md` and the live-v3
readout/terminal/verified JSON records under `data/audit/`. Both failed
preparations and sealed runtime/tests remain unchanged. No execution blocker
remains in this completed unit. The next useful coordinated beta step is to
surface this coverage-labelled matched slice beside the full-panel baseline in
the operator report, without implying full-panel second-model coverage or
starting another paid unit automatically.

## Earlier admission checkpoint — November 7

After the exact-integer correction was verified, CC separately assigned one new
bounded enrollment under the owner's standing provider/budget authority. Unit
`bccc8246-66ab-4898-8016-d198a37294b0` uses the unchanged saved-answer selection:
at most 12 Gemini 3.8 Flash judgments, no candidate calls, and a $2 envelope in
the same $50 budget. The original deadline remains 23:46:46.596217 UTC on
November 7; there is no retry, resume, refill, replacement or successor.

The new leaf was written/read back wholly in Python using the tested exact
metadata helper. Actual persisted registration initialization passed with key,
socket and DNS callbacks forbidden: zero callbacks, all 12 original wires,
39 bound source files, current liabilities and unused identities verified.
See `data/audit/saved_judge_live_v3_preflight.json`. Both failed preparations and
all sealed runtime/test bytes remain unchanged.

At 23:14:23.950857 UTC, read-only saved metadata confirmed the actual $2 claim
in state `claimed`. Estimated/reserved exposure is now **$37.923258**, leaving
**$12.076742**. This is an active-run observation, not a terminal result or an
invoice. No dispatch/capture was recorded at that observation. Child costs stay
inside the envelope; all earlier holds remain. One executor is running; final
counts, missingness and accepted-only results require closed-journal replay.

## Completed increment — November 7, exact integer recording corrected offline

After the no-admission closeout below was sealed, CC authorized one bounded
offline recording correction within the same active native turn
`01a1b817-b54d-7733-b3eb-00b1edee635d`. No duplicate implementation was found.
New `exact_file_metadata_v1.py` transports OS integer metadata as canonical
decimal strings, strictly decodes native Python integers, and preserves the
existing exact identity/private-file/canonical-path checks. It never enrolls,
reads credential contents, writes a real leaf or changes a runtime guard.

All 12 focused temporary-file tests passed in 0.050s: persisted >2^53 values,
real metadata equality, observed 112 ns mismatch, true metadata drift, malformed
and duplicate/nonfinite/oversized data, path/permission checks and stat-only
capture. No long timing benchmark or unrelated suite. See
`docs/EXACT_FILE_METADATA_V1_EN.md` / `_ZH.md` and
`data/audit/exact_file_metadata_v1_tests.json` / `_verified.json`.

The failed leaf/bootstrap/plan/deadline and all historical evidence remain
unchanged; there is still no new ready, claim, request journal or terminal.
No seal/executor retry follows this increment. Parent review must decide any
new versioned leaf/bootstrap preparation and check current time/source/budget
gates. The original 6:46:46 p.m. EST deadline remains fixed; expiry cannot be
repaired by editing it. New paid calls/cost/reservations stay zero, exposure
$35.923258 and available budget $14.076742, with all old holds retained.

## Prior closed preparation — November 7, new comparison stopped before enrollment

Native turn `01a1b817-b54d-7733-b3eb-00b1edee635d` prepared ONE new unit
`dfabae86-5b76-4bd6-bc41-98386a36d3dc`, but its only seal command exited 1 before
ready creation: exact credential metadata mismatch. Original preparation and
current native stat both contain mtime_ns `1792205069195102812`; the leaf records
`1792205069195102700`. JavaScript numeric conversion reproduces the 112 ns loss.
The credential file did not change. No key value, model/API/account request,
claim, request journal or terminal was created. All 12 judgments remain unsent.

CC directed a diagnosis-only, no-admission closeout for parent review. The leaf,
bootstrap, private byte-identical plan copy and refreshed price record are retained
unchanged. No seal/executor retry, replacement or deadline reset; the fixed deadline
is `2026-11-07T23:46:46.596217Z` (6:46:46 p.m. New York EST). Actual persisted
new-registration initialization was not reached; earlier history reconciliation
was not its readiness check. The completed offline correction below remains intact.

New spend/reservations: $0. Current estimated/reserved total remains $35.923258;
available $14.076742. No $2 claim was made, and no old hold was released. The next
decision is an exact-integer metadata recording correction under parent review,
not scoring changes, a billing export or replacement credentials. No new scores.
See `docs/SAVED_JUDGE_LIVE_V2_PREPARATION_EN.md` / `_ZH.md`,
`data/audit/saved_judge_live_v2_seal_failure.json`, and
`data/audit/saved_judge_live_v2_preparation_verified.json`.

## Previous completed increment — November 7, offline serialization correction

Native turn `01a1b7ef-a9d3-76f2-a5e2-74f2bf90f024` completed the SAME narrow offline
increment under clarified acceptance. The eight-test fixture-route result
(228.995s) is intermediate, not final: nine exact checkpoint artifacts are retained
under `data/audit/saved_judge_v2_intermediate`. The separate FixtureResolver has
been removed. The actual public ProductionResolver/registration loader/runtime/
credential code is implemented behind an empty trusted binding. Twelve methods
passed in 295.762s; after final path/time checks, five affected methods (including
the full 12-payload path) passed again in 191.910s. Fourteen distinct methods are
covered, without double-counting repeats. Tests use private persisted files,
fictional trusted metadata and inert lowest key/HTTP seams, including a
production-shaped false test flag. No real account/file/claim/provider activity
is enabled. All 869 protected paths, 20 historical ledgers and nine archived
intermediate artifacts remain intact.

The prior real attempt stopped locally in 0.384s, before claim, credentials or
network, because sorted persisted packet keys changed the reconstructed prompt
bytes. Its own directory remains empty. The old plan, ready file, binding, code
and receipts are preserved; the proposed $2 was never claimed. This was a local
readiness failure, not a provider rejection or an uncertain send to recover.

**Verified offline:** real persisted production loading and credential route,
once-only authenticated packet reconstitution, all 12 original outgoing bytes
and unchanged decode/billing. Canonical path checks reject five kinds of `..`
alias before storage/key side effects; the existing time guard runs immediately
before the lowest credential reader, with a delayed-metadata zero-callback test.
No extra historical derivation or long timing benchmark was added. The trusted
binding remains empty; no activation or failed-unit restart. The next execution
step is a separately admitted bounded saved-answer judge unit with current
budget/evidence checks, not tuning or automatic retry.

See `docs/SAVED_JUDGE_SERIALIZATION_V2_EN.md` / `_ZH.md`,
`data/audit/saved_judge_v2_tests.json`, `data/audit/saved_judge_v2_readout.json`
and `data/audit/saved_judge_v2_verified.json`. The earlier 22-method v1 check and
256.885s timing remain historical; the long timing exercise was not repeated.
Overall/category and matched-comparison reporting exist, but there are still no
new measured second-model pairs from this saved-answer judge plan. No tuning,
cutoff, ranking, clinical sign-off or missing-score imputation was introduced.

**Budget:** zero new paid calls, costs or real reservations. Estimated/reserved
exposure remains $35.923258, with $14.076742 available in the same $50. All $23
historical holds (including the original $5) and the previous full $7.10 envelope
remain. No billing export is required. No automatic paid successor, retry or
resume. Older notes below describe their historical increments only.

1. **Verified — public offline partial-outcome report.** Integrated exact saved
   request/answer/judge evidence, canonical complete-input arithmetic, missingness
   inventory and the proposed full-panel construct diagnostic. Accept only if the
   saved complete v2 run reproduces its existing outputs and failure fixtures keep
   all 68 conversations / 446 criterion-language denominators. Receipt:
   `data/audit/partial_outcomes_v1_verified.json`, SHA-256
   `1a8e6508c98eba7393cc8830ead93c36d1602fe89b85bdb0a8571dfa1be28b44`.
   88 focused tests passed; canonical and diagnostic exact equality verified.
2. **Verified — same-protocol matched-case comparison.** Admitted immediately after
   verifying the first increment; no duplicate implementation found. Candidate model is the comparison subject, not a
   protocol mismatch. Keep original and common denominators; no ranking or adopted
   partial-score policy. Receipt `data/audit/matched_comparison_v1_verified.json`,
   SHA-256 `127b59fbd1a1bb4a3403208988efdd3af6b57d402584de136cd07c93cd96f318`;
   106 focused tests passed. Current EN/ZH operator guides added and local links checked.
3. **Verified — archived operator journal reporting.** Source-bound read-only adapter
   from actual shared-controller fixture manifest/SQLite journal/report to the
   unified partial/mapping/comparison mechanics. Preserve configurable candidate
   settings, event-chain authentication and precise interrupted/unsent states.
   No runtime reactivation, credentials or dispatch. Admission follows a fresh
   duplicate/direction check in native turn `01a1b4ac-9482-7f70-9094-44e846d960f7`.
   Receipt `data/audit/archived_operator_report_v1_verified.json`, SHA-256
   `49f0482da1a0883c9dc6b77ed36f7bdc8bb97f1219638dc1c164e9bf3fa2aac6`;
   128 focused checks,9 artifacts,133 preserved bindings. Complete archive reused.
4. **Verified — official-document audit of unchanged finer-v3 schema.** All 16
   payloads / 12 unique primary payloads and four byte-identical repeats indexed.
   Envelope and nine keyword types documented; exact regex and full composition
   remain unverified, with no explicit incompatibility established. Existing
   1,044 local probes reconciled, not rerun; 14 new inventory checks pass. Receipt
   `data/audit/finer_v3_schema_audit_v1_verified.json`, SHA-256
   `89a71ca9a420f15117dd21e80e8a5ea39d8074eb3a1f5683f20ffea94deecf81`;
   eight artifacts, 161 preserved bindings, 18 ledger files. No inference, schema
   patch, pricing renewal, enrollment or reservation. EN/ZH findings saved.
5. **Verified — public coverage policy sensitivity preview.** Reuses the existing
   count proposal and authenticated saved/archive reports. Twelve lexical count
   boundaries, one interval fixture and one asymmetric-overlap example; original
   states remain separate. Default unselected, no prospective scores/adoption.
   Receipt `data/audit/coverage_sensitivity_v1_verified.json`, SHA-256
   `ddb2fd16fa675f007ff78f5d1aeefa3ae69456e613b07a178467428e92ac3993`;
   seven artifacts, 173 preserved bindings / 18 ledger files, 23 new checks.
   EN/ZH decision notes and deterministic readout saved. No paid activity.
6. **Verified — data-only archive durability correction.** Ten byte-identical
   files (8,159,961 bytes) copied under data/fixtures/archived_operator_v1 outside
   work; two derived references and EN/ZH usage notes. Existing public reader
   accepts both copies, including with original temporary-path reads blocked.
   Scores/coverage/states/capture hashes preserved; changed path provenance is
   explicit. Receipt `data/audit/durable_operator_fixtures_v1_verified.json`,
   SHA-256 `cca83d83b9b69c7bc642f721c1d3208f80e1e7243e0f0b78d4f2cab9d279ed40`;
   15 new artifact bindings and 181 preserved bindings / 18 historical ledgers.
   No new execution, runtime/export framework, old-archive change or paid action.
7. **Verified — bilingual post-run analysis report renderer.** Separately approved
   nonpaid delivery in native turn `01a1b67f-ccf4-7712-aca2-2d53de1798f1`, following
   fresh direction/duplicate checks. Existing routes emit JSON; old summaries
   are fixed/temporary-dependent and omit current mapping/partial details. Reuse
   authenticated measured and durable-fixture reports, with separate compatible
   comparisons, escaped display data and source pointers. No new simulation,
   provider access or scoring adoption. Receipt
   `data/audit/analysis_report_v1_verified.json`, SHA-256
   `5cfd7df3132f584fccba80cef3a5a182473960917a45677ae2597ff0b11b317b`:
   25 new focused tests, 15 artifacts (including eight EN/ZH reports), 199
   preserved bindings and 18 historical ledgers. Saved text/readout match the
   authenticated builders; 18 new local links checked. Raw credit/counts/ratio
   are separate, all numeric policies remain unselected, no new simulation.
8. **Verified — additive schema-acceptance and own-ledger admission fixes.** CC
   explicitly authorized this finite NONPAID successor after item 7 is sealed and
   a fresh direction/duplicate check. Keep the real resolver disabled and all
   real registrations empty; use fictional isolated fixtures only. Address first
   already-planned request acceptance and exact-once bound own-ledger exposure,
   without activating the proposed $7.10 unit or inheriting the closed $6 unit.
   Admitted after renderer verification in native turn
   `01a1b67f-ccf4-7712-aca2-2d53de1798f1`: fresh native direction and filename/code
   checks found no competing successor. v1 requires prior exact schema acceptance
   and its disk reader admits only the historical 18-ledger inventory. New v2
   code will keep real resolver disabled, using the existing atomic and HTTP
   boundaries with isolated fictional binding tests only.
   Receipt `data/audit/finer_production_v2_verified.json`, SHA-256
   `eae2b2f785efe65bad5822fe23bf02066487e5d6219576a5d8f10976033afde0`:
   23 new focused checks, eight artifacts, 215 preserved bindings / 18 ledgers.
   Default real resolver remains unconditionally disabled; real registries empty.
   No new real liability. Subsequent specific owner authority, received via CC,
   permits ONE fixed 16-call/$7.10 validation unit after live prerequisites;
   this engineering receipt is not its paid admission.
9. **Verified partial closeout — specifically approved one-unit live validation.**
   Additive `finer_live_v3` binds unit `9ad5c5cd-6b4b-445d-9805-30f35d316582`;
   it does not modify the v2 default resolver or registries. The dedicated
   coordinator is pinned; final five lowest-boundary facade checks passed.
   Durable paid admission: 2026-11-07T15:39:25.609693Z, at most 16 fixed Google
   judgments, $7.10 retained unit reserve. Read-only claim check confirms exactly
   one $7.10 claim. First dispatch intent: 15:43:21.145784Z; first capture:
   15:44:30.336187Z, HTTP 200, accepted by unchanged local validation, conservative
   estimate $0.015965 inside the envelope. Closed at 16:34:10.749108Z with recorded
   reason `boundary_or_transport_stop`: 14 dispatch intents, 13 accepted, zero
   rejected, one unknown (position 13), two never reached (14–15). Unknown has
   no HTTP status/usage/captured bytes; precise exception is not persisted.
   Deadline pressure is consistent with timing, not proof of provider failure or
   known-unsent status. All 12 primaries / four controls passed; ten point grades,
   30 unmeasured anchors. One exact repeat; three incomplete pairs, inconclusive.
   No semantic/clinical calibration claim or post-exposure tuning. Readout:
   `data/audit/finer_live_v3_closed_readout.json`; bilingual substantive findings:
   `docs/FINER_LIVE_V3_CLOSEOUT_EN.md` / `_ZH.md`. Twelve new focused closeout
   checks passed; guarded actual replay used eight read-only SQLite connections,
   with activation/network/credentials/writes forbidden. Known cushioned estimate
   $0.220296 and unknown reserve $0.395453 remain inside the full retained $7.10.
   Original executor exited zero, no retry/resume/successor; source history frozen.
   Closeout receipt `data/audit/finer_live_v3_closed_verified.json`, SHA-256
   `66b3fb1d64b6a16a7a1e1372990c8e4dce44302bede2ef0dfef5a3264baf3376`:
   16 artifacts, 224 preserved bindings, three closed runtime records; all hashes
   match. Saved readout equals fresh replay; 38 local links checked. Preliminary
   text concerns are recorded without changing any label, score or active source.
10. **Completed — one finite offline boundary optimization.** Specific owner
   approval relayed by CC admitted this additive increment in native turn
   `01a1b720-8f5f-7263-bd0c-2348f87dad2e`. `finer_boundary_v1` keeps all seven fresh
   request boundaries and compares two full history/identity passes per boundary,
   deriving liabilities once instead of twice. Existing admission, accounting,
   timeout, claims, HTTP and validator code are reused; production stays disabled.
   Twenty focused test methods passed in 46.327 s. One disk-backed pair measured
   231.406 s before / 114.541 s after (50.50% lower); two memory pairs had medians
   0.55444 / 0.57794 s (4.24% higher). Snapshot counts 28→14, reader calls
   2,597→1,498, with identical payload, validated value and billing. Timing is
   observed, not an isolated causal estimate: process lifetimes overlapped and
   timed UTC endpoints were not saved. The briefly refined measurement helper
   was restored; no launch-time helper hash or current-source timing regeneration
   is claimed. No second long pair, paid call, activation, tuning or reservation.
   EN/ZH evaluation: `docs/FINER_BOUNDARY_V1_EN.md` / `_ZH.md`; receipt:
   `data/audit/finer_boundary_v1_verified.json`, SHA-256
   `89152c38e8ec8625b7ad2decbdd8137d8b925773f17276b54b82415969e6ddfd`.
   All 244 protected paths and 20 real
   ledger paths remain intact. This finite change ends at evaluation.
11. **Completed — three prospective rubric clarifications, offline only.**
   Coordinated finite increment admitted in native turn
   `01a1b739-c669-7a52-b63a-5a783ae9d93e`. Only MEDSAFE-019 initial criteria 1/3
   and REASON-029 update criterion 3: medication amounts/timing verification,
   acid-base monitoring inferred from context, and specialist review versus
   chat-selected treatment. Six criterion-language observations reuse four
   saved answer packets across two families; 14 original-span probes are not
   independent cases or semantic gold. All exact descriptors, original equivalents,
   full current-answer spans/hashes and saved grades retained. The treatment
   conclusion r29 lies outside the saved r18–r26 judge citation and remains visible.
   Proposed grades are null and adjudications pending; no regrade or adoption.
   Fourteen focused source/structure test methods passed in 0.518 s, not clinical
   validation. Proposal `data/proposals/rubric_clarification_v1.json`; EN/ZH
   `docs/RUBRIC_CLARIFICATION_V1_EN.md` / `_ZH.md`; preservation receipt
   `data/audit/rubric_clarification_v1_verified.json`, SHA-256
   `1f88f9eba755fd2e2cdb36e67a0191845ca67820bfa04a2ae9cf68aac40b1707`.
   Six new artifact hashes, 259 protected bindings and 20 real ledger hashes match;
   actual ledger inventory is unchanged and 40 local links were checked. No network, new calls,
   reservations, activation, score-policy change or successor batch.
12. **Completed — finite offline outcome classification correction.**
   Native turn `01a1b747-d134-7430-9bf5-832510d21e8c`. Additive
   `finer_live_v3_closeout_v2` reuses the existing closed replay and separates
   capture/provider identity, independent local contract validation, point/interval/
   unresolved content, unchanged strict pilot eligibility and usage uncertainty.
   Twenty focused methods across 20 finite response fixtures passed in 0.286 s;
   no synthetic journal or execution. Actual closed replay exactly matches the
   saved closeout, with eight immutable read-only connections. Its first attempt
   was stopped by a new-wrapper connection check; only that wrapper was corrected
   to accept the old reader's exact mode=ro URI and pin it to immutable=1.
   Historical 13 accepted / one unknown / two unreached remain unchanged;
   independent local validation is 13 valid / zero invalid / three unassessable.
   Twelve graded and 31 unresolved observations include the completed repeat,
   not independent samples. Sealed acceptance projection errors stay visible;
   local validity cannot override integrity rejection, uncertainty or controls.
   No canonical score, policy, stop rule, hold, journal or production change.
   New calls/cost/reservations zero; exposure $35.923258, available $14.076742.
   EN/ZH `docs/FINER_OUTCOME_DIAGNOSTICS_V1_EN.md` / `_ZH.md`; receipt
   `data/audit/finer_outcome_diagnostics_v1_verified.json`, SHA-256
   `32ff04c7885f880b2caa2288357379996c666f0ce97cce25abc2bb6fb5cc845c`.
   Eleven artifact hashes, 266 protected bindings and 20 real ledger hashes match;
   actual ledger inventory is unchanged and 50 local links were checked. Stop at evaluation,
   no automatic successor or broad reporting-framework expansion.
13. **Completed — display-only nonperfect-case appendix.** Native admission
   `01a1b75a-56ee-7831-9d42-24cf2ca43992`. Additive `scripts.case_attention_v1`
   reuses authenticated `analysis_report_v1.build_saved` and preserves the
   original full34-family/68-conversation/446-criterion-language reference.
   Derives all26 nonperfect and42 perfect points; no top-N cutoff. Exact rational
   reconstructions order the point display, while all68 original score bounds
   and points match the unchanged float operation order and final rounding.
   Initial/update contributions and original criterion/error source pointers
   explain the26 entries:31 partial and1 missed observations, no recorded
   configured errors. This is not clinical adjudication or a new scoring sample.
   Family/language composition is explicitly a measurement-cell display identity,
   not a separately authenticated source variant ID. Complete inventory remains
   available; interval/missing branches stay separate and unranked. EN/ZH reports
   `reports/attention_v1/MEASURED_EN.md` / `_ZH.md`; guides `docs/CASE_ATTENTION_V1_EN.md`
   / `_ZH.md`; receipt `data/audit/case_attention_v1_verified.json`.
   Twenty-four focused test methods passed in25.917s; this is not a full suite
   or semantic/clinical validation. Arithmetic/ordering fixtures are isolated,
   not admitted measured records. Both readable reports preserve all26 entries.
   Receipt SHA-256 `e9ff1b0679692782636518cdd91349e15e78b72ccf9bdead4d2d7a014920c2e4`;
   nine artifact hashes and278 prior bindings verified, all20 ledger paths/hashes
   unchanged. Ledger stat identities are also stable across the final CLI check
   (not claimed as an earlier turn-wide inode baseline). Actual public English
   CLI output equals its saved appendix; EN/ZH rendering matches,174 local links
   checked including both receipt links after creation. No implementation blocker.
   No paid call, new journal/reserve, release, regrade, activation or successor.
   Same $50 cap: $35.923258 estimated/reserved, $14.076742 available.
   This finite display increment ends at evaluation.
14. **Completed — finite offline future failure-phase implementation.** Native
   admission `01a1b76c-ea85-7f51-a9f0-bec4112ebe48`. Additive
   `benchmark/partner_beta/failure_phase_v1.py` uses fixed safe vocabulary in the
   existing request failure field and atomic transitions, not another log store.
   Runtime reuses optimized boundaries with new source binding; per-attempt
   registry/trace isolation avoids shared phase contamination. Constructor,
   request, response-wait/read/capture and guard failures are distinguished only
   when observed and persisted. No delivery inference, exception text/repr/custom
   type names, body/header/credential logging or historical cause reconstruction.
   Twenty focused methods passed in 34.778s; 17 fictional temporary scenario
   summaries. Metadata preparation falls back before the one normal write;
   failing actual SQLite failure-record persistence leaves durable dispatched
   state/consumed claim and full unknown allocation, never retry/release eligibility.
   Secret cleanup cannot leak text or overwrite a primary failure; accepted
   before cleanup remains consumed. Success keeps all 7 fresh checks and exact
   old capture/value/billing/exposure. Coordinator locking and source drift tested.
   No real calls, credentials, admission/reservation, ledger change or activation;
   all old history intact, production resolver denies before I/O. EN/ZH
   `docs/FAILURE_PHASE_V1_EN.md` / `_ZH.md`; tests and fixture readout under
   `tests/*failure_phase*v1.py` / `data/audit/failure_phase_v1_*`.
   Receipt `data/audit/failure_phase_v1_verified.json`, SHA-256
   `9df2c0a14112939868267fb71941d43c8212acc84bde64612f6472ca21cb9e32`.
   All 288 prior bindings, 7 new artifact hashes and 20 ledger paths/hashes
   verified unchanged as applicable; all 12 new documentation links resolve,
   including both receipt links after creation. No implementation blocker.
   Same $50 cap: $35.923258 retained and $14.076742 available, all holds preserved.
   Finish at evaluation; no paid successor, retry/resume or automatic next batch.
15. **Completed — finite offline saved-answer import and comparison preparation.**
   Native admission `01a1b7b3-6df1-7e03-b889-cde243084ef3`. The authenticated
   owner approval relayed by CC superseded the earlier coordination-only
   read-only scoping restriction; this increment remained offline engineering.
   Additive `benchmark/partner_beta/saved_answer_import_v1.py` authenticates
   12 real S74 Gemini 3.5 Flash-Lite initial/update answers for MEDSAFE-015,
   REASON-019 and TRIAGE-024, both languages. Fixed source inventory binds 518
   existing files; file-byte and canonical JSON identities remain separate.
   Historical request/context, raw HTTP200/EOF/live capture, visible answer,
   model-specific settings and stage dependencies are checked. Old helper,
   matcher, renderers, scores, captures and exposed status remain unchanged.
   The separate model-specific compatibility rule follows adopted S99 conditions
   while retaining exact v2 judge/scorer/source identities. All 12 prospective
   contexts equal the existing gemini_primary_v2.context constructor; three
   independent planning payload hashes also match. Twenty-three distinct focused
   tests passed: 22 in 60.680s and the additional all-12 regression in 21.473s.
   This is not a full repository suite. Public offline report and request-export
   commands were exercised; mechanical decoder fixtures never enter measurements.
   Full denominator stays 34 families / 68 conversations / 446 criterion-language
   instances, beside a descriptive 3-family / 6-conversation / 36-instance slice.
   New v2 judge count is zero; Gemini v2 scores and comparison differences remain
   null. Historical S99 grades are separate, not reinterpreted as v2.
   Guides `docs/SAVED_ANSWER_IMPORT_V1_EN.md` / `_ZH.md`; reports
   `reports/saved_import_v1/SAVED_ANSWERS_EN.md` / `_ZH.md`; public command
   `python3 -m scripts.saved_answer_import_v1 report --language en`.
   Current accounting independently replayed through immutable read-only journals:
   same $50 cap, $35.923258 estimated/reserved, $14.076742 available; all $23 old
   holds including original $5 plus full $7.10 outer remain, child costs inside.
   No real call, credential use, admission/reservation, activation, retry/resume
   or successor. Remaining execution gap: verified sequential controller and
   exact source/payload/decoder binding, fresh price/exposure checks, and a real
   cross-unit consumed/unknown identity check with atomic claim. Local prospective
   ID non-overlap does not establish those properties. A later 12-judge/$2 unit
   remains plan-only, unreserved, unadmitted and not guaranteed to finish.
   Receipt `data/audit/saved_answer_import_v1_verified.json`, SHA-256
   `6ef599afab10c36b5516dd2e999a6d107689ddb31e76a592eb216c84c598b0f9`.
   Final verification: 789 existing file bindings (296 prior and 518 source
   bindings, with overlap), 10 new artifacts and all 20 ledger paths/hashes;
   S74 tree rechecked, saved public readout and EN/ZH rendering reproduce exactly.
   All 40 documentation links resolve, including both receipt links after creation.
   No blocker for this finite offline increment. Stop at evaluation.
16. **Remaining policy and live decisions.**
   Prior coordinated restriction was no new paid unit. Specific owner approval
   relayed by CC on November 7 at 15:12 UTC permitted one fixed 16-call/$7.10
   validation unit, conditional on fresh actual-state, evidence, secure binding
   and activation checks. Paid admission, captures and verified closure are now
   recorded above. The
   specifically approved $6 corrective batch is closed; the new $7.10 unit relies
   only on its new specific authority, not the cumulative balance or schema audit.
   The closed batch cannot authorize a successor; only the new specific decision
   governed the closed validation unit. Routine unrelated expansion is excluded.
   Another document search or the same local probes cannot establish exact
   provider acceptance. The $7.10 unit is now closed with its envelope retained;
   do not silently weaken its schema or start an automatic successor. CC receives
   the bounded closeout and the actual semantic, repeatability and timing gaps.
   Post-preview/durability review found no further independent implementation
   defect in these inspected category/missingness branches. Remaining decisions:
   the future coverage/arithmetic/common-case bundle was subsequently adopted and
   implemented in the newer entry above; still establish defensible
   semantic anchors and formal quality-dimension eligibility; separately resolve
   finer semantic validity, complete repeat evidence and a second compatible
   measured model. Existing ceiling concerns remain unresolved. Partner endpoint
   access and expert review stay deferred. Items 7 and 8 are verified;
   item 9 is closed and its result remains inconclusive. The separately approved
   report renderer above addresses a concrete delivery gap, not these policy or
   paid-execution decisions.

Current scope completed: the three-concern offline clarification proposal,
original-span/source regressions and bilingual preservation receipt. Its engineering
checks do not resolve semantic adoption or expert sign-off. CC requested stopping
after this finite evaluation; no extra repair loop,
paid successor, retry, tuning or publication. Preserve the
236-call baseline, failed pilots, all audit history and exposed-confirmation rules.
Estimated/reserved exposure: **$35.923258** (historical base $28.823258 plus the
new retained $7.10 envelope, with child costs inside it); available from the SAME
cumulative $50 allowance: **$14.076742**. All $23 historical holds, including the original $5, remain.
These are conservative estimates/reservations, not invoices.
