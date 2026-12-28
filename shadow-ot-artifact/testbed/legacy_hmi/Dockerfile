FROM python:3.9-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY hmi_app.py .
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Preserved surfaces:
#   tcp/80  - HTTP HMI front-end
#   tcp/23  - Telnet-banner stub (no shell)
#   tcp/502 - Forwarded Modbus client surface
# Removed: telnetd package, hardcoded credentials, command-exec endpoints.
EXPOSE 80 23 502

CMD ["python", "hmi_app.py"]
