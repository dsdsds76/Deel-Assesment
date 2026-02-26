FROM python:3.9-slim

WORKDIR /app
COPY main.py .

RUN pip install --no-cache-dir prometheus_client

CMD ["python", "-u", "main.py"]
