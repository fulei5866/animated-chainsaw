"""
Financial ratios and metrics calculations.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def current_ratio(current_assets: float, current_liabilities: float) -> float:
    """
    Calculate current ratio (liquidity measure).
    
    Formula: Current Ratio = Current Assets / Current Liabilities
    
    Args:
        current_assets: Total current assets
        current_liabilities: Total current liabilities
        
    Returns:
        Current ratio
        
    Example:
        >>> current_ratio(50000, 25000)
        2.0
    """
    if current_liabilities == 0:
        raise ValueError("Current liabilities cannot be zero")
    
    ratio = current_assets / current_liabilities
    logger.debug(f"Current ratio: {current_assets}/{current_liabilities} = {ratio}")
    return round(ratio, 2)


def quick_ratio(
    current_assets: float,
    inventory: float,
    current_liabilities: float
) -> float:
    """
    Calculate quick ratio (acid-test ratio).
    
    Formula: Quick Ratio = (Current Assets - Inventory) / Current Liabilities
    
    Args:
        current_assets: Total current assets
        inventory: Inventory value
        current_liabilities: Total current liabilities
        
    Returns:
        Quick ratio
        
    Example:
        >>> quick_ratio(50000, 10000, 25000)
        1.6
    """
    if current_liabilities == 0:
        raise ValueError("Current liabilities cannot be zero")
    
    ratio = (current_assets - inventory) / current_liabilities
    logger.debug(f"Quick ratio: ({current_assets}-{inventory})/{current_liabilities} = {ratio}")
    return round(ratio, 2)


def debt_to_equity(total_debt: float, total_equity: float) -> float:
    """
    Calculate debt-to-equity ratio.
    
    Formula: D/E = Total Debt / Total Equity
    
    Args:
        total_debt: Total debt
        total_equity: Total shareholder equity
        
    Returns:
        Debt-to-equity ratio
        
    Example:
        >>> debt_to_equity(100000, 200000)
        0.5
    """
    if total_equity == 0:
        raise ValueError("Total equity cannot be zero")
    
    ratio = total_debt / total_equity
    logger.debug(f"Debt-to-equity ratio: {total_debt}/{total_equity} = {ratio}")
    return round(ratio, 2)


def return_on_investment(gain: float, cost: float) -> float:
    """
    Calculate return on investment (ROI).
    
    Formula: ROI = (Gain - Cost) / Cost × 100%
    
    Args:
        gain: Investment gain/return
        cost: Investment cost
        
    Returns:
        ROI as percentage
        
    Example:
        >>> return_on_investment(12000, 10000)
        20.0
    """
    if cost == 0:
        raise ValueError("Investment cost cannot be zero")
    
    roi = ((gain - cost) / cost) * 100
    logger.debug(f"ROI: ({gain}-{cost})/{cost} = {roi}%")
    return round(roi, 2)


def return_on_equity(net_income: float, shareholder_equity: float) -> float:
    """
    Calculate return on equity (ROE).
    
    Formula: ROE = Net Income / Shareholder Equity × 100%
    
    Args:
        net_income: Net income
        shareholder_equity: Total shareholder equity
        
    Returns:
        ROE as percentage
        
    Example:
        >>> return_on_equity(50000, 250000)
        20.0
    """
    if shareholder_equity == 0:
        raise ValueError("Shareholder equity cannot be zero")
    
    roe = (net_income / shareholder_equity) * 100
    logger.debug(f"ROE: {net_income}/{shareholder_equity} = {roe}%")
    return round(roe, 2)


def return_on_assets(net_income: float, total_assets: float) -> float:
    """
    Calculate return on assets (ROA).
    
    Formula: ROA = Net Income / Total Assets × 100%
    
    Args:
        net_income: Net income
        total_assets: Total assets
        
    Returns:
        ROA as percentage
        
    Example:
        >>> return_on_assets(50000, 500000)
        10.0
    """
    if total_assets == 0:
        raise ValueError("Total assets cannot be zero")
    
    roa = (net_income / total_assets) * 100
    logger.debug(f"ROA: {net_income}/{total_assets} = {roa}%")
    return round(roa, 2)


def profit_margin(net_income: float, revenue: float) -> float:
    """
    Calculate profit margin.
    
    Formula: Profit Margin = Net Income / Revenue × 100%
    
    Args:
        net_income: Net income
        revenue: Total revenue
        
    Returns:
        Profit margin as percentage
        
    Example:
        >>> profit_margin(25000, 100000)
        25.0
    """
    if revenue == 0:
        raise ValueError("Revenue cannot be zero")
    
    margin = (net_income / revenue) * 100
    logger.debug(f"Profit margin: {net_income}/{revenue} = {margin}%")
    return round(margin, 2)


def gross_profit_margin(gross_profit: float, revenue: float) -> float:
    """
    Calculate gross profit margin.
    
    Formula: Gross Profit Margin = Gross Profit / Revenue × 100%
    
    Args:
        gross_profit: Gross profit
        revenue: Total revenue
        
    Returns:
        Gross profit margin as percentage
        
    Example:
        >>> gross_profit_margin(40000, 100000)
        40.0
    """
    if revenue == 0:
        raise ValueError("Revenue cannot be zero")
    
    margin = (gross_profit / revenue) * 100
    logger.debug(f"Gross profit margin: {gross_profit}/{revenue} = {margin}%")
    return round(margin, 2)


def operating_margin(operating_income: float, revenue: float) -> float:
    """
    Calculate operating margin.
    
    Formula: Operating Margin = Operating Income / Revenue × 100%
    
    Args:
        operating_income: Operating income
        revenue: Total revenue
        
    Returns:
        Operating margin as percentage
        
    Example:
        >>> operating_margin(30000, 100000)
        30.0
    """
    if revenue == 0:
        raise ValueError("Revenue cannot be zero")
    
    margin = (operating_income / revenue) * 100
    logger.debug(f"Operating margin: {operating_income}/{revenue} = {margin}%")
    return round(margin, 2)


def earnings_per_share(net_income: float, outstanding_shares: float) -> float:
    """
    Calculate earnings per share (EPS).
    
    Formula: EPS = Net Income / Outstanding Shares
    
    Args:
        net_income: Net income
        outstanding_shares: Number of outstanding shares
        
    Returns:
        Earnings per share
        
    Example:
        >>> earnings_per_share(100000, 10000)
        10.0
    """
    if outstanding_shares == 0:
        raise ValueError("Outstanding shares cannot be zero")
    
    eps = net_income / outstanding_shares
    logger.debug(f"EPS: {net_income}/{outstanding_shares} = {eps}")
    return round(eps, 2)


def price_to_earnings(stock_price: float, earnings_per_share: float) -> float:
    """
    Calculate price-to-earnings ratio (P/E).
    
    Formula: P/E = Stock Price / Earnings Per Share
    
    Args:
        stock_price: Current stock price
        earnings_per_share: Earnings per share
        
    Returns:
        P/E ratio
        
    Example:
        >>> price_to_earnings(150, 10)
        15.0
    """
    if earnings_per_share == 0:
        raise ValueError("Earnings per share cannot be zero")
    
    pe_ratio = stock_price / earnings_per_share
    logger.debug(f"P/E ratio: {stock_price}/{earnings_per_share} = {pe_ratio}")
    return round(pe_ratio, 2)
