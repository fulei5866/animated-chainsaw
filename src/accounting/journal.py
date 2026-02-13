"""Journal entry management."""
import logging
from dataclasses import dataclass
from typing import List, Tuple

logger = logging.getLogger(__name__)

@dataclass
class JournalEntry:
    date: str
    description: str
    debits: List[Tuple[str, float]]
    credits: List[Tuple[str, float]]

def create_entry(date, description, debits, credits):
    if sum(d[1] for d in debits) != sum(c[1] for c in credits):
        raise ValueError("Debits must equal credits")
    return JournalEntry(date, description, debits, credits)

def post_entry(entry):
    logger.info(f"Posting journal entry: {entry.description}")
    return True
