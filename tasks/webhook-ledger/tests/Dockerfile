FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends strace && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /app /tests /logs/verifier
COPY grader.py worker.py test.sh /tests/
COPY schema.sql /tests/schema.sql
RUN chmod 700 /logs/verifier && chmod 755 /tests && chmod 644 /tests/worker.py && chmod 600 /tests/grader.py
