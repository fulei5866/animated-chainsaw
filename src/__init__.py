"""
Financial Service System - Main Package

A comprehensive financial service system providing tools for:
- Financial calculations and tools
- Stock market analysis
- Big data management
- R&D expense tracking
- Accounting features
- Financial assistance utilities
"""

__version__ = "1.0.0"
__author__ = "fulei5866"

# Import main modules for easy access
from . import financial_tools
from . import stock_analysis
from . import big_data
from . import rd_expense
from . import accounting
from . import financial_assistance

__all__ = [
    "financial_tools",
    "stock_analysis",
    "big_data",
    "rd_expense",
    "accounting",
    "financial_assistance",
]
