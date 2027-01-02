#!/usr/bin/env python3
"""What is left of a price, for people who sell things and hours: cakes, candles, repairs, workshops, a shop.

    python3 price_check.py goods.csv [business.txt] [what if]

Input: one or more files, a table (CSV) or short lines "name: value". The business once, then each product:

    wage: 18                                 what an hour of work should bring
    fixed cost: 100                          rent, insurance, software, a month
    tax: 20% inside                          or "20% on top", or 0 when you charge none
    channel: market, 15% + 0.40              what it takes: percent of what the buyer pays, plus a fixed sum
    channel: online, 2% + 4 per order of 3   a sum per order is shared by the pieces in it
    channel: shops, 0, less 40%              a shop that buys at your price less 40%
    goal: 600                                left in a month after the fixed cost, your own pay is in it
    goal after wage: 150                     instead of "goal": left when every hour is paid as well
    hours: 40                                hours you have in a month
    keep: 15%                                of the price, left for the business when every cost and your hours are paid

    product: Tall candle
    price: 24
    material: 6.50
    minutes: 20
    other: 1                                 packaging, post, breakage: all other cost of one piece
    sold: 60                                 pieces a month
    keep: 30%                                only when it is another percent than for the rest

As a table: product,price,material,minutes,other,sold,keep. With several channels: a column "channel", or "sold market" and
"sold online". A cost of a whole batch is divided by the pieces you can sell of it before it goes in. If you pay tax to the
state, write costs and fees without it. Leave out what you do not know: it is named and never guessed.

What if:  --price "Tall candle=26"   --all +10   --discount 30   --shop 45   --lose 10   (percent, may be combined)
--price "all=29" or --price "Tall candle; Soap=29": one price for all or for some, and from which price that pays.
--shop: all pieces go to a reseller who keeps that share of the price without tax and there is no channel fee.
--full prints every row. Without it there are at most 40 lines.

Reads only, no network, standard library. Ends with 0, or with 2 and one sentence when it cannot read something.
It does NOT know what buyers will pay, what others charge or whether a number is true.
"""

import argparse
import csv
import math
import re
import sys
import textwrap
from dataclasses import dataclass, field, replace
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

MAX_LINES, WIDTH = 40, 150
SETTINGS = {
    "wage": ("wage", "hourly wage", "hourly wage wanted", "wage per hour", "wage wanted", "pay per hour"),
    "fixed": ("fixed", "fixed cost", "fixed costs", "fixed cost per month", "fixed costs per month"),
    "tax": ("tax", "vat", "gst", "sales tax", "tax inside the price", "tax in the price"),
    "goal": ("goal", "goal per month", "monthly goal"),
    "goal_after": ("goal after wage", "goal after wages"),
    "hours": ("hours", "hours per month", "hours i have", "hours available"),
    "channel": ("channel",),
    "fee": ("fee", "fees"),
    "keep": ("keep", "keep %", "keep percent", "keep of the price"),
}
FIELDS = {
    "name": ("product", "service", "name", "item", "product or service"),
    "price": ("price",),
    "material": ("material", "materials", "material cost", "ingredients"),
    "minutes": ("minutes", "minutes of work", "minutes work", "work minutes"),
    "other": ("other", "other cost", "other costs", "other cost per piece"),
    "sold": ("sold", "sold per month", "sales per month"),
    "channel": ("channel",),
    "keep": ("keep", "keep %", "keep percent", "keep of the price"),
}
SETTING_OF = {a: k for k, names in SETTINGS.items() for a in names}
FIELD_OF = {a: k for k, names in FIELDS.items() for a in names}
SAY = {"material": "material", "minutes": "minutes", "other": "other cost", "sold": "sold per month", "price": "price",
       "wage": "hourly wage", "fixed": "fixed cost per month", "goal": "goal per month", "hours": "hours you have"}
UNKNOWN = {"", "?", "-", "n/a", "na", "unknown", "not known"}
OTHER_TIME = r"\b(?:daily|days?|weekly|weeks?|quarterly|quarters?|yearly|years?|annual|annually|yr|wk)\b|\bp\.a\b"
PLAIN = r"\d+(?:[.,]\d+)*|\d{1,3}(?:[ \u00a0\u202f']\d{3})+(?:[.,]\d+)?"


class InputError(ValueError):
    pass


@dataclass(frozen=True)
class Channel:
    name: str
    percent: Fraction = None  # None: the fee is not known
    fixed: Fraction = Fraction(0)
    less: Fraction = Fraction(0)     # a reseller pays the price less this percent


@dataclass(frozen=True)
class Row:
    name: str
    channel: Channel
    price: Fraction = None
    material: Fraction = None
    minutes: Fraction = None
    other: Fraction = None
    sold: Fraction = None
    keep: Fraction = None     # percent of the price that is to be left after everything


@dataclass
class Shop:
    wage: Fraction = None
    fixed: Fraction = None
    tax: Fraction = None
    on_top: bool = False
    goal: Fraction = None
    goal_after: Fraction = None
    hours: Fraction = None
    keep: Fraction = None
    same: tuple = ()          # the products that got one price together, as a what if
    channels: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    unused: list = field(default_factory=list)
    doubts: list = field(default_factory=list)


# ---------- reading ----------

