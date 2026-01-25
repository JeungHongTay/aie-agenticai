FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/
RUN pip install -U pip && pip install -r requirements.txt

COPY src /app/src


ENV PYTHONPATH=/app/src

EXPOSE 8000
CMD ["python", "src/app/main.py"]
