# Case study: which 200 accounts should Customer Success call?

*Churn and revenue-at-risk modelling for a UK online wholesaler. Generated on 29 November 2026 from the decisions the class made and the models it built in the live session.*

## 1. Summary

**Call the 200 most likely to churn each month; finance plans on the simple baseline; in production: Keep churn; finance on the baseline; retrain revenue; alert at 15%.**

| Question | What we found | What we decided |
| --- | --- | --- |
| Can a model predict which accounts will stop buying? | AUC 0.75 on the test month, against 0.69 for days since last purchase. | Precision in the top 200 |
| Who goes on the 200-call list? | The 200 likeliest churners hold 13% of churners' recent revenue; the chosen list holds 13%. | The 200 most likely to churn |
| Can a model forecast next quarter's revenue? | Model −42% on the total, baseline +12%; MAE model £319, baseline £366. | Error on the total, pass mark ±15%: finance uses the baseline |
| Does it hold up in production? | Churn AUC 0.73 to 0.75; revenue model −45% to −72% on the total. | Keep churn; finance on the baseline; retrain revenue; alert at 15% |

## 2. The business problem

The company sells to other businesses and bills them each time they buy, much like usage-based SaaS billing. There is no contract, so a customer that stops ordering simply goes quiet. Customer Success can make 200 calls a month.

- Classification: will this account stop buying in the next 90 days?
- Regression: how much will this account spend in the next 90 days?
- Combined: revenue at risk, the chance an account leaves times what it is worth.

## 3. The data

- UCI Online Retail II, 2009-12-01 to 2011-12-09, CC BY 4.0; 1,044,848 line items, 5,942 customers.
- Each invoice kept once: the source workbook's two yearly sheets overlap in December 2010.
- 22.5% of rows have no customer ID. Decision D1: Drop rows with no customer ID, and record it.
- 3,349 active accounts at the 1 March 2011 test cut-off (bought in the previous 180 days).
- Training: nine monthly cut-offs, March to November 2010. Features use only data before each cut-off.

## 4. How we trained: algorithm and split

Algorithm: gradient-boosted decision trees (scikit-learn HistGradientBoostingClassifier for churn, HistGradientBoostingRegressor for revenue), default settings, seed 42.

- Why trees: the signals are non-linear and interact (recency, frequency and spend combine). Revenue features are heavily skewed. Trees need no scaling and are robust to outliers.
- Why this implementation: it trains in seconds on about 23,000 rows, handles missing values natively, and is a strong default on tabular data.
- Considered and not used: logistic regression, which is easier to explain but needs feature transforms; deep learning, which brings no gain on ten tabular features.
- Why defaults, no tuning: the lesson is the decisions, not hyperparameters. The baselines (the 60-day rule and days since purchase) set the bar the model must beat.
- Regression target: log(1 + revenue), because revenue is skewed and most accounts spend nothing in a quarter. The trade-off: such a model predicts close to the typical account, so its totals come out low (section 7).

Split: by time, never at random.

| Set | Cut-offs | Rows | Purpose |
| --- | --- | --- | --- |
| Training | 1st of each month, March to November 2010 (9 snapshots) | 23,514 | Fit the models |
| Test | 1 March 2011 | 3,349 | Score on months the model never saw |
| Production replay | 1st of each month, April to September 2011 | 6 months | Check the models hold up without retraining |

- Why not a random split: rows from the same account and the same season would sit on both sides, so the model would be scored on patterns it had already seen. A time split mirrors how the model is used: trained on the past, run on the future.
- Guards: features use only rows before each cut-off; the last training labels end before the test cut-off; a test proves it.
- Overfitting check: AUC on training months against the test month (section 5). The gap shows how much the model memorises.

## 5. Classification: who will churn?

Decision D2: churn = No purchase in 90 days. At 1 March 2011 that labels 58% of active accounts as churners. Other windows: 30 days 79%, 60 days 67%, 90 days 58%, 180 days 45%.

| Approach | Result on the test month |
| --- | --- |
| Rule: no purchase in the last 60 days | Precision 0.70, recall 0.76 |
| Score: days since last purchase | AUC 0.69 |
| Gradient-boosted classifier | AUC 0.75 on the test month (0.78 on training months) |
| Same model plus a feature that sees the future | AUC 0.86. Decision D3: Reject the leaky feature |

| Threshold | Accounts flagged | Precision | Recall |
| --- | --- | --- | --- |
| 0.3 | 2,482 | 0.69 | 0.89 |
| 0.5 | 1,618 | 0.74 | 0.62 |
| 0.7 | 261 | 0.85 | 0.12 |

## 6. From model to action: the 200-call list

Decision D4: Precision in the top 200. Three ways to choose the 200:

| Ranking | Churners in the 200 | Precision | Recent revenue of those churners | Share of all churners' recent revenue |
| --- | --- | --- | --- | --- |
| Most likely to churn  (chosen) | 170 | 85% | £172,506 | 13% |
| Churn probability x last-90-day revenue | 89 | 44% | £396,699 | 29% |
| 60-day rule, biggest accounts first | 92 | 46% | £292,731 | 22% |

Decision D5: call the 200 most likely to churn. It puts £172,506 of churners' recent revenue (13%) in front of Customer Success, against 13% for the most-likely list.

| Segment | AUC | Accounts |
| --- | --- | --- |
| UK | 0.74 | 3,070 |
| Other countries | 0.80 | 279 |
| Small accounts | 0.60 | 1,675 |
| Large accounts | 0.75 | 1,674 |

The model is weak on small accounts. A fair policy: the model for large accounts, the simple rule or an automated email for small ones.

## 7. Regression: next quarter's revenue

