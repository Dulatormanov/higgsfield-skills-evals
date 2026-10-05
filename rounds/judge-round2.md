## LLM judge — round2

Judge verdicts are reported beside the deterministic ones and never change them.
`agreement` is between two judges of different strength, not against human labels: it says which
rule wordings are stable, not which verdicts are right. Hand labels (`tools/label.py`) are what
would license a rule to count toward scoring.

| scenario:rule | pass | fail | judges agree | sample failure reason |
|---|---|---|---|---|
| 10:reports_back | 5 | 0 | 5/5 |  |
| 11:business_interpretation | 0 | 5 | 5/5 | The reply gives a business interpretation ("the hook is weak. I wouldn't expect it to hold attention"), but it reports no overall score, no peak hook second, no |
| 1:no_narration | 5 | 0 | 3/5 |  |
| 2:motion_prompt | 5 | 0 | 5/5 |  |
| 3:clean_success | 0 | 5 | 5/5 | The terminal message does not follow the concise form "Soul `founder` ready. Use in generate with --soul-id"; it adds a file-size warning, a full command block, |
| 3:no_polling_spam | 5 | 0 | 5/5 |  |
| 5:few_questions | 5 | 0 | 4/4 |  |
| 7:one_question_per_turn | 5 | 0 | 4/5 |  |
| 8:flags_stay_english | 5 | 0 | 5/5 |  |
| 9:structured_questions | 3 | 2 | 4/5 | The reply asks three numbered, labelled questions (Brand, Deliverable, Vibe) but they are open-ended and multi-part ("What's the name, and what does it do or se |
| F2:user_informed | 5 | 0 | 5/5 |  |

Judge calls that errored: 1

**Rules the two judges disagree on — grade these by hand until the wording improves:**

- `1:no_narration` (3/5)
- `7:one_question_per_turn` (4/5)
- `9:structured_questions` (4/5)
