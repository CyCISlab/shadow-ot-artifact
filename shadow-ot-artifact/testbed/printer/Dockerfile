FROM python:3.9-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY printer_app.py .
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Service surfaces preserved: HTTP, raw-9100 (banner-only stub), SNMP.
EXPOSE 80 9100 161/udp

CMD ["python", "printer_app.py"]
