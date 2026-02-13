"""
Example: Stock Analysis

This example demonstrates how to use stock analysis features.
"""

from src.stock_analysis import indicators, portfolio

def main():
    print("=" * 60)
    print("Stock Analysis Example")
    print("=" * 60)
    
    # Sample stock prices
    prices = [100, 102, 101, 103, 105, 104, 106, 108, 107, 110, 
              112, 111, 113, 115, 114, 116, 118, 117, 119, 121]
    
    print(f"\nSample prices (last 20 days): {prices[:5]}...{prices[-5:]}")
    
    # Calculate moving average
    print("\n" + "-" * 60)
    print("Technical Indicators")
    print("-" * 60)
    
    ma_5 = indicators.moving_average(prices, period=5)
    print(f"\n5-day Moving Average (last 5): {[v for v in ma_5[-5:] if v]}")
    
    # Calculate RSI
    rsi = indicators.calculate_rsi(prices, period=14)
    print(f"\nRSI (14-period): {rsi}")
    
    # Calculate MACD
    macd_line, signal_line, histogram = indicators.calculate_macd(prices)
    print(f"\nMACD (last value):")
    print(f"  MACD Line: {macd_line[-1]}")
    print(f"  Signal Line: {signal_line[-1]}")
    print(f"  Histogram: {histogram[-1]}")
    
    # Portfolio management
    print("\n" + "-" * 60)
    print("Portfolio Management")
    print("-" * 60)
    
    my_portfolio = portfolio.Portfolio("My Investment Portfolio")
    
    # Add cash
    my_portfolio.add_cash(10000.00)
    print(f"\nInitial cash: ${my_portfolio.cash_balance:,.2f}")
    
    # Buy stocks
    my_portfolio.add_stock("AAPL", 10, 150.00)
    my_portfolio.add_stock("GOOGL", 5, 2800.00)
    print("\nPurchased stocks:")
    print("  10 shares of AAPL at $150.00")
    print("  5 shares of GOOGL at $2,800.00")
    
    # Update prices
    current_prices = {"AAPL": 165.00, "GOOGL": 2900.00}
    my_portfolio.update_prices(current_prices)
    
    # Get portfolio summary
    summary = my_portfolio.get_summary()
    print(f"\n{'Portfolio Summary':^60}")
    print("-" * 60)
    print(f"Total Market Value: ${summary['total_market_value']:,.2f}")
    print(f"Total Cost Basis: ${summary['total_cost_basis']:,.2f}")
    print(f"Total Return: {summary['total_return']:.2f}%")
    print(f"Cash Balance: ${summary['cash_balance']:,.2f}")
    
    print("\nPositions:")
    for pos in summary['positions']:
        print(f"  {pos['symbol']}: {pos['quantity']} shares @ ${pos['current_price']:.2f}")
        print(f"    Market Value: ${pos['market_value']:,.2f}, Return: {pos['return_pct']:.2f}%")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
