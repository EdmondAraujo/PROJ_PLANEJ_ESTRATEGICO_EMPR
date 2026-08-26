from typing import Dict, Any, Union
from enum import Enum


class Currency(str, Enum):
    BRL = "R$"
    USD = "US$"
    EUR = "EUR"


class Scale(str, Enum):
    UNIT = "Unidade"
    THOUSANDS = "Milhares"
    MILLIONS = "Milhões"


EXCHANGE_RATES = {
    Currency.BRL: 1.0,
    Currency.USD: 5.2,
    Currency.EUR: 5.7,
}

SCALE_FACTORS = {
    Scale.UNIT: 1,
    Scale.THOUSANDS: 1_000,
    Scale.MILLIONS: 1_000_000,
}

CURRENCY_SYMBOLS = {
    Currency.BRL: "R$",
    Currency.USD: "US$",
    Currency.EUR: "€",
}

SCALE_LABELS = {
    Scale.UNIT: "",
    Scale.THOUSANDS: " (mil)",
    Scale.MILLIONS: " (mi)",
}


def convert_currency(value: float, from_currency: Currency, to_currency: Currency) -> float:
    if from_currency == to_currency:
        return value
    brl_value = value * EXCHANGE_RATES[from_currency]
    return brl_value / EXCHANGE_RATES[to_currency]


def convert_scale(value: float, from_scale: Scale, to_scale: Scale) -> float:
    if from_scale == to_scale:
        return value
    base_value = value * SCALE_FACTORS[from_scale]
    return base_value / SCALE_FACTORS[to_scale]


def apply_conversion(
    value: float,
    from_currency: Currency = Currency.BRL,
    to_currency: Currency = Currency.BRL,
    from_scale: Scale = Scale.UNIT,
    to_scale: Scale = Scale.UNIT,
) -> float:
    converted = convert_currency(value, from_currency, to_currency)
    converted = convert_scale(converted, from_scale, to_scale)
    return converted


def format_value(
    value: float,
    currency: Currency = Currency.BRL,
    scale: Scale = Scale.UNIT,
    decimals: int = 2,
) -> str:
    symbol = CURRENCY_SYMBOLS[currency]
    label = SCALE_LABELS[scale]
    formatted = f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{symbol} {formatted}{label}"


def convert_dict_values(
    data: Dict[str, Any],
    from_currency: Currency = Currency.BRL,
    to_currency: Currency = Currency.BRL,
    from_scale: Scale = Scale.UNIT,
    to_scale: Scale = Scale.UNIT,
) -> Dict[str, Any]:
    result = {}
    for key, value in data.items():
        if isinstance(value, dict):
            result[key] = convert_dict_values(value, from_currency, to_currency, from_scale, to_scale)
        elif isinstance(value, (int, float)):
            result[key] = apply_conversion(value, from_currency, to_currency, from_scale, to_scale)
        else:
            result[key] = value
    return result