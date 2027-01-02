# Changelog

All notable changes to Pricing analyst are listed here. Versions follow semantic versioning.

## v0.7.3

- `price_check.py` reads "1.5 hours each" as 90 minutes. Before, it was 1.5 minutes. The same holds for hours in German, French, Spanish, Italian and Dutch, such as "2 Stunden". Days are refused with one sentence.
- `price_check.py` refuses a number for another time, such as a fixed cost of "1200 a year" or sales of "15 per week". Before, it counted as a month.
- `price_check.py` refuses "30 cents" and "20p" and says how to write it. Before, a fee of 30 cents was read as 30.00.
- `price_scenarios.py` shows a cost under 0.0001 and part of a unit as they are. Before, the table said 0.0000 and 0. The sums were right.

## v0.7.2

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.7.1

- The page has a new title: "Pricing Analyst: set prices you can defend and afford". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.

## v0.7.0

- Changed: goods, hours and services come first. The agent runs `price_check.py` before it names a price. Before, it often did the sum by itself.
- Changed: when your price or plan holds, the first line says yes, with one number to watch and no list of warnings.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.6.0

- New in `price_check.py`: `keep: 15%` for the whole business or per product. It shows how much of each price is left after every cost
  and your hours. It also gives the lowest price that leaves that share.
- New in `price_check.py`: one price for several products, `--price "all=29"` or `--price "Mug; Bowl=29"`. It says from which price
  that pays your wage on each, on all together and from which it reaches the goal.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.5.0

- New: `scripts/price_check.py` for people who sell goods and hours: cakes, candles, repairs, workshops, a small shop. It reads a CSV or a short "name: value" file and prints what is left of each price after tax, fee, material and other cost, what that pays per hour, the lowest price that pays the wage and the price that reaches the goal of a month.
- New: it tries a change before you make it: one new price, a percent on all, a discount, a reseller's margin, customers who leave. Old and new stand side by side, with the sales you may lose or need until the change pays.
- What is not given is named and never guessed. A number that can be read two ways, such as 7.300, stops the run with one sentence.
- New: two example files in `examples/` and a run in the README.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.4.1

- Fixed: a pack price that was not a number ("10" in quotes) was left out of the fee table without a word. It stops the run now with the name of the pack.
- Fixed: `"packs": null` crashed the script. It means no packs.
- Fixed: a fee percent of 0.04 (meant as 4%) gave margins that were too high with no warning. It is still read as 0.04%, and a warning now says to write 4 for 4%.
- Fixed: a key the script does not know, such as `pack`, was ignored. It is named in a warning now.
- Fixed: a file that starts with a byte order mark was refused.
- `SKILL.md` and the README now say what the script does not see.

## v0.4.0

- The worked example is corrected: what it says now follows from its own numbers and sources.
- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The skill description uses more of the words people say for this job, so an agent finds it for an everyday request.
- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- `examples/`: the input files of the runs in the README, so you can repeat them.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `pricing-analyst-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
