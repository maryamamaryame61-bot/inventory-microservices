FROM python:3.12-slim

WORKDIR /app/inventory-backend

COPY inventory-backend/requirements.txt .

RUN pip install --no-cache-dir --timeout 180 --retries 10 -r requirements.txt

COPY inventory-backend/ .

COPY msoa_sqlite_databases/inventory/ /app/msoa_sqlite_databases/inventory/

EXPOSE 8083 50051

CMD ["python", "start.py"]
