"""Financial tools module for core financial calculations."""

from .currency import CurrencyConverter, get_exchange_rate, convert
from .interest import (
    simple_interest,
    compound_interest,
    present_value,
    future_value,
    annuity_payment
)
from .ratios import (
    current_ratio,
    quick_ratio,
    debt_to_equity,
    return_on_investment,
    return_on_equity,
    profit_margin
)
from .tax import calculate_income_tax, calculate_sales_tax, calculate_capital_gains_tax

__all__ = [
    "CurrencyConverter",
    "get_exchange_rate",
    "convert",
    "simple_interest",
    "compound_interest",
    "present_value",
    "future_value",
    "annuity_payment",
    "current_ratio",
    "quick_ratio",
    "debt_to_equity",
    "return_on_investment",
    "return_on_equity",
    "profit_margin",
    "calculate_income_tax",
    "calculate_sales_tax",
    "calculate_capital_gains_tax",
]
