"""price_check.py. Every sum is checked a second way: a sale walked through cent by cent, a price found by counting upwards."""
import contextlib
import importlib.util
import io
import pathlib
import random
import re
import subprocess
import sys
import tempfile
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction as F

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "skills" / "pricing-analyst-agent" / "scripts" / "price_check.py"
spec = importlib.util.spec_from_file_location("price_check", P)
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)

SHOP = """wage: 18
fixed cost: 100
tax: 20% inside
channel: market, 15% + 0.40
goal: 600
hours: 40

product: Tall candle
price: 24
material: 6.50
minutes: 20
other: 1
sold: 60

product: Soap
price: 6
material: 2
minutes: 10
other: 0.50
sold: 20
"""


def run(*args, text=SHOP, name="w11.txt", code=0):
    """The program as a person runs it. Returns what it prints."""
    with tempfile.TemporaryDirectory() as tmp:
        f = pathlib.Path(tmp, name)
        f.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = pc.main([str(f), *args])
        assert rc == code, (rc, err.getvalue(), out.getvalue())
        assert "Traceback" not in err.getvalue()
        return err.getvalue() if code else out.getvalue()


def refused(text, *words, args=()):
    said = run(*args, text=text, code=2)
    assert said.count("\n") == 1, said
    for w in words:
        assert w in said, (w, said)


def walk(price, percent, fixed, tax, on_top, cost, less=0):
    """A second way: follow the buyer's money. No formula of the program is used."""
    asked = F(price) * (100 - F(less)) / 100
    buyer_pays = asked + asked * F(tax) / 100 if on_top else asked
    before_tax = asked if on_top else buyer_pays * 100 / (100 + F(tax))
    to_the_state = buyer_pays - before_tax
    to_the_channel = buyer_pays * F(percent) / 100 + F(fixed)
    return buyer_pays - to_the_state - to_the_channel - F(cost)


