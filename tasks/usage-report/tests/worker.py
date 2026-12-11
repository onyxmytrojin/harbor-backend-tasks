"""Runs the submitted report, unprivileged. Usage: worker.py DB CASES_JSON. Prints one JSON line of results."""
import importlib.util
import json
import sqlite3
import sys

db_path, cases = sys.argv[1], json.loads(sys.argv[2])
spec = importlib.util.spec_from_file_location("report", "/app/report.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)
db = sqlite3.connect(db_path)
print(json.dumps([report.usage_report(db, *case) for case in cases]))
