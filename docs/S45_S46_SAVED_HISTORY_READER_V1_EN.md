# Offline beta update: older saved requests now read correctly

The beta still works without a partner API. The observable-component example,
saved overall/category results and missing-score explanations are available from
[Beta start here](../BETA_START_HERE.md). This update does not introduce a new
scoring scale or change any historical score.

## What was fixed

The maintained saved-history reader did not understand the older S45/S46 layout:
`request.json` contains a row and a context hash; `result.json` contains the saved
acceptance decision; transport evidence is under `capture/`. Skip-only jobs have
no request payload. The existing reader now handles these two exact saved banks.

Their provenance comes from existing records, not newly invented trust:

- S45's 67 files match the source-tree hash in the already-frozen S46 amendment.
- S46's 193 files match the source-tree hash in the already-frozen S47 plan.
- Original writer files, protocols, row-to-job IDs and payload serialization are
  checked against those bindings. Saved response bodies are hashed, not decoded
  into new judgments. Context hashes remain declared hashes; no context or account
  identity is reconstructed.

| Saved unit | Attempt records | Accepted metadata | Rejected metadata | Skip-only jobs |
|---|---:|---:|---:|---:|
| S45 | 7 | 6 | 1 | 0 |
| S46, new records only | 16 | 15 | 1 | 45 |
| Combined mapped records | 23 | 21 | 2 | 45 |

S46's saved report says 23 cumulative attempts because it already includes S45's
seven. Those seven are not added again. The 68 job records are therefore **not 68
paid calls**, and these counts are not independently reconciled provider billing.

S45's seventh attempt keeps its original `usage_accounting` rejection and
unknown-charge state. S46's later conservative accounting treatment does not
rewrite it. The 45 skips mean no call in that source-local job only; they do not
prove a request was never sent elsewhere. All records remain ineligible for
dispatch. No failed, uncertain or completed request was resent.

## Tests and preservation

Six focused checks passed, with zero failures and zero unrun checks. They exercised
the actual maintained reader, frozen source bindings, changed/missing/extra files,
uncertainty and skip conservation, partial-result rejection and finite read limits.
All 16 prohibited callbacks were zero, including network, credentials, database,
financial refresh, old runner replay and the broad inventory collector.

The two banks, previous register/receipts, saved scores and ledger files remain
unchanged. There are 413 unique protected files across this check and its inherited
protection list. The original reader source is archived alongside the new plan.
The separate five-call forward/recovery binding fix already passed four checks;
its receipt was preserved, not rerun. This is provenance repair, not measured
calibration improvement.

## Scoring and missing scores remain usable offline

The component example distinguishes support, opposition, contradiction, omission,
uncertainty and unavailable review. Component counts are not turned into grades.
The saved beta still has 18 planned conversations and 108 criterion positions.
Gemini has 105 accepted labels and three unavailable positions; its overall and
triage scores remain withheld, not zero or an average over a smaller denominator.
Medication-safety and reasoning category displays and the MiniMax baseline are
unchanged. Different candidate settings still prevent an eligible model ranking.

To inspect the missing result and its source, from the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_status_v1 --family HC-MT-TRIAGE-018 --case-language zh-Hans --format text
```

There is no partner-API blocker to this offline work. A new paid calibration probe
is not admitted: the old project register is still incomplete, including older
JSONL/claim-view provenance and deliberately unread private-source entries. This
two-bank correction does not resolve those other sources or set a global complete
flag. Genuine runtime/account bindings and fresh financial admission are separate
requirements, not reasons to request new keys or billing exports now. No new
model experiment or clinical validation is claimed.

### Exact remaining provenance boundary

One more local check is now complete: the S71 claim at
`work/s71-source-claims/030f79a59d64708b75dee6540692ff5a520b4a4956a3deae57f9dd0c6b334ed1.json`
matches the already-authenticated S71 manifest's approval and its consumed-approval
copy. The frozen writer shows this is a single-use admission marker written before
network activity—not an additional request, proof of delivery or reusable consent.
[Saved proof](../data/audit/s71_existing_claim_view_proof_v1.json).

The older answer files `work/candidate_grok_answers_live_20261008.jsonl` and
`work/candidate_grok_smoke_live_20261008.jsonl` have sidecars with a configured
maximum of two HTTP retries, but no per-attempt payload/request IDs, output-file
hash or provenance revision. That retry allowance does not establish how many
attempts actually occurred. The October 12 Gemini `difficulty_audit` answer and
judgment sidecars do record Git revision
`a824b10f364c845a0be6663341e52abbff9cfd1f`, but not output-byte/per-attempt bindings.
The saved producer at that revision writes the answer file and manifest after the
calls; its case/model counts cannot supply the missing transport journal.

The smallest useful local follow-up is to link any independently saved original
attempt/capture records to those exact outputs. No such link was established by
this bounded check. If those original records do not exist, a full physical-call
history cannot be manufactured from the answer files; a separately reviewed
conservative history policy would be needed, not an automatic complete flag.

The saved inventory also names 33 deliberately unread entries, including
`work/hidden_candidates`, `work/reviewer_packets`, `work/xi_an_private_intake.json`,
`work/xi_an_ocr_private` and `work/step2_s30_source_review`. Their missing fact is
non-sensitive original-producer or owner provenance distinguishing raw source
material from provider-job records and linking the latter to attempt metadata.
That requires trustworthy metadata if it is not already available—not reading
private clinical/holdout content or inferring status from a filename. The complete
path list and eight other claim roots are in the
[scoped boundary record](../data/audit/remaining_history_boundary_v1.json).
These are precise limits on a global history claim, not blockers to offline scores.

New calls, estimated cost, reservations and releases: **zero**. The last saved
estimated/reserved exposure remains $39.923258, leaving $10.076742 within the same
$50 allowance. It was not refreshed and is not an invoice; all holds, including
the original $5, remain.

[Six-check verification](../data/audit/s45_s46_reader_v1_verification.json) ·
[Scoped record readout](../data/audit/s45_s46_reader_v1_readout.json) ·
[Five-call recovery binding](FORWARD_RECOVERY_HISTORY_BINDING_V1_EN.md) ·
[中文说明](S45_S46_SAVED_HISTORY_READER_V1_ZH.md)
