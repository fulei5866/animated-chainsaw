"""Tests for stock analysis module."""
import pytest
from src.stock_analysis import indicators, portfolio

def test_moving_average():
    prices = [100, 102, 101, 103, 105]
    ma = indicators.moving_average(prices, 3)
    assert ma[-1] == 103.0

def test_rsi():
    prices = [44, 44.34, 44.09, 43.61, 44.33, 44, 43.5, 43.9, 44.2, 44.5, 44.8, 45, 45.2, 44.9, 44.6]
    rsi = indicators.calculate_rsi(prices, 14)
    assert rsi is not None
    assert 0 <= rsi <= 100

def test_portfolio():
    p = portfolio.Portfolio()
    p.add_cash(10000)
    assert p.cash_balance == 10000
    p.add_stock("AAPL", 10, 150)
    assert len(p.positions) == 1
