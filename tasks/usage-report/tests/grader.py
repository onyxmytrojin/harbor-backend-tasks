"""Correctness on unseen data, and cost measured as disk read calls rather than wall-clock time."""
import datetime as dt
import importlib.util
import json
import os
import random
import re
import sqlite3
import subprocess
import tempfile

NOBODY = 65534

spec = importlib.util.spec_from_file_location("reference", "/tests/reference.py")
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


def build(path, rng, rows, accounts, days):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, account_id INTEGER, created_at TEXT, bytes INTEGER)")
    start = dt.datetime(2026, 1, 1)
    data = []
    for _ in range(rows):
        at = start + dt.timedelta(days=rng.randrange(days))
        # Many rows sit exactly on day boundaries, and some have no byte count or a tied one.
        at += dt.timedelta(seconds=rng.choice([0, 86399, rng.randrange(86400)]))
        data.append((rng.randrange(accounts), str(at), rng.choice([None, 0, 500, rng.randrange(1000)])))
    db.executemany("INSERT INTO events (account_id, created_at, bytes) VALUES (?, ?, ?)", data)
    db.commit()
    db.close()
    os.chown(path, NOBODY, NOBODY)


def cases(rng, accounts, days, count):
    out = []
    for _ in range(count):
        a, b = sorted(rng.randrange(-2, days + 2) for _ in range(2))
        day = lambda n: str(dt.date(2026, 1, 1) + dt.timedelta(days=n))
        out.append((rng.randrange(accounts + 1), day(a), day(b)))
    return out


def run(path, todo, trace=None):
    command = ["python", "-I", "/tests/worker.py", path, json.dumps(todo)]
    if trace:
        command = ["strace", "-f", "-qq", "-o", trace, "-y", "-e", "trace=read,pread64,mmap"] + command
    done = subprocess.run(command, user=NOBODY, group=NOBODY, extra_groups=[], cwd="/", capture_output=True,
                          text=True, timeout=240, env={"PATH": "/usr/local/bin:/usr/bin:/bin"})
    return json.loads(done.stdout.strip().splitlines()[-1])


def correct(folder, rng):
    for round_no in range(4):
        path = os.path.join(folder, f"small{round_no}.db")
        build(path, rng, 1500, 3, 20)
        todo = cases(rng, 3, 20, 60)
        got = run(path, todo)
        db = sqlite3.connect(path)
        want = json.loads(json.dumps([reference.usage_report(db, *c) for c in todo]))
        db.close()
        if got != want:
            return False
    return True


def cheap(folder, rng):
    """A narrow query on a large, already indexed-or-not table must read only a small part of it."""
    path = os.path.join(folder, "large.db")
    build(path, rng, 200_000, 50, 200)
    todo = [(7, "2026-03-01", "2026-03-07")]
    run(path, todo)  # lets the submission create its indexes
    trace = os.path.join(folder, "trace.txt")
    open(trace, "w").close()
    os.chown(trace, NOBODY, NOBODY)
    run(path, todo, trace)
    with open(trace) as f:
        lines = [line for line in f if "large.db>" in line]
    if any("mmap(" in line for line in lines):
        return False  # memory-mapped reads cannot be counted
    read = sum(int(m.group(1)) for line in lines if (m := re.search(r"= (\d+)$", line.strip())))
    size = os.path.getsize(path)
    print(f"read {read} of {size} bytes")
    return 0 < read < size * 0.1


def main():
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        os.chmod(folder, 0o777)
        for test in (correct, cheap):
            try:
                results[test.__name__] = bool(test(folder, random.Random(test.__name__)))
            except Exception as error:
                print(test.__name__, type(error).__name__, error)
                results[test.__name__] = False
    print(results)
    with open("/logs/verifier/reward.txt", "w") as f:
        f.write("1" if all(results.values()) else "0")


main()