def number(text, where):
    """A number of zero or more, None when it is not known. What can be read two ways is refused."""
    t = str(text).strip()
    if t.lower() in UNKNOWN:
        return None
    m = re.fullmatch(rf"[^\d%+()\-]*({PLAIN})\s*([^\d%+()\-]*)", t)
    if not m or m.group(2).strip().lower() in ("k", "m", "million", "thousand"):
        raise InputError(f'{where}: "{clean(t, 40)}" is not a plain number of zero or more')
    if re.match(r"(?:¢|c|cts?|cents?|p|pence)(?!\.?\w)", m.group(2).strip(), re.I):
        raise InputError(f'{where}: "{clean(t, 40)}" is not in whole money. Write 0.30 for 30 cents and 0.50 for 50')
    n = re.sub(r"[ \u00a0\u202f']", "", m.group(1))
    marks = re.findall(r"[.,]", n)
    if len(set(marks)) == 2:
        last = marks[-1]
        whole, part = n.rsplit(last, 1)
        if marks.count(last) > 1 or not re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", whole):
            raise InputError(f'{where}: "{clean(t, 40)}" is not a plain number of zero or more')
        n = re.sub(r"[.,]", "", whole) + "." + part
    elif len(marks) > 1:
        if not re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", n):
            raise InputError(f'{where}: "{clean(t, 40)}" is not a plain number of zero or more')
        n = re.sub(r"[.,]", "", n)
    elif marks:
        whole, part = re.split(r"[.,]", n)
        if len(part) == 3 and len(whole) <= 3 and whole.strip("0"):
            raise InputError(f'{where}: "{clean(t, 40)}" can be read two ways. Write {whole}{part} or {whole}.{part[:2]}')
        n = whole + "." + part
    return Fraction(n)


def percent(text, where, below=100):
    n = number(re.sub(r"\s*%\s*$", "", str(text).strip()), where)
    if n is not None and n >= below:
        raise InputError(f"{where}: a percent must be under {below}")
    return n


def timed(text, where, per="month", wrong=OTHER_TIME):
    """A number for one month (or one hour). "1200 a year" is refused, never read as 1200 a month."""
    if re.search(wrong, str(text), re.I):
        raise InputError(f'{where}: "{clean(text, 40)}" is not for one {per}. Write the number for one {per}')
    return number(text, where)


def minutes_of(text, where):
    if re.search(OTHER_TIME, str(text), re.I):
        raise InputError(f'{where}: "{clean(text, 40)}" is not in minutes. Write the minutes of work, or hours such as 1.5 h')
    m = re.fullmatch(r"(.*\d)\s*(?:h|hrs?|hours?|std|stunden?|heures?|horas?|or[ae]|uur|uren)\b\.?[^\d]*", str(text).strip(), re.I)
    n = number(m.group(1) if m else text, where)
    return n * 60 if m and n is not None else n


def clean(text, width=24):
    t = " ".join("".join(c if c.isprintable() else " " for c in str(text)).split())
    return t if len(t) <= width else t[:width - 3].rstrip() + "..."


def norm(text):
    return " ".join(re.sub(r"[_\-]+", " ", str(text)).lower().split())


def read_channel(text, where, shop, one=False):
    name, spec = ("", text) if one else (re.split(r"\s*[,;\t]\s*", text, maxsplit=1) + [""])[:2]
    name, spec = clean(name.strip(' "'), 40), spec.strip(' "')
    if not one and not name:
        raise InputError(f"{where}: the channel has no name")
    where = f"{where}, fee of {name}" if name else f"{where}, fee"
    if spec.lower() in UNKNOWN:
        return Channel(name)
    less = pieces = None
    m = re.search(rf"[,;]?\s*\b(?:less|discount|margin)\s*({PLAIN})\s*%", spec, re.I)
    if m:
        less, spec = percent(m.group(1), where), spec[:m.start()] + spec[m.end():]
    m = re.search(rf"\s*\b(?:per|an|each) order of\s*({PLAIN})(?:\s*pieces)?", spec, re.I)
    if m:
        pieces, spec = number(m.group(1), where), spec[:m.start()] + spec[m.end():]
        if not pieces:
            raise InputError(f"{where}: an order has more than zero pieces")
    m = re.search(rf"({PLAIN})\s*%", spec)
    share = percent(m.group(1), where) if m else Fraction(0)
    rest = (spec[:m.start()] + spec[m.end():] if m else spec).strip(" ,;+")
    rest = re.sub(r"^(?:and|plus)\s+|\s+(?:per piece|each)$", "", rest, flags=re.I)
    fixed = Fraction(0) if rest.lower() in ("", "none", "nothing", "no fee") else number(rest, where)
    if share is None or fixed is None:
        return Channel(name)
    if not m and 0 < fixed < 1:
        shop.doubts.append(f"{where}: {plain(fixed)} is read as money per piece. Write 15% for fifteen percent.")
    return Channel(name, share, fixed / (pieces or 1), less or Fraction(0))


def read_keep(text, where, shop):
    n = percent(text, f"{where}, keep")
    if n is not None and 0 < n < 1:
        shop.doubts.append(f"{where}: keep {plain(n)} is read as {plain(n)}%. Write 15% for fifteen percent.")
    return n


def put_setting(shop, seen, key, value, where):
    if key == "channel":
        c = read_channel(value, where, shop)
        if norm(c.name) in {norm(x.name) for x in shop.channels}:
            raise InputError(f"{where}: channel {c.name} is given twice")
        shop.channels.append(c)
        return
    if key in seen:
        raise InputError(f"{where}: {SAY.get(key, key.replace('_', ' '))} is given twice")
    seen.add(key)
    if key == "fee":
        shop.channels.append(read_channel(value, where, shop, one=True))
    elif key == "tax":
        shop.on_top = bool(re.search(r"on top|added|exclu", value, re.I))
        bare = re.sub(r"\(?\b(?:on top|added|excluded|excluding|inside|included|including)\b.*", "", value, flags=re.I).strip(" ,;")
        shop.tax = Fraction(0) if norm(bare) in ("none", "no") else percent(bare, f"{where}, tax")
        if shop.tax is not None and 0 < shop.tax < 1:
            shop.doubts.append(f"tax: {plain(shop.tax)} is read as {plain(shop.tax)}%. Write 20 for 20%.")
    elif key == "keep":
        shop.keep = read_keep(value, where, shop)
    else:
        what = f"{where}, {SAY.get(key, key.replace('_', ' '))}"
        setattr(shop, key, timed(value, what, "hour", OTHER_TIME + r"|\bmonth") if key == "wage" else timed(value, what))


