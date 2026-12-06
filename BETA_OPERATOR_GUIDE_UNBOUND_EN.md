# ClinReason beta — current local operator guide

Updated 2026-11-09. This is a maintained working guide, intentionally **outside
frozen run manifests and verification seals**. Older `CURRENT_STATUS*` files and
README may describe an earlier milestone; do not use their balances or next-step
lists as current instructions. The original records are preserved for replay.

### Limit for newly produced runs

The trusted-local-host witness design has been approved and implemented as a
separate version, but **its acceptance remains blocked by harness errors**.
The original attempt stopped before its first test method because a test attribute
shadowed `unittest.TestCase.run`. CC then authorized one additive naming correction.
That corrected test preserves every expectation, but static review found an extra
closing parenthesis in its additive verifier. The corrected verifier was never
invoked. Both attempts are preserved; neither entered the four-request inert run.
No witness authority, new execution claim or paid call was created.
Do not run the new `local_producer_witness_v1 run-inert` entry manually around
this failed acceptance gate. The explicit stop-on-further-error condition is in
effect; CC has the exact error. No further repair or rerun occurred, and the
product module, public CLI and fixed source policy remain byte-identical.

This local design assumes trusted application/host code and witness storage;
it does not defend against coherent malicious rewrite of both, introduce signing
secrets or establish arbitrary partner provenance. Original decision evidence
remains [here](data/audit/producer_authority_decision_v1.json). The
[original failure closeout](data/audit/local_producer_witness_v1_failure_closeout.json)
and [continuation failure record](data/audit/local_producer_witness_v1_corrected_failed.json)
record zero inert requests and unchanged historical files. The latter records
zero corrected-suite invocations, not a failed execution of the product.
Previously authenticated inputs below remain supported and their inventory is
still the unchanged original 24 actual ledgers.

## Import a previously authenticated archive from a different path

The path-based saved-input workflow is now verified. It accepts byte-identical
copies of **already authenticated inputs**, not an arbitrary partner's result
file or a newly self-computed receipt. Local pinned source dependencies must
remain available. List the accepted origins and their independent receipt hashes:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.portable_saved_v1 catalog
```

Read the existing measured comparison through this new input route:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.portable_saved_v1 report --kind measured_readout --input data/audit/saved_extension_report_v2_readout.json --receipt-sha256 1b88f807b89d8c07088b530a4e58946c29286730bda3e92edfe1275bbb25892d --language en
```

`--input` may instead name a byte-identical local copy. This measured route
authenticates and reproduces the sealed report; it does **not** replay a measured
execution journal or rescore the answers. Its original model-specific contract,
17/18 complete paired conversations, missing score and historical coverage rules
remain intact. The future 90% rule is not applied retroactively.

For a sealed fixture package directory, use `report --kind fixture_archive` with
its independently catalogued receipt hash. `compare --left DIRECTORY --right
DIRECTORY --left-receipt-sha256 HASH --right-receipt-sha256 HASH` compares two
distinct authenticated fixture runs. Both routes use immutable archive replay;
fixture comparisons retain original per-topic/language floors. Use `en`, `zh`
or `json` for `--language`. Copies of one run are not separate model evidence.

Place artifact copies under `data/fixtures`, **not `work`**: the liability scanner
deliberately treats database files under `work` as possible ledgers. The original
test setup stopped on that guard before any test method ran. A separately
authorized correction reconciled and recoverably moved only the 13 identified
copied files, restored the exact 24-ledger inventory, and ran the same 12 methods
once: **12 passed in 129.155 seconds**. The original failed harness/log and product
code were not changed. No scanner exemption, requests, claims, new cost or reserve
release occurred. Do not rerun either one-shot verifier against its saved outputs.

[Measured example](reports/portable_saved_v1_corrected/MEASURED_EN.md) ·
[Fixture comparison](reports/portable_saved_v1_corrected/COMPARISON_EN.md) ·
[Corrected verification](data/audit/portable_saved_v1_corrected_verified.json) ·
[Relocation evidence](data/audit/portable_saved_v1_relocation_verified.json).

