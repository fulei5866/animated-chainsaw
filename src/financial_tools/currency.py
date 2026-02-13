"""
Currency conversion and exchange rate management.
"""

from typing import Dict, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class CurrencyConverter:
    """Handles currency conversion and exchange rate management."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the currency converter.
        
        Args:
            api_key: API key for exchange rate service (optional)
        """
        self.api_key = api_key
        self._exchange_rates: Dict[str, float] = {}
        self._last_update: Optional[datetime] = None
        self._cache_duration = timedelta(hours=1)
    
    def update_rates(self) -> None:
        """Fetch and update exchange rates from API."""
        # Placeholder for actual API integration
        # In production, this would call an exchange rate API
        logger.info("Updating exchange rates")
        self._exchange_rates = {
            "USD": 1.0,
            "EUR": 0.85,
            "GBP": 0.73,
            "JPY": 110.0,
            "CNY": 6.45,
            "AUD": 1.35,
            "CAD": 1.25,
            "CHF": 0.92,
        }
        self._last_update = datetime.now()
    
    def get_rate(self, from_currency: str, to_currency: str) -> float:
        """
        Get exchange rate between two currencies.
        
        Args:
            from_currency: Source currency code (e.g., 'USD')
            to_currency: Target currency code (e.g., 'EUR')
            
        Returns:
            Exchange rate
            
        Raises:
            ValueError: If currency codes are invalid
        """
        if not self._exchange_rates or self._is_cache_expired():
            self.update_rates()
        
        if from_currency not in self._exchange_rates:
            raise ValueError(f"Unsupported currency: {from_currency}")
        if to_currency not in self._exchange_rates:
            raise ValueError(f"Unsupported currency: {to_currency}")
        
        # Convert through USD as base currency
        from_rate = self._exchange_rates[from_currency]
        to_rate = self._exchange_rates[to_currency]
        
        rate = to_rate / from_rate
        logger.debug(f"Exchange rate {from_currency} to {to_currency}: {rate}")
        return rate
    
    def convert(self, amount: float, from_currency: str, to_currency: str) -> float:
        """
        Convert amount from one currency to another.
        
        Args:
            amount: Amount to convert
            from_currency: Source currency code
            to_currency: Target currency code
            
        Returns:
            Converted amount
        """
        if from_currency == to_currency:
            return amount
        
        rate = self.get_rate(from_currency, to_currency)
        converted = amount * rate
        logger.info(f"Converted {amount} {from_currency} to {converted:.2f} {to_currency}")
        return round(converted, 2)
    
    def _is_cache_expired(self) -> bool:
        """Check if exchange rate cache has expired."""
        if not self._last_update:
            return True
        return datetime.now() - self._last_update > self._cache_duration
    
    def get_supported_currencies(self) -> list:
        """
        Get list of supported currency codes.
        
        Returns:
            List of currency codes
        """
        if not self._exchange_rates:
            self.update_rates()
        return list(self._exchange_rates.keys())


# Module-level convenience functions
_default_converter = CurrencyConverter()


def get_exchange_rate(from_currency: str, to_currency: str) -> float:
    """
    Get exchange rate between two currencies using default converter.
    
    Args:
        from_currency: Source currency code
        to_currency: Target currency code
        
    Returns:
        Exchange rate
    """
    return _default_converter.get_rate(from_currency, to_currency)


def convert(amount: float, from_currency: str, to_currency: str) -> float:
    """
    Convert amount between currencies using default converter.
    
    Args:
        amount: Amount to convert
        from_currency: Source currency code
        to_currency: Target currency code
        
    Returns:
        Converted amount
    """
    return _default_converter.convert(amount, from_currency, to_currency)
