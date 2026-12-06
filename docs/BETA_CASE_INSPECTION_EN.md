# Inspect a saved beta case

The existing command can now show a single saved case, with its original scores,
criterion labels and evidence locations. It needs no API key and makes no calls.

From the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_status_v1 --family HC-MT-TRIAGE-018 --case-language zh-Hans --format text
```

Omit `--case-language` to see both languages. Omit `--format text` for JSON.
Running the command with no options retains its existing saved-status JSON.
An unknown family reports the nine available IDs without reading a caller path.

The displayed Chinese TRIAGE-018 conversation has no accepted Gemini update:
its score remains unavailable, and its three missing criterion positions retain
the original timing-rejection reason. Missing is not zero. The full scope stays
18 conversations and 108 criterion positions, with 105 accepted Gemini labels
and three unavailable. Filtering never computes a substitute overall score.

These are provisional historical results, not new grades or a ranking. Evidence
locators retain their saved JSON pointers; this command verifies the fixed saved
report's hash, not every underlying clinical source anew. Clinical and bilingual
sign-off remain pending. Historical reports and budget holds are unchanged.
