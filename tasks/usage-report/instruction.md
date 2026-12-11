# Make the usage report fast without changing its results

`/app/report.py` has `usage_report(db, account_id, first_day, last_day)`. It is far too slow on large tables.

`db` is an open `sqlite3.Connection` with this table:

    events(id INTEGER PRIMARY KEY, account_id INTEGER, created_at TEXT, bytes INTEGER)

`created_at` is UTC, written as `YYYY-MM-DD HH:MM:SS`. `bytes` may be NULL. `first_day` and `last_day` are
`YYYY-MM-DD` strings and both are inclusive.

Make the function fast. It must return exactly what it returns now, for any data. You may create indexes on the
connection you are given. Keep the signature. Only the Python standard library is available.
Only `/app/report.py` is graded.
