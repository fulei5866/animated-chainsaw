# API Reference

## Financial Tools Module

### Currency Module
- `CurrencyConverter` - Currency conversion and exchange rate management
- `get_exchange_rate(from, to)` - Get exchange rate between currencies
- `convert(amount, from, to)` - Convert amount between currencies

### Interest Module
- `simple_interest(principal, rate, time)` - Calculate simple interest
- `compound_interest(principal, rate, time, frequency)` - Calculate compound interest
- `present_value(fv, rate, time)` - Calculate present value
- `future_value(pv, rate, time)` - Calculate future value

### Ratios Module
- `current_ratio(assets, liabilities)` - Calculate current ratio
- `return_on_investment(gain, cost)` - Calculate ROI
- `profit_margin(net_income, revenue)` - Calculate profit margin

## Stock Analysis Module

### Indicators
- `moving_average(prices, period)` - Simple moving average
- `calculate_rsi(prices, period)` - Relative Strength Index
- `calculate_macd(prices)` - MACD indicator

### Portfolio
- `Portfolio` - Portfolio management class
- `add_stock(symbol, quantity, price)` - Add stock position
- `sell_stock(symbol, quantity, price)` - Sell stock position

## Accounting Module

### Journal
- `create_entry(date, description, debits, credits)` - Create journal entry
- `post_entry(entry)` - Post entry to ledger

### Ledger
- `GeneralLedger` - General ledger management
- `Account` - Account data structure

For detailed usage, see examples/ directory.
