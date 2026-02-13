"""
Example: Currency Conversion

This example demonstrates how to use the currency conversion features.
"""

from src.financial_tools import currency

def main():
    print("=" * 60)
    print("Currency Conversion Example")
    print("=" * 60)
    
    # Initialize currency converter
    converter = currency.CurrencyConverter()
    
    # Update exchange rates
    print("\nUpdating exchange rates...")
    converter.update_rates()
    
    # Get supported currencies
    currencies = converter.get_supported_currencies()
    print(f"\nSupported currencies: {', '.join(currencies)}")
    
    # Convert USD to EUR
    amount_usd = 1000.00
    amount_eur = converter.convert(amount_usd, 'USD', 'EUR')
    print(f"\n{amount_usd} USD = {amount_eur} EUR")
    
    # Convert EUR to GBP
    amount_gbp = converter.convert(amount_eur, 'EUR', 'GBP')
    print(f"{amount_eur} EUR = {amount_gbp} GBP")
    
    # Get exchange rate
    rate = converter.get_rate('USD', 'JPY')
    print(f"\nExchange rate USD to JPY: {rate}")
    
    # Multiple conversions
    print("\n" + "-" * 60)
    print("Multiple Currency Conversions")
    print("-" * 60)
    
    base_amount = 5000.00
    from_currency = 'USD'
    target_currencies = ['EUR', 'GBP', 'JPY', 'CNY']
    
    print(f"\nConverting {base_amount} {from_currency}:")
    for target in target_currencies:
        converted = converter.convert(base_amount, from_currency, target)
        print(f"  {target}: {converted}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
