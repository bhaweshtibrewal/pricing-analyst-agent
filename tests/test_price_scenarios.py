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


# --- hard inputs that used to give a wrong table without a word --------------------------------------------
def cli(data):
    import contextlib
    import io
    out, err = io.StringIO(), io.StringIO()
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        p = pathlib.Path(tmp) / "inputs.json"
        p.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
        code = ps.main([str(p)])
    return code, out.getvalue(), err.getvalue()


def test_a_pack_that_is_not_a_number_is_refused():
    for packs in (["10", 20], [True], [0, 10], [-5], "10,20", [float("nan")]):
        code, out, err = cli(dict(CFG, packs=packs))
        assert code == 2 and "packs" in err and not out, (packs, err)


def test_packs_null_or_left_out_is_no_pack_table():
    for cfg in (dict(CFG, packs=None), {k: v for k, v in CFG.items() if k != "packs"}):
        code, out, err = cli(cfg)
        assert code == 0 and "payment fee share" not in out and not err, err


def test_a_fee_written_as_a_fraction_is_warned_about():
    code, out, err = cli(dict(CFG, fee={"percent": 0.04, "fixed": 0.4}))
    assert code == 0 and "Write 4 for 4%" in err, err
    assert not cli(CFG)[2] and not cli(dict(CFG, fee={"percent": 0, "fixed": 0}))[2]


def test_a_misspelled_key_is_named_and_a_number_must_be_a_number():
    cfg = {("pack" if k == "packs" else k): v for k, v in CFG.items()}
    assert "check the spelling: pack" in cli(cfg)[2]
    assert cli(dict(CFG, fee={"percent": float("nan"), "fixed": 0}))[0] == 2


def test_a_file_with_a_byte_order_mark_is_read():
    assert cli(json.dumps(CFG).encode("utf-8-sig"))[0] == 0


def test_a_small_cost_and_a_part_of_a_unit_are_not_shown_as_zero():
    cfg = {"cost_per_unit": {"measured": 0.000004, "planning": 0.005, "worst_case": 0.00125}, "usage_per_account": {"low": 0.5, "base": 800, "high": 1000000},
           "plans": [{"name": "S", "price": 19, "included_units": 2.5, "overage_price": 0.00002}], "fee": {"percent": 4, "fixed": 0.4}}
    out = ps.render(cfg)
    for words in ("measured 0.000004 ", "planning 0.0050 ", "worst_case 0.00125 ", "2.5 units included, overage 0.00002 per unit", "usage low 0.5, base 800, high 1000000;"):
        assert words in out, (words, out)
