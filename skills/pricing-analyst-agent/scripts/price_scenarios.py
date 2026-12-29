#!/usr/bin/env python3
"""Print the pricing scenario table and the payment fee-share table from a small JSON file.

Every table is labelled "Scenario": arithmetic from stated assumptions, not a forecast.
Standard library only. Reads one file and prints to stdout.

Input example (all money in one currency):
{
  "cost_per_unit": {"measured": 0.002, "planning": 0.005, "worst_case": 0.02},
  "usage_per_account": {"low": 200, "base": 800, "high": 3000},
  "plans": [{"name": "Starter", "price": 19, "included_units": 500, "overage_price": 0.015}],
  "fee": {"percent": 4, "fixed": 0.40},
  "packs": [10, 20, 50, 100]
}
"""
import json
import sys

COSTS = ("measured", "planning", "worst_case")
USAGE = ("low", "base", "high")


class InputError(ValueError):
    pass


def _num(d, key, where):
    v = d.get(key) if isinstance(d, dict) else None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
        raise InputError(f"{where}.{key} must be a number of zero or more")
    return float(v)


def validate(cfg):
    if not isinstance(cfg, dict):
        raise InputError("top level must be an object")
    costs = {k: _num(cfg.get("cost_per_unit"), k, "cost_per_unit") for k in COSTS}
    usage = {k: _num(cfg.get("usage_per_account"), k, "usage_per_account") for k in USAGE}
    plans = cfg.get("plans")
    if not isinstance(plans, list) or not plans:
        raise InputError("plans must be a non-empty list")
    out = []
    for i, p in enumerate(plans):
        out.append({"name": str(p.get("name", f"plan {i + 1}")) if isinstance(p, dict) else f"plan {i + 1}",
                    "price": _num(p, "price", f"plans[{i}]"),
                    "included_units": _num(p, "included_units", f"plans[{i}]"),
                    "overage_price": _num(p, "overage_price", f"plans[{i}]")})
    fee = {"percent": _num(cfg.get("fee", {}), "percent", "fee"), "fixed": _num(cfg.get("fee", {}), "fixed", "fee")}
    packs = [float(x) for x in cfg.get("packs", []) if isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0]
    return costs, usage, out, fee, packs


def revenue(plan, units):
    return plan["price"] + max(0.0, units - plan["included_units"]) * plan["overage_price"]


def fee_amount(amount, fee):
    return amount * fee["percent"] / 100 + fee["fixed"] if amount > 0 else 0.0


def scenario_rows(plan, costs, usage, fee):
    rows = []
    for c in COSTS:
        cells = []
        for u in USAGE:
            rev = revenue(plan, usage[u])
            cost = usage[u] * costs[c]
            cells.append((rev, cost, rev - fee_amount(rev, fee) - cost))
        rows.append((c, cells))
    return rows


def render(cfg):
    costs, usage, plans, fee, packs = validate(cfg)
    lines = []
    for plan in plans:
        lines.append(f"Scenario: {plan['name']} at {plan['price']:.2f}, {plan['included_units']:.0f} units included, "
                     f"overage {plan['overage_price']:.4f} per unit. Per account per month.")
        lines.append("Assumptions: usage " + ", ".join(f"{u} {usage[u]:.0f}" for u in USAGE)
                     + f"; fee {fee['percent']:g}% plus {fee['fixed']:.2f}.")
        lines.append(f"{'cost level':<12}" + "".join(f"{u + ' usage (rev / cost / margin)':>36}" for u in USAGE))
        for c, cells in scenario_rows(plan, costs, usage, fee):
            label = f"{c} {costs[c]:.4f}"
            lines.append(f"{label:<12}" + "".join(f"{f'{r:.2f} / {k:.2f} / {m:.2f}':>36}" for r, k, m in cells))
        lines.append("")
    if packs:
        lines.append(f"Scenario: payment fee share, fee {fee['percent']:g}% plus {fee['fixed']:.2f}.")
        lines.append(f"{'pack price':>10}{'fee':>10}{'fee share':>12}")
        for p in packs:
            f = fee_amount(p, fee)
            lines.append(f"{p:>10.2f}{f:>10.2f}{f / p * 100:>11.1f}%")
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: price_scenarios.py inputs.json", file=sys.stderr)
        return 2
    try:
        with open(argv[0], encoding="utf-8") as fh:
            sys.stdout.write(render(json.load(fh)))
    except (OSError, json.JSONDecodeError, InputError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
