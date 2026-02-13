"""
Example: R&D Expense Management

This example demonstrates how to track and manage R&D expenses.
"""

from src.rd_expense import tracker, budget, reporting

def main():
    print("=" * 60)
    print("R&D Expense Management Example")
    print("=" * 60)
    
    # Set up budgets
    print("\nSetting up project budgets")
    print("-" * 60)
    
    budget.set_budget("AI Research", 100000.00)
    budget.set_budget("Product Development", 150000.00)
    print("Budget allocated:")
    print("  AI Research: $100,000")
    print("  Product Development: $150,000")
    
    # Track expenses
    print("\n" + "-" * 60)
    print("Tracking R&D Expenses")
    print("-" * 60)
    
    expenses_data = [
        ("AI Research", "Personnel", 5000.00, "2026-02-01", "ML Engineer salary"),
        ("AI Research", "Equipment", 2500.00, "2026-02-05", "GPU servers"),
        ("AI Research", "Software", 1200.00, "2026-02-10", "ML framework licenses"),
        ("Product Development", "Personnel", 8000.00, "2026-02-01", "Developer salaries"),
        ("Product Development", "Materials", 3500.00, "2026-02-07", "Prototype materials"),
    ]
    
    for project, category, amount, date, desc in expenses_data:
        expense = tracker.add_expense(project, category, amount, date, desc)
        print(f"\nAdded expense:")
        print(f"  Project: {project}")
        print(f"  Category: {category}")
        print(f"  Amount: ${amount:,.2f}")
        print(f"  Description: {desc}")
    
    # Check budget status
    print("\n" + "-" * 60)
    print("Budget Status")
    print("-" * 60)
    
    for project_name in ["AI Research", "Product Development"]:
        remaining = budget.check_budget(project_name)
        print(f"\n{project_name}:")
        print(f"  Remaining budget: ${remaining:,.2f}")
    
    # Get expense summary
    print("\n" + "-" * 60)
    print("Expense Summary by Project")
    print("-" * 60)
    
    for project_name in ["AI Research", "Product Development"]:
        project_expenses = tracker.get_expenses(project=project_name)
        total = sum(e.amount for e in project_expenses)
        print(f"\n{project_name}:")
        print(f"  Number of expenses: {len(project_expenses)}")
        print(f"  Total spent: ${total:,.2f}")
        
        # By category
        categories = {}
        for expense in project_expenses:
            categories[expense.category] = categories.get(expense.category, 0) + expense.amount
        
        print("  By category:")
        for cat, amt in categories.items():
            print(f"    {cat}: ${amt:,.2f}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