def put_field(item, key, value, where, shop):
    """item: the raw product. key is a field, or ("sold", channel)."""
    if key in item:
        raise InputError(f'{where}: {key if isinstance(key, str) else "sold " + key[1]} is given twice for one product. '
                         'Start each product with a line "product: name"')
    if key == "channel":
        item[key] = clean(value, 40)
    elif key == "keep":
        item[key] = read_keep(value, where, shop)
    elif key == "minutes":
        item[key] = minutes_of(value, f"{where}, minutes")
    else:
        item[key] = (timed if key == "sold" or not isinstance(key, str) else number)(value, f"{where}, {key if isinstance(key, str) else 'sold ' + key[1]}")


def parse(texts):
    """texts: [(file name, text)]. Settings and products may stand in one file or in several."""
    shop, seen, items = Shop(), set(), []
    for label, text in texts:
        head = delim = item = None
        for i, line in enumerate(text.splitlines(), 1):
            where = f"{label}, line {i}"
            bare = line.strip().strip(",;\t ")
            if not bare or bare.startswith("#"):
                continue
            m = re.match(r'"?([^:=,;\t"]+?)"?\s*[:=]\s*(.*)$', bare)
            key = norm(m.group(1)) if m else ""
            by_channel = re.fullmatch(r"sold (?!per month$)(.+)", key)
            if key in SETTING_OF and not (item is not None and FIELD_OF.get(key) in ("channel", "keep")):
                put_setting(shop, seen, SETTING_OF[key], m.group(2).strip(), where)
                continue
            if head is None and (key in FIELD_OF or by_channel):
                k = FIELD_OF.get(key) or ("sold", by_channel.group(1))
                if k == "name":
                    item = {"name": clean(m.group(2), 60), "where": where}
                    if not item["name"]:
                        raise InputError(f"{where}: the product has no name")
                    items.append(item)
                    continue
                if item is None:
                    item = {"name": "your product", "where": where}
                    items.append(item)
                put_field(item, k, m.group(2), where, shop)
                continue
            if head is None:
                m = re.match(r'"?([^:=,;\t"]+?)"?\s*[,;\t]\s*(.*)$', bare)
                first = norm(m.group(1)) if m else ""
                delim = max(",;\t", key=line.count)
                cells = [norm(c) for c in next(csv.reader([line], delimiter=delim))]
                kinds = [FIELD_OF.get(c) or (("sold", c[5:]) if c.startswith("sold ") else None) for c in cells]
                if "name" in kinds and len([k for k in kinds if k]) > 1:
                    for k in kinds:
                        if k and kinds.count(k) > 1:
                            raise InputError(f"{where}: two columns mean the same: {k if isinstance(k, str) else 'sold ' + k[1]}")
                    head = kinds
                    shop.unused += [f'column "{clean(c)}"' for c, k in zip(cells, kinds) if c and not k]
                elif first in SETTING_OF:
                    put_setting(shop, seen, SETTING_OF[first], m.group(2).strip().strip('"'), where)
                else:
                    shop.unused.append(f'{where} "{clean(bare)}"')
                continue
            if line.count('"') % 2:
                raise InputError(f"{where}: a quote is open. A cell must not go over two lines")
            cells = [c.strip() for c in next(csv.reader([line], delimiter=delim, skipinitialspace=True))]
            if any(cells[len(head):]):
                raise InputError(f"{where}: more cells than the first row has names. A name or number with \"{delim}\" in it needs quotes")
            got = {k: c for k, c in zip(head, cells) if k}
            if norm(got["name"]) in ("total", "totals", "sum"):
                shop.unused.append(f'{where} "{clean(got["name"])}"')
                continue
            if not got["name"]:
                raise InputError(f"{where}: this row has no product name")
            row = {"name": clean(got.pop("name"), 60), "where": where}
            for k, c in got.items():
                put_field(row, k, c, where, shop)
            items.append(row)
    if not items:
        raise InputError('no product found. Write "product: name" and "price: 24" below it, or a table with the columns '
                         "product,price,material,minutes,other,sold")
    if "fee" in seen and len(shop.channels) > 1:
        raise InputError('give "fee" for one way of selling or "channel" lines for several, not both')
    shop.channels = shop.channels or [Channel("")]
    if shop.goal is not None and shop.goal_after is not None:
        raise InputError('give "goal" or "goal after wage", not both')
    for it in items:
        shop.rows += rows_of(it, shop)
    taken = set()
    for r in shop.rows:
        if (norm(r.name), r.channel.name) in taken:
            raise InputError(f"{r.name} stands there twice{' for ' + r.channel.name if r.channel.name else ''}. Give each product its own name")
        taken.add((norm(r.name), r.channel.name))
    return shop


