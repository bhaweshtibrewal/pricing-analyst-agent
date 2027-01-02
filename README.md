<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.png">
  <img src="assets/header-light.png" alt="Pricing Analyst Agent: See which plan loses money for your heaviest users before you publish its price. A free, open-source AI agent by Bhawesh Tibrewal." width="100%">
</picture>

# Pricing Analyst: set prices you can defend and afford

AI pricing strategy agent: an AI agent skill for any AI assistant or agent.

<h3>See which plan loses money for your heaviest users before you publish its price.</h3>

<a href="LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-licence-dark.svg"><img src="assets/badge-licence-light.svg" alt="Licence: APACHE-2.0" height="30"></picture></a> <a href="CHANGELOG.md"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-version-dark.svg"><img src="assets/badge-version-light.svg" alt="Version: 0.7.2" height="30"></picture></a> <a href="https://www.npmjs.com/package/bhaweshtibrewal-crew"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-mcp-dark.svg"><img src="assets/badge-mcp-light.svg" alt="Mcp: ON NPM" height="30"></picture></a> <a href="https://bhaweshtibrewal.com/ai-agents/pricing-analyst-agent/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-site-dark.svg"><img src="assets/badge-site-light.svg" alt="Website of the crew" height="30"></picture></a>

<h3><a href="#quick-install">Install</a> &nbsp;·&nbsp; <a href="https://github.com/bhaweshtibrewal/ai-agents">The whole AI crew</a></h3>

<p><picture><source media="(max-width: 600px)" srcset="assets/demo-phone.svg"><img src="assets/demo.svg" alt="A captured run of price_scenarios.py: at worst-case cost the first plan loses money on heavy users, the second does not." width="100%"></picture></p>

</div>

