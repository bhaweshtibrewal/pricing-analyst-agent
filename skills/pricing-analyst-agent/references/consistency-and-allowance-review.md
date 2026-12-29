# Plan consistency and allowance review

## Plan table consistency check

1. List every place a plan is defined: billing code, plan config, allowance constants, docs, the pricing page, any
   sales sheet.
2. Search each one for plan names, prices, limits and allowance constants. Use `grep -E` for alternation.
3. Compare value by value.
4. Write one row per mismatch.

| Where | What it says | Where else | What that says | Decided value | Fix owner |
|---|---|---|---|---|---|
| plan config | 3 projects on entry plan | pricing page | 5 projects | owner decided 3 on <date> | web team |

A common mismatch: a price labelled "per project" while the code enforces it "per account". Do not fix it alone. It is
fixed together with the pricing model the owner picks.

## Allowance review after a period of usage tracked but not charged

Many teams run a usage meter with usage tracked but not charged first: it counts and shows usage but blocks nothing.

1. **Check the precondition.** The meter ran with usage tracked but not charged in production for the agreed period. Confirm it. Never
   assume.
2. **Get counts** read-only, by account id only. No content and no names.
   - Usage per account per window and per week.
   - How many accounts reached each limit.
   - For shared or guest allowances, how many reached their share in normal use.
3. **Work out:**
   - median and 90th percentile use per account;
   - the share of free accounts that would have been blocked;
   - what fraction of guests ran into their share limit;
   - cost per account per week at the measured unit cost.
4. **Apply rules the owner already set,** for example "if normal users hit the guest share, raise it".
5. **Propose each change** as a choice with the data. Switching from tracked-but-not-charged to enforcing waits for the owner's yes,
   together with the customer-facing words that explain the limit.

## Review row

| Number | Today | Count-only data (dates) | Rule the owner set | Proposal |
|---|---|---|---|---|
| Free weekly allowance | <value> | <share reaching it> | <rule> | keep / change to <value> |

## Charge only for Live

Run this in every pricing page review and before any plan change ships.

1. Open the capability status file (its path is `capability_status_file` in `.crew/pricing-analyst-agent.md`). Each
   capability is Live or Rolling out there and nowhere else.
2. List every line a plan charges for: the plan itself, add-ons, overage and packs.
3. Map each line to the capabilities it depends on. A line that depends on a Rolling-out capability fails.
4. A Rolling-out capability may appear on the pricing page with its tag, as long as no price, allowance or limit is
   tied to it.
5. No status file: say so. Treat every capability as Rolling out until someone shows evidence it is live. Ask the
   owner to start one.

Review row: `line | capability | status | billed? | pass or fail | fix`.
