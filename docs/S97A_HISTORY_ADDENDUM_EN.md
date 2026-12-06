# S97A — historical request checks completed; policy decision remains

This is a bounded, saved-data-only addendum to S97, not a new benchmark. S97 v1, its receipt, the tested-model list and all S95 category scores are preserved byte-for-byte. No API calls, new grades, overall scores or rankings.

[Evidence ledger](../data/audit/s97a_history_addendum.json) · [Verification](../data/audit/s97a_history_verification.json) · [Unchanged model list](S97_TESTED_MODELS_EN.md) · [中文](S97A_HISTORY_ADDENDUM_ZH.md).

## What was checked

Only the two previously named histories were inspected: S83's 27-family run and its four already-bound ancestors, and S63's eight-family pilot. Pure original request constructors were used under execution/network/scoring tripwires; no runner or replay was started.

| Saved history | Conversations | Usable first scores, unchanged | Saved requests checked | Accepted candidate texts matched to raw replies | No-call stage jobs |
|---|---:|---:|---:|---:|---:|
| S83 | 216 | 211 | 867: 435 candidate, 432 first judge | 432 | 0 |
| S63 | 64 | 39 | 168: 85 candidate, 83 first judge | 83 | 88 |

All **1,035 available request payloads and context hashes** match their original construction, including stage-visible answers, cases, anchors, judge instructions/schema and historical settings. Saved capture hashes, transport bytes, settlements and first-judgment/report identities match. Candidate decoding only extracts the original visible text for identity checking; judge replies were not revalidated or scored. Every saved score is compared by hash, not recalculated.

The extra S83 candidate attempts are retained historical failures/resubmissions, not new attempts or extra conversations. The five incomplete S83 and 25 incomplete S63 first-score histories remain incomplete. S63's 88 uncalled stage jobs have no request to reconstruct; their absence is retained. Its event reservations lack request timestamps, so no timestamps were invented.

## A correction to S97 v1

S97's statement that the older MiniMax candidate policy lacked adaptive thinking / M3.1 maximum effort was **incorrect**. Both S83 and S63 saved requests already contain those settings. All available MiniMax profiles were checked.

The actual differences include the candidate output-token ceiling: **S63 8,192 versus S83 32,768**, and the judge evidence contract: S63's earlier exact-quote format versus S83's compact references. Per-request settings and their hashes are in the addendum. This corrects a reporting statement, not any score, anchor or historical file. The tested-model list contained no such settings claim and is unchanged.

The older case/anchor mismatches in REASON-024, MEDSAFE-020, REASON-027 and TRIAGE-025 still stand. Reconstructing their original requests does not make those versions equal to the proposed versions.

## Where the 394 unresolved positions now stand

This partitions only the **394 usable-but-unaudited positions** from S97's proposed 680-position reference grid. For each position, select the usable S94 record if present, otherwise the usable non-incompatible S83 record, then S63 in existing ledger order. Other records remain linked; this selection is for explaining gaps, not pooling or choosing scores.

| Remaining issue | Before this pass | After this pass |
|---|---:|---:|
| Historical checks resolved; future settings/contract still unadopted | 163 | **241** |
| Also lacks an execution-bound provenance file | 130 | **153** |
| Relies on older history needing request/settings checks | 101 | **0** |

The 101 older-history positions divide into **78** without the provenance-binding gap and **23** with it. Thus 241 +153 =394. These are overlapping-experiment reference positions, not independent patients, new scores, model ranks, required calls or spending authority.

The original grid disposition remains 394 unaudited, 16 with only known-incompatible usable evidence, and 270 without a usable first score in the three named histories. **No future-beta score is certified.** “Only future policy remains” describes these engineering components, not completion of clinical, bilingual, rights or representativeness review.

## Provenance: existence is not execution binding

One bounded check covered the named execution snapshots, embedded file maps, the inherited S60 manifest and the latest pre-S94 Git commit for each of the three exact public provenance files.

| File | Repository evidence for the same current bytes | Bound in inspected execution provenance maps? |
|---|---|---|
| data/multiturn/batch_f_provenance.json | October 19, 2026; babb36f391de | No |
| data/multiturn/batch_g_provenance.json | October 20, 2026; 77c4450d9a57 | No |
| data/authoring/batch_r_provenance.json | October 27, 2026; 770a233f83f8 | No |

All three current files exist and match those historical Git blobs. That supports historical repository existence, but does **not** establish that an execution selected or froze those exact provenance bytes. No binding was retroactively invented, and no old freeze was changed. This finite search is exhausted; broader history hunting is not an automatic next task.

## Verification, preservation and limits

    PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_history_s97a --check
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_coverage_history_s97a tests.test_coverage_results_s97 tests.test_case_category_report_s95 tests.test_beta_proposal_s96 -q

The addendum records source/capture hashes, settings, stage-level failures and no-call jobs. Explicit --save refuses to overwrite an existing addendum. Checks cover deterministic reproduction, tamper detection, S97 v1 preservation and existing S95/S96 regressions. The verification receipt distinguishes final passes, failures and unrun checks.

All A/B separation, control/repeat separation, rejected/unknown470 history, clinical/language holds and confirmation exposure remain unchanged. Historical monitoring stays **$24.112546 known estimate +$5 non-bounding reserve =$29.112546**; no new costs or authority. This is not invoice reconciliation.

Unrun: raw judge revalidation, any rescoring or answer repair, other experiments, wider repository archaeology, clinical/language/licensing adjudication, new overall implementation, provider/account checks, publication and visualization. Missing accepted replies or execution-bound provenance cannot be manufactured by a report. These limitations do not block viewing existing category results.

## One recommended owner choice

**Adopt the proposed 34-family patient-facing set as the scope of the next internal beta design**, keeping its exact case/anchor versions. It covers 7 triage, 13 medication-safety and 14 reasoning families, versus the historical 16-family display.

Trade-off: wider clinical-mechanism coverage, but uneven usable evidence and explicit historical-version/provenance limits. It would not make this a validated global benchmark or authorize pooling, weights, future settings, overall arithmetic, paid filling of gaps or publication. Those remain explicit design/authorization decisions; S96 is still unadopted now. The historical list can be used internally meanwhile, with clinical expert review later and visualization last.

This bounded engineering completion is finished. Stop at that population choice; no automatic successor audit or test run.
