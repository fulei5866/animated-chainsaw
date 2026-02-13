# Development Guide

## Project Structure

The project follows a modular architecture with clear separation of concerns:

- `src/financial_tools/` - Core financial calculations
- `src/stock_analysis/` - Stock market analysis tools
- `src/big_data/` - Big data processing
- `src/rd_expense/` - R&D expense management
- `src/accounting/` - Accounting features
- `src/financial_assistance/` - Utility functions

## Development Setup

1. Clone the repository
2. Create a virtual environment: `python -m venv venv`
3. Activate: `source venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Install dev dependencies: `pip install -e .[dev]`

## Running Tests

```bash
pytest tests/
```

## Code Style

The project uses:
- Black for code formatting
- Flake8 for linting
- MyPy for type checking

Run checks:
```bash
black src/
flake8 src/
mypy src/
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run tests and linting
6. Submit a pull request
