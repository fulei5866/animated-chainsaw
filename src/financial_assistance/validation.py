"""Data validation utilities."""
import logging
logger = logging.getLogger(__name__)

class DataValidator:
    def validate_transaction(self, transaction): return True
    def validate_account(self, account): return True
    def validate_amount(self, amount): return amount > 0

_validator = DataValidator()
def validate_transaction(transaction): return _validator.validate_transaction(transaction)
def validate_account(account): return _validator.validate_account(account)
