"""
Tax calculation functions.
"""

import logging
from typing import List, Tuple, Optional

logger = logging.getLogger(__name__)


def calculate_income_tax(
    income: float,
    tax_brackets: Optional[List[Tuple[float, float]]] = None
) -> float:
    """
    Calculate income tax based on progressive tax brackets.
    
    Args:
        income: Taxable income
        tax_brackets: List of (upper_limit, rate) tuples
                     Default uses sample US tax brackets
        
    Returns:
        Total tax amount
        
    Example:
        >>> calculate_income_tax(50000)
        6617.5
    """
    if income < 0:
        raise ValueError("Income cannot be negative")
    
    # Default US-style progressive tax brackets (simplified)
    if tax_brackets is None:
        tax_brackets = [
            (10275, 0.10),      # 10% up to $10,275
            (41775, 0.12),      # 12% from $10,276 to $41,775
            (89075, 0.22),      # 22% from $41,776 to $89,075
            (170050, 0.24),     # 24% from $89,076 to $170,050
            (215950, 0.32),     # 32% from $170,051 to $215,950
            (539900, 0.35),     # 35% from $215,951 to $539,900
            (float('inf'), 0.37)  # 37% above $539,900
        ]
    
    tax = 0.0
    previous_limit = 0.0
    
    for upper_limit, rate in tax_brackets:
        if income <= previous_limit:
            break
        
        taxable_in_bracket = min(income, upper_limit) - previous_limit
        tax += taxable_in_bracket * rate
        previous_limit = upper_limit
        
        logger.debug(
            f"Bracket: {previous_limit}-{upper_limit}, "
            f"Rate: {rate}, Tax: {taxable_in_bracket * rate}"
        )
    
    logger.info(f"Income tax calculated: Income={income}, Tax={tax}")
    return round(tax, 2)


def calculate_sales_tax(amount: float, tax_rate: float) -> float:
    """
    Calculate sales tax.
    
    Args:
        amount: Purchase amount
        tax_rate: Sales tax rate (as decimal, e.g., 0.08 for 8%)
        
    Returns:
        Sales tax amount
        
    Example:
        >>> calculate_sales_tax(100, 0.08)
        8.0
    """
    if amount < 0:
        raise ValueError("Amount cannot be negative")
    if tax_rate < 0 or tax_rate > 1:
        raise ValueError("Tax rate must be between 0 and 1")
    
    tax = amount * tax_rate
    logger.debug(f"Sales tax: {amount} × {tax_rate} = {tax}")
    return round(tax, 2)


def calculate_capital_gains_tax(
    purchase_price: float,
    sale_price: float,
    short_term_rate: float = 0.22,
    long_term_rate: float = 0.15,
    is_long_term: bool = True
) -> Tuple[float, float]:
    """
    Calculate capital gains tax.
    
    Args:
        purchase_price: Original purchase price
        sale_price: Sale price
        short_term_rate: Short-term capital gains tax rate
        long_term_rate: Long-term capital gains tax rate
        is_long_term: Whether holding period qualifies for long-term rate
        
    Returns:
        Tuple of (capital_gain, tax_amount)
        
    Example:
        >>> calculate_capital_gains_tax(10000, 15000, is_long_term=True)
        (5000.0, 750.0)
    """
    if purchase_price < 0 or sale_price < 0:
        raise ValueError("Prices cannot be negative")
    
    capital_gain = sale_price - purchase_price
    
    if capital_gain <= 0:
        logger.info("No capital gain, no tax owed")
        return (round(capital_gain, 2), 0.0)
    
    tax_rate = long_term_rate if is_long_term else short_term_rate
    tax = capital_gain * tax_rate
    
    logger.info(
        f"Capital gains tax: Gain={capital_gain}, "
        f"Rate={tax_rate} ({'long-term' if is_long_term else 'short-term'}), "
        f"Tax={tax}"
    )
    
    return (round(capital_gain, 2), round(tax, 2))


def calculate_property_tax(
    assessed_value: float,
    mill_rate: float
) -> float:
    """
    Calculate property tax.
    
    Args:
        assessed_value: Assessed property value
        mill_rate: Tax rate in mills (1 mill = 0.001)
        
    Returns:
        Property tax amount
        
    Example:
        >>> calculate_property_tax(300000, 25)
        7500.0
    """
    if assessed_value < 0:
        raise ValueError("Assessed value cannot be negative")
    if mill_rate < 0:
        raise ValueError("Mill rate cannot be negative")
    
    tax = assessed_value * (mill_rate / 1000)
    logger.debug(f"Property tax: {assessed_value} × {mill_rate}/1000 = {tax}")
    return round(tax, 2)


def calculate_payroll_tax(
    gross_salary: float,
    social_security_rate: float = 0.062,
    medicare_rate: float = 0.0145,
    unemployment_rate: float = 0.006
) -> dict:
    """
    Calculate payroll taxes.
    
    Args:
        gross_salary: Gross salary amount
        social_security_rate: Social security tax rate
        medicare_rate: Medicare tax rate
        unemployment_rate: Unemployment tax rate
        
    Returns:
        Dictionary with breakdown of payroll taxes
        
    Example:
        >>> calculate_payroll_tax(50000)
        {'social_security': 3100.0, 'medicare': 725.0, 'unemployment': 300.0, 'total': 4125.0}
    """
    if gross_salary < 0:
        raise ValueError("Gross salary cannot be negative")
    
    social_security_tax = gross_salary * social_security_rate
    medicare_tax = gross_salary * medicare_rate
    unemployment_tax = gross_salary * unemployment_rate
    total_tax = social_security_tax + medicare_tax + unemployment_tax
    
    result = {
        'social_security': round(social_security_tax, 2),
        'medicare': round(medicare_tax, 2),
        'unemployment': round(unemployment_tax, 2),
        'total': round(total_tax, 2)
    }
    
    logger.info(f"Payroll taxes calculated: {result}")
    return result
