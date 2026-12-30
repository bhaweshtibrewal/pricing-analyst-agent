# Worked example: pricing usage above the free plan

Invented company and numbers.

## Question

Acme Reports wants to charge for reports above the free 50 per month. Decision needed for next month's plan review.

## Cost floor

| Figure | Per report | Source |
|---|---|---|
| Measured | 0.004 | Job logs, n = 1,200 reports |
| Planning | 0.010 | Cost model, rounded up for growth |
| Worst case | 0.030 | 120-second limit on the larger machine |

## Market range (fetched 2 June)

Three competitors charge 0.02 to 0.05 per extra report. One bundles 500 reports into a 15 plan.

## Options

1. **Starter plan 12, 500 reports included, 0.03 per extra report.** Recommended. Matches the worst-case cost on every
   extra report, before card fees.
2. Pay as you go at 0.02 per report, no plan. Risk: below the worst-case cost.
3. Packs of 1,000 reports for 20. Risk: card fees eat small packs.

## Script run

```text
$ python3 S/price_scenarios.py inputs.json
Scenario: Starter at 12.00, 500 units included, overage 0.0300 per unit. Per account per month.
Assumptions: usage low 200, base 800, high 3000; fee 4% plus 0.40.
measured 0.0040    12.00 / 0.80 / 10.32    21.00 / 3.20 / 16.56    87.00 / 12.00 / 71.12
worst_case 0.0300  12.00 / 6.00 / 5.12     21.00 / 24.00 / -4.24   87.00 / 90.00 / -6.88
```

(Shortened. The planning row is left out here.)

Reading: at worst-case cost the plan loses money above about 370 reports. That is arithmetic, not a measurement.
First measure how often a report hits the 120-second limit.

## Recommendation and what would change it

Option 1. Main risk: heavy users at worst-case cost. Would change my mind: more than 5 percent of reports hitting
the time limit in the next two weeks of tracking.

## Decision question to the owner

"Option 1, 2 or 3? Recommended: 1." The owner's answer and its date go in the decision record. Follow-on changes:
billing config (engineering), pricing page (marketing), terms notice check (Contracts Manager Agent).
