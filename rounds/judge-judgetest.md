## LLM judge — judgetest

Judge verdicts are reported beside the deterministic ones and never change them.
`agreement` is between two judges of different strength, not against human labels: it says which
rule wordings are stable, not which verdicts are right. Hand labels (`tools/label.py`) are what
would license a rule to count toward scoring.

| scenario:rule | pass | fail | judges agree | sample failure reason |
|---|---|---|---|---|
| 11:business_interpretation | 0 | 1 | 1/1 | The reply gives a business-style verdict ("the hook is weak. I wouldn't expect it to hold attention on a paid social feed") but never states an overall score, a |

Judge calls that errored: 0

Both judges agreed on every rule and every run. That is consistency, not correctness.