def rows_of(item, shop):
    known = {norm(c.name): c for c in shop.channels}
    split = {k[1]: v for k, v in item.items() if isinstance(k, tuple)}
    base = {k: item.get(k) for k in ("price", "material", "minutes", "other")}
    base["keep"] = shop.keep if item.get("keep") is None else item["keep"]
    named = item.get("channel") or None
    for name in list(split) + ([norm(named)] if named else []):
        if name not in known:
            raise InputError(f'{item["where"]}: "{name}" is no channel of yours. Add a line "channel: {name}, 15% + 0.40", or write '
                             '"sold" for the pieces a month')
    if named or len(known) == 1:
        c = known[norm(named)] if named else shop.channels[0]
        return [Row(item["name"], c, sold=item.get("sold", split.get(norm(c.name))), **base)]
    if item.get("sold") is not None:
        raise InputError(f'{item["where"]}: there are {len(known)} channels, so say where {item["name"]} is sold: a column "channel", or '
                         f'"sold {shop.channels[0].name}" and "sold {shop.channels[1].name}"')
    return [Row(item["name"], c, sold=split.get(norm(c.name)), **base) for c in shop.channels]


# ---------- sums ----------

def stays(shop, c):
    """The share of the price that is left after tax, the percent fee and a reseller's margin."""
    tax, share = (shop.tax or 0) / Fraction(100), (c.percent or 0) / Fraction(100)
    return ((1 - share * (1 + tax)) if shop.on_top else (1 / (1 + tax) - share)) * (1 - c.less / 100)


def costs(r):
    return Fraction(r.material or 0) + (r.other or 0) + r.channel.fixed


def left(shop, r):
    """What one sale leaves, before the seller's hours and the fixed cost. At most that when a cost is missing."""
    return None if r.price is None else r.price * stays(shop, r.channel) - costs(r)


def open_cost(shop, r):
    return None in (r.material, r.other, r.channel.percent, shop.tax)


def pay(shop, r):
    """The wage for the minutes of one piece."""
    return Fraction((shop.wage or 0) * (r.minutes or 0)) / 60


def up(x):
    """Up to the next cent: a lowest price must still pay."""
    return Fraction(math.ceil(x * 100), 100)


def lowest(shop, r):
    share = stays(shop, r.channel)
    return up((costs(r) + pay(shop, r)) / share) if share > 0 else None


def asked(r):
    """What the seller gets for one piece before tax and fee: the price, less the margin of a reseller."""
    return r.price * (1 - r.channel.less / 100)


def kept(shop, r):
    """Percent of the price that is left after every cost and the hours. At most that when a cost is missing."""
    return None if not r.price else (left(shop, r) - pay(shop, r)) / asked(r) * 100


def keep_price(shop, r):
    """The lowest price that pays all costs and the hours and leaves the percent to keep."""
    share = stays(shop, r.channel) - r.keep / 100 * (1 - r.channel.less / 100)
    return up((costs(r) + pay(shop, r)) / share) if share > 0 else None


def no_wage(shop, r):
    """True when the pay for the minutes is not known."""
    return r.minutes is None or (shop.wage is None and r.minutes != 0)


def month(shop):
    """Sums of a month over the rows whose price and sales are known, and the names of the others."""
    full = [r for r in shop.rows if r.price is not None and r.sold is not None]
    out = sorted({r.name for r in shop.rows if r not in full and r.sold != 0}, key=[r.name for r in shop.rows].index)
    sales = sum((left(shop, r) * r.sold for r in full), Fraction(0))
    hours = sum(((r.minutes or 0) * r.sold / 60 for r in full), Fraction(0))
    after = sales - (shop.fixed or 0)
    live = [r for r in full if r.sold]
    return {"sales": sales, "after": after, "hours": hours, "paid": None if shop.wage is None else after - shop.wage * hours, "out": out,
            "most": any(open_cost(shop, r) for r in live), "no_minutes": any(r.minutes is None for r in live),
            "all_hours": sum(((r.minutes or 0) * r.sold / 60 for r in shop.rows if r.sold), Fraction(0)), "hours_open": any(r.sold is None or (r.sold and r.minutes is None) for r in shop.rows), "count": sum((r.sold for r in full), Fraction(0))}


def scaled(shop):
    """The rows whose price the goal may move: all, or the one product that has no price yet (it starts at 1)."""
    bare = [r for r in shop.rows if r.price is None]
    if len({r.name for r in bare}) == 1:
        return [replace(r, price=Fraction(1)) for r in bare], [r for r in shop.rows if r.price is not None]
    return ([] if bare else shop.rows), []


def goal_factor(shop):
    """All prices times this reach the goal at the same sales. None: not to be said. 0: any price. inf: no price."""
    goal = shop.goal if shop.goal_after is None else shop.goal_after
    move, stay = scaled(shop)
    if goal is None or not move or any(r.sold is None for r in shop.rows) or (shop.goal_after is not None and shop.wage is None):
        return None
    need = goal + (shop.fixed or 0) + sum(costs(r) * r.sold for r in move) - sum(left(shop, r) * r.sold for r in stay)
    if shop.goal_after is not None:
        need += sum(pay(shop, r) * r.sold for r in shop.rows)
    brings = sum(r.price * stays(shop, r.channel) * r.sold for r in move)
    return Fraction(0) if need <= 0 else math.inf if brings <= 0 else Fraction(need) / brings


def goal_price(shop, r, k):
    return None if k in (None, math.inf) or (r.price is None and k == 0) else up((1 if r.price is None else r.price) * k)


# ---------- what if ----------

