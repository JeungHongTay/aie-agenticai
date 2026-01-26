FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -U pip && pip install -r requirements.txt

COPY main.py /app/main.py
CMD ["python", "/app/main.py"]
