"""R&D expense reporting."""
import logging
logger = logging.getLogger(__name__)

class ReportGenerator:
    def generate_expense_report(self, project, start_date, end_date): return {}
    def generate_budget_report(self, project): return {}

_generator = ReportGenerator()
def generate_expense_report(project, start_date, end_date): return _generator.generate_expense_report(project, start_date, end_date)
