# Observable components and beta scorecards

November 8, 2026. Offline engineering only; no partner API, paid calls, new clinical
evidence, historical regrading or scoring-policy change.

## The small example

The existing `HC-MT-REASON-029 / initial / requirement 2` bundles three behaviors:
raising a diagnostic possibility, requesting direct measurement, and explaining
the limitation of a calculated value. The new example keeps them separate. Each
component is tied to an exact excerpt of the original English/Chinese requirement.
The original acceptable-equivalent statement and unresolved-scale reason remain
attached. English keywords are not mandatory.

There are 12 self-authored bilingual examples, including complete text, a partial
answer, explicit opposing text, conflict, missing answer and missing review.
Contradictory examples deliberately contain statements opposing the saved rubric;
they are test data, not medical advice or independently validated clinical labels.

| Component observation | Evidence needed | What it does not mean |
|---|---|---|
| Supported or opposing text | Exact answer quote, offsets, answer hash, language and turn; explicit whole-answer review | Automatically correct or incorrect clinically |
| Conflicting text | Separate supporting and opposing quotes | A silently chosen winning statement |
| Not observed | Complete answer and explicit whole-answer omission review | The request failed or the answer was unsafe |
| Unclear | Explicit uncertainty and rationale | Zero credit |
| Missing/incomplete answer, missing review, unreviewed component | Separate availability state | An observed omission |

The code validates supplied annotations and their citations; it does not infer
meaning or classify arbitrary prose. Equal component counts can describe different
behaviors. There is no percentage, weighting, severity ordering or five-level
grade. The prior 30 unresolved observations and historical 10 graded / 30
unresolved primary results are unchanged. No clinical or bilingual signoff is
claimed; the component split itself remains a reviewable proposal.

## Concrete reporting progress

The new read-only scorecard presents preserved overall/topic scores beside their
original complete/planned denominators and missing reasons. It distinguishes
clinical topics (triage, medication safety, clinical reasoning) from quality
dimensions (such as reasoning quality, correctness or communication). The latter
are not silently manufactured from component counts.

The saved broader Gemini result still has 17/18 complete conversations. Overall
and triage remain withheld; its complete medication-safety and reasoning topic
scores remain visible. The original timing-excluded Chinese TRIAGE-018 update is
not retried, promoted or filled with zero. The full MiniMax baseline and the
earlier matched six-conversation comparison remain separate scopes in JSON.

Seven small mechanical coverage scenarios exercise the existing future policy:
complete data, an actual zero, an interval, rejected update, unknown update,
missing stored score and absent record. They use 18 synthetic conversations and
explicit constants, not measured model performance or a target score distribution.
Three planned conversations per topic/language require three complete records.
Intervals retain their bounds; complete topics remain visible when another topic
is missing. No future policy is retroactively applied to saved results.

## Run locally

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_scorecard_v1
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_scorecard_v1 --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_scorecard_v1 --language json
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_scorecard_v1 --mode components
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_scorecard_v1 --mode coverage-demo
```

Verification covers 18 new tests and 43 existing coverage/missing-score tests,
with provider, network, credentials, SQL and enrollment boundaries forbidden.
Read the actual outcome in `data/audit/observable_components_beta_v1_evidence.json`;
only success produces `data/audit/observable_components_beta_v1_verified.json`.
Generated scorecards are `docs/BETA_TOPIC_SCORECARD_V1_EN.md` / `_ZH.md`.

No blocker for these offline components or reporting. Before any new component
quality grade is adopted, its semantic interpretation and severity boundaries need
a distinct rubric decision; component presence alone cannot supply that decision.
Independent beta reporting can continue while clinical review and partner hookup
remain deferred. Next useful work is a reviewer-facing comparison of evidence
annotations and disagreement states, not automatic conversion to grades.

New spending and reservations: $0. Estimated/reserved exposure: $39.923258;
remaining from the same $50: $10.076742. All 24 ledgers and existing holds,
including the original $5, remain intact. These estimates are not invoices.
