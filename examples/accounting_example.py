"""
Example: Accounting Operations

This example demonstrates how to use accounting features.
"""

from src.accounting import journal, ledger

def main():
    print("=" * 60)
    print("Accounting Example")
    print("=" * 60)
    
    # Create journal entries
    print("\nCreating Journal Entries")
    print("-" * 60)
    
    # Entry 1: Cash sale
    entry1 = journal.create_entry(
        date="2026-02-01",
        description="Cash sales for February 1st",
        debits=[("Cash", 5000.00)],
        credits=[("Sales Revenue", 5000.00)]
    )
    print(f"\nEntry 1: {entry1.description}")
    print(f"  Debits: {entry1.debits}")
    print(f"  Credits: {entry1.credits}")
    
    # Entry 2: Purchase supplies
    entry2 = journal.create_entry(
        date="2026-02-05",
        description="Purchased office supplies",
        debits=[("Office Supplies", 350.00)],
        credits=[("Cash", 350.00)]
    )
    print(f"\nEntry 2: {entry2.description}")
    print(f"  Debits: {entry2.debits}")
    print(f"  Credits: {entry2.credits}")
    
    # Entry 3: Pay salaries
    entry3 = journal.create_entry(
        date="2026-02-15",
        description="Payroll for first half of February",
        debits=[("Salary Expense", 8000.00)],
        credits=[("Cash", 8000.00)]
    )
    print(f"\nEntry 3: {entry3.description}")
    print(f"  Debits: {entry3.debits}")
    print(f"  Credits: {entry3.credits}")
    
    # Post entries
    print("\n" + "-" * 60)
    print("Posting Entries to Ledger")
    print("-" * 60)
    
    for i, entry in enumerate([entry1, entry2, entry3], 1):
        journal.post_entry(entry)
        print(f"Entry {i} posted successfully")
    
    # General Ledger example
    print("\n" + "-" * 60)
    print("General Ledger Accounts")
    print("-" * 60)
    
    gl = ledger.GeneralLedger()
    
    # Create accounts
    gl.add_account("1000", "Cash", "Asset")
    gl.add_account("1100", "Accounts Receivable", "Asset")
    gl.add_account("4000", "Sales Revenue", "Revenue")
    gl.add_account("5000", "Cost of Goods Sold", "Expense")
    
    print("\nChart of Accounts:")
    for code, account in gl.accounts.items():
        print(f"  {code} - {account.name} ({account.type})")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
