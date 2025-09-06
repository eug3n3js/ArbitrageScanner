FROM python:3.11-slim

WORKDIR /app

COPY . /app/

RUN pip install --no-cache-dir --upgrade -r /app/requirements.txt

ENV PYTHONPATH=/app

ENV PYTHONUNBUFFERED=1

CMD sleep 60 && pytest --maxfail=1 --disable-warnings --tb=short && python -m src.main.main