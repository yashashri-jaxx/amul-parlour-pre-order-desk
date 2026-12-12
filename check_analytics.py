import sqlite3
from pathlib import Path

# Read our SQL file
sql_text = Path("sql/analytics.sql").read_text(encoding="utf-8")

# Separate the five queries
queries = [
    query.strip()
    for query in sql_text.split(";")
    if query.strip()
]

# Connect to SQLite database
connection = sqlite3.connect("desk.db")

try:
    for number, query in enumerate(queries, start=1):

        cursor = connection.execute(query)

        print(f"\n========== Q{number} ==========")

        columns = [column[0] for column in cursor.description]
        print(" | ".join(columns))

        for row in cursor.fetchall():
            print(" | ".join(str(value) for value in row))

finally:
    connection.close()