FROM python:3.12-slim

WORKDIR /app

# Keep container output unbuffered for easier debugging.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir pytest

COPY . /app

CMD ["pytest", "-q"]
