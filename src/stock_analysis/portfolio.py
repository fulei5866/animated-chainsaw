"""
Portfolio management and optimization.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class Position:
    """Represents a stock position in a portfolio."""
    symbol: str
    quantity: int
    purchase_price: float
    purchase_date: str
    current_price: Optional[float] = None
    
    def market_value(self) -> float:
        """Calculate current market value of position."""
        price = self.current_price or self.purchase_price
        return self.quantity * price
    
    def cost_basis(self) -> float:
        """Calculate cost basis of position."""
        return self.quantity * self.purchase_price
    
    def unrealized_gain_loss(self) -> float:
        """Calculate unrealized gain/loss."""
        if self.current_price is None:
            return 0.0
        return self.market_value() - self.cost_basis()
    
    def return_percentage(self) -> float:
        """Calculate return percentage."""
        if self.current_price is None:
            return 0.0
        return ((self.current_price - self.purchase_price) / self.purchase_price) * 100


class Portfolio:
    """Manages a portfolio of stock positions."""
    
    def __init__(self, name: str = "My Portfolio"):
        """
        Initialize portfolio.
        
        Args:
            name: Portfolio name
        """
        self.name = name
        self.positions: List[Position] = []
        self.cash_balance: float = 0.0
        self.transactions: List[Dict] = []
    
    def add_cash(self, amount: float) -> None:
        """
        Add cash to portfolio.
        
        Args:
            amount: Cash amount to add
        """
        if amount < 0:
            raise ValueError("Amount must be positive")
        
        self.cash_balance += amount
        self.transactions.append({
            'type': 'deposit',
            'amount': amount,
            'timestamp': datetime.now().isoformat()
        })
        logger.info(f"Added ${amount:.2f} cash to portfolio")
    
    def add_stock(
        self,
        symbol: str,
        quantity: int,
        price: float,
        date: Optional[str] = None
    ) -> None:
        """
        Add a stock position to portfolio.
        
        Args:
            symbol: Stock ticker symbol
            quantity: Number of shares
            price: Purchase price per share
            date: Purchase date (defaults to today)
        """
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if price <= 0:
            raise ValueError("Price must be positive")
        
        cost = quantity * price
        if cost > self.cash_balance:
            raise ValueError("Insufficient cash balance")
        
        purchase_date = date or datetime.now().strftime("%Y-%m-%d")
        position = Position(symbol, quantity, price, purchase_date)
        
        # Check if we already have this stock
        existing = self.get_position(symbol)
        if existing:
            # Average down/up the position
            total_shares = existing.quantity + quantity
            total_cost = existing.cost_basis() + cost
            existing.quantity = total_shares
            existing.purchase_price = total_cost / total_shares
        else:
            self.positions.append(position)
        
        self.cash_balance -= cost
        self.transactions.append({
            'type': 'buy',
            'symbol': symbol,
            'quantity': quantity,
            'price': price,
            'cost': cost,
            'timestamp': purchase_date
        })
        
        logger.info(f"Bought {quantity} shares of {symbol} at ${price:.2f}")
    
    def sell_stock(self, symbol: str, quantity: int, price: float) -> float:
        """
        Sell a stock position.
        
        Args:
            symbol: Stock ticker symbol
            quantity: Number of shares to sell
            price: Sale price per share
            
        Returns:
            Realized gain/loss
        """
        position = self.get_position(symbol)
        if not position:
            raise ValueError(f"No position found for {symbol}")
        if quantity > position.quantity:
            raise ValueError(f"Cannot sell {quantity} shares, only have {position.quantity}")
        
        proceeds = quantity * price
        cost_basis = (position.purchase_price * quantity)
        realized_gain = proceeds - cost_basis
        
        if quantity == position.quantity:
            self.positions.remove(position)
        else:
            position.quantity -= quantity
        
        self.cash_balance += proceeds
        self.transactions.append({
            'type': 'sell',
            'symbol': symbol,
            'quantity': quantity,
            'price': price,
            'proceeds': proceeds,
            'realized_gain': realized_gain,
            'timestamp': datetime.now().isoformat()
        })
        
        logger.info(
            f"Sold {quantity} shares of {symbol} at ${price:.2f}, "
            f"realized gain: ${realized_gain:.2f}"
        )
        return realized_gain
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """Get position by symbol."""
        for position in self.positions:
            if position.symbol == symbol:
                return position
        return None
    
    def update_prices(self, prices: Dict[str, float]) -> None:
        """
        Update current prices for all positions.
        
        Args:
            prices: Dictionary of symbol -> current_price
        """
        for position in self.positions:
            if position.symbol in prices:
                position.current_price = prices[position.symbol]
        logger.debug("Updated portfolio prices")
    
    def total_market_value(self) -> float:
        """Calculate total market value of portfolio."""
        return sum(pos.market_value() for pos in self.positions) + self.cash_balance
    
    def total_cost_basis(self) -> float:
        """Calculate total cost basis."""
        return sum(pos.cost_basis() for pos in self.positions)
    
    def total_return(self) -> float:
        """Calculate total portfolio return."""
        market_value = self.total_market_value()
        cost_basis = self.total_cost_basis()
        if cost_basis == 0:
            return 0.0
        return ((market_value - cost_basis) / cost_basis) * 100
    
    def get_summary(self) -> Dict:
        """Get portfolio summary."""
        return {
            'name': self.name,
            'cash_balance': round(self.cash_balance, 2),
            'positions_count': len(self.positions),
            'total_market_value': round(self.total_market_value(), 2),
            'total_cost_basis': round(self.total_cost_basis(), 2),
            'total_return': round(self.total_return(), 2),
            'positions': [
                {
                    'symbol': pos.symbol,
                    'quantity': pos.quantity,
                    'purchase_price': pos.purchase_price,
                    'current_price': pos.current_price,
                    'market_value': round(pos.market_value(), 2),
                    'return_pct': round(pos.return_percentage(), 2)
                }
                for pos in self.positions
            ]
        }