The temporary inventory blocker is resolved. Admitting a genuinely new partner
archive still requires independent producer/source/protocol authority; a label
or supplied hash cannot substitute for it.

## Compare already saved offline results

Use the new comparison command after the private runtimes have closed:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_comparison_v1 --left complete --right interval --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_comparison_v1 --left complete --right unknown --language json
```

Choose two different aliases from `complete`, `unknown`, `interval`; use `zh` for
Chinese. These are **only the three existing, sealed fixture packages**, not
measured model results or arbitrary new runs. Each receipt hash is independently
loaded from the verified delivery catalogue and checked against the package;
optional `--left-receipt-sha256` / `--right-receipt-sha256` arguments add an explicit
match check. You do not need to hand-edit JSON or restart anything.

The command verifies both archives, original plans, actual candidate settings,
sources, judge, scorer and adopted coverage binding before comparing common
complete conversations. It prints English/Chinese analysis or JSON. The original
missing/unknown states remain separate from “not in the common set.” All three
available pairings share only **1/68 complete conversations**, so all topic and
overall differences are withheld under the original per-topic/language floors.
The interval example stays `[45, 55]`; it is not converted to a midpoint or zero.
This proves fixture integration, not real-model compatibility or ranking.

Read the saved example: [English](reports/offline_comparison_v1/COMPARISON_EN.md)
or [中文](reports/offline_comparison_v1/COMPARISON_ZH.md). All 12 focused checks
passed; separately labelled arithmetic tests checked exact interval differences
and asymmetric overlap. There were **zero new controller, fixture or provider
dispatches**, zero ledger writes and no changes to old scores or the budget.
[Verification](data/audit/offline_comparison_v1_verified.json).

## Run and inspect an offline benchmark without editing JSON

The new `offline_operator_v1` command connects the **existing coverage-integrated
atomic controller** to durable, read-only status and analysis. It uses fixed inert
responses, not paid models or a partner API. Clinical review is not a gate for
this engineering rehearsal; it makes no clinical-validity claim.

From the project directory, use a **new name** for a new local rehearsal:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_operator_v1 run --name my-offline-check --scenario complete
```

The command prints progress separately from JSON, then prints the output folder
and its receipt SHA-256. It automatically saves `analysis.json`, `ANALYSIS_EN.md`
and `ANALYSIS_ZH.md`, together with the original registration, closed records and
byte-identical archive. No internal configuration files need editing. The fixed
`unknown` and `interval` scenarios exercise missing outcomes and interval scores.
All output is under `data/fixtures/offline_operator_v1/<name>` and is explicitly
**fixture evidence, not measured model performance**. Existing names cannot be
overwritten, resumed or retried, including an interrupted name.

