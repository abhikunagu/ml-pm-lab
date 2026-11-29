# ML Project Build Rules

## Reproducibility
- Use random seed 42 for all reproducible experiments.
- Use a fixed cut-off date when creating training and testing datasets.
- Record the cut-off date and assumptions in the reports.
- Rerun relevant tests after every code change.

## Machine Learning Rules
- Prevent data leakage between training and testing.
- Do not use information that would be unavailable at prediction time.
- Keep training and evaluation data separate.
- Record model metrics and baseline comparisons.

## Product Decisions
- Follow decisions/product.toml as the source of truth.
- Do not change product decisions without approval.
- Respect the monthly capacity of 200 Customer Success calls.

## Development Rules
- Keep source code inside src/.
- Keep reports inside reports/.
- Keep raw data outside Git.
- Run tests before marking a node complete.
- Provide short summaries after each build step.

# Project Build Rules

- Use seed 42 for reproducible experiments.
- Record the cut-off date for every dataset split.
- Rerun relevant tests after every code change.
- Follow decisions/product.toml as the source of truth.
- Keep raw data and trained models out of Git.
- Provide short summaries after each build step.
