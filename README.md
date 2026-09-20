# Banking ETL Pipeline

A full end-to-end ETL pipeline built to simulate real-world banking data challenges: multiple messy source formats, broken foreign keys, and fraud-relevant analytics — built step-by-step in Python, MySQL, and Power BI.

## Why this project

Real banking data rarely arrives clean. Mergers, legacy exports, third-party feeds, and manual entry all introduce messiness that a well-designed intake form never would. This project deliberately generates realistic "dirty" data — duplicates, inconsistent date formats, missing values, orphaned foreign keys — and builds a pipeline that handles it the way a real fraud/investigations or data engineering team would: by preserving anomalies for investigation rather than silently discarding them.

## Architecture

```
banking_etl/
├── data/
│   ├── raw/              # Original messy source files (4 formats)
│   └── processed/        # Cleaned, joined output
├── src/
│   ├── extract/          # One reader per source format
│   ├── transform/        # Cleaning, standardization, joining
│   ├── load/              # MySQL loader with error handling
│   ├── analytics/         # Fraud detection rules
│   └── generate_sample_data.py
├── logs/
│   └── etl.log            # Persistent, timestamped run history
├── config/
│   └── config.py          # Reads credentials from .env
└── requirements.txt
```

## Pipeline stages

| Stage | What it does |
|---|---|
| **Extract** | Reads CSV, Excel, JSON, and PDF (via `pdfplumber`) source files as-is — no cleaning, so the raw data is never lost |
| **Transform** | Standardizes 3 mixed date formats, deduplicates by primary key (not superficial similarity), cleans text fields, handles missing values per-field, flags (not deletes) orphaned foreign keys |
| **Load** | Loads into 3 normalized MySQL tables, with per-row error handling so one bad row never crashes the load |
| **Analyze** | Statistical fraud detection: amount outliers and transaction velocity, both relative to each account's own baseline |

## Key engineering decisions

- **Extract stays "dumb."** Extraction never fixes data — that's Transform's job. This preserves an honest record of what the source data actually looked like, which matters when debugging.
- **Orphaned records are flagged, not deleted.** An account pointing to a non-existent customer could indicate data corruption, a sync failure, or fraud — deleting it would destroy potential evidence. Both `accounts` and `transactions` carry an `is_orphaned` column instead.
- **No enforced foreign keys.** This is a deliberate trade-off: a live transactional system should enforce referential integrity, but a fraud/investigation data warehouse needs to preserve anomalies as data, not reject them. Integrity is monitored via flags, not enforced by the database.
- **Left joins, not inner joins.** An inner join would have silently dropped every flagged orphaned record at the exact moment they became most useful (the joined view). Left joins preserve everything, with nulls signaling broken links — which surfaced a real finding: orphaned accounts cascade into "orphaned" transactions downstream, a distinction captured explicitly via a `link_status` column (`fully_linked` / `account_orphaned` / `transaction_orphaned`).
- **Robust statistics over naive ones, for outlier detection.** An initial mean/standard-deviation z-score failed to catch injected large-amount outliers, because the outliers themselves distorted their own baseline (a known issue called outlier masking). Switched to median/MAD (Median Absolute Deviation), which resists distortion from the very outliers it's meant to detect.

## Setup

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

Create a `.env` file (not committed — see `.gitignore`):
```
DB_HOST=localhost
DB_PORT=3306
DB_USER=banking_etl_svc
DB_PASSWORD=your_password
DB_NAME=banking_etl
```

Create the MySQL database and a scoped service user (not root) with `CREATE`/`SELECT`/`INSERT`/`UPDATE`/`DELETE` on that database only.

## Running the pipeline

```bash
python src/generate_sample_data.py      # generates raw data in data/raw/
python src/load/mysql_loader.py          # extracts, transforms, loads into MySQL
python src/analytics/fraud_detection.py  # runs outlier and velocity detection
```

## Fraud detection results

Both detection rules use each account's own historical behavior as the baseline, not a fixed threshold applied uniformly — a fixed "any transaction over X" rule would flag normal activity on high-volume accounts while missing real anomalies on low-volume ones.

- **Amount outliers:** validated by injecting known large-amount transactions into the sample data and confirming detection, after fixing an outlier-masking bug in the initial approach
- **Velocity outliers:** correctly returned zero flags on data with no clustering pattern — an honest negative result, not a broken detector

## Known limitations / next steps

- Loader uses row-by-row inserts (`cursor.execute` in a loop), fine at this data volume but would need batch inserts (`executemany`) at production scale
- Detection thresholds (3.5 MAD, 3+ transactions/day) are illustrative starting points, not tuned against labeled fraud data
- No automated tests yet — validation so far has been manual, via deliberate anomaly injection

## Stack

Python (pandas, pymysql, pdfplumber, Faker, fpdf2), MySQL (via WampServer), Power BI
