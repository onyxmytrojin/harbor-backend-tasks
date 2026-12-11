import sqlite3


def _apply(db_path, event):
    db = sqlite3.connect(db_path)
    pid, kind = event["payment_id"], event["type"]
    row = db.execute("SELECT failed_attempts FROM payments WHERE payment_id = ?", (pid,)).fetchone()
    if row is None:
        db.execute("INSERT INTO payments (payment_id, status) VALUES (?, ?)", (pid, kind))
        db.commit()
    db.execute("UPDATE payments SET status = ? WHERE payment_id = ?", (kind, pid))
    if kind == "failed":
        db.execute("UPDATE payments SET failed_attempts = failed_attempts + 1 WHERE payment_id = ?", (pid,))
    elif kind == "succeeded":
        db.execute("INSERT INTO ledger (payment_id, kind, amount) VALUES (?, 'charge', ?)", (pid, event["amount"]))
    else:
        db.execute("INSERT INTO ledger (payment_id, kind, amount) VALUES (?, 'refund', ?)", (pid, event["amount"]))
    db.commit()
    db.close()


_seen = set()


def handle(db_path, event):
    if event["event_id"] not in _seen:
        _seen.add(event["event_id"])
        _apply(db_path, event)
