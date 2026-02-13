# User Guide

## Getting Started

### Installation
```bash
git clone https://github.com/fulei5866/animated-chainsaw.git
cd animated-chainsaw
pip install -r requirements.txt
```

### Basic Usage

#### Currency Conversion
```python
from src.financial_tools import currency
converted = currency.convert(100, 'USD', 'EUR')
```

#### Stock Analysis
```python
from src.stock_analysis import indicators
prices = [100, 102, 101, 103, 105]
ma = indicators.moving_average(prices, 3)
```

#### Accounting
```python
from src.accounting import journal
entry = journal.create_entry(
    date="2026-02-13",
    description="Sales",
    debits=[("Cash", 1000)],
    credits=[("Revenue", 1000)]
)
```

## Advanced Features

See the examples/ directory for comprehensive usage examples.
