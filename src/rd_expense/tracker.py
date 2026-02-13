"""R&D expense tracking."""
import logging
from dataclasses import dataclass
from typing import List

logger = logging.getLogger(__name__)

@dataclass
class Expense:
    project: str
    category: str
    amount: float
    date: str
    description: str = ""

class ExpenseTracker:
    def __init__(self):
        self.expenses: List[Expense] = []
    def add_expense(self, project, category, amount, date, description=""): 
        expense = Expense(project, category, amount, date, description)
        self.expenses.append(expense)
        return expense
    def get_expenses(self, project=None, category=None): 
        return [e for e in self.expenses if (not project or e.project == project) and (not category or e.category == category)]

_tracker = ExpenseTracker()
def add_expense(project, category, amount, date, description=""): return _tracker.add_expense(project, category, amount, date, description)
def get_expenses(project=None, category=None): return _tracker.get_expenses(project, category)
