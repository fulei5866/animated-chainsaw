"""
Interest calculations and time value of money functions.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def simple_interest(principal: float, rate: float, time: float) -> float:
    """
    Calculate simple interest.
    
    Formula: I = P × r × t
    
    Args:
        principal: Initial principal amount
        rate: Annual interest rate (as decimal, e.g., 0.05 for 5%)
        time: Time period in years
        
    Returns:
        Interest amount
        
    Example:
        >>> simple_interest(1000, 0.05, 2)
        100.0
    """
    if principal < 0 or rate < 0 or time < 0:
        raise ValueError("All parameters must be non-negative")
    
    interest = principal * rate * time
    logger.debug(f"Simple interest: P={principal}, r={rate}, t={time}, I={interest}")
    return round(interest, 2)


def compound_interest(
    principal: float,
    rate: float,
    time: float,
    frequency: int = 1
) -> float:
    """
    Calculate compound interest and return future value.
    
    Formula: FV = P × (1 + r/n)^(n×t)
    
    Args:
        principal: Initial principal amount
        rate: Annual interest rate (as decimal)
        time: Time period in years
        frequency: Compounding frequency per year (1=annual, 12=monthly, 365=daily)
        
    Returns:
        Future value including principal and interest
        
    Example:
        >>> compound_interest(1000, 0.05, 2, 12)
        1104.94
    """
    if principal < 0 or rate < 0 or time < 0 or frequency <= 0:
        raise ValueError("Invalid parameters for compound interest")
    
    future_value = principal * (1 + rate / frequency) ** (frequency * time)
    logger.debug(
        f"Compound interest: P={principal}, r={rate}, t={time}, "
        f"n={frequency}, FV={future_value}"
    )
    return round(future_value, 2)


def present_value(future_value: float, rate: float, time: float) -> float:
    """
    Calculate present value of a future amount.
    
    Formula: PV = FV / (1 + r)^t
    
    Args:
        future_value: Future value amount
        rate: Discount rate (as decimal)
        time: Time period in years
        
    Returns:
        Present value
        
    Example:
        >>> present_value(1100, 0.05, 2)
        997.73
    """
    if future_value < 0 or rate < 0 or time < 0:
        raise ValueError("All parameters must be non-negative")
    
    pv = future_value / ((1 + rate) ** time)
    logger.debug(f"Present value: FV={future_value}, r={rate}, t={time}, PV={pv}")
    return round(pv, 2)


def future_value(present_value: float, rate: float, time: float) -> float:
    """
    Calculate future value of a present amount.
    
    Formula: FV = PV × (1 + r)^t
    
    Args:
        present_value: Present value amount
        rate: Interest rate (as decimal)
        time: Time period in years
        
    Returns:
        Future value
        
    Example:
        >>> future_value(1000, 0.05, 2)
        1102.5
    """
    if present_value < 0 or rate < 0 or time < 0:
        raise ValueError("All parameters must be non-negative")
    
    fv = present_value * ((1 + rate) ** time)
    logger.debug(f"Future value: PV={present_value}, r={rate}, t={time}, FV={fv}")
    return round(fv, 2)


def annuity_payment(
    present_value: float,
    rate: float,
    periods: int
) -> float:
    """
    Calculate periodic payment for an annuity (loan payment).
    
    Formula: PMT = PV × [r × (1 + r)^n] / [(1 + r)^n - 1]
    
    Args:
        present_value: Loan amount or present value
        rate: Interest rate per period (as decimal)
        periods: Number of payment periods
        
    Returns:
        Payment amount per period
        
    Example:
        >>> annuity_payment(10000, 0.05/12, 60)
        188.71
    """
    if present_value < 0 or rate < 0 or periods <= 0:
        raise ValueError("Invalid parameters for annuity payment")
    
    if rate == 0:
        return present_value / periods
    
    payment = present_value * (rate * (1 + rate) ** periods) / ((1 + rate) ** periods - 1)
    logger.debug(
        f"Annuity payment: PV={present_value}, r={rate}, "
        f"n={periods}, PMT={payment}"
    )
    return round(payment, 2)


def effective_annual_rate(nominal_rate: float, frequency: int) -> float:
    """
    Calculate effective annual rate from nominal rate.
    
    Formula: EAR = (1 + r/n)^n - 1
    
    Args:
        nominal_rate: Nominal annual interest rate (as decimal)
        frequency: Compounding frequency per year
        
    Returns:
        Effective annual rate
        
    Example:
        >>> effective_annual_rate(0.05, 12)
        0.0512
    """
    if nominal_rate < 0 or frequency <= 0:
        raise ValueError("Invalid parameters for effective annual rate")
    
    ear = (1 + nominal_rate / frequency) ** frequency - 1
    logger.debug(f"Effective annual rate: r={nominal_rate}, n={frequency}, EAR={ear}")
    return round(ear, 4)
