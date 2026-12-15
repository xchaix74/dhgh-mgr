FROM python:3.12-slim

LABEL project="gh-dh-issues"
LABEL version="1.1.0"

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY config.yaml /app/config.yaml
COPY app /app/app

ENTRYPOINT ["python", "-m", "app.cli"]
