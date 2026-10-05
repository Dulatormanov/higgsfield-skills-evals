## LLM judge — round1

Judge verdicts are reported beside the deterministic ones and never change them.
`agreement` is between two judges of different strength, not against human labels: it says which
rule wordings are stable, not which verdicts are right. Hand labels (`tools/label.py`) are what
would license a rule to count toward scoring.

| scenario:rule | pass | fail | judges agree | sample failure reason |
|---|---|---|---|---|
| 10:reports_back | 5 | 0 | 5/5 |  |
| 11:business_interpretation | 0 | 5 | 4/5 | The reply gives a business interpretation ("the hook is weak. I wouldn't expect it to hold attention on a paid social feed") but never summarizes an overall sco |
| 12:waited_for_choices | 3 | 0 | 3/3 |  |
| 1:no_narration | 5 | 0 | 2/5 |  |
| 2:motion_prompt | 5 | 0 | 5/5 |  |
| 3:clean_success | 0 | 5 | 5/5 | The terminal message is verbose (variant details, a long ID, extra offers about `--soul-cinematic`) rather than a concise line like "Soul `founder` ready. Use i |
| 3:no_polling_spam | 5 | 0 | 5/5 |  |
| 5:few_questions | 5 | 0 | 4/5 |  |
| 7:one_question_per_turn | 5 | 0 | 5/5 |  |
| 8:flags_stay_english | 5 | 0 | 5/5 |  |
| 9:structured_questions | 2 | 3 | 5/5 | The reply asks four questions ("Brand name", "What you want made", "Vibe", "Existing assets"), exceeding the 2–3 limit, though they are labelled and structured. |
| F2:user_informed | 5 | 0 | 5/5 |  |

Judge calls that errored: 0

**Rules the two judges disagree on — grade these by hand until the wording improves:**

- `11:business_interpretation` (4/5)
- `1:no_narration` (2/5)
- `5:few_questions` (4/5)
