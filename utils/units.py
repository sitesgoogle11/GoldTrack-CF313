"""Standard bullion bars and Egyptian gold pounds.

A bar or a pound is a fixed, known weight, so the app offers them as units you
pick instead of grams you type. Every value here is priced by the same price
service as a gram price - nothing is hardcoded and nothing is rounded twice.

Weights:
  - Bullion bars (سبائك) in the retail weights Egyptian dealers actually sell.
  - Egyptian gold pounds (جنيهات): the pound is 8 g of 21K, half is 4 g,
    quarter is 2 g.
"""
from services.gold import GOLD_POUND_GRAMS, OUNCE_GRAMS

BAR_GRAMS = (1.0, 2.5, 5.0, 10.0, 20.0, OUNCE_GRAMS, 50.0, 100.0)


def _bar_label(grams: float) -> str:
    if abs(grams - OUNCE_GRAMS) < 0.0001:
        return "1 oz bar (31.1 g)"
    if grams == int(grams):
        return f"{int(grams)} g bar"
    return f"{grams:g} g bar"


STANDARD_UNITS = tuple(
    [{"id": f"bar-{grams:g}", "group": "bar", "label": _bar_label(grams),
      "karat": 24, "grams": round(grams, 4)} for grams in BAR_GRAMS]
    + [
        {"id": "pound-1", "group": "pound", "label": "Gold pound (8 g)", "karat": 21,
         "grams": GOLD_POUND_GRAMS},
        {"id": "pound-half", "group": "pound", "label": "Half pound (4 g)", "karat": 21,
         "grams": GOLD_POUND_GRAMS / 2},
        {"id": "pound-quarter", "group": "pound", "label": "Quarter pound (2 g)", "karat": 21,
         "grams": GOLD_POUND_GRAMS / 4},
    ]
)

UNIT_GROUPS = (("bar", "Gold bars", "سبائك"), ("pound", "Gold pounds", "جنيهات"))


def unit_by_id(unit_id: str):
    for unit in STANDARD_UNITS:
        if unit["id"] == unit_id:
            return unit
    return None


def unit_value(unit: dict, price_lookup) -> float | None:
    """Value of one unit at the live gram price for its karat."""
    price = price_lookup(unit["karat"])
    if not price:
        return None
    return round(unit["grams"] * price, 2)


def units_with_values(price_lookup) -> list[dict]:
    """Every standard unit with its value at the current price."""
    out = []
    for unit in STANDARD_UNITS:
        row = dict(unit)
        row["price_per_gram"] = price_lookup(unit["karat"])
        row["value"] = unit_value(unit, price_lookup)
        out.append(row)
    return out