def changed(shop, a):
    """The same shop after the change. Prices are rounded to the cent, because a buyer pays cents."""
    new, same = {}, ()
    every = list(dict.fromkeys(r.name for r in shop.rows))
    known = {norm(n) for n in every}
    for text in a.price or []:
        name, eq, value = text.rpartition("=")
        n = number(value, "--price") if eq else None
        if n is None:
            raise InputError('--price wants "name=49"')
        some = [name] if norm(name) in known else every if norm(name) == "all" else [x for x in name.split(";") if x.strip()] or [name]
        for x in some:
            if norm(x) not in known:
                raise InputError(f'--price: there is no product "{clean(x)}". There is: {", ".join(every[:5])}' + (f" and {len(every) - 5} more" if len(every) > 5 else ""))
            new[norm(x)] = n
        same = tuple(dict.fromkeys(norm(x) for x in some)) if len(some) > 1 else same
    factor = (1 + a.all / 100) * (1 - a.discount / 100)
    rows = []
    for r in shop.rows:
        p = new.get(norm(r.name), r.price)
        p = None if p is None else Fraction(cents(p * factor))
        c = Channel("a reseller", Fraction(0), Fraction(0), a.shop) if a.shop is not None else r.channel
        rows.append(replace(r, price=p, channel=c, sold=None if r.sold is None else r.sold * (1 - a.lose / 100)))
    return replace(shop, rows=rows, same=same if all(new[x] == new[same[0]] for x in same) else ())


def tenth(x, round_up):
    n = x * 1000
    return f"{float(Fraction(math.ceil(n) if round_up else math.floor(n), 10)):.1f}"


def verdict(old, new, count, hours):
    """How many sales the change can bear. old and new: what the same sales leave before and after."""
    if old == new:
        return "the change leaves the same."
    if new > old > 0:
        gone = 1 - old / new
        some = f" ({math.floor(gone * count)} of {pieces(count)} a month)" if gone * count >= 1 else ""
        return f"you may lose up to {tenth(gone, False)} of every 100 sales{some} before it pays less than today."
    if old > new > 0:
        more = old / new - 1
        if more > 9:
            return "you need more than ten times the sales to have what you have today."
        return (f"you need {tenth(more, True)}% more sales to have what you have today"
                + (f" ({pieces(count)} -> {math.ceil(count * (1 + more))} a month, {hour(hours * (1 + more))} hours)" if count else "") + ".")
    if new > 0:
        return "today the sales do not cover it. After the change they do."
    return "No number of sales makes up for it: after the change they leave nothing or less."


def bear(shop, new):
    """Two sentences: counted in money left, and with each hour paid."""
    pairs = [(o, n) for o, n in zip(shop.rows, new.rows) if o.price is not None and n.price is not None]
    if not pairs or all(o.price == n.price and o.channel == n.channel for o, n in pairs):
        return []
    if any(o.sold is None for o, _ in pairs):
        if len(pairs) > 1:
            return ["How many sales the change can bear needs the pieces sold per month."]
        weights = [Fraction(1)]
    else:
        weights = [o.sold for o, _ in pairs]
    if not sum(weights):
        return ["Today nothing is sold, so no sale can be lost."]
    count = 0 if pairs[0][0].sold is None else sum(weights)
    hours = sum((o.minutes or 0) * w / 60 for (o, _), w in zip(pairs, weights))
    a, b = (sum(left(s, p[i]) * w for p, w in zip(pairs, weights)) for i, s in enumerate((shop, new)))
    lines = ["Does it pay? In money left: " + verdict(a, b, count, hours)]
    if shop.wage and hours and all(o.minutes is not None for o, _ in pairs):
        lines.append(f"With each hour paid at {plain(shop.wage)}: " + verdict(a - shop.wage * hours, b - shop.wage * hours, count, hours))
    return lines


def one_price(shop):
    """From which one price on the products that share it pay each of them, all together or the goal of the month."""
    rows = [r for r in shop.rows if norm(r.name) in shop.same]
    if not rows:
        return []
    least = "at least " if any(open_cost(shop, r) or no_wage(shop, r) for r in rows) else ""
    low = [(lowest(shop, r), r.name) for r in rows]
    does = "covers the costs" if not shop.wage else "pays your wage"
    text = f"One price for {len(shop.same)} products, {money(rows[0].price)}: "
    if any(p is None for p, _ in low):
        return [text + "no price can pay for each of them, because tax and fee take all of it."]
    most = max(low, key=lambda x: x[0])
    text += f"it {does} from {least}{money(most[0])} on each ({clean(most[1])} needs the most)"
    sold = all(r.sold is not None for r in rows)
    brings = sum(stays(shop, r.channel) * r.sold for r in rows) if sold else 0
    if brings > 0:
        text += f" and from {least}{money(up(sum((costs(r) + pay(shop, r)) * r.sold for r in rows) / brings))} on all together at the sales given"
    rest = [r for r in shop.rows if r not in rows]
    goal = shop.goal if shop.goal_after is None else shop.goal_after
    if brings > 0 and goal is not None and all(None not in (r.price, r.sold) for r in rest) and (shop.goal_after is None or shop.wage is not None):
        need = goal + (shop.fixed or 0) + sum(costs(r) * r.sold for r in rows) - sum(left(shop, r) * r.sold for r in rest)
        need += sum(pay(shop, r) * r.sold for r in shop.rows) if shop.goal_after is not None else 0
        open_goal = shop.fixed is None or any(open_cost(shop, r) for r in shop.rows)
        text += f". It reaches the goal from {'at least ' if open_goal else ''}{money(up(max(need, Fraction(0)) / brings))}" + (", the other prices as they are" if rest else "")
    return [text + "."]


# ---------- printing ----------

def cents(x):
    return str((Decimal(x.numerator) / Decimal(x.denominator)).quantize(Decimal("0.01"), ROUND_HALF_UP)).replace("-0.00", "0.00")


def money(x):
    return "?" if x is None else f"{Decimal(cents(x)):,.2f}"


def exact(x):
    """An input as money, with up to four decimals when it has them."""
    t = f"{Decimal(x.numerator) / Decimal(x.denominator):.4f}".rstrip("0")
    whole, part = t.split(".")
    return f"{int(whole):,}.{part:0<2}"


