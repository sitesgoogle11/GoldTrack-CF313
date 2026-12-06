"""One place for money, weight and percentage formatting."""


def money(value, currency="EGP", decimals=2) -> str:
    if value is None:
        return "-"
    return f"{value:,.{decimals}f} {currency}"


def grams(value) -> str:
    return "-" if value is None else f"{value:,.2f} g"


def pct(value) -> str:
    return "-" if value is None else f"{value:+.2f}%"


def signed(value) -> str:
    return "-" if value is None else f"{value:+,.2f}"
