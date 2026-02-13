"""General ledger management."""
import logging
from dataclasses import dataclass
from typing import List, Dict

logger = logging.getLogger(__name__)

@dataclass
class Account:
    code: str
    name: str
    type: str
    balance: float = 0.0

class GeneralLedger:
    def __init__(self):
        self.accounts: Dict[str, Account] = {}
    def add_account(self, code, name, account_type): 
        self.accounts[code] = Account(code, name, account_type)
    def get_account(self, code): 
        return self.accounts.get(code)
    def update_balance(self, code, amount): 
        if code in self.accounts:
            self.accounts[code].balance += amount
