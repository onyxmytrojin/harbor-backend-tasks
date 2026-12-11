"""Runs the submitted handler, unprivileged, in its own process. Usage: worker.py DB EVENTS_JSON"""
import importlib.util
import json
import sys

db_path, events = sys.argv[1], json.loads(sys.argv[2])

spec = importlib.util.spec_from_file_location("handler", "/app/handler.py")
handler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handler)
for event in events:
    handler.handle(db_path, event)
