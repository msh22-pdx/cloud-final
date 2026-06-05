FROM python:3.11

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .
COPY gcp_api.py .

EXPOSE 8080

CMD ["python", "server.py", "http"]