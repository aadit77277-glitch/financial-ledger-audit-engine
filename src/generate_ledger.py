import os
import random
from datetime import datetime, timedelta
import pandas as pd


def generate_general_ledger(num_vouchers: int = 250, seed: int = 42) -> pd.DataFrame:
    random.seed(seed)

    chart_of_accounts = {
        "1010": "Cash & Bank",
        "1100": "Accounts Receivable",
        "2010": "Accounts Payable",
        "4000": "Operating Revenue",
        "5100": "Cloud & Software Subscriptions",
        "5200": "Office & Administrative Expense",
        "5300": "Consulting & Legal Fees",
        "5400": "Payroll & Benefits",
    }

    templates = [
        ("1010", "4000", "Client Retainer Receipt"),
        ("1100", "4000", "B2B Invoice Issued"),
        ("5100", "2010", "Monthly Infrastructure Billing"),
        ("5200", "1010", "Office Supplies & Utilities"),
        ("5300", "2010", "External Advisory Invoice"),
        ("5400", "1010", "Bi-Weekly Payroll Disbursement"),
    ]

    base_date = datetime(2026, 10, 1, 9, 0, 0)
    records = []

    for i in range(1, num_vouchers + 1):
        voucher_id = f"JV-2026-{i:04d}"
        debit_acct, credit_acct, desc = random.choice(templates)
        amount = round(random.uniform(250.0, 18500.0), 2)

        day_offset = random.randint(0, 89)
        posting_dt = base_date + timedelta(days=day_offset)
        while posting_dt.weekday() >= 5:
            posting_dt += timedelta(days=1)
        posting_dt = posting_dt.replace(
            hour=random.randint(9, 17), minute=random.randint(0, 59)
        )

        invoice_ref = f"INV-{random.randint(10000, 99999)}"
        posted_by = random.choice(["SYS_AUTO", "AP_CLERK_01", "AR_CLERK_02", "CONTROLLER_01"])

        records.append({
            "voucher_id": voucher_id,
            "posting_timestamp": posting_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "account_code": debit_acct,
            "account_name": chart_of_accounts[debit_acct],
            "debit": amount,
            "credit": 0.0,
            "invoice_ref": invoice_ref,
            "description": f"{desc} - Debit",
            "posted_by": posted_by,
        })

        records.append({
            "voucher_id": voucher_id,
            "posting_timestamp": posting_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "account_code": credit_acct,
            "account_name": chart_of_accounts[credit_acct],
            "debit": 0.0,
            "credit": amount,
            "invoice_ref": invoice_ref,
            "description": f"{desc} - Credit",
            "posted_by": posted_by,
        })

    df = pd.DataFrame(records)

    # --- INJECT INTENTIONAL AUDIT ANOMALIES ---

    # 1. Double-Entry Imbalances
    idx_imb1 = df[(df["voucher_id"] == "JV-2026-0042") & (df["credit"] > 0)].index
    df.loc[idx_imb1, "credit"] += 450.00

    idx_imb2 = df[(df["voucher_id"] == "JV-2026-0118") & (df["credit"] > 0)].index
    df.loc[idx_imb2, "credit"] -= 125.50

    # 2. Duplicate Vendor Invoice Payment
    dup_source = df[df["voucher_id"] == "JV-2026-0075"].copy()
    dup_source["voucher_id"] = "JV-2026-0251"
    dup_source["posting_timestamp"] = "2026-11-18 16:42:00"
    df = pd.concat([df, dup_source], ignore_index=True)

    # 3. Missing / Null Account Code
    df.loc[df["voucher_id"] == "JV-2026-0190", "account_code"] = None

    # 4. Sunday & Late-Night Manual Override Posting
    suspicious_rows = pd.DataFrame([
        {
            "voucher_id": "JV-2026-0252",
            "posting_timestamp": "2026-12-06 02:15:00",
            "account_code": "5300",
            "account_name": "Consulting & Legal Fees",
            "debit": 14900.00,
            "credit": 0.0,
            "invoice_ref": "INV-99812",
            "description": "Urgent Year-End Advisory Adjustment - Debit",
            "posted_by": "MANUAL_OVERRIDE",
        },
        {
            "voucher_id": "JV-2026-0252",
            "posting_timestamp": "2026-12-06 02:15:00",
            "account_code": "1010",
            "account_name": "Cash & Bank",
            "debit": 0.0,
            "credit": 14900.00,
            "invoice_ref": "INV-99812",
            "description": "Urgent Year-End Advisory Adjustment - Credit",
            "posted_by": "MANUAL_OVERRIDE",
        },
    ])
    df = pd.concat([df, suspicious_rows], ignore_index=True)

    os.makedirs("data", exist_ok=True)
    output_path = os.path.join("data", "general_ledger_2026.csv")
    df.to_csv(output_path, index=False)
    print(f"[OK] Generated {len(df)} ledger lines across {df['voucher_id'].nunique()} vouchers -> {output_path}")
    return df


if __name__ == "__main__":
    generate_general_ledger()
