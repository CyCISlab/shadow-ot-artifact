FROM python:3.9-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY camera_app.py .
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Service surfaces preserved:
#   tcp/80  - HTTP management
#   tcp/22  - SSH banner-only stub (no shell)
#   tcp/5020 - Modbus-gateway pivot surface (FC03 read-only in public release)
# REMOVED in the public release:
#   - openssh-server package and hardcoded root password
#   - "backdoor" service on tcp/9999
EXPOSE 80 22 5020

CMD ["python", "camera_app.py"]
