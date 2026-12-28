# -*- coding: utf-8 -*-
"""
Network-printer reference container (public release).
"""

from flask import Flask, request, jsonify
import os
import secrets
import socket
import struct
import threading

app = Flask(__name__)

DEVICE_INFO = {
    "class": "printer_reference_class",
    "role": "unmanaged network-printer reference (testbed)",
}

NETWORK_CONFIG = {
    "it_interface": {
        "ip": os.environ.get("IT_IP", "10.0.0.50"),
        "vlan": 10,
    },
    "ot_interface": {
        "ip": os.environ.get("OT_IP", "192.168.95.102"),
        "vlan": 95,
    },
}

SNMP_CONFIG = {
    "community_read": secrets.token_urlsafe(12),
    "community_write": secrets.token_urlsafe(16),
}

# Placeholder job list. The internal version contained suggestive document
# names; the public release uses neutral placeholders only.
PRINT_JOBS = [
    {"id": 1001, "user": "user-a", "doc": "placeholder_doc_1.pdf", "pages": 1},
    {"id": 1002, "user": "user-b", "doc": "placeholder_doc_2.pdf", "pages": 1},
]

VISIBLE_HOSTS = {
    "192.168.95.2":   {"name": "plc_reference",     "services": [80, 502]},
    "192.168.95.5":   {"name": "hmi_reference",     "services": [80, 502]},
    "192.168.95.104": {"name": "gateway_reference", "services": [80, 502, 20000]},
}


@app.route('/')
def index():
    return ("<html><body>"
            f"<h1>{DEVICE_INFO['class']}</h1>"
            "<p>Status: Ready</p>"
            "<ul>"
            "<li><a href='/config'>Configuration</a></li>"
            "<li><a href='/jobs'>Print Jobs</a></li>"
            "<li><a href='/network'>Network</a></li>"
            "<li><a href='/api/scan'>Visible Hosts</a></li>"
            "</ul></body></html>")


@app.route('/config')
def config():
    return jsonify({
        "device": DEVICE_INFO,
        "network": NETWORK_CONFIG,
        "snmp": {"v3_enabled": False,
                 "note": "Community strings generated per container start;"
                         " values not exposed via this endpoint in the public release."},
        "services": {"http": 80, "snmp": 161, "raw_9100": 9100},
    })


@app.route('/jobs')
def jobs():
    return jsonify({"status": "success", "jobs": PRINT_JOBS})


@app.route('/network')
def network():
    return jsonify({
        "status": "success",
        "interfaces": NETWORK_CONFIG,
        "note": "Printer is modelled as IT-OT-adjacent reference class.",
    })


@app.route('/api/scan')
def api_scan():
    results = []
    for ip, info in VISIBLE_HOSTS.items():
        results.append({
            "ip": ip,
            "hostname": info["name"],
            "services": info["services"],
            "status": "up",
        })
    return jsonify({"status": "success", "hosts": results})


@app.route('/api/proxy', methods=['POST'])
def api_proxy():
    """Released stub. The internal version implemented a raw TCP proxy that
    could route arbitrary payloads to arbitrary targets; the public release
    returns a static response so the federate's surface probe still observes
    the route, without offering the relay capability."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/modbus', methods=['POST'])
def api_modbus():
    """Modbus forwarding endpoint, preserved because the federate uses it as
    a reachability surface. Forwards a read request to the simulated PLC
    only; the public release does not expose arbitrary multi-function write
    capability beyond what the simulated PLC itself accepts."""
    data = request.get_json() or {}
    target_ip = data.get('ip', '192.168.95.2')
    target_port = int(data.get('port', 502))
    function = int(data.get('function', 3))
    address = int(data.get('address', 0))
    count = int(data.get('count', 1))
    if function != 3:
        return jsonify({"status": "service available",
                        "version": "stub",
                        "note": "Released stub: only read-holding-registers (FC03)"
                                " is forwarded by the public release of this proxy."})
    try:
        pdu = struct.pack('>BHH', function, address, count)
        length = len(pdu) + 1
        mbap = struct.pack('>HHHB', 1, 0, length, 1)
        frame = mbap + pdu
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect((target_ip, target_port))
        sock.send(frame)
        response = sock.recv(256)
        sock.close()
        if len(response) >= 9:
            # Modbus FC03 response: MBAP(7) + function(1) + byte_count(1) + data
            data_bytes = response[8:]
            byte_count = data_bytes[0] if data_bytes else 0
            registers = []
            for i in range(1, byte_count + 1, 2):
                if i + 1 < len(data_bytes):
                    registers.append(struct.unpack('>H', data_bytes[i:i+2])[0])
            return jsonify({"status": "success", "registers": registers})
        return jsonify({"status": "success", "raw": response.hex()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/pjl', methods=['POST'])
def api_pjl():
    """Released stub. The internal version simulated PJL command processing
    including @PJL RDYMSG-style display tampering; the public release returns
    a static response so the surface is observable but the execution path
    is removed."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/exec', methods=['POST'])
def api_exec():
    """Released stub. The internal version executed shell commands."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/snmp/get', methods=['GET'])
def snmp_get():
    return jsonify({"status": "service available",
                    "version": "stub",
                    "note": "SNMP responder shape preserved; community-string"
                            " enumeration is not supported by the public release."})


@app.route('/api/snmp/set', methods=['POST'])
def snmp_set():
    """Released stub. The internal version permitted SNMP writes under a
    public community; the public release disables writes entirely."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/compromise/status')
def compromise_status():
    return jsonify({"compromised": False, "released": "stub"})


@app.route('/api/compromise/reset', methods=['POST'])
def compromise_reset():
    return jsonify({"status": "noop", "released": "stub"})


def pjl_banner_only_server():
    """Released stub. The internal version interpreted @PJL commands and
    could simulate display tampering; the public release answers with a
    fixed @PJL OK banner and closes the connection."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 9100))
    server.listen(5)
    while True:
        try:
            client, _addr = server.accept()
            try:
                client.recv(2048)
                client.send(b"@PJL OK\r\n")
            finally:
                client.close()
        except Exception:
            pass


if __name__ == '__main__':
    threading.Thread(target=pjl_banner_only_server, daemon=True).start()
    print(f"[printer] reference container up; class={DEVICE_INFO['class']}")
    print(f"[printer] HTTP tcp/80, raw-9100 tcp/9100 (banner-only stub),"
          f" SNMP udp/161 (stub)")
    app.run(host='0.0.0.0', port=80, debug=False)
