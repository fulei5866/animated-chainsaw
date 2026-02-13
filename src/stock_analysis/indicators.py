"""
Technical indicators for stock analysis.
"""

import logging
from typing import List, Tuple, Optional
import statistics

logger = logging.getLogger(__name__)


def moving_average(prices: List[float], period: int = 20) -> List[float]:
    """
    Calculate simple moving average (SMA).
    
    Args:
        prices: List of prices
        period: Number of periods for moving average
        
    Returns:
        List of moving average values
        
    Example:
        >>> moving_average([100, 102, 101, 103, 105], 3)
        [None, None, 101.0, 102.0, 103.0]
    """
    if period <= 0:
        raise ValueError("Period must be positive")
    if len(prices) < period:
        logger.warning(f"Not enough data points for MA({period})")
        return [None] * len(prices)
    
    ma_values = [None] * (period - 1)
    
    for i in range(period - 1, len(prices)):
        window = prices[i - period + 1:i + 1]
        ma = sum(window) / period
        ma_values.append(round(ma, 2))
    
    logger.debug(f"Calculated MA({period}) for {len(prices)} prices")
    return ma_values


def exponential_moving_average(
    prices: List[float],
    period: int = 12,
    smoothing: float = 2.0
) -> List[float]:
    """
    Calculate exponential moving average (EMA).
    
    Args:
        prices: List of prices
        period: Number of periods
        smoothing: Smoothing factor (default: 2)
        
    Returns:
        List of EMA values
    """
    if period <= 0:
        raise ValueError("Period must be positive")
    if len(prices) < period:
        return [None] * len(prices)
    
    multiplier = smoothing / (period + 1)
    ema_values = [None] * (period - 1)
    
    # Initial EMA is SMA
    initial_sma = sum(prices[:period]) / period
    ema_values.append(initial_sma)
    
    # Calculate EMA for remaining values
    for i in range(period, len(prices)):
        ema = (prices[i] * multiplier) + (ema_values[-1] * (1 - multiplier))
        ema_values.append(round(ema, 2))
    
    logger.debug(f"Calculated EMA({period}) for {len(prices)} prices")
    return ema_values


def calculate_rsi(prices: List[float], period: int = 14) -> Optional[float]:
    """
    Calculate Relative Strength Index (RSI).
    
    Args:
        prices: List of prices
        period: RSI period (typically 14)
        
    Returns:
        RSI value (0-100) or None if insufficient data
        
    Example:
        >>> calculate_rsi([44, 44.34, 44.09, 43.61, 44.33], 4)
        50.0
    """
    if len(prices) < period + 1:
        logger.warning(f"Not enough data for RSI({period})")
        return None
    
    # Calculate price changes
    changes = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    
    gains = [change if change > 0 else 0 for change in changes]
    losses = [abs(change) if change < 0 else 0 for change in changes]
    
    # Calculate average gain and loss
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    
    if avg_loss == 0:
        return 100.0
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    logger.debug(f"RSI({period}): {rsi:.2f}")
    return round(rsi, 2)


def calculate_macd(
    prices: List[float],
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9
) -> Tuple[List[float], List[float], List[float]]:
    """
    Calculate MACD (Moving Average Convergence Divergence).
    
    Args:
        prices: List of prices
        fast_period: Fast EMA period
        slow_period: Slow EMA period
        signal_period: Signal line period
        
    Returns:
        Tuple of (MACD line, signal line, histogram)
    """
    fast_ema = exponential_moving_average(prices, fast_period)
    slow_ema = exponential_moving_average(prices, slow_period)
    
    # Calculate MACD line
    macd_line = []
    for i in range(len(prices)):
        if fast_ema[i] is not None and slow_ema[i] is not None:
            macd_line.append(round(fast_ema[i] - slow_ema[i], 2))
        else:
            macd_line.append(None)
    
    # Calculate signal line (EMA of MACD)
    macd_values = [v for v in macd_line if v is not None]
    signal_ema = exponential_moving_average(macd_values, signal_period)
    
    # Pad signal line to match length
    signal_line = [None] * (len(macd_line) - len(signal_ema)) + signal_ema
    
    # Calculate histogram
    histogram = []
    for i in range(len(macd_line)):
        if macd_line[i] is not None and signal_line[i] is not None:
            histogram.append(round(macd_line[i] - signal_line[i], 2))
        else:
            histogram.append(None)
    
    logger.debug(f"Calculated MACD({fast_period},{slow_period},{signal_period})")
    return macd_line, signal_line, histogram


def bollinger_bands(
    prices: List[float],
    period: int = 20,
    std_dev: float = 2.0
) -> Tuple[List[float], List[float], List[float]]:
    """
    Calculate Bollinger Bands.
    
    Args:
        prices: List of prices
        period: Moving average period
        std_dev: Number of standard deviations
        
    Returns:
        Tuple of (upper band, middle band, lower band)
    """
    middle_band = moving_average(prices, period)
    upper_band = []
    lower_band = []
    
    for i in range(len(prices)):
        if middle_band[i] is None:
            upper_band.append(None)
            lower_band.append(None)
        else:
            window = prices[max(0, i - period + 1):i + 1]
            std = statistics.stdev(window) if len(window) > 1 else 0
            upper_band.append(round(middle_band[i] + (std * std_dev), 2))
            lower_band.append(round(middle_band[i] - (std * std_dev), 2))
    
    logger.debug(f"Calculated Bollinger Bands({period}, {std_dev})")
    return upper_band, middle_band, lower_band


def calculate_volatility(prices: List[float], period: int = 20) -> Optional[float]:
    """
    Calculate historical volatility (standard deviation of returns).
    
    Args:
        prices: List of prices
        period: Period for calculation
        
    Returns:
        Volatility as percentage or None
    """
    if len(prices) < period + 1:
        return None
    
    # Calculate returns
    returns = [(prices[i] - prices[i - 1]) / prices[i - 1] 
               for i in range(1, len(prices))]
    
    recent_returns = returns[-period:]
    volatility = statistics.stdev(recent_returns) * 100
    
    logger.debug(f"Volatility({period}): {volatility:.2f}%")
    return round(volatility, 2)
