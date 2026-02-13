"""Report generation utilities."""
import logging
logger = logging.getLogger(__name__)

class ReportGenerator:
    def generate_pdf_report(self, data, template): return "report.pdf"
    def generate_excel_report(self, data, filename): return filename
    def generate_csv_report(self, data, filename): return filename

_generator = ReportGenerator()
def generate_pdf_report(data, template): return _generator.generate_pdf_report(data, template)
def generate_excel_report(data, filename): return _generator.generate_excel_report(data, filename)