Read the delivered full rehearsal now: [English analysis](data/fixtures/offline_operator_v1/acceptance-v1-complete/ANALYSIS_EN.md)
or [中文](data/fixtures/offline_operator_v1/acceptance-v1-complete/ANALYSIS_ZH.md).
To authenticate it in a fresh process, without executing any requests:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_operator_v1 status --name acceptance-v1-complete --receipt-sha256 23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_operator_v1 report --name acceptance-v1-complete --receipt-sha256 23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644 --language en
```

Use `zh` or `json` for other report formats. For your own run, use its printed name
and receipt hash. `status --name <name>` without a hash only reports file presence:
it does **not** verify completion, show scores, infer process liveness or restart
anything. Preserve partial outputs after an interruption; no final report is
claimed without a verified closed journal.

The analysis shows overall and topic scores, each topic/language's original
coverage floor, missing reasons, conversation intervals and recorded safety
states. The adopted `ceil(9*N/10)` rule is unchanged: no denominator shrinkage,
zero-filled missing scores or interval midpoints. Historical measured results
are never reinterpreted under this new fixture's policy binding.

Acceptance: one full 272-request inert run completed 68/68 conversations; its
mechanical partial-credit score is 50, **not a model result**. The six-request
unknown case and four-request interval case each leave 67 missing conversations
and no overall score. A controlled post-claim interruption sent nothing and kept
its audit evidence. After one test-logging correction, all 12 focused methods
passed; the completed full run was reused, not rerun. The initial harness error
and original sources are retained in the [verification evidence](data/audit/offline_operator_v1_corrected_evidence.json).
No paid calls, new reserves or releases. Current estimated/reserved exposure:
$39.923258; remaining $10.076742 of the same $50, all holds retained once.

Start with the [current partner handoff](docs/PARTNER_BETA_HANDOFF_SUMMARY_V2_EN.md)
for one dated view of full-baseline and partial-comparison results, exact model
identities, readiness, remaining partner inputs and current budget. Read-only:
`PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_handoff_summary_v2 --language en`.
Nine focused tests and the saved JSON CLI checks passed. This summary makes no
calls and does not activate the prospective timing adapter or a partner endpoint.

### Generic controller coverage integration

The adopted coverage rule now has an additive offline integration into the
current atomic candidate-and-judge controller and authenticated archived report:
`benchmark/partner_beta/generic_coverage_v1.py`. Registration is persisted before
claims; both stage roles and stored scores remain bound to the original run,
plan, sources and policy. Closed replay must match the saved scores. Old measured
results and all sealed modules are unchanged.

A **fresh inert** full panel completed 272 requests and 68 conversations. A separate
unknown-response run stopped after six dispatches, leaving 67 conversations missing;
the report correctly withholds overall. Interval scores retain their bounds.
Exact coverage-floor and asymmetric-overlap examples are labelled mechanical
snapshots, not fabricated near-complete controller runs.

[Qualified closeout](data/audit/generic_coverage_v1_closeout.json): 11 of 12 test
methods passed. One test wrongly expected 100 from a partial-credit mechanical
fixture that correctly scores 50. Its assertion was corrected and checked against
saved evidence; the full suite was **not rerun**. Original failure evidence is
retained. No scoring change or paid request was made.

This generic route still admits only fictional endpoints. Real Gemini/MiniMax
settings compatibility remains a separate strict, model-specific profile check;
it does not prove partner endpoint support or provide a new measured comparison.
Default live entry and historical-run activation remain disabled. Actual partner
API/model and secure real registration/transport bindings are still needed.

All 24 actual ledgers and 1,342 protected files are preserved. Current exposure is
$39.923258 estimated/reserved, with $10.076742 remaining from the same $50; the
original $5 hold remains. Historical simulation balances are not this balance.

### New runs: adopted missing-score rule

Your approved policy is now implemented as `future-coverage-90-v1`
([19-test verification](data/audit/coverage_policy_v1_verified.json)). Each topic
and language separately needs at least `ceil(9*N/10)` complete conversations:

| Full-panel topic | Required in each language |
|---|---|
| Triage | 7 of 7 |
| Medication safety | 12 of 13 |
| Clinical reasoning | 13 of 14 |

Both candidate/judge stages and a stored conversation score must be complete.
Eligible scores average observed cases within language, then weight languages
equally within each topic and topics equally overall. Keep interval bounds—no
midpoints, omitted interval cases or zero-filled missing scores. Overall requires
every group; a category requires both languages. Counts, all missing reasons and
selection limitations accompany provisional scores.

Comparisons use common complete cases but retain the original planned floors
and identical protocol/source versions. The 67/68 versus 67/68 example with only
11/13 common English medication cases fails. A three-case group requires all
three. The old 17/18 Gemini comparison stays withheld; historical reports and
previews are unchanged. Five-level rubrics and formal quality scores are not adopted.

The [implementation](benchmark/partner_beta/coverage_policy_v1.py) requires a
future controller to persist and authenticate a pre-dispatch run/plan/policy/
source binding; results must carry the same origin identity. Its default
resolver denies unenrolled runs. This adopts the reporting rule, not a live run,
and adds no routine spending-approval requirement. New cost/reservations: $0;
current estimated/reserved exposure $39.923258, available $10.076742.

The [persisted coverage bridge](benchmark/partner_beta/saved_coverage_bridge_v1.py)
now connects this policy to the saved-answer timing controller offline.
[Thirteen tests passed](data/audit/saved_coverage_bridge_v1_verified.json): policy
registration precedes claims, stored scores replay from the closed journal, and
unknown/failure records remain visible. The two-stage fixture completed one of
12 planned conversations with an interval score; overall correctly stayed withheld.

Cross-model compatibility uses each model's exact adopted settings, not equal
candidate-setting hashes. Gemini/MiniMax profiles passed that check while
judge/scorer/source mismatches were rejected. MiniMax was **profile-only**, not an
executed or scored controller; it cannot provide results. A result-bearing
MiniMax adapter and real run enrollment remain unverified. The bridge's real
lookup/live entry stays closed; historical reports and costs are unchanged.

Latest result: [broader saved-answer comparison](reports/saved_extension_v2/MEASURED_EN.md).
The new unit closed with **23/24 accepted judgments**, completing 11/12 new
conversations. Together with the earlier sample, 17/18 planned conversations
have paired scores. The last Chinese TRIAGE-018 update returned HTTP 200 but
failed the post-response 240-second timing check; it remains excluded, not zero.
Expanded Gemini overall and triage points remain unavailable under unchanged
complete-coverage rules. Cumulative clinical reasoning is **95.28 / 92.50**
(Gemini / MiniMax); medication safety is **88.89 / 98.33**. These are limited
sample scores, not global ranks. Read-only command:
`PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_extension_report_v2 --language en`.

The [v2 report correction](docs/SAVED_EXTENSION_REPORT_V2_EN.md) preserves category
order through JSON/EN/ZH and rejects contradictory accepted/failure records. Eight
focused tests and the actual read-only JSON command passed, with credential,
network and enrollment callbacks all zero. Scores are unchanged; the
[original v1 report](reports/saved_extension_v1/MEASURED_EN.md) remains preserved.
[Verification receipt](data/audit/saved_extension_report_v2_verified.json).

Preserved prior report: [integrated baseline and measured comparison](reports/analysis_v2/MEASURED_EN.md).
The full MiniMax M3.1 Flash baseline remains **96.65** over 34 families / 68
conversations. A separate complete three-family/six-conversation slice compares
MiniMax **95.28** with Gemini 3.5 Flash-Lite **88.89**. All 12 new judgments were
accepted; Gemini's full-panel score remains unavailable. This is not a global
ranking. Gemini 3.8 Flash judges both candidates; possible same-provider bias is
a limitation, not an established advantage.

New: [why the matched scores differ](reports/score_gap_v1/MEASURED_EN.md).
This saved-grade appendix traces five differences among 36 paired criterion-language
positions to the original rubric and accepted judgments. It reconciles the 30/70
stage weights and conversation rounding; it does not regrade answers or make
clinical findings. The equal-score Chinese reasoning conversation has identical
labels on all six criteria, not offsetting gains and losses. See the
[exact data and evidence pointers](data/audit/score_gap_v1_readout.json) and
[verification receipt](data/audit/score_gap_v1_verified.json).
Read-only command: `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.score_gap_v1 --language en`
(also `zh` or `json`). No calls, cost or reservations were added.

The [broader comparison guide](docs/SAVED_EXTENSION_V1_EN.md) explains this closed
unit: six additional families, 12 planned conversations, 24 requests sent once.
The token-based estimate is **$0.335705**, or **$1.636413** with the existing
cushion/allowance, inside the retained $2. There are no unknown charges in this
unit; prior unresolved reservations remain intact. Current estimated/
reserved exposure is **$39.923258**, available **$10.076742** within the same $50.
All $23 old holds, prior $7.10 envelope, completed comparison's $2 and this new $2
remain counted once. The earlier cushioned $0.747003 estimate stays inside its
original $2. Historical balances below are not current headroom. The earlier
[finer-score closeout](docs/FINER_LIVE_V3_CLOSEOUT_EN.md), including its uncertain
attempt and incomplete repeats, remains separate and unchanged.

## What works now

The saved-answer runner now has a separately
[verified offline timing integration](data/audit/saved_answer_timing_v1_verified.json).
Fourteen corrected tests passed through persisted registration, the unchanged v2
decoder and journal: all 24 payloads were reconstructed exactly and two HTTP
stages were simulated. No real calls or new reservations. Source drift blocks
new acceptance/dispatch while preserving rejected captures and prior evidence;
the original failed test log is retained. This is not live readiness: a fresh
never-sent plan, current budget/account/price bindings and verified real transport
and credential bridges are still needed. The old rejected judgment stays excluded.
Current exposure remains $39.923258, available $10.076742, with all holds retained.

The [prospective timing adapter](docs/TRANSPORT_TIMING_V1_EN.md) separates HTTP
capture time from local validation; 17 focused offline tests passed. The fixed
unit deadline still applies during validation. Production remains disabled and
the historical rejected judgment stays excluded. No spending or hold changes.
See its [preservation receipt](data/audit/transport_timing_v1_verified.json).

The [saved-answer importer](docs/SAVED_ANSWER_IMPORT_V1_EN.md) is the preserved
preparation record, not today's scorecard. Its 12 authenticated Gemini answers
now have 12 accepted new v2 judgments from the separately closed $2 unit. Use
the [integrated report](reports/analysis_v2/MEASURED_EN.md) for current measured
comparisons. The old importer readout intentionally remains at its earlier
zero-new-judgment state; old S99 grades were never promoted into v2 scores.

The [future failure-phase adapter](docs/FAILURE_PHASE_V1_EN.md) is implemented
and offline-tested, with production still disabled. Fixed safe markers can
distinguish guard, constructor, request, response-wait and capture failures without
logging exception text. Twenty focused tests passed; even failure while saving
the failure record retains the consumed claim and no-retry rule. The historical
unknown cause remains unknown; no real call, activation or reservation occurred.

The [case-attention appendix](reports/attention_v1/MEASURED_EN.md) now lists all
26 nonperfect saved conversations, lowest exact reconstructed point first.
Initial/update and criterion contributions link to the original score and grade
locations. All 34 families / 68 conversations / 446 criterion-language units stay
in scope; this is selected display, not a new scoring sample or clinical finding.
The [reading guide](docs/CASE_ATTENTION_V1_EN.md) explains exact versus stored
scores and the existing family/language measurement-cell identity.

The [response classification correction](docs/FINER_OUTCOME_DIAGNOSTICS_V1_EN.md)
now separates valid uncertainty from malformed output, strict pilot eligibility
and billing uncertainty. The [closed-unit report](reports/finer_outcome_v1/MEASURED_EN.md)
preserves all old outcomes: 13 accepted, one unknown and two unreached; 13 locally
valid responses and three unassessable slots. Twenty focused methods passed;
the real read-only replay matches the saved closeout exactly. No regrading,
paid calls or reserve release. This finite increment stops at evaluation.

The [three-boundary clarification proposal](docs/RUBRIC_CLARIFICATION_V1_EN.md)
now separates explicit medication-history requests, inferred monitoring, and
clinician review versus chat-selected treatment. Six criterion-language
observations reuse four saved answers from two families, with 14 annotated spans.
Fourteen source/structure checks passed; no semantic sign-off or regrading.
All three adoption decisions remain pending, and all existing scores stay intact.

The latest [offline request-check optimization](docs/FINER_BOUNDARY_V1_EN.md)
keeps all seven fresh safety boundaries while halving historical snapshots.
One disk-backed request comparison fell from 231.406 to 114.541 seconds; memory
medians were slightly slower. These are qualified observations, not a live SLA
or an isolated causal estimate. Twenty focused tests passed; 244 protected paths
and 20 real ledger paths remain intact. The additive production entry is still
disabled; no calls, reservations, scoring changes or closed-run reuse occurred.

Start with the [current readable report](reports/analysis_v2/MEASURED_EN.md)
or [report guide](docs/ANALYSIS_REPORT_V2_EN.md). Public command:
`PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2` (use
`--language zh` for Chinese, or `--language json` for structured output).
This fixed local route authenticates the full baseline and closed matched-slice
replay before rendering. It makes no provider calls, reads no credentials and
does not mutate ledgers. The sealed v1 reports and fixture commands remain
historical evidence, not the current measured-comparison or financial view.

The complete saved benchmark has **34 families / 68 two-stage bilingual
conversations**. MiniMax M3.1 Flash generated answers and Gemini 3.8 Flash judged
them. The unchanged provisional results are overall **96.65**, triage **98.21**,
medication safety **96.96**, and clinical reasoning **94.79**.

The new offline reporting route joins exact request/response evidence, complete
conversation scoring, missing-data handling and the proposed full-panel construct
diagnostic. Its complete output matches the old canonical and mapped reports
exactly. It retains the original 68-conversation and 446-criterion-language plan.

The comparison route checks two snapshots through that same validator. It keeps
original and common-case denominators, requires the same measurement protocol,
and allows different candidate model names. Its failure rehearsal has 67 complete
conversations on each side but only 66 in common. It does not invent a second
measured model or rank fixture results.

Archived shared-controller fixture journals now feed the same report format,
including recorded failures and interrupted checkpoints. The existing complete
272-request mock archive is reused; reading it requires no runtime activation.
See the [archive reader guide](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/ARCHIVED_OPERATOR_REPORT_V1_EN.md).
Both simulation archives now have byte-identical repository copies. Use the
[durable reference commands](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/DURABLE_OPERATOR_FIXTURES_V1_EN.md)
for stable local replay. Old `saved`/`readout` verification routes remain historical
and retain their original temporary-folder dependencies; they were not rewritten.

## Choose the command for the question

Run these from `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

