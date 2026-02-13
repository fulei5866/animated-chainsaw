"""Tests for financial tools module."""
import pytest
from src.financial_tools import interest, ratios, currency

def test_simple_interest():
    result = interest.simple_interest(1000, 0.05, 2)
    assert result == 100.0

def test_compound_interest():
    result = interest.compound_interest(1000, 0.05, 2, 1)
    assert result > 1100.0

def test_current_ratio():
    result = ratios.current_ratio(50000, 25000)
    assert result == 2.0

def test_currency_converter():
    converter = currency.CurrencyConverter()
    converter.update_rates()
    rate = converter.get_rate('USD', 'USD')
    assert rate == 1.0
