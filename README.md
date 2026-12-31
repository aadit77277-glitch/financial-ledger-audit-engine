# Automated Financial Ledger & Audit Engine

A Python and SQLite general-ledger auditing tool designed to ingest double-entry accounting records, compute a consolidated trial balance, and flag high-risk accounting anomalies for controller review.

## Key Capabilities
- **Double-Entry Imbalance Detection (SQL):** Verifies that total debits equal total credits across every journal voucher (`ABS(SUM(debit) - SUM(credit)) > 0.01`).
- **Duplicate Invoice Identification (SQL):** Flags identical vendor invoice references and amounts posted across distinct journal vouchers.
- **Chart of Accounts Validation (Pandas):** Isolates unmapped or null general-ledger account codes prior to period close.
- **Off-Hours & Weekend Control Monitoring (Pandas):** Flags manual journal entries posted on weekends or between 12:00 AM and 5:00 AM.
- **Automated Trial Balance & Exception Reporting:** Exports a consolidated trial balance (`output/trial_balance_summary.csv`) and an itemized exception log (`output/audit_exceptions_report.csv`).

## Project Structure
- `data/general_ledger_2026.csv` — Synthetic double-entry general ledger dataset
- `data/audit_ledger.db` — Generated SQLite database
- `output/audit_exceptions_report.csv` — Itemized audit anomalies flagged by the engine
- `output/trial_balance_summary.csv` — Consolidated general ledger trial balance
- `src/generate_ledger.py` — Generates realistic journal entries and injects intentional anomalies
- `src/audit_engine.py` — Runs SQL and Pandas audit rules and exports reports

## Quickstart
1. Install dependencies: `pip install -r requirements.txt`
2. Generate sample ledger data: `python src/generate_ledger.py`
3. Run the audit pipeline: `python src/audit_engine.py`
