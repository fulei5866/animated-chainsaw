# Quick Start Guide

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/fulei5866/animated-chainsaw.git
   cd animated-chainsaw
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure the system (optional):**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

## Running Examples

### Option 1: Using the run script (Linux/Mac)
```bash
./run.sh
```
Then select an option from the menu.

### Option 2: Manual execution
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Currency conversion
python examples/currency_conversion_example.py

# Stock analysis
python examples/stock_analysis_example.py

# Accounting
python examples/accounting_example.py

# R&D expense management
python examples/rd_expense_example.py
```

## Running Tests

```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python -m pytest tests/ -v
```

## Using the Modules

### Financial Tools Example
```python
from src.financial_tools import interest, currency

# Calculate compound interest
fv = interest.compound_interest(1000, 0.05, 5, 12)
print(f"Future value: ${fv}")

# Currency conversion
amount_eur = currency.convert(100, 'USD', 'EUR')
print(f"100 USD = {amount_eur} EUR")
```

### Stock Analysis Example
```python
from src.stock_analysis import indicators, portfolio

# Calculate RSI
prices = [100, 102, 101, 103, 105, 104, 106]
rsi = indicators.calculate_rsi(prices, 14)
print(f"RSI: {rsi}")

# Create portfolio
my_portfolio = portfolio.Portfolio()
my_portfolio.add_cash(10000)
my_portfolio.add_stock("AAPL", 10, 150.00)
```

### Accounting Example
```python
from src.accounting import journal, ledger

# Create journal entry
entry = journal.create_entry(
    date="2026-02-13",
    description="Sales revenue",
    debits=[("Cash", 1000.00)],
    credits=[("Revenue", 1000.00)]
)

# Post to ledger
journal.post_entry(entry)
```

### R&D Expense Example
```python
from src.rd_expense import tracker, budget

# Set budget
budget.set_budget("AI Research", 100000.00)

# Track expense
tracker.add_expense(
    project="AI Research",
    category="Equipment",
    amount=5000.00,
    date="2026-02-13",
    description="GPU servers"
)

# Check remaining budget
remaining = budget.check_budget("AI Research")
print(f"Remaining: ${remaining}")
```

## Next Steps

- Read the [User Guide](docs/user_guide.md) for detailed usage instructions
- Check the [API Reference](docs/api_reference.md) for complete API documentation
- Review the [Development Guide](docs/development_guide.md) if you want to contribute

## Getting Help

- Check the [examples/](examples/) directory for more code samples
- Read the [documentation](docs/) for detailed information
- Open an issue on GitHub for questions or problems

## Project Structure

```
animated-chainsaw/
├── src/                    # Source code
│   ├── financial_tools/   # Financial calculations
│   ├── stock_analysis/    # Stock market analysis
│   ├── big_data/          # Data processing
│   ├── rd_expense/        # R&D expense management
│   ├── accounting/        # Accounting features
│   └── financial_assistance/ # Utilities
├── examples/              # Usage examples
├── tests/                 # Test suite
├── docs/                  # Documentation
├── config/                # Configuration
└── README.md             # Main documentation
```
