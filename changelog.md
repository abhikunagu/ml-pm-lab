# Changelog

## [N1.1] Dataset download and profiling

- Downloaded and extracted the Online Retail II dataset.
- Combined the 2009-10 and 2010-11 workbook sheets into `data/raw/retail.csv`.
- Profiled missing customer IDs, cancelled transactions, countries, and invoice counts.
- Generated the profiling report at `reports/profile.json`.
- All 5 N1.1 acceptance tests passed.

## [D1.1] Missing customer IDs

- Missing-ID treatment decided with a rationale.

## [N2.1] Churn-window scan

- Churn share by window; cleaning enforces D1.

## [D2.1] Churn window

- Churn window decided with a rationale.

## [N3.1] Features and time split

- Feature and target tables, time split, no future data.
- Churn label reads the D2 window.

## [N3.2] One more feature

- Leakage shown and contained.

## [D3.1] Leakage verdict

- Leakage verdict decided with a rationale.

## [N4.1] Churn classifier and baselines

- Classifier against two baselines; threshold trade-off.

## [D4.1] Churn metric

- Churn metric decided with a rationale.

## [N4.2] 200-call list and slices

- Top-200 comparison of three rankings at D0 capacity.
- Rankings correct; slice AUCs reported.

## [D5.1] Call list decision

- Selected the probability-ranked top 200 customers for Customer Success outreach.
- Achieved 85% precision in the top 200, aligned with the precision-first D4.1 decision.
- Trade-off: 12.72% of churner historical revenue covered, compared with 29.26% for revenue-at-risk ranking.
- Generated `reports/call_list.csv` with 200 unique customers.

## [N5.1] Revenue regressor

- Totals and MAE against the baseline: the metric decides the winner.
- Finance-source rule under a total-error pass mark.

## [D6.1] Finance metric

- Finance metric and pass mark decided.

## [N6.1] Monitoring replay

- Six-month replay table and chart.
- Production replay over six months.

## [D7.1] Monitoring response

- Monitoring response and alert decided.

## [N7.1] Architecture and data-flow diagrams

- Both diagrams exist and cover every script.

## [N8.1] Case study for the company

- Case study generated from the decisions and live results.
