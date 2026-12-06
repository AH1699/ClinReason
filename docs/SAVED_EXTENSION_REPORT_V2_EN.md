# A consistent report, with the same scores

The new read-only report fixes two presentation and integrity issues. Categories
now appear in catalog order—triage, medication safety, clinical reasoning—even
after JSON storage. A result marked accepted must explicitly have `failure: null`;
contradictory or missing failure metadata stops reporting instead of being scored.
All 23 actual accepted extension judgments meet that requirement.

This is a separately versioned report, not a rerun or scoring change. Original
source, reports, grades, receipts and journals remain untouched. The old timing
rejection is still excluded. The prospective timing adapter is a separate,
offline-only change; this report does not activate it or apply it to old data.

## Read the result

Use [English results](../reports/saved_extension_v2/MEASURED_EN.md),
[中文结果](../reports/saved_extension_v2/MEASURED_ZH.md) or
[ordered JSON](../data/audit/saved_extension_report_v2_readout.json).
The authenticated, read-only local command is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_extension_report_v2 --language en
```

Use `zh` or `json` for the other formats. JSON includes an explicit
`category_order` array because object-key order is not guaranteed across tools.
Our serializer writes category maps in that order; rendering restores it even
when another store alphabetizes the keys. This array controls display, not weights.

There are still 23/24 accepted new judgments and 11/12 complete new conversations;
cumulative coverage is 17/18 conversations and 105/446 full-panel criterion-language
positions. The Chinese TRIAGE-018 update remains missing. Expanded Gemini overall
and triage points stay unavailable; missing scores are not zero. Complete
cumulative reasoning is Gemini 95.28 / MiniMax 92.50, and medication safety
88.89 / 98.33. These limited comparisons do not establish a global ranking or
clinical validity. Same-provider judge bias remains unmeasured.

## Verification and budget

Eight focused tests cover persisted JSON/EN/ZH order, contradictory accepted
records in either unit, missing failure metadata, unchanged scores/missingness,
and retained closed-record, identity and raw-grade checks. The actual JSON CLI is
replayed with network, credential and enrollment callbacks forbidden. Its measured
content must equal the original report except version and category-order metadata.
The [receipt](../data/audit/saved_extension_report_v2_verified.json) records the
result and inherited file/ledger hashes. Historical reports are not overwritten.

New calls, spending and reservations: **zero**. Estimated/reserved exposure remains
**$39.923258**, with **$10.076742** available within the same $50. All holds,
including the original $5, remain; these estimates are not invoices. No billing
export is required, and no paid successor is launched by this report correction.
