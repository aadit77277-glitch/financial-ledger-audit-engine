import os
import sqlite3
import pandas as pd


def run_audit_pipeline(csv_path: str = "data/general_ledger_2026.csv") -> None:
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Ledger file not found at {csv_path}. Run generate_ledger.py first.")

    df = pd.read_csv(csv_path, dtype={"account_code": str})
    df["posting_timestamp"] = pd.to_datetime(df["posting_timestamp"])

    db_path = os.path.join("data", "audit_ledger.db")
    conn = sqlite3.connect(db_path)
    df.to_sql("general_ledger", conn, if_exists="replace", index=False)

    exceptions = []

    # CHECK 1 (SQL): Double-Entry Imbalances
    imbalance_query = """
        SELECT
            voucher_id,
            ROUND(SUM(debit), 2) AS total_debit,
            ROUND(SUM(credit), 2) AS total_credit,
            ROUND(SUM(debit) - SUM(credit), 2) AS variance
        FROM general_ledger
        GROUP BY voucher_id
        HAVING ABS(SUM(debit) - SUM(credit)) > 0.01
    """
    imbalances = pd.read_sql_query(imbalance_query, conn)
    for _, row in imbalances.iterrows():
        exceptions.append({
            "voucher_id": row["voucher_id"],
            "rule_violated": "DOUBLE_ENTRY_IMBALANCE",
            "severity": "HIGH",
            "details": f"Debit (${row['total_debit']:,.2f}) != Credit (${row['total_credit']:,.2f}); Variance: ${row['variance']:,.2f}"
        })

    # CHECK 2 (SQL): Duplicate Vendor Invoices Posted Across Distinct Vouchers
    duplicate_query = """
        SELECT
            invoice_ref,
            account_code,
            debit AS amount,
            COUNT(DISTINCT voucher_id) AS voucher_count,
            GROUP_CONCAT(DISTINCT voucher_id) AS vouchers
        FROM general_ledger
        WHERE debit > 0
        GROUP BY invoice_ref, account_code, debit
        HAVING COUNT(DISTINCT voucher_id) > 1
    """
    duplicates = pd.read_sql_query(duplicate_query, conn)
    for _, row in duplicates.iterrows():
        exceptions.append({
            "voucher_id": row["vouchers"],
            "rule_violated": "DUPLICATE_INVOICE_POSTING",
            "severity": "HIGH",
            "details": f"Invoice {row['invoice_ref']} for ${row['amount']:,.2f} posted multiple times across vouchers ({row['vouchers']})"
        })

    # CHECK 3 (Pandas): Missing / Unmapped Account Codes
    missing_acct = df[df["account_code"].isna()]
    for voucher_id in missing_acct["voucher_id"].unique():
        exceptions.append({
            "voucher_id": voucher_id,
            "rule_violated": "MISSING_ACCOUNT_CODE",
            "severity": "MEDIUM",
            "details": "One or more journal lines contain a null/unmapped GL account code"
        })

    # CHECK 4 (Pandas): Weekend or Off-Hours (12 AM - 5 AM) Postings
    off_hours = df[
        (df["posting_timestamp"].dt.day_of_week >= 5) |
        (df["posting_timestamp"].dt.hour < 5)
    ]
    for voucher_id, group in off_hours.groupby("voucher_id"):
        ts = group["posting_timestamp"].iloc[0]
        user = group["posted_by"].iloc[0]
        exceptions.append({
            "voucher_id": voucher_id,
            "rule_violated": "OFF_HOURS_OR_WEEKEND_POSTING",
            "severity": "MEDIUM",
            "details": f"Posted on {ts.strftime('%A %Y-%m-%d at %H:%M')} by {user}"
        })

    # Trial Balance Summary via SQL
    trial_balance_query = """
        SELECT
            COALESCE(account_code, 'UNMAPPED') AS account_code,
            account_name,
            ROUND(SUM(debit), 2) AS total_debit,
            ROUND(SUM(credit), 2) AS total_credit,
            ROUND(SUM(debit) - SUM(credit), 2) AS net_balance
        FROM general_ledger
        GROUP BY account_code, account_name
        ORDER BY account_code
    """
    trial_balance = pd.read_sql_query(trial_balance_query, conn)
    conn.close()

    os.makedirs("output", exist_ok=True)
    exceptions_df = pd.DataFrame(
        exceptions, columns=["voucher_id", "rule_violated", "severity", "details"]
    )
    exceptions_path = os.path.join("output", "audit_exceptions_report.csv")
    tb_path = os.path.join("output", "trial_balance_summary.csv")

    exceptions_df.to_csv(exceptions_path, index=False)
    trial_balance.to_csv(tb_path, index=False)

    print("\n=== TRIAL BALANCE SUMMARY ===")
    print(trial_balance.to_string(index=False))
    print(f"\n=== AUDIT EXCEPTIONS FLAGGED ({len(exceptions_df)} ISSUES) ===")
    print(exceptions_df.to_string(index=False))
    print(f"\n[OK] Reports exported to '{exceptions_path}' and '{tb_path}'")


if __name__ == "__main__":
    run_audit_pipeline()
