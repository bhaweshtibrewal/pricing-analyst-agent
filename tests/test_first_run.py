"""First run: each script runs from a folder with no .crew/ setup files and returns a normal exit code (0 clean, 1 findings)."""
import contextlib
import importlib.util
import io
import os
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "pricing-analyst-agent" / "scripts"
CASES = {
    "price_scenarios.py": lambda tmp: [_write(tmp, 'inputs.json', '{"cost_per_unit": {"measured": 0.002, "planning": 0.005, "worst_case": 0.02}, "usage_per_account": {"low": 200, "base": 800, "high": 3000}, "plans": [{"name": "Starter", "price": 19, "included_units": 500, "overage_price": 0.015}], "fee": {"percent": 4, "fixed": 0.40}, "packs": [10, 20]}')],
    "price_check.py": lambda tmp: [_write(tmp, 'goods.csv', 'product,price,material\nMug,20,5\n')],
}


def _write(tmp, name, text):
    p = pathlib.Path(tmp, name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_first_run_with_no_crew_folder():
    for name, setup in CASES.items():
        spec = importlib.util.spec_from_file_location("first_run_" + name[:-3], SCRIPTS / name)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            assert not pathlib.Path(tmp, ".crew").exists()
            old = os.getcwd()
            os.chdir(tmp)
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    try:
                        rc = mod.main(setup(tmp))
                    except SystemExit as e:
                        rc = e.code
            finally:
                os.chdir(old)
            assert (0 if rc is None else rc) in (0, 1), (name, rc)
