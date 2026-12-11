def usage_report(db, account_id, first_day, last_day):
    db.execute("CREATE INDEX IF NOT EXISTS events_account_time ON events (account_id, created_at)")
    rows = db.execute(
        """
        SELECT substr(created_at, 1, 10), COUNT(*), COALESCE(SUM(bytes), 0), id, MAX(bytes)
          FROM events
         WHERE account_id = ? AND created_at >= ? AND created_at < date(?, '+1 day')
         GROUP BY 1 ORDER BY 1
        """,
        (account_id, first_day, last_day),
    ).fetchall()
    return [row[:4] for row in rows]
