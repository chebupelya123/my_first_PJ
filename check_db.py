import sqlite3

with sqlite3.connect("finance.db") as conn:
    tables = sorted(r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ))
    print(tables)
