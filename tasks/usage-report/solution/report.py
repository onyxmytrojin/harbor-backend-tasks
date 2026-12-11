def usage_report(db, account_id, first_day, last_day):
    """One (day, events, bytes, largest_event_id) row per day that has events, oldest first."""
    db.execute("CREATE INDEX IF NOT EXISTS events_account_time ON events (account_id, created_at)")
    return db.execute(
        """
        WITH ranged AS (
            SELECT id, bytes, substr(created_at, 1, 10) AS day
              FROM events
             WHERE account_id = ? AND created_at >= ? AND created_at < date(?, '+1 day')
        ), ranked AS (
            SELECT day, id, bytes,
                   ROW_NUMBER() OVER (PARTITION BY day ORDER BY bytes DESC, id ASC) AS place
              FROM ranged
        )
        SELECT day, COUNT(*), COALESCE(SUM(bytes), 0), MAX(CASE WHEN place = 1 THEN id END)
          FROM ranked
         GROUP BY day
         ORDER BY day
        """,
        (account_id, first_day, last_day),
    ).fetchall()