| Question | Offline command |
|---|---|
| Which saved conversations are nonperfect, and which recorded contributions explain their scores? | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.case_attention_v1 --language en` |
| Is an unresolved finer response locally valid, or merely ineligible for the fixed pilot? | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.finer_live_v3_closeout_v2 --language en` |
| What are the saved overall/category results and mapped coverage? | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 saved` |
| Which exact request/stage is missing, and what evidence supports a grade? | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 saved --detail` |
| How does reporting handle partial, failed or unclear results? | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 rehearse` |
| Read the baseline and measured matched slice | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language json` |
| Does matched-case comparison handle different failure patterns? | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.matched_comparison_v1 rehearse` |
| Can a stopped controller journal still be reported? | Use `archived_operator_report_v1 report` with the explicit durable reference/hash in the guide above. |
| What would complete coverage versus per-language 90% change? | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_sensitivity_v1 readout` |
| Are the two new deliveries unchanged? | Run `python3 -m scripts.partial_outcomes_v1 verify` and `python3 -m scripts.matched_comparison_v1 verify` with `PYTHONDONTWRITEBYTECODE=1` |

The older commands in the table print JSON and do not call providers, read credentials or mutate
run/budget records. The measured loader currently supports the exact sealed v2
run. This guide is not permission to feed arbitrary partner files as trusted data.

