import sqlite3

# Connect to our database
connection = sqlite3.connect("desk.db")

# Get all database tables
tables = connection.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
    ORDER BY name
""").fetchall()

print("DATABASE TABLES:")
print("----------------")

for (table,) in tables:

    print(f"\nTABLE: {table}")

    # Display columns and primary keys
    columns = connection.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    print("Columns:")

    for column in columns:
        print(
            f"  {column[1]} | Type: {column[2]} | "
            f"Primary Key: {column[5]}"
        )

    # Display foreign keys
    foreign_keys = connection.execute(
        f"PRAGMA foreign_key_list({table})"
    ).fetchall()

    print("Foreign Keys:")

    for fk in foreign_keys:
        print(f"  {fk[3]} -> {fk[2]}.{fk[4]}")

    # Count CHECK constraints
    create_sql = connection.execute(
        "SELECT sql FROM sqlite_master WHERE name = ?",
        (table,)
    ).fetchone()[0]

    print("CHECK constraints:", create_sql.upper().count("CHECK"))

connection.close()