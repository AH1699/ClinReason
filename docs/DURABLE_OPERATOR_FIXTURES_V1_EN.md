# Stable local replay of operator fixtures

The complete and interrupted simulation archives now have durable copies under
`data/fixtures/archived_operator_v1`, outside `work/` and the real ledger inventory.
Ten copied files total **8,159,961 bytes**. Their bytes match the previously sealed
sources; no new execution, grade, claim or reservation was created.

The existing public read-only adapter accepts both new references unchanged.
The complete fixture still has 68/68 conversations and 272 accepted requests.
The interrupted fixture still has zero complete conversations: one accepted
candidate request, one uncertain judge request, 68 unattempted jobs and 202 blocked
dependencies. Its uncertain capture is retained, not promoted into a grade or
made safe to resend. Original 68-conversation / 446-criterion-language denominators
are unchanged. These fixtures are not measured model performance.

Scorecards, missing inventories, partial previews, request coverage and comparison
records match exactly. Criterion diagnostics, stage safety and request outcomes
match after normalizing only their archive-directory provenance. All raw-capture
hashes match, including incomplete captures. New reference and snapshot hashes
differ because addresses and copy provenance legitimately changed; whole reports
are **not** claimed byte-identical.

## Read the durable copies

From the project root, use the existing commands with the new references:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 report --reference data/fixtures/archived_operator_v1/complete.reference.json --reference-sha256 3309a64d96991675e0ddf18a218eb535768d5d9311013d0aa5628c4023461652
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 report --reference data/fixtures/archived_operator_v1/interrupted.reference.json --reference-sha256 eaa43842ae4a6a30d075ceae0716f4ef76e8d02e63457722764988480323897f
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.coverage_sensitivity_v1 archive --reference data/fixtures/archived_operator_v1/interrupted.reference.json --reference-sha256 eaa43842ae4a6a30d075ceae0716f4ef76e8d02e63457722764988480323897f --policy per_language_90
```

The last command shows the unadopted count alternative; all prospective numeric
scores remain null. No runtime or credential enrollment is needed to read these
fixtures. References bind this workspace's absolute paths; this is a stable local
handoff, not a portable installation or an uploaded package.

Old temporary sources, references, verification commands and receipts are
preserved. Historical `saved`, `readout` and verification routes that use those old
references retain their temporary-folder dependency; they were not rewritten.
The explicit durable-reference commands above are the stable local route. They
still require the unchanged project evidence and reader source files.

This data-only correction costs **$0**, with no provider calls, new simulations,
real-ledger writes or hold changes. Same cumulative budget: **$28.823258**
estimated/reserved, **$21.176742** available, all **$23** historical holds intact.
No new paid unit is authorized, and no coverage or scoring policy is adopted.

The [receipt](../data/audit/durable_operator_fixtures_v1_verified.json) records
source/copy hashes before and after replay, original receipt links and the
preserved project bindings.