def cents(x):
    return str((Decimal(x.numerator) / Decimal(x.denominator)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def row_of(out, name):
    return next(l for l in out.splitlines() if l.startswith(name))


def test_left_and_pay_per_hour():
    # 24.00: tax 4.00, fee 3.60 + 0.40, material 6.50, other 1.00 -> 8.50 in 20 minutes = 25.50 an hour
    out = run()
    assert re.search(r"24\.00 +8\.50 +25\.50", row_of(out, "Tall candle")), out
    # 6.00: tax 1.00, fee 1.30, 2.50 -> 1.20 in 10 minutes = 7.20 an hour
    line = row_of(out, "Soap")
    assert re.search(r"6\.00 +1\.20 +7\.20", line) and "UNDER YOUR WAGE" in line, out


def test_loss_is_said():
    out = run(text=SHOP.replace("material: 2\n", "material: 4\n"))
    assert "LOSS" in row_of(out, "Soap") and "-0.80" in row_of(out, "Soap")
    assert "LOSS" not in row_of(out, "Tall candle")


def test_zero_left_is_no_loss_and_the_wage_itself_is_enough():
    out = run(text="wage: 0\ntax: 0\nfee: 0\nfixed: 0\nproduct: A\nprice: 5\nmaterial: 5\nother: 0\nminutes: 6\nsold: 1\n")
    assert "LOSS" not in row_of(out, "A") and "UNDER" not in row_of(out, "A")
    out = run(text="wage: 20\ntax: 0\nfee: 0\nfixed: 0\nproduct: A\nprice: 15\nmaterial: 5\nother: 0\nminutes: 30\nsold: 1\n")
    assert "UNDER" not in row_of(out, "A")


def test_month_against_goal_and_hours():
    # 60 x 8.50 + 20 x 1.20 = 534.00, less 100 = 434.00, goal 600: 166.00 short. 60 x 20 + 20 x 10 minutes = 23.3 hours
    out = run()
    for w in ("534.00", "434.00", "166.00 short", "23.3", "you have 40"):
        assert w in out, (w, out)
    # with each hour paid at 18: 434 - 23.333 x 18 = 14.00
    assert "14.00" in out


def test_money_walk_and_counted_lowest_price_agree_on_300_random_shops():
    rnd = random.Random(11)
    for _ in range(300):
        tax, on_top, percent = rnd.choice([0, 6, 19, 25]), rnd.random() < 0.5, rnd.choice([0, 3, 15, 30])
        fixed, less = F(rnd.randint(0, 400), 100), rnd.choice([0, 0, 40])
        price, material, other = F(rnd.randint(100, 9000), 100), F(rnd.randint(0, 2000), 100), F(rnd.randint(0, 300), 100)
        minutes, wage = rnd.randint(1, 90), rnd.randint(5, 40)
        text = (f"wage: {wage}\ntax: {tax}% {'on top' if on_top else 'inside'}\nchannel: x, {percent}% + {float(fixed):.2f}"
                + (f", less {less}%" if less else "") + f"\nproduct: A\nprice: {float(price):.2f}\nmaterial: {float(material):.2f}\n"
                f"other: {float(other):.2f}\nminutes: {minutes}\nsold: 3\nfixed: 0\n")
        shop = pc.parse([("t", text)])
        r = shop.rows[0]
        assert pc.left(shop, r) == walk(price, percent, fixed, tax, on_top, material + other, less), text
        low = pc.lowest(shop, r)
        pays = lambda p: walk(p, percent, fixed, tax, on_top, material + other, less) >= F(wage) * minutes / 60
        assert (low * 100).denominator == 1 and pays(low) and not pays(low - F(1, 100)), (text, float(low))


def test_goal_percentage_found_by_counting_upwards():
    shop = pc.parse([("t", SHOP)])
    k = pc.goal_factor(shop)
    def month(step):  # all prices + step tenths of a percent
        up = lambda p: F(p) * (1000 + step) / 1000
        return 60 * walk(up(24), 15, "0.4", 20, False, "7.5") + 20 * walk(up(6), 15, "0.4", 20, False, "2.5") - 100
    step = next(s for s in range(0, 5000) if month(s) >= 600)
    assert F(step - 1, 1000) < k - 1 <= F(step, 1000)
    assert f"+{step / 10:.1f}%" in run()


def test_goal_after_the_wage():
    out = run(text=SHOP.replace("goal: 600", "goal after wage: 14"))
    assert "reached" in out, out
    out = run(text=SHOP.replace("goal: 600", "goal after wage: 15"))
    assert "1.00 short" in out, out


def test_goal_for_the_one_product_that_has_no_price():
    text = "wage: 20\nfixed: 50\ntax: 0\nfee: 10%\ngoal: 200\nproduct: Repair\nprice:\nmaterial: 5\nother: 0\nminutes: 30\nsold: 10\n"
    # 10 x (0.9 p - 5) - 50 = 200 -> p = 33.34 rounded up. The wage alone: (5 + 10) / 0.9 = 16.67
    out = run(text=text)
    line = row_of(out, "Repair")
    assert "16.67" in line and "33.34" in line and "price" in out.split("Not given")[1], out
    assert walk("33.34", 10, 0, 0, False, 5) * 10 - 50 >= 200 > walk("33.33", 10, 0, 0, False, 5) * 10 - 50


def test_fee_is_taken_on_the_price_with_tax():
    text = "tax: 25% on top\nwage: 0\nfixed: 0\nchannel: m, 10%\nproduct: A\nprice: 100\nmaterial: 0\nother: 0\nminutes: 60\nsold: 1\n"
    assert re.search(r"100\.00 +87\.50", row_of(run(text=text), "A"))
    assert re.search(r"100\.00 +70\.00", row_of(run(text=text.replace("on top", "inside")), "A"))


def test_tax_word_missing_is_read_as_inside_and_said():
    assert "tax 25% inside the price" in run(text=SHOP.replace("20% inside", "25%"))


def test_rounding():
    text = "tax: 0\nwage: 0\nfixed: 0\nfee: 0\nproduct: A\nprice: 1.005\n"
    refused(text, "1.005", "two ways")
    text = "tax: 0\nwage: 1\nfixed: 0\nfee: 5%\nproduct: A\nprice: 0.10\nmaterial: 0\nother: 0\nminutes: 60\nsold: 1\n"
    assert re.search(r"0\.10 +0\.10", row_of(run(text=text), "A"))          # 0.095 goes up
    assert "24.75" in row_of(run("--all", "+10", text=SHOP.replace("price: 24", "price: 22.50")), "Tall candle")
    assert "-0.00" not in run(text=text.replace("0.10", "0.001").replace("wage: 1", "wage: 0").replace("fee: 5%", "fee: 0% + 0.002"))


def test_zero_sales():
    out = run(text=re.sub(r"sold: \d+", "sold: 0", SHOP))
    assert "-100.00" in out and "700.00 short" in out
    assert "no price reaches the goal with no sales" in out, out
    assert "nothing is sold" in run("--all", "+10", text=re.sub(r"sold: \d+", "sold: 0", SHOP))


def test_what_is_missing_is_named_and_never_guessed():
    out = run(text=SHOP.replace("material: 6.50", "material:").replace("other: 0.50", "other: ?"))
    after = out.split("Not given")[1]
    assert "material" in after and "Tall candle" in after and "other cost" in after and "Soap" in after
    assert "<=15.00" in row_of(out, "Tall candle") and "<=1.70" in row_of(out, "Soap"), out
    assert "at most" in out
    out = run(text=SHOP.replace("sold: 20\n", ""))
    assert "sold per month" in out.split("Not given")[1] and "without Soap" in out and "short" not in out, out
    out = run(text=SHOP.replace("wage: 18\n", "").replace("fixed cost: 100\n", ""))
    after = out.split("Not given")[1]
    assert "hourly wage" in after and "fixed cost" in after and "UNDER YOUR WAGE" not in out
    out = run(text="product: A\nprice: 5\n")
    after = out.split("Not given")[1]
    for w in ("material", "minutes", "other cost", "sold per month", "hourly wage", "fixed cost", "tax", "fee", "goal", "hours"):
        assert w in after, (w, out)


def test_a_loss_is_a_loss_even_with_a_cost_missing():
    assert "LOSS" in row_of(run(text=SHOP.replace("material: 2\n", "material: 9\n").replace("other: 0.50", "other:")), "Soap")


def test_price_all_discount_shop_lose():
    line = row_of(run("--price", "tall CANDLE=30"), "Tall candle")
    assert "24.00 > 30.00" in line and f"8.50 > {cents(walk(30, 15, '0.4', 20, False, '7.5'))}" in line, line
    line = row_of(run("--all", "+10"), "Tall candle")
    assert "24.00 > 26.40" in line and f"> {cents(walk('26.4', 15, '0.4', 20, False, '7.5'))}" in line
    assert "24.00 > 21.60" in row_of(run("--all", "-10"), "Tall candle")
    line = row_of(run("--discount", "30"), "Tall candle")
    assert "24.00 > 16.80" in line and f"> {cents(walk('16.8', 15, '0.4', 20, False, '7.5'))}" in line
    # a shop keeps 45% of the price without tax and there is no market fee: 20.00 x 0.55 = 11.00, less 7.50 = 3.50
    out = run("--shop", "45")
    assert "8.50 > 3.50" in row_of(out, "Tall candle") and "LOSS" in row_of(run("--shop", "65"), "Tall candle")
    out = run("--lose", "10")
    assert "480.60" in out, out  # 0.9 x 534


def test_sales_that_may_be_lost():
    out = run("--all", "+10")
    old = 60 * walk(24, 15, "0.4", 20, False, "7.5") + 20 * walk(6, 15, "0.4", 20, False, "2.5")
    new = 60 * walk("26.4", 15, "0.4", 20, False, "7.5") + 20 * walk("6.6", 15, "0.4", 20, False, "2.5")
    lost = next(n for n in range(1, 1001) if new * (1000 - n) / 1000 < old) - 1  # counted in tenths of a percent
    assert f"{lost / 10:.1f} of every 100 sales" in out, (lost, out)
    out = run("--discount", "10")
    new = 60 * walk("21.6", 15, "0.4", 20, False, "7.5") + 20 * walk("5.4", 15, "0.4", 20, False, "2.5")
    need = next(n for n in range(1, 100000) if new * (1000 + n) / 1000 >= old)
    assert f"{need / 10:.1f}% more sales" in out, (need, out)
    assert "No number of sales" in run("--discount", "60")


def test_channels_by_column_and_per_order():
    text = ("wage,18\nfixed cost,0\ntax,0\nchannel,market,10% + 4.00 per order of 2\nchannel,own shop,0\n"
            "product,price,material,minutes,other,sold market,sold own shop\nMug,20,5,30,1,10,5\n")
    out = run(text=text, name="w11.csv")
    lines = [l for l in out.splitlines() if l.startswith("Mug")]
    assert len(lines) == 2 and "10.00" in lines[0] and "14.00" in lines[1], out  # 20 - 2 - 2 - 6 and 20 - 6
    assert "170.00" in out
    refused(text.replace("sold own shop", "sold fair"), "fair", "channel")
    refused(text.replace("sold market,sold own shop", "sold,colour"), "2 channels")
    out = run(text=text.replace("sold market,sold own shop", "channel,sold").replace(",10,5\n", ",own shop,5\n"), name="w11.csv")
    assert "14.00" in row_of(out, "Mug") and "70.00" in out


def test_semicolon_decimal_comma_and_two_files():
    with tempfile.TemporaryDirectory() as tmp:
        a, b = pathlib.Path(tmp, "a.csv"), pathlib.Path(tmp, "b.txt")
        a.write_bytes("﻿Product;Price;Material;Minutes;Other;Sold\n\"Käse; groß\";1.024,50;6,50;20 min;1;60\n;;;;;\nTotal;99;;;;\n".encode("utf-8"))
        b.write_text("wage: € 18,00\nfixed: 0\ntax: none\nfee: 1,5% + 0,30\n", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert pc.main([str(a), str(b)]) == 0
        want = cents(walk("1024.5", "1.5", "0.3", 0, False, "7.5"))
        assert f"{float(want):,.2f}" in row_of(out.getvalue(), "Käse"), out.getvalue()
        assert "Total" in out.getvalue().split("Not used")[1]


def test_numbers_that_could_mean_two_things():
    n = pc.number
    assert n("1.234,50", "x") == n("1,234.50", "x") == n("1 234.50", "x") == F("1234.5")
    assert n("1" + chr(0xA0) + "234", "x") == n("1" + chr(0x202F) + "234", "x") == 1234
    assert n("R$ 12,75", "x") == F("12.75") and n("0.045", "x") == F("0.045") and n("1,234,567", "x") == 1234567
    assert n("?", "x") is None and n("", "x") is None and n("unknown", "x") is None
    for bad in ("7.300", "1,350", "-5", "ten", "5k", "1 35", "nan", "inf", "1e5", "30%", "3-4", "1.2.3,4,5"):
        try:
            n(bad, "price")
        except pc.InputError as e:
            assert "price" in str(e), e
        else:
            raise AssertionError(bad)
    assert pc.minutes_of("1.5 h", "m") == 90 and pc.minutes_of("20 min", "m") == 20 and pc.minutes_of("2 hours", "m") == 120


def test_it_fails_with_one_sentence():
    refused("", "no product")
    refused("hello\n", "no product")
    refused("product,price\nFox, 60 pieces,590\n", "line 2", "quotes")
    refused("product,price\n\"Fox,590\n", "line 2")
    refused("product,price\n,590\n", "line 2", "name")
    refused(SHOP + "wage: 20\n", "wage", "twice")
    refused(SHOP + "price: 20\n", "price", "twice")
    refused(SHOP.replace("Soap", "Tall candle"), "Tall candle", "twice")
    refused(SHOP.replace("20% inside", "100%"), "tax")
    refused(SHOP.replace("15%", "120%"), "market")
    refused(SHOP, "Lamp", "Tall candle", args=("--price", "Lamp=3"))
    refused(SHOP, "--price", args=("--price", "Lamp"))
    refused(SHOP, "--discount", args=("--discount", "100"))
    refused(SHOP, "--shop", args=("--shop", "-5"))
    refused(SHOP, "--all", args=("--all", "ten"))
    refused(b"PK\x03\x04 a spreadsheet", "CSV")
    said = io.StringIO()
    with contextlib.redirect_stderr(said):
        assert pc.main(["/no/such/w11.csv"]) == 2 and pc.main([str(ROOT)]) == 2 and pc.main([]) == 2
    assert "Traceback" not in said.getvalue()


def test_a_fee_and_tax_that_eat_the_whole_price():
    out = run(text=SHOP.replace("15%", "90%"))
    assert "none" in row_of(out, "Tall candle") and "no price reaches the goal" in out, out


def test_a_share_written_as_a_fraction_is_questioned():
    assert "Write 20 for 20%" in run(text=SHOP.replace("20% inside", "0.2"))
    assert "Write 15% for fifteen percent" in run(text=SHOP.replace("15% + 0.40", "0.15"))


def test_never_more_than_40_lines():
    many = "product,price,material,minutes,other,sold a,sold b,colour\n" + "".join(
        f"Thing number {i} with a rather long name,{5 + i},{4 if i % 3 else ''},{'' if i % 7 == 0 else 9},,{i if i % 5 else ''},3,red\n" for i in range(60))
    head = "tax: 0.2\nchannel: a, 15%\nchannel: b, 0.15\ngoal: 5000\nhours: 20\nwage: 15\n"
    for text in (SHOP, many, head + many, head + "fixed: 4\nkeep: 20%\n" + many):
        for args in ((), ("--all", "+10", "--lose", "5"), ("--shop", "45"), ("--price", "all=12", "--all", "+10"), ("--discount", "90")):
            if "channel" not in text and "sold a" in text:
                text = "channel: a\nchannel: b\n" + text
            out = run(*args, text=text)
            assert len(out.splitlines()) <= 40, (len(out.splitlines()), out)
            assert max(map(len, out.splitlines())) <= 160, out
    assert "more rows" in out and "LOSS" in out
    assert "Thing number 59" in run("--full", text=head + many)


def test_formulas_stand_there_once_with_numbers_to_check():
    out = run()
    assert out.count("Left = ") == 1 and out.count("Lowest price = ") == 1
    assert "24.00 / 1.2 = 20.00" in out and "cannot know" in out and "what others charge" in out


def test_it_reads_only_and_uses_no_network():
    src = P.read_text(encoding="utf-8")
    assert not re.search(r"import (socket|urllib|http|subprocess)|write_text|\"w\"", src)


def test_examples_and_the_run_in_the_readme():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    shown = re.findall(r"```console\n\$ python3 \S*price_check\.py ([^\n]+)\n(.*?)```", readme, re.S)
    assert shown, "no run of price_check.py in the README"
    for args, want in shown:
        r = subprocess.run([sys.executable, "-I", "-B", str(P), *__import__("shlex").split(args)], cwd=ROOT / "examples", capture_output=True, text=True)
        assert r.returncode == 0 and r.stdout.strip() == want.strip(), r.stdout + r.stderr
    for f in ("price-check.csv", "price-check.txt"):
        r = subprocess.run([sys.executable, "-I", "-B", str(P), str(ROOT / "examples" / f)], capture_output=True, text=True)
        assert r.returncode == 0 and "Not given" in r.stdout or "Nothing is missing" in r.stdout, r.stdout + r.stderr


def test_free_hours_bought_in_goods_and_one_piece():
    text = "wage: 0\ntax: 0\nfixed: 10\nfee: 10%\ngoal: 5\nproduct: Lamp\nprice: 50\nmaterial: 30\nother: 1\nminutes: 0\nsold: 1\n"
    out = run(text=text)
    assert re.search(r"50\.00 +14\.00 +- +34\.45", row_of(out, "Lamp")) and "1 piece" in out and "1 pieces" not in out, out
    out = run(text=text.replace("sold: 1", "sold: 7.123456"))
    assert "7.1 pieces" in out and "7.12" not in out


def test_the_words_on_what_a_change_can_bear():
    v = lambda a, b, count=0: pc.verdict(F(a), F(b), count, F(10))
    assert "20.0 of every 100 sales (20 of 100 a month)" in v(80, 100, 100)
    assert "a month" not in v(80, 100, 1)            # not "0 of 1"
    assert "25.0% more sales" in v(100, 80, 100) and "100 -> 125" in v(100, 80, 100)
    assert "more than ten times" in v(100, 9, 100)
    assert "No number of sales" in v(100, 0) and "No number of sales" in v(-1, -2)
    assert "do not cover it" in v(-1, 5) and "the same" in v(5, 5)


def test_long_names_stay_apart():
    out = run(text=SHOP.replace("Tall candle", "Mug with a wooden handle, large").replace("Soap", "Mug with a wooden handle, small"))
    assert "handle, large" in out and "handle, small" in out


def test_a_price_tried_on_a_product_without_one():
    out = run("--price", "Repair=40", text="wage: 20\nfixed: 50\ntax: 0\nfee: 10%\ngoal: 200\nproduct: Repair\nmaterial: 5\nother: 0\nminutes: 30\nsold: 10\n")
    assert "? > 40.00" in out and "After the change" in out and "260.00" in out and "goal reached" in out, out  # 10 x 31 - 50


def test_keep_a_percent_of_the_price_after_everything():
    out = run(text=SHOP.replace("wage: 18\n", "wage: 18\nkeep: 10%\n"))
    # Tall candle: 8.50 left, 6.00 of it is the wage for 20 minutes: 2.50 of 24.00 = 10.4%
    line = row_of(out, "Tall candle")
    assert "10.4%" in line and "UNDER" not in line, out
    # Soap: 1.20 - 3.00 = -1.80 of 6.00 = -30.0%
    assert "-30.0%" in row_of(out, "Soap"), out
    out = run(text=SHOP.replace("wage: 18\n", "wage: 18\nkeep: 11%\n"))
    assert "KEEPS LESS" in row_of(out, "Tall candle") and "UNDER YOUR WAGE" in row_of(out, "Soap"), out
    assert "Keep price = " in out and out.count("Keep price = ") == 1
    assert "keep price" not in run() and "Keep price" not in run()


def test_keep_price_counted_cent_by_cent_on_200_random_shops():
    rnd = random.Random(21)
    for _ in range(200):
        tax, on_top, percent = rnd.choice([0, 6, 20]), rnd.random() < 0.5, rnd.choice([0, 3, 15])
        fixed, less, keep = F(rnd.randint(0, 300), 100), rnd.choice([0, 0, 40]), rnd.choice([5, 15, 30])
        cost, minutes, wage = F(rnd.randint(50, 900), 100), rnd.randint(0, 60), rnd.randint(5, 40)
        text = (f"wage: {wage}\ntax: {tax}% {'on top' if on_top else 'inside'}\nkeep: 1%\nfixed: 0\nchannel: x, {percent}% + {float(fixed):.2f}"
                + (f", less {less}%" if less else "") + f"\nproduct: A\nkeep: {keep}%\nprice: 9\nmaterial: {float(cost):.2f}\nother: 0\nminutes: {minutes}\nsold: 3\n")
        shop = pc.parse([("t", text)])
        r = shop.rows[0]
        kept = lambda p: walk(p, percent, fixed, tax, on_top, cost, less) - F(wage) * minutes / 60 - F(p) * (100 - less) / 100 * keep / 100
        p = F(1, 100)
        while kept(p) < 0:   # the first price in steps of 1.00, then back in cents
            p += 1
        while p > F(1, 100) and kept(p - F(1, 100)) >= 0:
            p -= F(1, 100)
        assert pc.keep_price(shop, r) == p, (text, float(p), pc.keep_price(shop, r))


def test_keep_per_product_and_in_a_table():
    text = "wage,0\ntax,0\nfixed,0\nfee,0\nproduct,price,material,minutes,other,sold,keep\nA,10,6,0,0,1,30%\nB,10,6,0,0,1,50\nC,10,6,0,0,1,\n"
    out = run(text=text, name="w12.csv")
    assert re.search(r"40\.0% +8\.58", row_of(out, "A")) and "KEEPS" not in row_of(out, "A"), out   # 6 / 0.7
    assert "12.00" in row_of(out, "B") and "KEEPS LESS" in row_of(out, "B") and "KEEPS" not in row_of(out, "C"), out
    # a price tried on: 12.00 keeps exactly 50%
    line = row_of(run("--price", "B=12", text=text, name="w12.csv"), "B")
    assert "40.0% > 50.0%" in line and "KEEPS LESS > ok" in line, line


def test_keep_that_no_price_can_reach_and_keep_with_a_cost_missing():
    out = run(text=SHOP.replace("wage: 18\n", "wage: 18\nkeep: 80%\n"))
    assert re.search(r"10\.4% +none +27\.74 +KEEPS LESS", row_of(out, "Tall candle")), out   # 68.3% stays, so 80% cannot
    out = run(text="tax: 0\nfee: 0\nfixed: 0\nkeep: 20%\nproduct: A\nprice: 10\nmaterial: 4\nother: 0\nminutes: 30\nsold: 1\n")
    assert "<=60.0%" in row_of(out, "A") and ">=5.00" in row_of(out, "A"), out    # the wage is not given
    refused(SHOP + "keep: 100%\n", "keep")
    assert "Write 15% for fifteen percent" in run(text=SHOP.replace("wage: 18\n", "wage: 18\nkeep: 0.15\n"))


def test_one_price_for_all_and_for_some():
    text = "wage: 18\ntax: 0\nfee: 10%\nfixed: 100\ngoal: 200\n" + "".join(
        f"product: {n}\nprice: {p}\nmaterial: {m}\nother: 0\nminutes: {t}\nsold: {s}\n" for n, p, m, t, s in (("Small", 10, 2, 10, 30), ("Large", 30, 12, 20, 10), ("Card", 3, 1, 0, 50)))
    out = run("--price", "all=14", text=text)
    for n, p in (("Small", 10), ("Large", 30), ("Card", 3)):
        assert f"{p}.00 > 14.00" in row_of(out, n), out
    out = run("--price", "small; LARGE = 14", text=text)
    assert "> 14.00" in row_of(out, "Small") and "> 14.00" in row_of(out, "Large") and ">" not in row_of(out, "Card"), out
    said = " ".join(out[out.index("One price for 2 products"):].split("Does it pay")[0].split())
    left = lambda p, m: walk(p, 10, 0, 0, False, m)
    cent = lambda good: next(F(c, 100) for c in range(1, 100000) if good(F(c, 100)))
    each = cent(lambda p: left(p, 2) >= 3 and left(p, 12) >= 6)
    mean = cent(lambda p: 30 * (left(p, 2) - 3) + 10 * (left(p, 12) - 6) >= 0)
    goal = cent(lambda p: 30 * left(p, 2) + 10 * left(p, 12) + 50 * left(3, 1) - 100 >= 200)
    assert f"from {cents(each)} on each" in said and f"from {cents(mean)} on all together" in said and f"from {cents(goal)}" in said and "Large" in said, (said, each, mean, goal)
    refused(text, "Lamp", args=("--price", "Small; Lamp=3"))


def test_one_price_says_only_what_the_numbers_give():
    text = "tax: 0\nfee: 0\nfixed: 0\n" + "".join(f"product: {n}\nprice: 10\nmaterial: 4\nother: 0\nminutes: 6\n" for n in ("A", "B"))
    out = run("--price", "all=9", text=text)
    assert "One price for 2 products" in out and "together" not in out and "goal from" not in out, out
    assert "One price" not in run("--price", "A=9", text=text)
    # a product that is really called "all" keeps its name
    assert " > " not in row_of(run("--price", "all=9", text=text.replace("product: B", "product: All")), "A")
    # a name with ; in it is found before it is cut
    assert "10.00 > 9.00" in row_of(run("--price", "A; big=9", text="product: \"A; big\"\nprice: 10\nmaterial: 1\n".replace("\"", "")), "A; big")


def test_hours_with_more_words_are_hours_and_days_are_refused():
    assert pc.minutes_of("1.5 hours each", "m") == 90 and pc.minutes_of("2 hrs per cake", "m") == 120 and pc.minutes_of("20 min each", "m") == 20
    refused(SHOP.replace("minutes: 20", "minutes: 2 days"), "2 days", "minutes")


def test_a_number_for_another_time_is_refused():
    for old, new in (("fixed cost: 100", "fixed cost: 1200 a year"), ("hours: 40", "hours: 10 a week"), ("goal: 600", "goal: 7200 yearly"), ("sold: 60", "sold: 15 per week"), ("sold: 60", "sold: 15 per wk"), ("fixed cost: 100", "fixed cost: 1200 p.a.")):
        refused(SHOP.replace(old, new), new.split(": ")[1], "one month")
    refused(SHOP.replace("wage: 18", "wage: 3000 a month"), "3000 a month", "one hour")
    assert run(text=SHOP.replace("hours: 40", "hours: 40 a month").replace("wage: 18", "wage: 18 an hour").replace("sold: 60", "sold: 60 p.m.")) == run()


def test_cents_are_not_read_as_whole_money():
    for cents_ in ("30 cents", "30c", "30p", "30 ¢"):
        refused(SHOP.replace("15% + 0.40", "2.9% + " + cents_), "0.30")
    refused(SHOP.replace("other: 1\n", "other: 50 cents\n"), "0.50")


def test_hours_in_other_languages_are_hours():
    import importlib.util
    import pathlib
    f = next(pathlib.Path(__file__).resolve().parents[1].glob("skills/*/scripts/price_check.py"))
    spec = importlib.util.spec_from_file_location("price_check_hours", f)
    pc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pc)
    for text, want in (("2 Stunden", 120), ("1,5 Std.", 90), ("2 heures", 120), ("3 horas", 180), ("2 uur", 120), ("2 ore", 120), ("45 Minuten", 45)):
        assert pc.minutes_of(text, "x") == want, text
