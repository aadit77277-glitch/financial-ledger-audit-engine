import os
import sys
import unittest
import pandas as pd

sys.path.insert(0, os.path.abspath("src"))
from generate_ledger import generate_general_ledger
from audit_engine import run_audit_pipeline


class TestAuditEngine(unittest.TestCase):
    def setUp(self):
        self.test_csv = os.path.join("data", "test_ledger_unseen.csv")
        self.exceptions_csv = os.path.join("output", "audit_exceptions_report.csv")

    def tearDown(self):
        if os.path.exists(self.test_csv):
            os.remove(self.test_csv)
        # Restore default seed=42 outputs after testing
        generate_general_ledger(num_vouchers=250, seed=42)
        run_audit_pipeline()

    def test_clean_ledger_zero_exceptions(self):
        clean_df = pd.DataFrame([
            {
                "voucher_id": "JV-CLEAN-001",
                "posting_timestamp": "2026-11-10 10:30:00",  # Tuesday 10:30 AM
                "account_code": "1010",
                "account_name": "Cash & Bank",
                "debit": 5000.00,
                "credit": 0.0,
                "invoice_ref": "INV-CLEAN-01",
                "description": "Clean Receipt - Debit",
                "posted_by": "SYS_AUTO",
            },
            {
                "voucher_id": "JV-CLEAN-001",
                "posting_timestamp": "2026-11-10 10:30:00",
                "account_code": "4000",
                "account_name": "Operating Revenue",
                "debit": 0.0,
                "credit": 5000.00,
                "invoice_ref": "INV-CLEAN-01",
                "description": "Clean Receipt - Credit",
                "posted_by": "SYS_AUTO",
            },
        ])
        clean_df.to_csv(self.test_csv, index=False)
        run_audit_pipeline(csv_path=self.test_csv)

        exceptions = pd.read_csv(self.exceptions_csv)
        self.assertEqual(len(exceptions), 0, "Expected 0 exceptions on a clean ledger")

    def test_different_seed_and_scale(self):
        generate_general_ledger(num_vouchers=500, seed=99)
        run_audit_pipeline()

        exceptions = pd.read_csv(self.exceptions_csv)
        self.assertGreaterEqual(len(exceptions), 5)
        self.assertIn("DOUBLE_ENTRY_IMBALANCE", exceptions["rule_violated"].values)
        self.assertIn("DUPLICATE_INVOICE_POSTING", exceptions["rule_violated"].values)
        self.assertIn("MISSING_ACCOUNT_CODE", exceptions["rule_violated"].values)
        self.assertIn("OFF_HOURS_OR_WEEKEND_POSTING", exceptions["rule_violated"].values)


if __name__ == "__main__":
    unittest.main()
