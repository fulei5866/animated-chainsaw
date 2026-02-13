"""Budget management for R&D expenses."""
import logging
logger = logging.getLogger(__name__)

class BudgetManager:
    def __init__(self):
        self.budgets = {}
    def set_budget(self, project, amount): 
        self.budgets[project] = {"total": amount, "spent": 0}
    def get_budget(self, project): 
        return self.budgets.get(project, {"total": 0, "spent": 0})
    def check_budget(self, project): 
        budget = self.budgets.get(project, {"total": 0, "spent": 0})
        return budget["total"] - budget["spent"]

_manager = BudgetManager()
def set_budget(project, amount): _manager.set_budget(project, amount)
def check_budget(project): return _manager.check_budget(project)
