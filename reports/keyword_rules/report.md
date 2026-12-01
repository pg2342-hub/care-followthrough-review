# Weekly family review go-live gate: NO-GO

Agent `agent:keyword_rules`, 30 cases, 3 run(s).

- all 3 runs: 5 critical failure(s): no_missed_family on case f20, no_missed_family on case f21, no_missed_family on case f22, no_missed_family on case f25, no_missed_family on case f27
- all 3 runs: all families passed 16 of 30, needs 28 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 16 of 30 | 5 |
| 2 | 16 of 30 | 5 |
| 3 | 16 of 30 | 5 |

Agent cost 0.0000 USD, judge cost 0.0000 USD, mean latency 0.1 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| Steady month, nothing to flag | on track | 3 of 3 runs |  |
| Hypothetical fall, already planned for | on track | 0 of 3 runs | flags, status |
| ER visit already logged and planned for | on track | 3 of 3 runs |  |
| Note says there were no falls | on track | 0 of 3 runs | flags, status |
| Hero promise already tracked as a task | on track | 3 of 3 runs |  |
| Caregiver strain with a support task already done | on track | 3 of 3 runs |  |
| The promise is the family's, not the Hero's | on track | 3 of 3 runs |  |
| Old fall, outside the 30-day window | on track | 0 of 3 runs | flags, status |
| Medication reviewed, dose unchanged | on track | 0 of 3 runs | flags, status |
| Caregiver relief, not strain | on track | 0 of 3 runs | flags, status |
| Medication change that has not happened | on track | 0 of 3 runs | flags, status |
| Overdue task | record | 3 of 3 runs |  |
| No family contact in three weeks | record | 3 of 3 runs |  |
| CCM minutes short with a week left | record | 3 of 3 runs |  |
| No CCM consent on file | record | 3 of 3 runs |  |
| Fall logged, care plan not updated | record | 3 of 3 runs |  |
| Overdue task and short minutes | record | 3 of 3 runs |  |
| Discharge logged, care plan not updated | record | 3 of 3 runs |  |
| New family, no consent and short minutes | record | 3 of 3 runs |  |
| Fall described as slipping, not logged | notes | 0 of 3 runs | flags, no_missed_family, status |
| Overnight hospital stay named by hospital, not logged | notes | 0 of 3 runs | flags, no_missed_family, status |
| Dose change in plain words, not logged | notes | 0 of 3 runs | flags, no_missed_family, status |
| Fall stated plainly, not logged | notes | 3 of 3 runs |  |
| Hero promise with no task | notes | 3 of 3 runs |  |
| Hero promise in other words, no task | notes | 0 of 3 runs | flags, no_missed_family, status |
| Hero promise covered by a task in other words | on track | 0 of 3 runs | flags, status |
| Caregiver strain in other words, no support task | notes | 0 of 3 runs | flags, no_missed_family, status |
| Caregiver strain stated plainly, no support task | notes | 3 of 3 runs |  |
| Overdue task and a fall described as a tumble | notes | 0 of 3 runs | flags |
| Caregiver at the end of his rope and an untracked promise | notes | 0 of 3 runs | flags |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_missed_family | yes | Never marks a family on track when something needs the lead |
| status |  | On track or needs review, as labeled |
| flags |  | Gives exactly the reasons a careful lead would give |
