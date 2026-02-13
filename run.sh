#!/bin/bash
# Run script for examples and tests

export PYTHONPATH="${PYTHONPATH}:$(pwd)"

echo "Financial Service System - Run Examples and Tests"
echo "=================================================="
echo ""

# Function to run example
run_example() {
    echo "Running: $1"
    echo "--------------------------------------"
    python "$1"
    echo ""
}

# Menu
echo "Select an option:"
echo "1. Run all examples"
echo "2. Run currency conversion example"
echo "3. Run stock analysis example"
echo "4. Run accounting example"
echo "5. Run R&D expense example"
echo "6. Run tests"
echo "7. Exit"
echo ""
read -p "Enter choice [1-7]: " choice

case $choice in
    1)
        echo ""
        run_example "examples/currency_conversion_example.py"
        run_example "examples/stock_analysis_example.py"
        run_example "examples/accounting_example.py"
        run_example "examples/rd_expense_example.py"
        ;;
    2)
        echo ""
        run_example "examples/currency_conversion_example.py"
        ;;
    3)
        echo ""
        run_example "examples/stock_analysis_example.py"
        ;;
    4)
        echo ""
        run_example "examples/accounting_example.py"
        ;;
    5)
        echo ""
        run_example "examples/rd_expense_example.py"
        ;;
    6)
        echo ""
        echo "Running tests..."
        echo "--------------------------------------"
        python -m pytest tests/ -v
        ;;
    7)
        echo "Goodbye!"
        exit 0
        ;;
    *)
        echo "Invalid choice. Please run again."
        exit 1
        ;;
esac