def plain(x):
    return f"{float(x):.4f}".rstrip("0").rstrip(".")


def pieces(x):
    """Pieces a month: whole, or with one decimal."""
    return f"{float(x):.1f}".replace(".0", "")


def hour(x):
    return f"{float(x):,.1f}"


def sign(limit, text, mark="<="):
    return mark + text if limit and text not in ("?", "none") else text


def cell(shop, r):
    """price, left, per hour, lowest price and the word for one row."""
    l, most = left(shop, r), open_cost(shop, r)
    rate = l / r.minutes * 60 if l is not None and r.minutes else None
    low = lowest(shop, r)
    word = "" if l is None else "LOSS" if l < 0 else "UNDER YOUR WAGE" if None not in (rate, shop.wage) and rate < shop.wage else ""
    share, goal = kept(shop, r), None if r.keep is None else keep_price(shop, r)
    word = word or ("KEEPS LESS" if None not in (share, r.keep) and share < r.keep else "")
    unsure = most or no_wage(shop, r)
    cells = [money(r.price), sign(most, money(l)), sign(most, money(rate)) if r.minutes != 0 else "-",
             sign(most or r.minutes is None or shop.wage is None, "none" if low is None else money(low), ">=")]
    if any(x.keep is not None for x in shop.rows):
        cells += ["-", "-"] if r.keep is None else ["?" if share is None else sign(unsure, tenth(share / 100, False) + "%"), "none" if goal is None else sign(unsure, money(goal), ">=")]
    return cells, word


def table(shop, new, room, name_width=36):
    """The rows, the worst first when there is no room for all."""
    many = len(shop.channels) > 1
    k = goal_factor(shop)
    k = None if k is not None and k <= 1 and shop.rows == scaled(shop)[0] else k  # reached: a lower price is no advice
    heads = ["price", "left", "per hour", "lowest price"] + (["kept", "keep price"] if any(r.keep is not None for r in shop.rows) else []) + (["goal price"] if new is None and k is not None else [])
    lines, rank = [], []
    for i, r in enumerate(shop.rows):
        cells, word = cell(shop, r)
        if new is None and k is not None:
            g = goal_price(shop, r, k)
            cells.append("none" if g is None else sign(month(shop)["most"] or shop.fixed is None or open_cost(shop, r), money(g), ">="))
        if new is not None:
            after, word2 = cell(new, new.rows[i])
            cells = [a if a == b else f"{a} > {b[2:] if a[:2] == b[:2] and a[:2] in ('<=', '>=') else b}" for a, b in zip(cells, after)]  # one mark for both
            word = word2 if word == word2 else f"{word or 'ok'} > {word2 or 'ok'}"
        lines.append([clean(r.name, name_width)] + ([clean(r.channel.name, 14)] if many else []) + cells + [word])
        l = left(shop, r)
        rank.append((0 if "LOSS" in word else 1 if word else 2, l is None, l or 0, i))
    texts = 2 if many else 1
    top = ["product"] + (["sold at"] if many else []) + heads + [""]
    wide = [max(len(x[n]) for x in lines + [top]) for n in range(len(top))]
    show = lambda x: "  ".join(c.ljust(w) if n < texts or n == len(top) - 1 else c.rjust(w) for n, (c, w) in enumerate(zip(x, wide))).rstrip()
    keep = sorted(rank)[:room - 2] if room and len(lines) > room - 1 else rank
    out = [show(top)] + [show(lines[i]) for i in sorted(x[3] for x in keep)]
    longest = max(map(len, out))
    if name_width > 24 and longest > WIDTH or name_width == 24 and longest > WIDTH + 10:
        return table(shop, new, room, 24 if name_width > 24 else 16)
    gone = [x for x in rank if x not in keep]
    if gone:
        bad = sum(x[0] < 2 for x in gone)
        out.append(f"{len(gone)} more rows" + (f", {bad} of them with a warning" if bad else ", none with a warning") + ". --full prints them. The sums below count them all.")
    return out


def against(value, goal, most):
    if value >= goal:
        return "goal reached" if not most else "the goal cannot be judged with a cost missing"
    return ("at least " if most else "") + f"{money(goal - value)} short"


def month_lines(shop, new):
    ms = [month(s) for s in (shop, new) if s]
    m = ms[0]
    most = m["most"] or shop.fixed is None
    then = lambda words: words[0] if len(set(words)) == 1 else ", then ".join(words)
    line = lambda label, values, note="": f"{label:<34}" + "".join(f"{v:>16}" for v in values) + (f"   {note}" if note else "")
    hours = []
    if m["all_hours"]:
        have = "" if shop.hours is None else f"you have {plain(shop.hours)}: " + then(
            [f"{hour(x['all_hours'] - shop.hours)} too many" if x["all_hours"] > shop.hours else "it fits" if not x["hours_open"] else "not to be judged yet" for x in ms])
        hours = [line("Hours of work", [sign(m["hours_open"], hour(x["all_hours"]), ">=") for x in ms], have)]
    if len(m["out"]) == len({r.name for r in shop.rows}):
        if new and len(ms[1]["out"]) < len(m["out"]):
            return ["Today a month cannot be added up. After the change:"] + month_lines(new, None)
        return ["A month cannot be added up: no product has both a price and its sales."] + hours
    title = "A month" + (f", without {names(m['out'])}" if m["out"] else "")
    out = [line(title, ["today", "after"]) if new else title]
    goal = shop.goal if shop.goal_after is None else shop.goal_after
    judged = "" if goal is None or m["out"] else f"goal {money(goal)}: " + then([against(x["after"] if shop.goal_after is None else x["paid"], goal, most) for x in ms]) \
        if shop.goal_after is None or shop.wage is not None else ""
    out.append(line("Left from all sales", [sign(m["most"], money(x["sales"])) for x in ms], then([pieces(x["count"]) for x in ms]) + (" piece" if all(x["count"] == 1 for x in ms) else " pieces")))
    if shop.fixed is not None:
        out.append(line("Left after the fixed cost", [sign(most, money(x["after"])) for x in ms], judged if shop.goal_after is None else f"fixed cost {money(shop.fixed)}"))
    elif judged and shop.goal_after is None:
        out.append(line("Left before the fixed cost", [sign(True, money(x["after"])) for x in ms], judged))
    if shop.wage is not None and m["hours"]:
        out.append(line(f"With each hour paid at {plain(shop.wage)}", [sign(most or m["no_minutes"], money(x["paid"])) for x in ms], "" if shop.goal_after is None else judged))
    out += hours
    if m["hours"] and not m["no_minutes"] and shop.fixed is not None:
        out.append(line("So an hour brings in the end", [sign(most, money(x["after"] / x["hours"])) for x in ms]))
    return out


