import datetime as dt
import random
import sqlite3
import sys

rng = random.Random(1)
db = sqlite3.connect(sys.argv[1])
db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, account_id INTEGER, created_at TEXT, bytes INTEGER)")
start = dt.datetime(2026, 1, 1)
db.executemany(
    "INSERT INTO events (account_id, created_at, bytes) VALUES (?, ?, ?)",
    [(rng.randrange(20), str(start + dt.timedelta(seconds=rng.randrange(90 * 86400))), rng.randrange(1000))
     for _ in range(20000)],
)
db.commit()
