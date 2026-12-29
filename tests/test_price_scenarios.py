import importlib.util
import json
import pathlib
import tempfile

P = pathlib.Path(__file__).resolve().parents[1] / "skills" / "pricing-analyst-agent" / "scripts" / "price_scenarios.py"
spec = importlib.util.spec_from_file_location("price_scenarios", P)
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)

CFG = {
    "cost_per_unit": {"measured": 0.002, "planning": 0.005, "worst_case": 0.02},
    "usage_per_account": {"low": 200, "base": 800, "high": 3000},
    "plans": [{"name": "Starter", "price": 19, "included_units": 500, "overage_price": 0.015}],
    "fee": {"percent": 4, "fixed": 0.40},
    "packs": [10, 20, 50, 100],
}


def test_revenue_with_and_without_overage():
    plan = ps.validate(CFG)[2][0]
    assert ps.revenue(plan, 200) == 19
    assert abs(ps.revenue(plan, 800) - 23.5) < 1e-9


def test_fee_matches_reference_table():
    fee = {"percent": 4, "fixed": 0.40}
    assert abs(ps.fee_amount(10, fee) - 0.80) < 1e-9
    assert abs(ps.fee_amount(100, fee) - 4.40) < 1e-9


def test_margin_at_worst_case_high_usage():
    costs, usage, plans, fee, _ = ps.validate(CFG)
    rows = dict(ps.scenario_rows(plans[0], costs, usage, fee))
    rev, cost, margin = rows["worst_case"][2]
    assert abs(rev - 56.5) < 1e-9 and abs(cost - 60) < 1e-9
    assert margin < 0


def test_every_table_is_labelled_scenario():
    out = ps.render(CFG)
    assert out.count("Scenario:") == 2
    assert "8.0%" in out and "4.4%" in out


def test_negative_cost_is_refused():
    bad = json.loads(json.dumps(CFG))
    bad["cost_per_unit"]["measured"] = -1
    try:
        ps.validate(bad)
    except ps.InputError:
        return
    raise AssertionError("negative cost accepted")


def test_cli_exit_codes():
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(CFG, fh)
    assert ps.main([fh.name]) == 0
    assert ps.main([]) == 2
    assert ps.main(["/nonexistent/x.json"]) == 2
