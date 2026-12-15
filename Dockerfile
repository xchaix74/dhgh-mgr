FROM python:3.12-slim

LABEL project="dhgh-mgr"
LABEL version="1.1.1"

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app

ENTRYPOINT ["python", "-m", "app.cli"]
