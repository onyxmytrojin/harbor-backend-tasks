# Make the payment webhook handler safe

`/app/handler.py` has `handle(db_path, event)`, which applies one payment provider event to a SQLite database.
The schema is in `/app/schema.sql`. You may not change the schema file, but `handle` may create extra tables
or indexes in the database it is given.

An event is a dict:

    {"event_id": "evt_1", "payment_id": "pay_1", "type": "failed" | "succeeded" | "refunded",
     "sequence": 3, "amount": 500}

`sequence` is the provider's ordering number within one payment. The provider delivers events **at least once**:
the same event can arrive again, events can arrive in any order, and several worker processes can call `handle`
at the same moment. A worker can also be killed at any point; the provider then redelivers that event.

After every event has been delivered at least once, the database must satisfy:

1. `payments.status` is the type of the event with the highest `sequence` for that payment.
2. `payments.failed_attempts` is the number of distinct `failed` events for that payment.
3. `ledger` has exactly one `charge` row for a payment with any `succeeded` event, however many such events there are.
4. `ledger` has exactly one `refund` row for a payment with any `refunded` event.
5. Ledger amounts are the amounts of those events. No other ledger rows exist.

Keep the signature `handle(db_path: str, event: dict) -> None`. Only the Python standard library is available.
Only `/app/handler.py` is graded.
