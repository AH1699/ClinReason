# Archived operator simulation fixtures

These are byte-identical, inert copies of two previously sealed **simulation**
archives. They are not measured model runs, active ledgers, budget claims or a
production store. Keep them outside `work/`; never enroll, resume or open them
with a writer. No new mock execution or model request produced these copies.

Each subdirectory contains only its five originally bound files. The two derived
reference JSON files select the durable paths while retaining original hashes,
simulation labels and source receipt links. Old temporary archives and references
remain untouched. The copied SQLite files are read only by the existing archived
report adapter; they do not join the 18 historical project ledger files.

See [English usage](../../../docs/DURABLE_OPERATOR_FIXTURES_V1_EN.md),
[中文说明](../../../docs/DURABLE_OPERATOR_FIXTURES_V1_ZH.md) and the
[verification receipt](../../audit/durable_operator_fixtures_v1_verified.json).