**Pricing Analyst Agent** is a free, open-source AI agent skill. It prepares pricing options with a labelled cost floor, dated market range, arithmetic and scenarios, then recommends one. It never sets a price. It works in any AI assistant or agent that loads the open Agent Skills format, local agents included (see [Use it with](#use-it-with)). An `AGENTS.md` copy covers other coding agents.

## What it does

<h3>Three costs, never one</h3>

<img align="right" src="assets/row-1.svg" alt="Three costs, never one: quoted from the worked example" width="470">

Cost per unit is shown as measured, planned and worst case, each with where it came from.

<br clear="all">

<h3>A scenario is not a forecast</h3>

<img align="right" src="assets/row-2.svg" alt="A scenario is not a forecast: quoted from the worked example" width="470">

Every table is labelled as arithmetic from stated assumptions, so nobody reads it as a promise.

<br clear="all">

<h3>It says what would change its mind</h3>

<img align="right" src="assets/row-3.svg" alt="It says what would change its mind: quoted from the worked example" width="470">

The recommendation comes with the evidence that would reverse it, so you know what to watch.

<br clear="all">

**What it won't do:** finding the unlisted subscriptions you pay (use the [Finance Manager Agent](https://github.com/bhaweshtibrewal/finance-manager-agent)) or naming and positioning (use the [Positioning Strategist Agent](https://github.com/bhaweshtibrewal/positioning-strategist-agent)).

<details>
<summary><b>Everything it does, in full</b></summary>

The agent works like a pricing analyst who prepares decisions for an owner. It:

1. Shows the cost floor per unit as measured, planning and worst case, side by side.
2. Builds a dated market range from competitors' own pricing pages.
3. Lists the value levers each plan sells and traces them to product limits.
4. Writes two or three options with arithmetic, labelled scenarios and risks.
5. Recommends one and says what evidence would change that.
6. Checks that every plan table agrees and reviews usage allowances after a period of usage tracked but not charged.

7. Plans how to learn what buyers will pay and how to change a price safely.
8. Prints the scenario and fee-share tables with a standard-library script.

It never sets or publishes a price and never edits billing code.

A cost floor and scenarios guide, decision templates, a consistency and allowance review guide, a willingness-to-pay
guide, a price change guide and a worked example are in `skills/pricing-analyst-agent/references/`. The scenario
script is in `scripts/`.

The pricing page review also checks that plans charge only for capabilities marked Live in your status file.

</details>

<details>
<summary><b>Repeat the runs on this page</b></summary>

Every terminal on this page is a captured run of the files in this repo. Nothing in it was edited, long lines are only
wrapped. To repeat them:

```bash
git clone https://github.com/bhaweshtibrewal/pricing-analyst-agent
cd pricing-analyst-agent/examples
python3 ../skills/pricing-analyst-agent/scripts/price_scenarios.py inputs.json | tail -3 | tr -s ' ' | cut -d' ' -f1,2,13-17
python3 ../skills/pricing-analyst-agent/scripts/price_scenarios.py inputs-fixed.json | tail -3 | tr -s ' ' | cut -d' ' -f1,2,13-17
```

</details>

## Quick install

```bash
npx skills add bhaweshtibrewal/pricing-analyst-agent
```

It works in any AI assistant or agent that loads the open Agent Skills format. The routes are under [Use it with](#use-it-with). Every install route is under [Install](#install).

## Use it over MCP

Load this agent, or the whole AI crew, into any AI assistant or agent that speaks MCP with the free local MCP server [bhaweshtibrewal-crew](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew).
It runs on your own machine and checks every file against the hub catalogue.

```bash
# this agent only
npx -y bhaweshtibrewal-crew --only pricing-analyst-agent
# the whole crew
npx -y bhaweshtibrewal-crew
```

Add the line as an MCP server in your assistant's settings. Setup lines for each kind of client are in the [MCP server README](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew#readme).

<details>
<summary><b>First run, how it works and the rules it follows</b></summary>

## First run

On first use in a project the skill sets itself up. It reads `.crew/profile.md` (shared by every crew member) and
`.crew/pricing-analyst-agent.md`, or detects what it can from your project and asks at most 5 short questions with suggested
defaults. It finds every place your plan table lives and any capability status file, then asks for the unit of charge and your standing rules. Skip any question, or say "reconfigure" later. No secrets are stored, only environment
variable names.

## How it works

1. The skill is one folder: `skills/pricing-analyst-agent/SKILL.md` plus 6 reference files that load only when a step needs them.
2. The agent loads it when a request matches the skill's description, or when it is asked for by name.
3. It follows the written workflow step by step and asks only for what is missing.
4. The skill is plain Markdown plus two standard-library Python scripts. No background process and no account.

## Rules it follows

From `SKILL.md`, word for word:

- Short, plain sentences.
- Every price you cite has a source you opened. Every estimate carries a label.
- Label every figure: measured, planning, worst case or scenario. Give the sample size for anything measured.
- A scenario is arithmetic from stated assumptions. It is not a forecast. Keep it inside the analysis and the owner's decision document.
- The owner decides every price, plan, limit, allowance and discount. Nothing is shown in public until they say so.
- A pricing analysis never edits billing code, plan config or payment provider settings. List the changes for their owners.

</details>

<details>
<summary><b>When to use it and example prompts</b></summary>

## When to use it

The skill loads when a request looks like one of these:

- "How should we price usage above the free plan?"
- "Is our entry plan priced above what it costs us to serve?"
- "Our plan limits differ between the code, the docs and the pricing page. Find every mismatch."
- "We ran usage metering with usage tracked but not charged for two weeks. Should the allowances change?"
- "What share of a small prepaid pack goes to card fees?"
- "Compare our pricing unit with five competitors."

## Example prompts

```text
We want to charge for usage above the free plan. Our measured cost per job is in finance/costs.md. Give me options with a recommendation.

Check that our plan limits agree across src/billing/plans.ts, docs/pricing.md and the pricing page.

We ran the usage meter with usage tracked but not charged for two weeks. Here are the counts by account id. Should the free allowance change?
We plan to raise the Pro plan price. Draft the migration table and the owner memo with the notice our terms promise.
Run the scenario script on pricing/inputs.json and explain where the plan loses money.
```

</details>

<details>
<summary><b>Use it with any AI assistant or agent</b></summary>

## Use it with

Pricing Analyst Agent is one folder in the open Agent Skills format (`skills/pricing-analyst-agent/SKILL.md`), so any AI assistant or agent that loads that format can use it as a skill. This repo's CI checks the format with the Agent Skills validator.

| Where you work | How to add it |
| --- | --- |
| A coding agent that loads skills | Copy `skills/pricing-analyst-agent/` into `.agents/skills/` in the project or `~/.agents/skills/` for every project, or into the skills folder your agent's docs name |
| An assistant with a plugin marketplace | `/plugin marketplace add bhaweshtibrewal/ai-agents` then `/plugin install pricing-analyst-agent@bhaweshtibrewal` |
| A chat assistant that takes skill uploads | Upload the folder, a `.zip` of it (ready on the [latest release](https://github.com/bhaweshtibrewal/pricing-analyst-agent/releases/latest)) or `SKILL.md` as a skill, with code execution on where it asks |
| A chat assistant without skills | Add `SKILL.md` to a project and ask it to follow the file |
| Any assistant that speaks MCP | Add `npx -y bhaweshtibrewal-crew --only pricing-analyst-agent` as an MCP server |
| A local agent on a local model | Copy the folder into the agent's skills folder, the same way as a coding agent |
| Any other agent | Point it at `AGENTS.md`, or paste `SKILL.md` into its instructions |

One copy into the shared `.agents/skills/` folder serves every agent that reads it:

```bash
git clone https://github.com/bhaweshtibrewal/pricing-analyst-agent
mkdir -p ~/.agents/skills && cp -R pricing-analyst-agent/skills/pricing-analyst-agent ~/.agents/skills/
```

Helper scripts run only where the agent can run code. Some hosted assistants give them no internet access.

</details>

<details>
<summary><b>FAQ</b></summary>

## FAQ

### What is Pricing Analyst Agent?

Pricing Analyst Agent is a free, open-source AI agent skill published as part of Bhawesh Tibrewal's AI Crew. It prepares pricing options with a labelled cost floor, dated market range, arithmetic and scenarios, then recommends one. It never sets a price.

### Does Pricing Analyst Agent work with my AI assistant?

Yes. Pricing Analyst Agent is a skill in the open Agent Skills format, so any AI assistant or agent that loads `SKILL.md` folders can use it: coding agents, chat assistants that take skill uploads and local agents. One that does not load skills can follow `AGENTS.md`. Every route is under [Use it with](#use-it-with).

### Can Pricing Analyst Agent run with a local model?

Yes, through any local agent that loads skills. Copy the folder into `~/.agents/skills/` (or the folder that agent's docs name), then start the agent on a local model.

### How is Pricing Analyst Agent installed?

Run `npx skills add bhaweshtibrewal/pricing-analyst-agent`. The other routes are under [Install](#install): a plugin marketplace, a manual copy or `AGENTS.md`.

### Is Pricing Analyst Agent free?

Yes. It is licensed under Apache-2.0, so it can be used, changed and shared, in commercial work too.

</details>

<details>
<summary><b>Every install route</b></summary>

## Install

### 1. From the crew marketplace (all agents)

```text
/plugin marketplace add bhaweshtibrewal/ai-agents
/plugin install pricing-analyst-agent@bhaweshtibrewal
```

### 2. From this repo alone

```text
/plugin marketplace add bhaweshtibrewal/pricing-analyst-agent
/plugin install pricing-analyst-agent@pricing-analyst-agent
```

### 3. `npx skills add`

```bash
npx skills add bhaweshtibrewal/pricing-analyst-agent
```

### 4. Manual copy

```bash
git clone https://github.com/bhaweshtibrewal/pricing-analyst-agent
cp -R pricing-analyst-agent/skills/pricing-analyst-agent ~/.agents/skills/
```

For one project only, copy into `<project>/.agents/skills/` instead. An agent that reads skills from another folder names it in its docs.

### 5. Any other AI assistant or agent

Copy `skills/pricing-analyst-agent/` into `.agents/skills/` (one project) or `~/.agents/skills/` (all projects). The routes are
under [Use it with](#use-it-with). An agent that does not load skills can follow `AGENTS.md`.

Installer commands change between versions. If one fails, check it against your tool's docs.

</details>

<details>
<summary><b>Repo layout and checks</b></summary>

## Repo layout

```text
skills/pricing-analyst-agent/SKILL.md          the workflow (Agent Skills format)
skills/pricing-analyst-agent/references/       playbooks, templates and checklists
skills/pricing-analyst-agent/scripts/          price_scenarios.py, price_check.py
tests/                            standard-library tests: python3 -I tests/run_all.py
AGENTS.md                         the same workflow for other agents
tools/check_repo.py               lint: leaks, ids, contact details, house style
.claude-plugin/plugin.json        plugin manifest
.claude-plugin/marketplace.json   single-plugin marketplace
.github/workflows/check.yml       CI: lint, skill format check, tests, gitleaks
CHANGELOG.md                      release notes
assets/                           header, demo and social preview images
llms.txt                          a short map of this repo for coding agents
CITATION.cff                      how to cite this repo
.github/repo-meta.json            GitHub description and topics
```

## Checking the repo

```bash
export CHECK_BANNED_WORDS=path/to/banned-words.txt   # your own private list, one word per line, never committed
python3 tools/check_repo.py --generic   # --generic: the video-study checks (post ids, view counts, captions) are off
gitleaks detect --source .
pip install skills-ref && agentskills validate skills/pricing-analyst-agent   # the skills-ref package installs agentskills
```

In CI the word list comes from the `CHECK_BANNED_WORDS` repo secret (the words themselves, one per line) and the
allow list from the `CHECK_ALLOW_PATTERNS` repo secret (one pattern per line).

</details>

<details>
<summary><b>More</b></summary>

## What is left of a price

`price_check.py` is for people who sell goods and hours: cakes, candles, repairs, workshops, a small shop. Give it a table or a
few "name: value" lines. The shop below is invented. `--discount 20` shows the same shop with 20% off everything.

```console
$ python3 ../skills/pricing-analyst-agent/scripts/price_check.py price-check.csv --discount 20
Price check: 4 products, tax 20% inside the price, wage 18 an hour.
market takes 12% + 0.50 per piece; own table takes 1.5% + 0.00 per piece.

product               sold at            price           left       per hour  lowest price
Tall candle           market     24.00 > 19.20   10.32 > 6.90  30.96 > 20.69         17.95
Tall candle           own table  24.00 > 19.20   13.34 > 9.41  40.02 > 28.24         15.04
Tin candle            market       9.50 > 7.60    2.58 > 1.22   12.88 > 6.11         10.94  UNDER YOUR WAGE
Tin candle            own table    9.50 > 7.60    4.07 > 2.52  20.37 > 12.60          8.93  ok > UNDER YOUR WAGE
Candle workshop seat  market     48.00 > 38.40  24.24 > 17.39  41.55 > 29.81         28.74
Candle workshop seat  own table  48.00 > 38.40  29.78 > 21.92  51.05 > 37.58         24.44
Jar repair            market     14.00 > 11.20    7.89 > 5.89  15.77 > 11.78         15.57  UNDER YOUR WAGE
Jar repair            own table  14.00 > 11.20    9.86 > 7.57  19.71 > 15.13         12.96  ok > UNDER YOUR WAGE

A month                                      today           after
Left from all sales                       1,656.67        1,125.12   182 pieces
Left after the fixed cost                 1,516.67          985.12   goal 1,800.00: 283.33 short, then 814.88 short
With each hour paid at 18                   538.67            7.12
Hours of work                                 54.3            54.3   you have 60: it fits
So an hour brings in the end                 27.91           18.13
Goal: at the same sales it takes +10.7% on all prices (or the goal price of each, rounded up).
After the change. Goal: at the same sales it takes +38.4% on all prices (or the goal price of each, rounded up).
Does it pay? In money left: you need 47.3% more sales to have what you have today (182 -> 268 a month, 80.0 hours).
With each hour paid at 18: you need 361.4% more sales to have what you have today (182 -> 840 a month, 250.6 hours).

Left = price without tax - fee - material - other cost. Your hours and the fixed cost are not taken off yet.
By hand, Tall candle: 24.00 / 1.2 = 20.00, fee 12% of 24.00 + 0.50 = 3.38, 20.00 - 3.38 - 5.20 - 1.10 = 10.32. 10.32 / 20 x 60 = 30.96 an hour.
Lowest price = (material + other cost + fixed fee + wage for the minutes) / the share of the price that stays, rounded up.
By hand, Tall candle: (5.20 + 1.10 + 0.50 + 6.00) / 0.7133 = 17.95. It pays your wage and nothing towards the fixed cost.

Nothing is missing in the input.
This is arithmetic from your numbers. It cannot know what buyers will pay, what others charge or whether a number is true.
```

It also takes `--price "Tall candle=26"`, `--all +10`, `--shop 45` (a reseller's margin) and `--lose 10` (customers who leave).

- **Keep a share.** The line `keep: 15%`, or a column `keep`, asks for 15% of the price to be left when every cost and your hours are
  paid. The table then shows what each price keeps today and the price that keeps enough.
- **One price for several.** `--price "Tall candle; Tin candle=15"` or `--price "all=15"` tries one price on them and says from which
  price that pays on each, on all together and for the goal.

## What the scripts do not see

`price_scenarios.py`: It does not see where a number came from or whether it is true, or taxes, refunds and chargebacks.
It assumes one fee per account per month and one currency.

`price_check.py`: It does not know what buyers will pay, what others charge or whether a number is true. It takes one tax rate and one
currency. Cost of a whole batch is divided by the pieces before it goes in.

</details>

## Make this agent better

Did it get something wrong? You can help from your browser. No terminal and no setup.

- **Tell us what went wrong:** [open the form](https://github.com/bhaweshtibrewal/pricing-analyst-agent/issues/new?template=agent-got-it-wrong.yml&agent=Pricing%20Analyst%20Agent). It asks three things: what you asked, what came back and what you expected.
- **Fix the words yourself:** [open this agent's text](https://github.com/bhaweshtibrewal/pricing-analyst-agent/edit/main/skills/pricing-analyst-agent/SKILL.md), change it and press the green button. GitHub makes
  your own copy and the pull request.
- **Suggest an agent we do not have:** [open the form](https://github.com/bhaweshtibrewal/ai-agents/issues/new?template=request-an-agent.yml).

Every report gets an answer or a fix within 15 days. [How it works, in one page](https://github.com/bhaweshtibrewal/ai-agents/blob/main/CONTRIBUTING.md).

## About the maker

Built by **Bhawesh Tibrewal**, an AI entrepreneur helping the world adapt to AI. His ventures:

- **[Xtarvrse](https://xtarvrse.com)**: starts and runs AI companies, one for each problem people face with AI.
- **[Quayutec](https://quayutec.com)**: one room where AI agents, tools and people work together.
- **[Xtarwall](https://xtarwall.com)**: agentic security for everything you ship.

Want help getting more from this skill, or a version tuned to your team? Connect with Bhawesh on
[LinkedIn](https://www.linkedin.com/in/bhaweshtibrewal), [GitHub](https://github.com/bhaweshtibrewal) or
[bhaweshtibrewal.com](https://bhaweshtibrewal.com).

## Licence

Apache License 2.0. See `LICENSE` and `NOTICE`. To cite this repo, use `CITATION.cff`.

Pricing Analyst Agent, Copyright 2026 Bhawesh Tibrewal.

> **See every agent in Bhawesh Tibrewal's AI Crew:** [the crew hub](https://github.com/bhaweshtibrewal/ai-agents) · [the website with every agent](https://bhaweshtibrewal.com/ai-agents/)
