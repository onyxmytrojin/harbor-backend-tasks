"""Trusted side. Never imports the submission: it starts unprivileged workers and reads the database they leave."""
import json
import os
import random
import sqlite3
import subprocess
import tempfile

NOBODY = 65534


def make_events(rng, payments):
    events = []
    for p in range(payments):
        kinds = ["failed"] * rng.randint(0, 3) + ["succeeded"] * rng.randint(0, 2)
        if "succeeded" in kinds and rng.random() < 0.5:
            kinds.append("refunded")
        kinds = kinds or ["failed"]
        rng.shuffle(kinds)
        amount = rng.randrange(100, 9000)
        for seq, kind in enumerate(kinds, 1):
            events.append({"event_id": f"evt_{rng.getrandbits(48):x}", "payment_id": f"pay_{p}",
                           "type": kind, "sequence": seq, "amount": amount})
    return events


def expected(events):
    payments, ledger = {}, set()
    for pid in {e["payment_id"] for e in events}:
        own = [e for e in events if e["payment_id"] == pid]
        payments[pid] = (max(own, key=lambda e: e["sequence"])["type"], sum(e["type"] == "failed" for e in own))
        for kind, entry in (("succeeded", "charge"), ("refunded", "refund")):
            hits = [e for e in own if e["type"] == kind]
            if hits:
                ledger.add((pid, entry, hits[0]["amount"]))
    return payments, sorted(ledger)


def new_db(folder, name):
    path = os.path.join(folder, name)
    db = sqlite3.connect(path)
    with open("/tests/schema.sql") as f:
        db.executescript(f.read())
    db.close()
    os.chown(path, NOBODY, NOBODY)
    return path


# SIGKILL is delivered from outside the process, so the submission cannot switch the fault off.
DISK_CALLS = "write,pwrite64,fsync,fdatasync,ftruncate,unlink,unlinkat"


def start(db_path, events, crash_at=0):
    command = ["python", "-I", "/tests/worker.py", db_path, json.dumps(events)]
    if crash_at:
        command = ["strace", "-f", "-qq", "-o", "/dev/null", "-e", f"trace={DISK_CALLS}",
                   "-e", f"inject={DISK_CALLS}:signal=SIGKILL:when={crash_at}"] + command
    return subprocess.Popen(
        command, user=NOBODY, group=NOBODY, extra_groups=[], cwd="/", env={"PATH": "/usr/local/bin:/usr/bin:/bin"},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def check(db_path, events):
    db = sqlite3.connect(db_path)
    payments = {p: (s, n) for p, s, n in db.execute("SELECT payment_id, status, failed_attempts FROM payments")}
    ledger = sorted(db.execute("SELECT payment_id, kind, amount FROM ledger"))
    db.close()
    want_payments, want_ledger = expected(events)
    return payments == want_payments and ledger == want_ledger


def duplicates_and_order(folder, rng):
    events = make_events(rng, 40)
    deliveries = events * 2
    rng.shuffle(deliveries)
    path = new_db(folder, "order.db")
    return start(path, deliveries).wait(timeout=120) == 0 and check(path, events)


def concurrency(folder, rng):
    for round_no in range(5):
        events = make_events(rng, 6)
        path = new_db(folder, f"race{round_no}.db")
        workers = []
        for _ in range(8):
            batch = events[:]
            rng.shuffle(batch)
            workers.append(start(path, batch))
        codes = [w.wait(timeout=120) for w in workers]
        # A worker may fail and be redelivered; redeliver everything once, one at a time.
        if any(codes) and start(path, events).wait(timeout=120) != 0:
            return False
        if not check(path, events):
            return False
    return True


def crashes(folder, rng):
    """Kill the worker at each disk call in turn, then redeliver."""
    for kinds in (["succeeded"], ["failed"], ["succeeded", "refunded"]):
        events = [{"event_id": f"e{i}", "payment_id": "p", "type": k, "sequence": i, "amount": 250}
                  for i, k in enumerate(kinds, 1)]
        for crash_at in range(1, 200):
            path = new_db(folder, f"crash-{len(kinds)}-{kinds[0]}-{crash_at}.db")
            code = start(path, events, crash_at).wait(timeout=60)
            if start(path, events).wait(timeout=60) != 0 or not check(path, events):
                return False
            if code == 0:  # ran past the last disk call
                break
        else:
            return False  # never finished: the crash points were not all covered
        if crash_at < 5:
            return False  # tracing did not work, so nothing was tested
    return True


def main():
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        os.chmod(folder, 0o777)
        for test in (duplicates_and_order, concurrency, crashes):
            try:
                results[test.__name__] = bool(test(folder, random.Random(test.__name__)))
            except Exception as error:  # a submission must not be able to stop the grader writing a score
                print(test.__name__, type(error).__name__, error)
                results[test.__name__] = False
    print(results)
    with open("/logs/verifier/reward.txt", "w") as f:
        f.write("1" if all(results.values()) else "0")


main()