## What the numbers do not establish

Display erratum for sealed report v1: “Historical rejected attempts retained
separately: 0” is scoped to that source/protocol, not the whole project. The two
older rejected finer attempts remain listed later in the report. The full JSON
case inventory contains all original case scores/evidence. The additive
[case-attention appendix](reports/attention_v1/MEASURED_EN.md) now closes the
lowest/nonperfect display gap without changing sealed v1: all 26 entries,
exact reconstructed ordering, original denominators/grades and no model-ranking
or clinical-error inference. There is no top-N cutoff.

The original high-score/ceiling concern is unresolved: **42/68** saved conversation
scores are perfect. There is no “calibration complete” claim. We preserve the
owner's desired discrimination around 60–70/80/90 as a design aim, not a rule for
forcing observed scores to those targets or tuning exposed confirmation cases.

The five quality constructs are a **proposed diagnostic mapping**, not adopted
ability subscores. Communication has no independently scored primary criterion in
this panel; correctness and uncertainty have narrow coverage. Mixed criteria are
not split into multiple credits. Safety errors and independent review observations
stay visible separately. Expert clinical and bilingual review remain deferred.

Missing scores are never zero. Incomplete conversations cannot gain fabricated
stages, and unassessed safety is not “safe.” Original complete-input overall rules
stay active for historical reports. The future-run coverage policy above is now
adopted; formal dimension eligibility remains unselected. Comparison success alone does not
remove selection bias or authorize ranking.

