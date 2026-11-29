# System Architecture and Data Flow

## Overview

This project builds a customer churn prediction and revenue forecasting workflow using the Online Retail II dataset.

The system processes historical retail transactions, creates customer-level features, trains machine learning models, generates a Customer Success call list, forecasts revenue, and monitors model performance.

Product decisions are owned by the Product Manager and class. Decisions are stored in `decisions/product.toml` and accessed by application scripts through `src/config.py`.

## Tech architecture

```mermaid
flowchart TB
    PM["Product Manager / Class"]
    DEC["decisions/product.toml<br/>D0-D7"]
    CFG["src/config.py<br/>Paths, seed, decision reader"]

    RAW["data/raw/retail.csv"]
    TRAIN["data/processed/train.csv"]
    TEST["data/processed/test.csv"]
    REPORTS["reports/"]

    subgraph INGESTION["Data ingestion and profiling"]
        DOWNLOAD["download.py"]
        PROFILE["profile_data.py"]
        LABELREPORT["build_labels_report.py"]
        LABELS["labels.py"]
    end

    subgraph ENGINEERING["Feature engineering and validation"]
        FEATURES["features.py"]
        LEAKAGE["leakage_demo.py"]
    end

    subgraph MODELLING["Prediction and prioritisation"]
        CHURN["churn.py"]
        CALLLIST["call_list.py"]
        REVENUE["revenue.py"]
    end

    subgraph MONITORING["Model monitoring"]
        MONITOR["monitor.py"]
    end

    PM --> DEC
    DEC --> CFG

    CFG --> DOWNLOAD
    CFG --> PROFILE
    CFG --> LABELREPORT
    CFG --> FEATURES
    CFG --> LEAKAGE
    CFG --> CHURN
    CFG --> CALLLIST
    CFG --> REVENUE
    CFG --> MONITOR

    DOWNLOAD --> RAW
    RAW --> PROFILE
    RAW --> LABELREPORT
    LABELREPORT --> LABELS
    RAW --> FEATURES

    FEATURES --> TRAIN
    FEATURES --> TEST

    TRAIN --> LEAKAGE
    TEST --> LEAKAGE

    TRAIN --> CHURN
    TEST --> CHURN
    CHURN --> CALLLIST

    TRAIN --> REVENUE
    TEST --> REVENUE
    RAW --> REVENUE

    RAW --> MONITOR
    TRAIN --> MONITOR
    CHURN --> MONITOR
    REVENUE --> MONITOR

    PROFILE --> REPORTS
    LABELREPORT --> REPORTS
    LEAKAGE --> REPORTS
    CHURN --> REPORTS
    CALLLIST --> REPORTS
    REVENUE --> REPORTS
    MONITOR --> REPORTS
```

## Data flow

