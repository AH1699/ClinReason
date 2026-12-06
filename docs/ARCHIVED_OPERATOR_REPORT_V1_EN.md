# Read an archived run without restarting it

The new archive adapter connects **genuine atomic-controller fixture journals**
to the unified missing-result, provisional mapping and matched-comparison report
format. It does not hand-build replacement outcomes or force the configured
candidate into the saved MiniMax request template.

## Use the read-only entry points

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 saved
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 readout
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 verify
```

`saved` reads the already-sealed complete controller mock archive. `readout`
includes a retained bounded failure archive and their comparison. `verify`
checks the saved delivery. Add `--detail` to `saved` for request states, capture
references, criterion evidence and safety/review observations.

The public Python functions are `report_archive(reference)` and
`compare_archives(left_reference, right_reference)` in
`benchmark.partner_beta.archived_operator_report_v1`. The CLI also accepts
`report --reference PATH --reference-sha256 SHA`, and a second reference/hash pair
for `compare`. References bind exact archive files and frozen producer sources.
Only **fixture archives** are admitted; this is not a trusted production importer.

No report command enrolls a runtime, checks a credential, dispatches, resumes,
writes a ledger or requires unexpired dispatch consent. Expired enrollment is
irrelevant to reading a closed, authenticated checkpoint. The separately named
`capture-fixture` command is an explicit two-attempt mocked rehearsal, not part
of report loading; it refuses once the saved fixture reference exists. Missing
archives are reported as missing, never silently recreated.

## What is authenticated

The reader verifies manifest/configuration, source hashes, admission claim,
execution-event chain, sequential order, logical and physical request identities,
dependency answers, full judge packet, raw capture, codec result and canonical
scorecard. It reuses the existing pure admission audit, request-journal audit,
closed replay, configurable controller context, Gemini-v2 codec and S36/S99
arithmetic. No grade or clinical criterion is changed.

SQLite opens with `mode=ro&immutable=1`. Unresolved `-wal`, `-shm` or `-journal`
files are rejected **before opening the database**, even if the base-file hash
matches. Hashes and file identities are checked again after reading and reporting;
replacing a file with identical bytes is also detected. This is archived-snapshot
consistency, not a claim to control arbitrary external writers or prove liveness.

The complete archive's five bound files still match its earlier receipt. Its
existing 272 mock requests were **reused, not regenerated**. The scorecard matches
exactly and has **68 complete conversations / 446 valid criterion-language units**.
These are mock results, not additional measured model performance.

## Failure and interruption are not the same as an unsent request

Reports retain the original journal state alongside normalized scoring state:

| Original evidence | Reporting treatment |
|---|---|
| Accepted capture and validated result | Existing grade may contribute |
| Rejected or malformed result | No grade; preserve capture and rejection |
| Reserved, dispatched, or unknown | Distinct original states; uncertain for scoring, never safe to resend |
| Durable known-not-sent transition | Not dispatched, with the actual pre-send reason |
| No claim in an authenticated sequential checkpoint | Not yet attempted **at that checkpoint**, with journal proof |
| Required accepted answer missing | Dependency blocked, no fabricated stage |

Absence alone is not evidence of no dispatch. Tail classification requires the
exact complete manifest and validated durable claim-before-dispatch sequence.
Missing/inconsistent journal evidence fails closed. An active or interrupted unit
is labelled a verified archived checkpoint, **not a final closed-run replay**.

The retained failure archive has one accepted candidate, one uncertain judgment,
68 not-yet-attempted logical jobs and 202 dependency-blocked jobs: 272 planned jobs
in total. It has zero complete conversations, not 68 zero scores. The original
68-conversation and 446-criterion-language denominators stay visible. Missing
safety is unassessed/null. Partial aggregation remains unselected; mapped credit
remains diagnostic, with no double credit or formal quality score. Comparison
retains the common subset and original inventories, with no ranking.

## Verification, storage and remaining limits

**128 focused checks passed:** a 126-test integration/regression run plus two
archive consistency tests. They traverse journals emitted by the existing shared
controller in temporary stores and read them after enrollment ends. Cases include
known-not-sent, rejected, unknown, reserved, dispatched, an unclosed unit, actual
configured timeout differences, corrupted event/results and sidecar/replacement
guards. The full repository suite was not run.

The complete archive and one bounded failure archive remain in explicitly bound
local temporary directories. Their reference JSON and hashes are saved under
`data/audit/`. If the operating system removes those directories, the report must
identify the missing target; it will not reconstruct an audit history. This
delivery is not a portable archive-export system or production storage enrollment.

New paid calls, costs and real reservations: **zero**. The **same cumulative $50**
cap still has **$28.823258 estimated/reserved exposure** and **$21.176742 available**.
All **$23 historical holds**, including the original **$5**, remain. These are not
invoice totals. Existing measured results, failed pilots and 18 real ledgers are
unchanged. Partner endpoint access, exact live schema/storage/account enrollment,
clinical review and scoring-policy adoption are still separate dependencies.
