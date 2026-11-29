






Changelog
All notable project milestones and deliverables are recorded below in
completion order.

N
1.1
N1.1 Dataset download and profiling
Downloaded and extracted the Online Retail II dataset.
Combined the 2009-10 and 2010-11 workbook sheets into
data/raw/retail.csv.
Profiled missing customer IDs, cancelled transactions, countries,
and invoice counts.
Recorded 1,044,848 transaction rows, 5,942 unique customers, and
235,287 rows with missing customer IDs.
Generated the profiling report at reports/profile.json.
All 5 N1.1 acceptance tests passed.
D
1.1
D1.1 Missing customer IDs
Documented the missing-customer-ID treatment and its rationale.
Kept the decision explicit so downstream labels, features, and
evaluation use a consistent customer eligibility rule.
N
2.1
N2.1 Churn-window scan
Evaluated churn share across candidate inactivity windows.
Recorded the window comparison to support a measurable
churn-definition decision.
Applied the missing-ID data treatment from D1.1.
D
2.1
D2.1 Churn window
Documented the selected churn window and its rationale.
Established the decision used by the churn-labeling step.
N
3.1
N3.1 Features and time split
Built feature and target tables using the selected churn definition.
Created a time-based train/evaluation split to avoid training on
future information.
Ensured the churn label follows the D2.1 window.
Kept feature construction aligned to information available at
prediction time.
N
3.2
N3.2 Leakage demonstration
Demonstrated the impact of a leaky feature and documented why it
must not be used for production scoring.
Compared the clean model AUC of 0.7285 with the leaky model AUC of
0.8619.
Recorded the AUC increase of 0.1334 as evidence of leakage risk.
Kept the production evaluation based on the clean feature set.
D
3.1
D3.1 Leakage verdict
Recorded the leakage verdict and its rationale.
Excluded the leaky feature from the production feature set and model
evaluation.
N
4.1
N4.1 Churn classifier and baselines
Trained and evaluated the churn classifier against two baselines.
Reviewed threshold trade-offs to support the precision-oriented
outreach use case.
Reported model performance using the clean, time-based evaluation
setup.
D
4.1
D4.1 Churn metric
Documented the churn metric and decision rationale.
Prioritized precision for the limited-capacity Customer Success
outreach workflow.
N
4.2
N4.2 200-call list and slices
Compared three customer-ranking approaches at the defined
200-customer outreach capacity.
Evaluated ranking quality and reported slice-level AUCs.
Generated the evidence used for the call-list decision.
D
5.1
D5.1 Call list decision
Selected the probability-ranked top 200 customers for Customer
Success outreach.
Achieved 85% precision in the top 200, aligned with the
precision-first D4.1 decision.
Captured 12.72% of churner historical revenue; the revenue-at-risk
ranking captured 29.26%.
Generated reports/call_list.csv with 200 unique customers.
Recorded the precision-versus-revenue-coverage trade-off in the
decision.
N
5.1
N5.1 Revenue regressor
Built and evaluated the revenue forecasting model against a
baseline.
Compared total error and MAE to determine whether the model met the
Finance decision criteria.
Generated the revenue evaluation output at reports/revenue.json.
D
6.1
D6.1 Finance metric
Documented the Finance metric and pass mark.
Established the rule for selecting the model or baseline as the
Finance source.
N
6.1
N6.1 Monitoring replay
Ran a six-month monitoring replay.
Produced the replay table and monitoring chart.
Generated monitoring outputs for review of model behavior over time.
D
7.1
D7.1 Monitoring response
Documented the monitoring response and alert decision.
Retained the churn model for the Customer Success use case.
Chose the baseline for Finance because the revenue model did not
meet the agreed Finance acceptance criterion.
N
7.1
N7.1 Architecture and data-flow diagrams
Created the technical architecture diagram.
Created the data-flow diagram.
Documented the scripts and their relationships across the project
workflow.
N
8.1
N8.1 Case study for the company
Generated the project case study from the recorded decisions and
completed results.
Published both reports/case_study.md and
reports/case_study.docx.
Included the project methodology, leakage analysis, model results,
operational decisions, monitoring evidence, and architecture
context.
Completed the N8.1 convergence check: all required gates passed,
with no failing gates.
Confirmed the project graph was complete and there were no remaining
project nodes.
2026
−
11
−
29
2026−11−29 Repository publication
Initialized the project Git repository on the main branch.
Added project source code, tests, specifications, documentation,
harness records, diagrams, and reports.
Kept local environment files, raw data, model artifacts, caches, and
other excluded files out of the Git commit through .gitignore.
Committed the completed project as d5529ef with message
Complete end-to-end churn and revenue forecasting ML project.
Pushed main to https://github.com/abhikunagu/ml-pm-lab.git.
Configured the local main branch to track origin/main.


