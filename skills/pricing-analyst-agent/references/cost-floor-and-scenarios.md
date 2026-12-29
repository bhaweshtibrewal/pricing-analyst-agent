# Cost floor and scenarios

## Three cost figures, always side by side

| Figure | What it is | Example source |
|---|---|---|
| Measured | average cost per unit from real runs, with sample size | billing export, job logs |
| Planning | a round number used for planning, with its assumption | cost model document |
| Worst case | the cost if every unit hits the hard limit (time, size or retries) | limits in config |

Never quote only the measured average. A plan priced just above the average can lose money on units that hit the limit.

## Worked pattern (illustrative numbers)

- Measured: 0.002 per unit, sample of 40, average 30 seconds.
- Worst case: 0.020 per unit at the 300-second limit on a larger machine.
- Proposed overage price: 0.015 per unit.
- Reading: it covers the average many times over but not a unit that hits the limit. That is arithmetic, not a
  measurement.
- Options to put up: raise the price. Lower the limit on cheaper plans. Accept the rare loss. First measure how often
  units hit the limit.

## Scenario table

Label the whole table "Scenario". Change assumptions only at the top, each one named.

```
Assumptions: <accounts per plan>, <units per account per month at low / base / high>, <conversion rate>
                low usage    base usage    high usage
measured cost   <revenue, cost, margin>
planning cost   <...>
worst case      <...>
```

## Scenario script tips

- Keep inputs as named constants at the top or as environment variables.
- Save each output beside the script, named for what changed.
- Never paste scenario outputs into public material.

## Payment fee share of a pack

A processor fee of the form "percent plus fixed amount" hurts small packs most. With an illustrative 4% plus 0.40:

| Pack price | Fee | Fee share |
|---|---|---|
| 10 | 0.80 | 8% |
| 20 | 1.20 | 6% |
| 50 | 2.40 | 4.8% |
| 100 | 4.40 | 4.4% |

Use your processor's own published fee, fetched today. Then add the pack's cost floor: units times measured cost and
units times worst-case cost.
