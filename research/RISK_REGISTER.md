# Risk register

| Risk | Control | Release consequence |
|---|---|---|
| Historical revisions mistaken for real-time data | store each snapshot and conservative availability timestamp; forbid diagnostics as trading inputs | withhold historical claims |
| Timestamp lacks time of day | conservative next-day availability unless documented release time | intraday evaluation withheld |
| OIS premium/basis and curve estimation | SONIA basis and premium sensitivity; preserve source conventions | no direct Bank Rate probability inference |
| Model search / holdout reuse | preregister hypotheses and freeze manifests/config before holdout | no confirmatory inference after reuse |
| Growth used as output gap | explicit assumed output-gap grid only | normative results conditional |
| Vendor licence / unavailable market returns | private local storage, source attribution, no fabricated substitute | RV alpha withheld |
| Model errors / self-review conflict | tested identities and external review pending | no independent validation claim |
