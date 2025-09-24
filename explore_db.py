import sqlite3

# Connect to the database
conn = sqlite3.connect('schemes_database.db')
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("Tables in database:", tables)

if tables:
    # Get schema for the first table
    table_name = tables[0][0]
    cursor.execute(f"PRAGMA table_info({table_name})")
    schema = cursor.fetchall()
    print(f"\nSchema for table '{table_name}':")
    for column in schema:
        print(f"  {column[1]} ({column[2]})")
    
    # Get a few sample rows
    cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
    sample_data = cursor.fetchall()
    print(f"\nSample data from '{table_name}':")
    for row in sample_data:
        print(f"  {row}")

conn.close()