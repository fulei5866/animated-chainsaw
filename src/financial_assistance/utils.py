"""Utility functions."""
from datetime import datetime

def format_currency(amount, currency="USD"):
    """Format amount as currency."""
    symbol = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}.get(currency, "$")
    return f"{symbol}{amount:,.2f}"

def parse_date(date_str, format="%Y-%m-%d"):
    """Parse date string."""
    return datetime.strptime(date_str, format)

def calculate_percentage(part, whole):
    """Calculate percentage."""
    if whole == 0: return 0
    return (part / whole) * 100