```mermaid
flowchart TD
    SOURCE["Online Retail II Excel workbook"]

    DOWNLOAD["download.py"]
    RAW["data/raw/retail.csv"]

    DATA["data.py<br/>read_raw, clean, purchases"]

    PROFILE["profile_data.py"]
    PROFILEOUT["reports/profile.json"]

    LABELREPORT["build_labels_report.py"]
    LABELS["labels.py"]
    LABELOUT["reports/labels.json"]

    DECISIONS["decisions/product.toml<br/>D0-D7"]
    CONFIG["config.py<br/>decision()"]

    FEATURES["features.py"]
    TABLES["data/processed/train.csv<br/>data/processed/test.csv"]

    LEAKAGE["leakage_demo.py"]
    LEAKOUT["reports/leakage.json"]

    CHURN["churn.py"]
    SCORED["data/processed/scored_test.csv"]
    CHURNOUT["reports/churn.json"]

    CALLLIST["call_list.py"]
    LISTOUT["reports/call_list.csv<br/>reports/call_list.json"]

    REVENUE["revenue.py"]
    REVOUT["reports/revenue.json<br/>reports/finance_forecast.json"]

    MONITOR["monitor.py"]
    MONOUT["reports/monitoring.json<br/>reports/monitoring.csv<br/>reports/monitoring.png"]

    SOURCE --> DOWNLOAD
    DOWNLOAD --> RAW

    RAW --> DATA
    RAW --> PROFILE
    PROFILE --> PROFILEOUT

    DATA --> LABELREPORT
    LABELREPORT --> LABELS
    LABELS --> LABELOUT

    RAW --> FEATURES
    FEATURES --> TABLES

    TABLES --> LEAKAGE
    LEAKAGE --> LEAKOUT

    TABLES --> CHURN
    CHURN --> SCORED
    CHURN --> CHURNOUT

    SCORED --> CALLLIST
    CALLLIST --> LISTOUT

    TABLES --> REVENUE
    RAW --> REVENUE
    REVENUE --> REVOUT

    RAW --> MONITOR
    TABLES --> MONITOR
    MONITOR --> MONOUT

    DECISIONS --> CONFIG

    CONFIG -. "D0: baseline and capacity" .-> FEATURES
    CONFIG -. "D1-D2: customer eligibility and churn window" .-> LABELREPORT
    CONFIG -. "D2: churn window" .-> FEATURES
    CONFIG -. "D3: reject leakage feature" .-> LEAKAGE
    CONFIG -. "D4: precision at 200" .-> CHURN
    CONFIG -. "D5: probability ranking" .-> CALLLIST
    CONFIG -. "D6: total error and 15% pass mark" .-> REVENUE
    CONFIG -. "D7: monitoring response" .-> MONITOR
```

## Component responsibilities

| Script | Responsibility |
|---|---|
| `download.py` | Downloads and combines the source workbook into the raw CSV |
| `profile_data.py` | Profiles the raw transaction data |
| `build_labels_report.py` | Builds the churn-window analysis report |
| `labels.py` | Calculates churn labels by inactivity window |
| `features.py` | Builds historical customer features and time-based train/test tables |
| `leakage_demo.py` | Demonstrates the impact of a future-data leakage feature |
| `churn.py` | Trains and evaluates the churn classifier and saves scored customers |
| `call_list.py` | Ranks customers and generates the Customer Success call list |
| `revenue.py` | Trains the revenue model and compares forecasting approaches |
| `monitor.py` | Replays monitoring metrics and creates monitoring reports |
| `data.py` | Shared raw-data loading, cleaning and purchase filtering |
| `config.py` | Shared paths, random seed and product-decision access |

## Data storage

| Location | Purpose |
|---|---|
| `data/raw/` | Raw retail transaction data |
| `data/processed/` | Customer feature tables and scored test data |
| `reports/` | Profiling, labels, model, call-list, finance and monitoring reports |
| `models/` | Model artifact storage |
| `decisions/product.toml` | Product decisions D0 through D7 |
| `docs/` | Project documentation and architecture |

## Product decision flow

Product decisions are owned by the Product Manager and class, not automatically selected by machine learning models.

Decisions are stored in `decisions/product.toml`.

`src/config.py` reads the decision file. A decision still marked `TBD` raises `DecisionPending`, stopping scripts that depend on it.

The major decisions are:

- **D0:** Establish a rule-based baseline and define the 200-call capacity.
- **D1:** Exclude transactions without customer IDs from customer-level modelling.
- **D2:** Use a 90-day inactivity window for churn.
- **D3:** Reject the future-data leakage feature.
- **D4:** Prioritise precision at a fixed capacity of 200 calls.
- **D5:** Select the probability-ranked call list.
- **D6:** Use total forecast error with a 15% pass mark for Finance.
- **D7:** Keep churn operational, switch revenue forecasting to the repeat-90-day baseline, and investigate/retrain the revenue model.

## Monitoring and operational response

The monitoring workflow evaluates model performance over time without monthly retraining.

The monitoring outputs include:

- Monthly churn rate
- Monthly churn-model AUC
- Revenue forecast total error
- Baseline revenue forecast error
- Monitoring chart and report files

The D7 decision keeps the churn model operational because its AUC remained above 0.70 during the six-month replay. Revenue forecasting switches to the repeat-90-day baseline while the revenue model is investigated and retrained.

A replacement revenue model must be validated against the baseline and approved by the model owner before deployment.