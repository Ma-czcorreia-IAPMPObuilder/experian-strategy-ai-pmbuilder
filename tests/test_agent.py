import importlib.util
from pathlib import Path
import unittest

SERVER = Path(__file__).resolve().parents[1] / "server.py"
spec = importlib.util.spec_from_file_location("strategy_server", SERVER)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class AgentToolTests(unittest.TestCase):
    def test_portfolio_sum_is_reconciled(self):
        self.assertEqual(sum(x["amount"] for x in mod.load_portfolio()) + mod.OTHER_OVERDUE_BRL, 64300.0)

    def test_scenario_math(self):
        result = mod.simulate_cash_impact(15, 0.80, 0.10)
        self.assertEqual(result["overdue_exposure_brl"], 64300.0)
        self.assertEqual(result["prioritized_receivables_brl"], 58600.0)
        self.assertEqual(result["gross_scenario_brl"], 46880.0)
        self.assertEqual(result["discount_concession_brl"], 4688.0)
        self.assertEqual(result["net_scenario_brl"], 42192.0)
        self.assertIn("não é previsão", result["warning"])

    def test_draft_never_sends(self):
        result = mod.draft_collection_action("R-001")
        self.assertFalse(result["sent"])
        self.assertTrue(result["requires_human_approval"])

    def test_followup_is_local(self):
        result = mod.create_followup_plan()
        self.assertFalse(result["created_externally"])
        self.assertTrue(result["requires_human_approval"])

    def test_allowlist_rejects_unknown_tool(self):
        with self.assertRaises(ValueError):
            mod.execute_tool("delete_customer", {})

    def test_allowlist_rejects_unknown_arguments(self):
        with self.assertRaises(ValueError):
            mod.execute_tool("rank_receivables", {"max_items": 3, "tenant_id": "x"})

    def test_limits_reject_out_of_range_scenario(self):
        with self.assertRaises(ValueError):
            mod.execute_tool("simulate_cash_impact", {"recovery_rate": 1.5})

    def test_collection_draft_never_sends(self):
        result = mod.execute_tool("draft_collection_action", {"receivable_id":"R-002"})
        self.assertFalse(result["sent"])

if __name__ == "__main__":
    unittest.main()
