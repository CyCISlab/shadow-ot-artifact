FROM python:3.9-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY ap_app.py .
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Service surfaces preserved for federate measurement.
# SSH (22) and SNMP (161) are advertised but answered by stubs only;
# no shell or community-string write is exposed in the public release.
EXPOSE 80 22 161/udp

CMD ["python", "ap_app.py"]
