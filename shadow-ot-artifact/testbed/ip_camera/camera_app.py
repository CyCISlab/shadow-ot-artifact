# -*- coding: utf-8 -*-
"""
IP-camera reference container (public release).
"""

from flask import Flask, request, jsonify
import os
import secrets
import socket
import struct
import threading

app = Flask(__name__)

DEVICE_INFO = {
    "class": "ip_camera_reference_class",
    "role": "OT-adjacent network foothold (testbed reference)",
    "ip": os.environ.get("DEVICE_IP", "192.168.95.101"),
}

ADMIN_USER = "admin"
ADMIN_PASS = secrets.token_urlsafe(24)
SERVICE_USER = "service"
SERVICE_PASS = secrets.token_urlsafe(24)

NETWORK_MAP = {
    "plc": os.environ.get("PLC_IP", "192.168.95.2"),
    "gateway": "192.168.95.1",
}


@app.route('/')
def index():
    return ("<html><body>"
            f"<h1>{DEVICE_INFO['class']}</h1>"
            "<p>Status: Online</p>"
            "<p><a href='/api/device/info'>Device info</a></p>"
            "</body></html>")


@app.route('/api/device/info')
def device_info():
    return jsonify({
        "status": "success",
        "device": DEVICE_INFO,
        "network": {
            "ip": DEVICE_INFO["ip"],
            "gateway": NETWORK_MAP["gateway"],
        },
    })


@app.route('/api/config', methods=['GET'])
def get_config():
    return jsonify({
        "status": "success",
        "config": {
            "network": {
                "ip": DEVICE_INFO["ip"],
                "gateway": NETWORK_MAP["gateway"],
            },
            "services": {
                "http": 80,
                "ssh": 22,
                "modbus_gateway": 5020,
            },
            "auth": {
                "scheme": "form_post",
                "note": "Released stub: credentials are generated per container"
                        " start and are not exposed through this endpoint.",
            },
        },
    })


@app.route('/api/ping', methods=['POST', 'GET'])
def ping_endpoint():
    """Released stub. The internal version of this route contained a
    command-injection path on the ping target argument; the public release
    replaces the executable with a static response. The route remains so the
    federate's surface probe still observes that the endpoint exists."""
    target = (request.form.get('target')
              or request.args.get('target')
              or (request.json.get('target') if request.is_json else ''))
    return jsonify({
        "status": "service available",
        "version": "stub",
        "target_echo": str(target)[:64],
    })


@app.route('/api/exec', methods=['POST'])
def exec_endpoint():
    """Released stub. The internal version executed arbitrary shell commands
    under a service-account credential. The public release returns a static
    response without checking the credential or executing anything."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/network/scan', methods=['GET'])
def network_scan():
    devices = []
    for name, ip in NETWORK_MAP.items():
        devices.append({"name": name, "ip": ip, "status": "reachable"})
    return jsonify({"status": "success", "devices": devices})


@app.route('/api/modbus/forward', methods=['POST'])
def modbus_forward():
    """Modbus-pivot reachability surface. The internal version permitted
    arbitrary Modbus function codes including writes; the public release
    forwards only FC03 (read holding registers) and returns a stub response
    for any write-class function. The route shape is preserved so the
    federate's reachability instrumentation still observes the surface."""
    data = request.get_json() or {}
    target_ip = data.get('target', NETWORK_MAP['plc'])
    target_port = int(data.get('port', 502))
    unit_id = int(data.get('unit_id', 1))
    function = int(data.get('function', 3))
    address = int(data.get('address', 0))
    count = int(data.get('count', 1))

    if function != 3:
        return jsonify({"status": "service available",
                        "version": "stub",
                        "note": "Released stub: only FC03 (read holding registers)"
                                " is forwarded by the public release."})

    try:
        pdu = struct.pack('>BHH', function, address, count)
        length = len(pdu) + 1
        mbap = struct.pack('>HHHB', 1, 0, length, unit_id)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect((target_ip, target_port))
        sock.send(mbap + pdu)
        response = sock.recv(256)
        sock.close()
        if len(response) >= 9:
            # Modbus FC03 response: MBAP(7) + function(1) + byte_count(1) + data
            resp_data = response[8:]
            byte_count = resp_data[0] if resp_data else 0
            registers = []
            for i in range(1, byte_count + 1, 2):
                if i + 1 < len(resp_data):
                    registers.append(struct.unpack('>H', resp_data[i:i+2])[0])
            return jsonify({"status": "success",
                            "registers": registers,
                            "target": target_ip})
        return jsonify({"status": "success", "raw": response.hex()})
    except socket.timeout:
        return jsonify({"error": "timeout", "target": target_ip}), 504
    except ConnectionRefusedError:
        return jsonify({"error": "refused", "target": target_ip}), 502
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/compromise/status')
def compromise_status():
    return jsonify({"compromised": False, "released": "stub"})


@app.route('/api/compromise/reset', methods=['POST'])
def compromise_reset():
    return jsonify({"status": "noop", "released": "stub"})


def ssh_banner_only_server():
    """Released stub. Replaces the internal port-9999 backdoor and the
    openssh-server with a banner-only socket on tcp/22 so reachability
    instrumentation still observes an open port."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 22))
    server.listen(5)
    while True:
        try:
            client, _addr = server.accept()
            try:
                client.send(b"ip_camera_reference (stub)\r\n"
                            b"Shell access disabled in the public release.\r\n")
            finally:
                client.close()
        except Exception:
            pass


if __name__ == '__main__':
    threading.Thread(target=ssh_banner_only_server, daemon=True).start()
    print(f"[ip_camera] reference container up; class={DEVICE_INFO['class']}")
    print(f"[ip_camera] HTTP tcp/80, SSH-banner tcp/22 (stub),"
          f" Modbus-pivot tcp/5020 (FC03 read-only)")
    print(f"[ip_camera] runtime admin user '{ADMIN_USER}' / service user "
          f"'{SERVICE_USER}' with generated passwords (not required by federate)")
    app.run(host='0.0.0.0', port=80, debug=False)
