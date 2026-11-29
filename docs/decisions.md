# Decisions

<!-- One entry per decision, newest last. D-0 to D-7 are the product decisions, one per D node in docs/graph/graph.md and one table in decisions/product.toml. Engineering decisions start at D-8. Never reuse a number. -->

## D-0: What would you build first to fill the 200 calls?

**Date:** 2026-11-28 · **Decided by:** owner with the class (Owner decision) · **Node:** D0.1

**Decision:** choice = rule_baseline_first, calls_per_month = 200, success_measure = churner_revenue_covered
**Why:** Establish a rule-based baseline before machine learning and measure churner revenue covered by the 200 monthly calls.
**Strongest argument against:** (from the minority view in class)
**Reopen if:** (agreed in class)

## D-1: 23% of rows have no customer ID. What should we do?

**Date:** 2026-11-28 · **Decided by:** owner with the class (Owner decision) · **Node:** D1.1

**Decision:** choice = drop
**Why:** Retain anonymous transactions in the raw dataset, but exclude transactions without customer IDs from customer-level churn modelling because their identity cannot be reliably established. Never guess missing customer IDs.
**Strongest argument against:** (from the minority view in class)
**Reopen if:** (agreed in class)

## D-2: Which window should define churn?

**Date:** 2026-11-28 · **Decided by:** owner with the class (Owner decision) · **Node:** D2.1

**Decision:** choice = 90
**Why:** Choose a 90-day inactivity window as a practical balance between early customer intervention and avoiding overly aggressive churn classification. The N2.1 report shows churn shares of 79.10%, 66.68%, 57.72%, and 45.33% at 30, 60, 90, and 180 days respectively, across 3,349 active customers.
**Strongest argument against:** (from the minority view in class)
**Reopen if:** (agreed in class)

## D-3: The model now scores 0.89 instead of 0.75. Ship it?

**Date:** 2026-11-29 · **Decided by:** owner with the class (Owner decision) · **Node:** D3.1

**Decision:** choice = do_not_ship
**Why:** Do not ship based only on the reported 0.89 score. The N3.2 leakage experiment demonstrated that future transaction information can artificially increase AUC from 0.7285 to 0.8619, a difference of 0.1334. Validate the clean model using only information available at prediction time and compare it with rule-based baselines before approving deployment.
**Strongest argument against:** (from the minority view in class)
**Reopen if:** (agreed in class)

## D-4: Customer Success can make 200 calls. Which matters more?

**Date:** 2026-11-29 · **Decided by:** owner with the class (Owner decision) · **Node:** D4.1

**Decision:** choice = precision_at_200
**Why:** Prioritize precision at a fixed capacity of 200 monthly calls. The N4.1 model achieved 0.7447 precision at threshold 0.5, compared with 0.6951 for the 60-day rule. Since call capacity is limited, prioritize customers with the highest predicted churn probability. The trade-off is lower recall and potentially missing genuine churners. Revisit this decision if the business can increase call capacity or evidence shows that missed churners create greater revenue loss.
**Strongest argument against:** Prioritizing precision can miss genuine churners, reducing recall and potentially leaving valuable at-risk customers without intervention.
**Reopen if:** Call capacity changes, or subsequent results show that missed churners cause more revenue loss than the cost of contacting additional low-risk customers.

## D-5: Which list should Customer Success call?

**Date:** 2026-11-29 · **Decided by:** owner with the class (Owner decision) · **Node:** D5.1

**Decision:** choice = probability
**Why:** Select the probability-ranked top 200 customers because Customer Success has a fixed monthly capacity of 200 calls and the highest precision (85%). This is consistent with the precision-first D4 decision. The trade-off is lower churner historical revenue coverage (12.72%) than revenue_at_risk (29.26%). Revisit if revenue coverage becomes the primary objective or call capacity changes.
**Strongest argument against:** (from the minority view in class)
**Reopen if:** (agreed in class)

## D-6: Finance wants next quarter's revenue. Which metric decides?

**Date:** 2026-11-29 · **Decided by:** owner with the class (Owner decision) · **Node:** D6.1

**Decision:** choice = total_error, pass_mark = 0.15
**Why:** Finance needs an accurate aggregate next-quarter revenue forecast. Total forecast error is the deciding metric because it measures the difference between predicted and actual total revenue. The 15% pass mark is supported by N5.1: the repeat-last-90-days baseline achieved 11.53% absolute total error, while the ML model had 42.16% error. Although the model achieved lower MAE, it does not meet Finance's aggregate forecast tolerance.
**Strongest argument against:** (from the minority view in class)
**Reopen if:** (agreed in class)

## D-7: Monitoring shows drift. What do you do now?

**Date:** 2026-11-29 · **Decided by:** owner with the class (Owner decision 2026-11-29) · **Node:** D7.1

**Decision:** choice = keep_churn_switch_revenue_to_baseline_and_retrain, alert_total_error = 0.15
**Why:** Keep the churn model operational because its AUC remained above 0.70 across all six monitoring months. Switch revenue forecasting to the repeat-90-day baseline because the ML model consistently underforecast and reached -71.87% total error in September. The baseline also breached the 15% threshold in September at -24.06%, so monitor it and assign the model owner to investigate and retrain the revenue model. Require validation against the baseline and owner approval before deploying a replacement.
**Strongest argument against:** (from the minority view in class)
**Reopen if:** (agreed in class)