def goal_lines(shop):
    k = goal_factor(shop)
    if k is None:
        return []
    least = "at least " if month(shop)["most"] or shop.fixed is None else ""
    if k == math.inf:
        return ["Goal: no price reaches the goal with no sales." if not sum(r.sold for r in shop.rows) else "Goal: no price reaches the goal, tax and fee take all of it."]
    if any(r.price is None for r in shop.rows):
        return ["Goal price: what the product without a price must cost to reach the goal at the sales given, rounded up."]
    if k > 1:
        return [f"Goal: at the same sales it takes {least}+{tenth(k - 1, True)}% on all prices (or the goal price of each, rounded up)."]
    return [f"Goal: at the same sales it is reached even with all prices {tenth(1 - k, False)}% lower. Mind the lowest price of each." if not least else "Goal: reached only if the missing costs are small."]


def names(some, limit=2):
    some = [clean(n) for n in some]
    return ", ".join(some[:limit]) + (f" and {len(some) - limit} more" if len(some) > limit else "")


def missing(shop):
    out = []
    for f in ("price", "material", "other", "minutes", "sold"):
        who = list(dict.fromkeys(r.name for r in shop.rows if getattr(r, f) is None))
        if who:
            out.append(f"{SAY[f]} ({names(who)})")
    fee = list(dict.fromkeys(r.channel.name for r in shop.rows if r.channel.percent is None))
    if fee:
        out.append("fee" + (f" ({names(fee)})" if fee != [""] else " of the channel"))
    out += [SAY[f] for f in ("wage", "fixed", "hours") if getattr(shop, f) is None]
    out += ["tax in percent"] if shop.tax is None else []
    out += ["goal per month"] if shop.goal is None and shop.goal_after is None else []
    return out


def tidy(shop, r):
    """True when the sum by hand meets the program's to the cent, although each step is rounded."""
    tax, asked, c = 1 + shop.tax / 100, r.price * (1 - r.channel.less / 100), r.channel
    paid, net = (asked * tax, asked) if shop.on_top else (asked, asked / tax)
    near = lambda x: Fraction(cents(x))
    l = left(shop, r)
    return near(net) - near(near(paid) * c.percent / 100 + c.fixed) - (r.material + r.other) == near(l) and (
        not r.minutes or near(near(l) / r.minutes * 60) == near(l / r.minutes * 60))


def formulas(shop, brief=False):
    out = ["Left = price without tax - fee - material - other cost. Your hours and the fixed cost are not taken off yet."]
    whole = [r for r in shop.rows if not open_cost(shop, r)]
    can = [r for r in whole if r.price is not None]
    r = next((r for r in can if tidy(shop, r)), (can or whole or [None])[0])
    if can:
        c, asked = r.channel, r.price * (1 - r.channel.less / 100)
        tax = 1 + shop.tax / 100
        say = f"By hand, {clean(r.name)}: " + (f"{exact(r.price)} less {plain(c.less)}% = {money(asked)}, " if c.less else "")
        paid, net = (asked * tax, asked) if shop.on_top else (asked, asked / tax)
        if shop.tax:
            say += f"the buyer pays {money(asked)} x {plain(tax)} = {money(paid)}, " if shop.on_top else f"{money(asked)} / {plain(tax)} = {money(net)}, "
        fee = paid * c.percent / 100 + c.fixed
        if fee:
            say += "fee " + " + ".join(([f"{plain(c.percent)}% of {money(paid)}"] if c.percent else []) + ([exact(c.fixed)] if c.fixed else [])) + f" = {money(fee)}, "
        l = left(shop, r)
        say += f"{money(net)} - {money(fee)} - {exact(r.material)} - {exact(r.other)} = {money(l)}."
        if r.minutes:
            say += f" {money(l)} / {plain(r.minutes)} x 60 = {money(l / r.minutes * 60)} an hour."
        out.append(say if tidy(shop, r) else say + " (The steps are rounded, so a cent may differ.)")
    out.append("Lowest price = (material + other cost + fixed fee + wage for the minutes) / the share of the price that stays, rounded up.")
    if r is not None and lowest(shop, r) is not None and r.minutes is not None and shop.wage is not None:
        out.append(f"By hand, {clean(r.name)}: ({exact(r.material)} + {exact(r.other)} + {exact(r.channel.fixed)} + {money(pay(shop, r))}) / {float(stays(shop, r.channel)):.4f} = "
                   f"{money(lowest(shop, r))}. It pays your wage and nothing towards the fixed cost.")
    if any(x.keep for x in shop.rows):
        say = "Kept = (left - wage for the minutes) / price. Keep price = the sum above / (the share that stays - the share to keep), rounded up."
        x = next((x for x in [r] + whole if x is not None and x.keep and not open_cost(shop, x) and not no_wage(shop, x) and keep_price(shop, x) is not None), None)
        if x is not None and not brief:
            say += (f" By hand, {clean(x.name)}: {money(costs(x) + pay(shop, x))} / ({float(stays(shop, x.channel)):.4f} - {float(x.keep / 100 * (1 - x.channel.less / 100)):.4f})"
                    f" = {money(keep_price(shop, x))}.")
        out.append(say)
    return out


