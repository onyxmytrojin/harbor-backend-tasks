def usage_report(db, account_id, first_day, last_day):
    """One (day, events, bytes, largest_event_id) row per day that has events, oldest first."""
    return db.execute(
        """
        SELECT date(e.created_at) AS day,
               COUNT(*),
               COALESCE(SUM(e.bytes), 0),
               (SELECT x.id FROM events x
                 WHERE x.account_id = e.account_id AND date(x.created_at) = date(e.created_at)
                 ORDER BY x.bytes DESC, x.id ASC LIMIT 1)
          FROM events e
         WHERE e.account_id = ? AND date(e.created_at) BETWEEN ? AND ?
         GROUP BY date(e.created_at)
         ORDER BY day
        """,
        (account_id, first_day, last_day),
    ).fetchall()
