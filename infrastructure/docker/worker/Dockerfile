FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY apps/api /app/api
COPY apps/worker /app/worker
RUN pip install --no-cache-dir /app/api /app/worker
CMD ["python", "-m", "relayforge_worker.main"]
