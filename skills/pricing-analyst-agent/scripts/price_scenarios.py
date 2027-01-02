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
A percent is written as 4 for 4%. "packs" may be left out. A wrong number stops the run (exit 2).

It does NOT see: where a number came from or whether it is true, taxes, refunds or chargebacks.
It assumes one fee per account per month and one currency.
"""
import json
import math
import sys

COSTS = ("measured", "planning", "worst_case")
USAGE = ("low", "base", "high")


class InputError(ValueError):
    pass


def read_text(path):
    """The text of a file saved as UTF-8 (with or without a mark, as Excel does) or as UTF-16 with a mark."""
    with open(path, "rb") as fh:
        raw = fh.read()
    return raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")


def _num(d, key, where):
    v = d.get(key) if isinstance(d, dict) else None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v < math.inf:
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
    packs = cfg.get("packs")
    if packs is None:
        packs = []
    if not isinstance(packs, list):
        raise InputError("packs must be a list of prices such as [10, 20]")
    packs = [_num({"price": x}, "price", f"packs[{i}]") for i, x in enumerate(packs)]
    if 0 in packs:
        raise InputError("packs: a price must be above zero")
    return costs, usage, out, fee, packs


def warnings(cfg):
    """Input that can be read but is probably not what was meant."""
    out = []
    percent = cfg["fee"]["percent"]
    if 0 < percent < 0.5:
        out.append(f"fee.percent is {percent:g}, read as {percent:g}%. Write 4 for 4%.")
    unknown = sorted(set(cfg) - {"cost_per_unit", "usage_per_account", "plans", "fee", "packs"})
    if unknown:
        out.append("not used, check the spelling: " + ", ".join(unknown))
    return out


def rate(x):
    """A cost or price of one unit: four decimals, more when four would change it."""
    return f"{x:.4f}" if float(f"{x:.4f}") == x else f"{x:.12f}".rstrip("0")


def count(x):
    """Units: whole, or with the decimals they have."""
    return f"{x:.0f}" if x == int(x) else f"{x:.6f}".rstrip("0")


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
        lines.append(f"Scenario: {plan['name']} at {plan['price']:.2f}, {count(plan['included_units'])} units included, "
                     f"overage {rate(plan['overage_price'])} per unit. Per account per month.")
        lines.append("Assumptions: usage " + ", ".join(f"{u} {count(usage[u])}" for u in USAGE)
                     + f"; fee {fee['percent']:g}% plus {fee['fixed']:.2f}.")
        lines.append(f"{'cost level':<12}" + "".join(f"{u + ' usage (rev / cost / margin)':>36}" for u in USAGE))
        for c, cells in scenario_rows(plan, costs, usage, fee):
            label = f"{c} {rate(costs[c])}"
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
        cfg = json.loads(read_text(argv[0]))
        sys.stdout.write(render(cfg))
        for line in warnings(cfg):
            print(f"warning: {line}", file=sys.stderr)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
