# Maintained isolated integration — current result

November 10, 2026 (California).

The scanner prototype now executes through the existing isolated coordinator/transaction/controller/HTTP-attempt/archive path with an explicit versioned source binding. The original `_baseline` and its two full scans remain unchanged. No production installation or source replacement occurred.

Four focused integration tests passed. Extra ledger, symlink, wrong root, changed cutover, inventory race, lost acknowledgement, budget overflow, completed-identity resend and consumed-entry resume checks remain effective. Two fresh software fixtures produced three inert exchanges each; neither is the closed actual benchmark or a new paid unit. Blank reviews remain unresolved, with no headline/category grades.

Measured full path: original 30.054 seconds; scanner v2 30.994 seconds. Both made 178 inventory calls. Inventory-only time fell from 0.808 to 0.615 seconds, but **no end-to-end speed improvement was demonstrated**. Do not promote it on timing grounds. Small synthetic directory shape, ordered pair and cache effects limit the comparison.

Code: `benchmark/partner_beta/isolated_inventory_binding_v2.py`. Tests: `tests/test_isolated_inventory_binding_v2.py`. Verification: `data/audit/isolated_inventory_integration_v2_verified.json` (SHA `ffe2cec425c4b395116b2da6f5fe2262e520a543d6cff8a6f224e85e24aea635`). Details: `docs/INVENTORY_INTEGRATION_V2_EN.md` and `_ZH.md`.

New spending/reservation: $0. Real ledger, old sources, native closure, rejected Google response, historical scores and all previous artifacts are unchanged. Fresh-allowance held/available remains $2/$48; original $5 hold and older liabilities remain.

Remaining boundary: no production scanner adoption or comparable-workload speed evidence. The quote contract still needs current-official-doc provider compatibility work; this scanner increment makes no schema-support or semantic-accuracy claim. No new user choice is needed for the completed offline work, and no paid successor has been launched.
