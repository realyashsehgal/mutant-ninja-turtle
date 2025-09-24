import sqlite3

# Connect to the new database
conn = sqlite3.connect('pdf_data.db')
cursor = conn.cursor()

# Get table names
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tables in pdf_data.db:", tables)

# If there's a schemes table, examine its structure
if tables:
    table_name = tables[0][0]  # Get first table name
    print(f"\nExamining table: {table_name}")
    
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()
    print("Columns:", columns)
    
    # Get a sample row
    cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
    sample_rows = cursor.fetchall()
    print(f"\nSample rows from {table_name}:")
    for i, row in enumerate(sample_rows, 1):
        print(f"Row {i}:", row[:3] if len(row) > 3 else row)  # Show first 3 columns
    
    # Get total count
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"\nTotal rows: {count}")

conn.close()