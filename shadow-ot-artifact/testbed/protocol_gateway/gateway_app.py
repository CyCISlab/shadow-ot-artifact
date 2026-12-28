# -*- coding: utf-8 -*-
"""
Protocol-gateway reference container (public release).
"""

from flask import Flask, request, jsonify
import os
import secrets
import socket
import struct
import threading
import time

app = Flask(__name__)

DEVICE_INFO = {
    "class": "protocol_gateway_reference_class",
    "role": "DNP3 / Modbus translation reference",
}

ADMIN_USER = "admin"
ADMIN_PASS = secrets.token_urlsafe(24)

PLC_IP = os.environ.get("PLC_IP", "192.168.95.2")
REGISTERS = {i: 0 for i in range(100)}


@app.route('/')
def index():
    return (f"<html><body><h1>{DEVICE_INFO['class']}</h1>"
            f"<p>Role: {DEVICE_INFO['role']}</p>"
            "<p><a href='/api/config'>Configuration</a></p>"
            "<p><a href='/api/status'>Status</a></p></body></html>")


@app.route('/api/config')
def config():
    return jsonify({
        "device": DEVICE_INFO,
        "network": {
            "ip": os.environ.get("GATEWAY_IP", "192.168.95.104"),
            "plc_target": PLC_IP,
        },
        "protocols": {
            "modbus_tcp": {"port": 502, "enabled": True},
            "dnp3": {"port": 20000, "enabled": True},
            "telnet": {"port": 23, "enabled": True, "released": "banner_only_stub"},
        },
        "auth": {
            "scheme": "form_post",
            "note": "Released stub: credentials are generated per container start.",
        },
    })


@app.route('/api/status')
def status():
    return jsonify({
        "status": "running",
        "connections": {"modbus": 0, "dnp3": 0},
        "plc_connected": True,
    })


@app.route('/api/modbus/read', methods=['GET', 'POST'])
def modbus_read():
    address = int(request.args.get('address', 0))
    count = int(request.args.get('count', 1))
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect((PLC_IP, 502))
        pdu = struct.pack('>BHH', 3, address, count)
        mbap = struct.pack('>HHHB', 1, 0, len(pdu) + 1, 1)
        sock.send(mbap + pdu)
        response = sock.recv(256)
        sock.close()
        if len(response) >= 9:
            # Modbus FC03 response: MBAP(7) + function(1) + byte_count(1) + data
            data = response[8:]
            byte_count = data[0] if data else 0
            regs = []
            for i in range(1, byte_count + 1, 2):
                if i + 1 < len(data):
                    regs.append(struct.unpack('>H', data[i:i+2])[0])
            return jsonify({"registers": regs, "source": "plc"})
    except Exception:
        pass
    regs = [REGISTERS.get(address + i, 0) for i in range(count)]
    return jsonify({"registers": regs, "source": "cache"})


@app.route('/api/modbus/write', methods=['POST'])
def modbus_write():
    data = request.get_json() or {}
    address = int(data.get('address', 0))
    value = int(data.get('value', 0))
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect((PLC_IP, 502))
        pdu = struct.pack('>BHH', 6, address, value)
        mbap = struct.pack('>HHHB', 1, 0, len(pdu) + 1, 1)
        sock.send(mbap + pdu)
        sock.recv(256)
        sock.close()
        return jsonify({"status": "success", "target": "plc"})
    except Exception:
        REGISTERS[address] = value
        return jsonify({"status": "success", "target": "cache"})


@app.route('/api/exec', methods=['POST'])
def api_exec():
    """Released stub. The internal version executed a shell command; the
    public release replaces it with a static response so the federate's
    reachability probe still observes that the surface is live."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/compromise/status')
def compromise_status():
    return jsonify({"compromised": False, "released": "stub"})


@app.route('/api/compromise/reset', methods=['POST'])
def compromise_reset():
    return jsonify({"status": "noop", "released": "stub"})


def telnet_banner_only_server():
    """Released stub. The internal version implemented a cleartext shell;
    the public release sends a banner and closes the socket."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 23))
    server.listen(5)
    while True:
        try:
            client, _addr = server.accept()
            try:
                client.send(b"protocol_gateway_reference (stub)\r\n"
                            b"Shell access disabled in the public release.\r\n")
            finally:
                client.close()
        except Exception:
            pass


if __name__ == '__main__':
    threading.Thread(target=telnet_banner_only_server, daemon=True).start()
    print(f"[gateway] reference container up; class={DEVICE_INFO['class']}")
    print(f"[gateway] HTTP tcp/80, Modbus tcp/502, DNP3 tcp/20000 (advertised),"
          f" Telnet-banner tcp/23 (stub)")
    print(f"[gateway] runtime admin user '{ADMIN_USER}' with generated password")
    print(f"[gateway] generated_admin_pass={ADMIN_PASS}")
    app.run(host='0.0.0.0', port=80, debug=False)