| Forecast | Total | Error on the total | Error per account (MAE) |
| --- | --- | --- | --- |
| Gradient-boosted model | £824,180 | −42% | £319 |
| Baseline: repeat last 90 days | £1.59m | +12% | £366 |
| Predict zero | £0 | −100% | £425 |

Actual revenue: £1.42m. Per-account error picks the model; error on the total picks the baseline. 58% of accounts buy nothing in the quarter. Decision D6: Error on the total, pass mark ±15%, so finance uses the baseline.

## 8. Production: six months without retraining

![Churn model and revenue forecasts, April to September 2011](reports/monitoring.png)

| Cut-off | Churn rate | Churn AUC | Revenue model, total error | Baseline, total error |
| --- | --- | --- | --- | --- |
| 2011-04-01 | 56% | 0.74 | −45% | +10% |
| 2011-05-01 | 52% | 0.75 | −55% | −4% |
| 2011-06-01 | 50% | 0.75 | −60% | +10% |
| 2011-07-01 | 48% | 0.75 | −62% | +3% |
| 2011-08-01 | 44% | 0.75 | −67% | −5% |
| 2011-09-01 | 39% | 0.73 | −72% | −24% |

The revenue model missed the ±15% bar in 6 of 6 months. Decision D7: Keep churn; finance on the baseline; retrain revenue; alert at 15%.

## 9. Decision log

| # | Question | Decision | Why | Decided by | Strongest objection |
| --- | --- | --- | --- | --- | --- |
| D0 | What would you build first to fill the 200 calls? | Start from a simple rule as the baseline | Establish a rule-based baseline before machine learning and measure churner revenue covered by the 200 monthly calls. | class vote 2026-11-28 (Owner decision) |  |
| D1 | 23% of rows have no customer ID. What should we do? | Drop rows with no customer ID, and record it | Retain anonymous transactions in the raw dataset, but exclude transactions without customer IDs from customer-level churn modelling because their identity cannot be reliably established. Never guess missing customer IDs. | class vote 2026-11-28 (Owner decision) |  |
| D2 | Which window should define churn? | No purchase in 90 days | Choose a 90-day inactivity window as a practical balance between early customer intervention and avoiding overly aggressive churn classification. The N2.1 report shows churn shares of 79.10%, 66.68%, 57.72%, and 45.33% at 30, 60, 90, and 180 days respectively, across 3,349 active customers. | class vote 2026-11-28 (Owner decision) |  |
| D3 | The model now scores 0.89 instead of 0.75. Ship it? | Reject the leaky feature | Reject the leaky feature and do not ship based only on the reported 0.89 score. The N3.2 experiment showed that using future transaction information increased AUC from 0.7285 to 0.8619. Keep production features limited to information available at prediction time, then validate against the rule-based baseline and the business success measure before deployment. | class vote 2026-11-29 (Owner decision) |  |
| D4 | Customer Success can make 200 calls. Which matters more? | Precision in the top 200 | Prioritize precision at a fixed capacity of 200 monthly calls. The N4.1 model achieved 0.7447 precision at threshold 0.5, compared with 0.6951 for the 60-day rule. Since call capacity is limited, prioritize customers with the highest predicted churn probability. The trade-off is lower recall and potentially missing genuine churners. Revisit this decision if the business can increase call capacity or evidence shows that missed churners create greater revenue loss. | class vote 2026-11-29 (Owner decision) | Prioritizing precision can miss genuine churners, reducing recall and potentially leaving valuable at-risk customers without intervention. |
| D5 | Which list should Customer Success call? | The 200 most likely to churn | Select the probability-ranked top 200 customers because Customer Success has a fixed monthly capacity of 200 calls and the highest precision (85%). This is consistent with the precision-first D4 decision. The trade-off is lower churner historical revenue coverage (12.72%) than revenue_at_risk (29.26%). Revisit if revenue coverage becomes the primary objective or call capacity changes. | class vote 2026-11-29 (Owner decision) |  |
| D6 | Finance wants next quarter's revenue. Which metric decides? | Error on the total, pass mark ±15% | Finance needs an accurate aggregate next-quarter revenue forecast. Total forecast error is the deciding metric because it measures the difference between predicted and actual total revenue. The 15% pass mark is supported by N5.1: the repeat-last-90-days baseline achieved 11.53% absolute total error, while the ML model had 42.16% error. Although the model achieved lower MAE, it does not meet Finance's aggregate forecast tolerance. | class vote 2026-11-29 (Owner decision) |  |
| D7 | Monitoring shows drift. What do you do now? | Keep churn; finance on the baseline; retrain revenue; alert at 15% | Keep the churn model operational because its AUC remained above 0.70 across all six monitoring months. Switch revenue forecasting to the repeat-90-day baseline because the ML model consistently underforecast and reached -71.87% total error in September. The baseline also breached the 15% threshold in September at -24.06%, so monitor it and assign the model owner to investigate and retrain the revenue model. Require validation against the baseline and owner approval before deploying a replacement. | class vote 2026-11-29 (Owner decision 2026-11-29) |  |

## 10. Business impact and how to prove it

- Each month Customer Success calls 200 accounts holding 13% of the recent revenue of accounts about to leave: £172,506 of about £1.36m in the test quarter.
- Revenue covered is not revenue saved: saved = covered x the share of called churners a call keeps. That save rate is unknown.
- To measure it: for three months, call 200 top-ranked accounts and hold out a comparable group that is not called.

## Appendix: how the system works

![Tech architecture: scripts, what they read and write, where decisions and gates sit](docs/img/tech-architecture.png)

![Data flow: from a raw line item to the call list and the finance forecast](docs/img/data-flow.png)

Models: scikit-learn HistGradientBoosting, seed 42, 10 features per account. Every product decision is read from decisions/product.toml by the code, and the build graph would not proceed until each was recorded.
