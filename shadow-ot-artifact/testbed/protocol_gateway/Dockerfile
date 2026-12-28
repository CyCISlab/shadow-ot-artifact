FROM python:3.9-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY gateway_app.py .
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Service surfaces preserved for federate measurement.
# Telnet (23) is advertised as a banner-only stub; no shell is exposed.
EXPOSE 80 23 502 20000

CMD ["python", "gateway_app.py"]
