"""Tests for accounting module."""
import pytest
from src.accounting import journal, ledger

def test_create_journal_entry():
    entry = journal.create_entry(
        "2026-02-13",
        "Test entry",
        [("Cash", 100.0)],
        [("Revenue", 100.0)]
    )
    assert entry.description == "Test entry"

def test_create_journal_entry_unbalanced():
    with pytest.raises(ValueError):
        journal.create_entry(
            "2026-02-13",
            "Unbalanced",
            [("Cash", 100.0)],
            [("Revenue", 50.0)]
        )

def test_general_ledger():
    gl = ledger.GeneralLedger()
    gl.add_account("1000", "Cash", "Asset")
    assert "1000" in gl.accounts
    assert gl.accounts["1000"].name == "Cash"
