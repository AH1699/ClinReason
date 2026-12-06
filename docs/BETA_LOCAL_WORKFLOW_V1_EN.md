# Working locally without the partner API

Run these commands from the ClinReason project directory. They do not call models.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_saved_scores_v1
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_saved_scores_v1 --language zh-Hans
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_saved_scores_v1 --json
```

This stable view reads the frozen score snapshot directly. It remains usable during an active test and has no credential, network, ledger, or partner-API dependency. It deliberately reports neither current spending nor current run status.

The historical overall/category scores keep their original coverage rules. A withheld score remains withheld; missing criteria are not zeroes. Models with different test conditions are not ranked. The three missing Gemini criterion positions remain explicitly visible.

For the authored component example, read `reports/beta_observations_v2/EXAMPLE_EN.md` or `EXAMPLE_ZH.md`. These demonstrate evidence, qualifiers, uncertainty and missing-review handling; they are not provider results. Any budget shown in an older saved example is its historical snapshot, not a live balance.

The bounded native observation test has a separate, authenticated result path: `python3 -m scripts.semantic_live_v1 replay` only reads a closed verified run. `save-report` writes the first immutable English/Chinese report under `reports/semantic_native_v1/`. Neither command resumes a writer or issues model requests. An active or incomplete run must not be passed off as a final result.

Implementation note: the original v1 launch entry stopped before admission because it requested a registered path too early. That failed entry and its verified package are preserved. The fixed v2 entry changes only installation order and retains the same plan, deadline, source checks, three-call/$2 limits and maintained sender. It is not a provider retry. Do not use an expired or consumed package as a new test.

Next product work is to inspect authentic component observations, retain genuine disagreements/uncertainty, and evaluate whether the proposed representation is usable. No historical rescaling toward 80, category patch, clinical-validation claim or automatic larger batch follows from this example.

Closeout update: the bounded run closed after two requests, with an accepted candidate, a rejected Google review and an unsent MiniMax review. Use `reports/semantic_native_v1_closeout/REPORT_EN.md` for the corrected terminal narrative; the original report is retained for audit. Both review positions remain unavailable. The saved-score CLI above still works and does not depend on this experiment succeeding. Next work is offline format/citation compatibility testing, not a retry or a historical regrade.