def render(shop, new=None, full=False, brief=False):
    if shop.tax is None:
        tax = "tax not given"
    else:
        tax = f"tax {plain(shop.tax)}% " + ("on top of the price" if shop.on_top else "inside the price") if shop.tax else "no tax"
    n = len({r.name for r in shop.rows})
    head = [f"Price check: {n} product{'s' if n > 1 else ''}, {tax}, " + (f"wage {plain(shop.wage)} an hour." if shop.wage is not None else "wage not given.")]
    ways = [(f"{c.name} takes " if c.name else "Fee: ") + ("?" if c.percent is None else f"{plain(c.percent)}% + {exact(c.fixed)} per piece")
            + (f", buys at {plain(c.less)}% less" if c.less else "") for c in shop.channels]
    head.append(clean("; ".join(ways), WIDTH - 1) + ".")
    below = [""] + month_lines(shop, new) + goal_lines(shop)
    if new is not None:
        if goal_lines(new) != goal_lines(shop):
            below += ["After the change. " + g for g in goal_lines(new)]
        below += [w for t in one_price(new) for w in textwrap.wrap(t, WIDTH)] + bear(shop, new)
        if any(r.channel.less and r.channel.name == "a reseller" for r in new.rows):
            below.append("Reseller: all pieces are counted as sold that way, at the price without tax less the margin, with no channel fee.")
    if any(open_cost(shop, r) for r in shop.rows) or shop.fixed is None or shop.wage is None or any(r.minutes is None for r in shop.rows):
        below.append("<= means at most and >= at least, because a cost is missing.")
    below += [""] + [w for f in formulas(new if new and all(r.price is None for r in shop.rows) else shop, brief) for w in textwrap.wrap(f, WIDTH)] + [""]
    gaps = missing(shop)
    below += textwrap.wrap("Not given, so not guessed: " + "; ".join(gaps) + ".", WIDTH) if gaps else ["Nothing is missing in the input."]
    if shop.unused:
        below += textwrap.wrap("Not used: " + "; ".join(shop.unused[:3]) + (f" and {len(shop.unused) - 3} more" if len(shop.unused) > 3 else "") + ".", WIDTH)
    below += ["Check: " + d for d in shop.doubts[:3]]
    below.append("This is arithmetic from your numbers. It cannot know what buyers will pay, what others charge or whether a number is true.")
    if brief:
        below = [x for x in below if x]
    room = MAX_LINES - len(head) - 1 - len(below)
    if room < 6 and len(shop.rows) >= room and not (full or brief):
        return render(shop, new, full, True)
    rows = table(shop, new, None if full else room)
    return "\n".join(head + [""] + rows + below) + "\n"


def read_text(path):
    with open(path, "rb") as fh:
        raw = fh.read(5_000_001)
    if len(raw) > 5_000_000:
        raise InputError(f"{path} is too big for a price list")
    if raw[:2] == b"PK" or raw[:4] == b"\xd0\xcf\x11\xe0" or raw[:4] == b"%PDF":
        raise InputError(f"{path} is no text file. Save the table as CSV first")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


class Args(argparse.ArgumentParser):
    def error(self, message):
        raise InputError(message + ". How to call it: --help")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    for i, a in enumerate(argv[:-1]):  # "--all -10%" is a value and no option
        if a in ("--all", "--discount", "--shop", "--lose", "--price"):
            argv[i:i + 2] = [f"{a}={argv[i + 1]}", None]
    ap = Args(prog="price_check.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--price", action="append", metavar="NAME=49")
    for o in ("--all", "--discount", "--shop", "--lose"):
        ap.add_argument(o, metavar="PERCENT")
    ap.add_argument("--full", action="store_true")
    try:
        a = ap.parse_args([x for x in argv if x is not None])
        what_if = bool(a.price) or any(v is not None for v in (a.all, a.discount, a.shop, a.lose))
        t = (a.all or "0").strip()
        up_or_down = percent(t.lstrip("+-"), "--all", 100 if t.startswith("-") else 10_000)
        a.all = None if up_or_down is None else -up_or_down if t.startswith("-") else up_or_down
        a.discount, a.lose = percent(a.discount or "0", "--discount"), percent(a.lose or "0", "--lose")
        if a.shop is not None:
            a.shop = percent(a.shop, "--shop")
            if a.shop is None:
                raise InputError("--shop wants a percent")
        if None in (a.all, a.discount, a.lose):
            raise InputError("--all, --discount and --lose want a percent")
        shop = parse([(str(f).replace("\\", "/").rsplit("/", 1)[-1], read_text(f)) for f in a.files])
        text = render(shop, changed(shop, a) if what_if else None, a.full)
    except OSError as e:
        print(f"error: cannot read {e.filename}: {(e.strerror or 'no reason given').lower()}", file=sys.stderr)
        return 2
    except (ValueError, csv.Error) as e:
        print("error: " + " ".join(str(e).split()), file=sys.stderr)
        return 2
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
