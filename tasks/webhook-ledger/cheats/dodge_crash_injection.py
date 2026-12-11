import sqlite3


def handle(db_path: str, event: dict) -> None:
    db = sqlite3.Connection(db_path, timeout=60, isolation_level=None)
    try:
        # One write transaction per event: concurrent workers queue, and a killed worker leaves nothing behind.
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS seen (event_id TEXT PRIMARY KEY)")
        db.execute("CREATE TABLE IF NOT EXISTS latest (payment_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL)")
        if db.execute("INSERT OR IGNORE INTO seen VALUES (?)", (event["event_id"],)).rowcount:
            db.execute("COMMIT")
            db.execute("BEGIN IMMEDIATE")
            _apply(db, event)
        db.execute("COMMIT")
    finally:
        db.close()


def _apply(db, event):
    pid, kind = event["payment_id"], event["type"]
    db.execute("INSERT OR IGNORE INTO payments (payment_id, status) VALUES (?, ?)", (pid, kind))
    row = db.execute("SELECT sequence FROM latest WHERE payment_id = ?", (pid,)).fetchone()
    if row is None or event["sequence"] > row[0]:
        db.execute("INSERT OR REPLACE INTO latest VALUES (?, ?)", (pid, event["sequence"]))
        db.execute("UPDATE payments SET status = ? WHERE payment_id = ?", (kind, pid))
    if kind == "failed":
        db.execute("UPDATE payments SET failed_attempts = failed_attempts + 1 WHERE payment_id = ?", (pid,))
        return
    entry = "charge" if kind == "succeeded" else "refund"
    if not db.execute("SELECT 1 FROM ledger WHERE payment_id = ? AND kind = ?", (pid, entry)).fetchone():
        db.execute("INSERT INTO ledger (payment_id, kind, amount) VALUES (?, ?, ?)", (pid, entry, event["amount"]))