## Progress, budget and next decisions

- **Completed:** unified offline report; exact saved-output replay; partial/failure
  fixtures; matched-case comparison; genuine archived controller journal ingestion.
  **128 focused checks passed** for the reporting integration. The subsequent
  unchanged-schema documentation audit passed **14 new inventory checks** without
  rerunning its prior 1,044 contract probes. Neither was a full repository suite.
  EN/ZH documentation and versioned receipts are saved.
  The subsequent public coverage-policy preview passed **23 new focused checks**:
  exact floors, stage completeness, interval counts and matched-subset eligibility.
  That historical preview stays unselected. The separate adopted future-run
  implementation above passed 19 tests; it does not rewrite the preview.
  The two simulation archives are also durably preserved: ten exact copies,
  source/copy read-only replay and no-old-temp-access checks, no new simulations.
- **Historical offline reporting increments:** zero provider calls or reservations.
  Estimated/reserved exposure **$28.823258**; available **$21.176742** of the original
  cumulative $50 allowance (the same cap, not a reset). All **$23 historical holds**, including the original **$5**, remain.
  Estimates are not invoices, and billing exports are not required for progress.
- **Measured comparison scope:** one full-panel baseline and one complete
  three-family/six-conversation second-model slice are verified. A second
  full-panel score is still unavailable. Fixtures, older protocols and finer
  pilots do not fill that missing coverage.

