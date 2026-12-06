# Read saved observation results without a runner

This beta increment adds a usable, offline readout of the six already-sealed
quote-protocol software tests. It does not run another model test. It presents
their observations beside the existing historical overall/category score table,
without changing either the old scores or the scoring rules.

## Try it

Run from the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_quote_saved_v1
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_quote_saved_v1 --scenario rejected --language zh-Hans
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_quote_saved_v1 --scenario timeout --json
```

The default example separates eight observable components/qualifiers. One
review did not review the answer; the other leaves kidney-function monitoring
unclear, with its supplied alternatives and quotation retained. Both responses
passed mechanical checks, but neither provides a determinate criterion level.
That is **two mechanically accepted records, not two usable scores**.

The six available scenarios are saved software fixtures, not six patients or
new provider responses:

| Scenario | Saved Google review | Usage information | MiniMax review |
|---|---|---|---|
| `unclear` | Mechanically accepted, unreviewed | Known fixture usage | Accepted but semantically unresolved |
| `rejected` | Rejected malformed review | Known fixture usage retained | Not dispatched |
| `usage-unknown` | Rejected | Unknown, not zero | Not dispatched |
| `timeout` | Unknown outcome after wire entry | Unknown, reservation retained in fixture | Not dispatched |
| `inject_header` | Unknown outcome before wire entry | No attributable usage | Not dispatched |
| `wrong_route` | Unknown outcome before wire entry | No attributable usage | Not dispatched |

The JSON includes original response bytes, request context, quoted evidence,
compiled observations, failure/capture records, wire provenance and usage status.
“Unknown” is the saved terminal state; it is not proof that a provider received
or charged a request. All responses and usage in this table are fabricated
software-test evidence. They do not establish real model or clinical accuracy.

## What remains unchanged

- The denominator is always three planned request positions and two reviews.
  Missing, rejected, unknown and not-dispatched records do not become zeros.
- New observation-level overall/category scores and rankings remain null.
  Agreement, quotations and ambiguous alternatives do not create adjudication.
- The existing historical table is reused exactly. Its Gemini coverage remains
  105/108 criterion positions, with three missing, and incomplete overall/triage
  scores withheld. Different historical test conditions still preclude ranking.
- The original closed Google rejection is not repaired or reinterpreted as an
  accepted result. The old observation protocol and report remain available.
- Nothing is sent, resumed, retried, installed, settled or adopted. The readout
  does not claim a current account balance or confer permission to send.

## Evidence and implementation

The independent integration receipt is the trust root, not a hash supplied by
the archive being read. Before interpreting observations, the reader checks the
receipt, original origin registration and closure, exact archive bytes, source
bindings and versioned local codec. It verifies the saved event chain, request
order, body/header/mode/account/route bindings and complete versus unknown
captures. SQLite opens only the copied archive in immutable read-only mode.

The original temporary archives were copied byte for byte into
`data/fixtures/quote_saved_readout_v1/`: seven files per scenario, 42 files in
total. The original origin registration is preserved separately. The copy does
not recreate original filesystem identity, runtime registration or credentials.
No original temporary directory is needed to read these copies. The pinned
maintained local sources are still required; changed or missing sources cause
refusal. Archived source is never imported or executed.

`benchmark/partner_beta/quote_saved_readout_v1.py` reuses the existing
`semantic_pair_view_v1.compare` code with an explicitly identified quote-v3
protocol dependency, and `scripts/beta_saved_scores_v1.py` for historical scores
and rendering. It does not change the old comparator's globals or mislabel the
new protocol as the old review prompt. `scripts/beta_quote_saved_v1.py` exposes
only the six named scenarios, not arbitrary archives or executable paths.

## Verification and current boundary

18 focused tests cover actual saved reading with runtime imports prohibited,
no dependence on original temporary files, read-only copied SQLite, uncertainty,
raw-review preservation, tampering and self-rehashed copies, source/receipt
pins, linked/missing files, sidecars, bilingual output, CLI output and eight
older saved/closed-report regressions. The verification record also checks
predecessor source, ledger, historical-score and closed-run hashes before and
after the tests.

Repeat the offline verification without writing reports or a new receipt:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.verify_quote_saved_readout_v1
```

There is no partner-API blocker for this capability. Its deliberate boundary is
that sealed synthetic software evidence is not live provider compatibility,
semantic reliability, clinical validation or a calibrated beta grade. This
increment does not activate a production runner or settle historical charges.
At verification, additional spending/reservations are $0; the preserved fresh
allowance remains $2 held and $48 available. Older liabilities and the original
$5 unresolved-charge hold remain untouched. This is a dated audit statement,
not a balance computed by the saved readout.

Generated example: `reports/beta_quote_saved_v1/unclear.json`, `REPORT_EN.md` and
`REPORT_ZH.md`. Verification: `data/audit/quote_saved_readout_v1_verified.json`.
