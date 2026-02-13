import sqlite3

def check_voucher_status(db_path="cy_finance.db"):
    """Check voucher status in database"""
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check voucher_main table structure
        cursor.execute("PRAGMA table_info(voucher_main)")
        columns = cursor.fetchall()
        print("Voucher_main columns:")
        for col in columns:
            print(f"  {col[1]} ({col[2]})")
        
        # Check voucher 1 status
        cursor.execute("SELECT voucher_no, status FROM voucher_main WHERE voucher_no = ?", ("1",))
        result = cursor.fetchone()
        if result:
            print(f"\nVoucher 1 status: {result[1]}")
            if result[1] != 1:
                print("⚠️ Voucher status is not 1 - this may cause it to be excluded from printing")
        
        # List all vouchers with their status
        cursor.execute("SELECT voucher_no, status FROM voucher_main ORDER BY voucher_no LIMIT 10")
        all_vouchers = cursor.fetchall()
        print("\nAll vouchers (limit 10):")
        for voucher in all_vouchers:
            print(f"  Voucher {voucher[0]}: status={voucher[1]}")
            
    except Exception as e:
        print(f"Error: {str(e)}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    check_voucher_status()