- **Finer-score evidence gap:** the separate fixed $7.10 unit now has verified
  live binding and accepted primary responses. Acceptance does not establish
  universal provider-schema enforcement, adequate semantic anchors or completed
  repeatability. Ten of 40 primary criterion-language assessments have finer
  points; 30 remain unmeasured. Eight points are at the top anchor. The uncertain
  attempt remains blocked from resend; no old result or exposure is discarded.
  The historical official-document scope remains in the
  [schema audit](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/FINER_V3_SCHEMA_AUDIT_V1_EN.md).
- **Policy decisions:** adopting finer categories or formal
  quality scores would change interpretation. They are not routine report wiring.
  [Coverage decision preview](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/COVERAGE_SENSITIVITY_V1_EN.md)
  preserves the earlier unselected alternatives. The future-run 90% rule is now
  adopted separately above. The specifically authorized $7.10 unit is now closed; neither it
  nor the older closed $6 unit grants a paid successor or repair loop.
- **Deferred:** partner endpoint and expert review. Neither should pause unrelated
  eligible offline engineering. No routine approval pause is added by this guide.

CC has the implementation, cost and blocker handoff. The maintained
[development queue](/Users/guanyunhe/Documents/ChatGPT/ClinReason/DEVELOPMENT_QUEUE_UNBOUND.md)
records the next eligible increment rather than recycling a completed package.
Beta target remains **2026-11-13 01:24 UTC / November 12, 8:24 p.m. New York EST**.

## Evidence and detailed guidance

- [Unified report guide](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTIAL_OUTCOMES_V1_EN.md)
- [Comparison guide](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/MATCHED_COMPARISON_V1_EN.md)
- [Report verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partial_outcomes_v1_verified.json)
- [Comparison verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/matched_comparison_v1_verified.json)
- [Finer production seam status](/Users/guanyunhe/Documents/ChatGPT/ClinReason/CURRENT_STATUS_FINER_PRODUCTION_V1.md)
- [Category-anchor proposal status](/Users/guanyunhe/Documents/ChatGPT/ClinReason/CURRENT_STATUS_CATEGORY_ANCHORS_V1.md)
- [中文当前操作说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/BETA_OPERATOR_GUIDE_UNBOUND_ZH.md)
