FROM python:3.12-slim
WORKDIR /app
COPY report.py make_db.py ./
RUN python make_db.py /app/sample.db
