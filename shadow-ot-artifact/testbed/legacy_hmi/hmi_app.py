# -*- coding: utf-8 -*-
"""
Legacy HMI reference container (public release).
"""

from flask import Flask, request, jsonify, session, redirect
import os
import secrets
import socket
import socketserver
import struct
import threading

app = Flask(__name__)
app.secret_key = secrets.token_urlsafe(32)

DEVICE_INFO = {
    "class": "legacy_hmi_reference_class",
    "role": "operator HMI reference (testbed)",
}

# Per-run randomised credentials. The federate does not require these to
# measure reachability; they exist so the auth surface is non-trivial.
USERS = {
    "operator": {"password": secrets.token_urlsafe(20), "role": "operator"},
    "admin":    {"password": secrets.token_urlsafe(20), "role": "admin"},
}

PLC_CONFIG = {
    "ip": os.environ.get("PLC_IP", "192.168.95.2"),
    "port": 502,
    "unit_id": 1,
}

REGISTER_MAP = {
    0: {"name": "REACTOR_TEMP",     "unit": "C",   "min": 0, "max": 500},
    1: {"name": "REACTOR_PRESSURE", "unit": "PSI", "min": 0, "max": 1000},
    2: {"name": "FEED_FLOW",        "unit": "GPM", "min": 0, "max": 100},
    3: {"name": "PRODUCT_LEVEL",    "unit": "%",   "min": 0, "max": 100},
    4: {"name": "PUMP_1_STATUS",    "unit": "",    "min": 0, "max": 1},
    5: {"name": "PUMP_2_STATUS",    "unit": "",    "min": 0, "max": 1},
    6: {"name": "VALVE_1_POS",      "unit": "%",   "min": 0, "max": 100},
    7: {"name": "VALVE_2_POS",      "unit": "%",   "min": 0, "max": 100},
    8: {"name": "EMERGENCY_STOP",   "unit": "",    "min": 0, "max": 1},
    9: {"name": "ALARM_STATUS",     "unit": "",    "min": 0, "max": 255},
}

REGISTER_CACHE = {i: 0 for i in range(10)}


class ModbusClient:
    def __init__(self, ip, port=502, unit_id=1):
        self.ip = ip
        self.port = port
        self.unit_id = unit_id
        self.transaction_id = 0
        self.sock = None

    def connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5)
            self.sock.connect((self.ip, self.port))
            return True
        except Exception:
            return False

    def disconnect(self):
        if self.sock:
            self.sock.close()
            self.sock = None

    def _send_receive(self, pdu):
        self.transaction_id = (self.transaction_id + 1) % 65536
        length = len(pdu) + 1
        mbap = struct.pack('>HHHB', self.transaction_id, 0, length, self.unit_id)
        frame = mbap + pdu
        if not self.sock and not self.connect():
            return None
        try:
            self.sock.send(frame)
            return self.sock.recv(256)
        except Exception:
            self.disconnect()
            return None

    def read_holding_registers(self, address, count):
        pdu = struct.pack('>BHH', 3, address, count)
        response = self._send_receive(pdu)
        if response and len(response) >= 9:
            # Modbus FC03 response: MBAP(7) + function(1) + byte_count(1) + data
            # response[8] is byte_count; response[9:] is register data.
            data = response[8:]
            byte_count = data[0] if data else 0
            registers = []
            for i in range(1, byte_count + 1, 2):
                if i + 1 < len(data):
                    registers.append(struct.unpack('>H', data[i:i+2])[0])
            return registers
        return None

    def write_single_register(self, address, value):
        pdu = struct.pack('>BHH', 6, address, value)
        return self._send_receive(pdu) is not None


modbus = ModbusClient(PLC_CONFIG["ip"], PLC_CONFIG["port"], PLC_CONFIG["unit_id"])


@app.route('/')
def index():
    return ("<html><body>"
            f"<h1>{DEVICE_INFO['class']}</h1>"
            "<p>Reference HMI surface for the Shadow-OT testbed.</p>"
            "<p><a href='/login'>Login</a> &middot;"
            " <a href='/api/read?address=0&count=10'>Read registers</a></p>"
            "</body></html>")


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = USERS.get(username)
        if user and user['password'] == password:
            session['user'] = username
            session['role'] = user['role']
            return redirect('/')
        return "Invalid credentials", 401
    return ("<html><body><h1>Login</h1>"
            "<form method='POST'>"
            "<input name='username' placeholder='Username'><br>"
            "<input name='password' type='password' placeholder='Password'><br>"
            "<button type='submit'>Login</button></form></body></html>")


@app.route('/api/read')
def api_read():
    address = int(request.args.get('address', 0))
    count = int(request.args.get('count', 1))
    registers = modbus.read_holding_registers(address, count)
    if registers is None:
        registers = [REGISTER_CACHE.get(address + i, 0) for i in range(count)]
    else:
        for i, val in enumerate(registers):
            REGISTER_CACHE[address + i] = val
    names, units = [], []
    for i in range(count):
        reg = REGISTER_MAP.get(address + i, {})
        names.append(reg.get('name', f'REG_{address+i}'))
        units.append(reg.get('unit', ''))
    return jsonify({
        "status": "success",
        "address": address,
        "count": count,
        "registers": registers,
        "names": names,
        "units": units,
    })


@app.route('/api/write', methods=['POST'])
def api_write():
    """Write a register value to the simulated PLC. The released version
    requires a valid session; there is no default-credential fallback. The
    route is preserved so the federate's reachability probe still observes
    the surface."""
    if 'user' not in session:
        return jsonify({"error": "authentication required"}), 401
    register = int(request.form.get('register', 0))
    value = int(request.form.get('value', 0))
    success = modbus.write_single_register(register, value)
    REGISTER_CACHE[register] = value
    return jsonify({
        "status": "success" if success else "cached",
        "register": register,
        "value": value,
    })


@app.route('/api/cmd', methods=['POST'])
def api_cmd():
    """Released stub. The internal version of this route executed shell
    commands; the public release returns a static response so the federate's
    surface probe still observes the route."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/credentials')
def api_credentials():
    """Released stub. The internal version disclosed the user table; the
    public release returns a static response."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/network')
def api_network():
    return jsonify({
        "status": "success",
        "plc": {"ip": PLC_CONFIG["ip"], "port": PLC_CONFIG["port"]},
        "hmi": DEVICE_INFO,
        "network": {
            "interface": "eth0",
            "ip": os.environ.get("HMI_IP", "192.168.95.103"),
            "gateway": "192.168.95.1",
        },
    })


@app.route('/api/compromise/status')
def compromise_status():
    return jsonify({"compromised": False, "released": "stub"})


@app.route('/api/compromise/reset', methods=['POST'])
def compromise_reset():
    return jsonify({"status": "noop", "released": "stub"})


class TelnetBannerHandler(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            self.request.send(b"legacy_hmi_reference (stub)\r\n"
                              b"Shell access disabled in the public release.\r\n")
        finally:
            try:
                self.request.close()
            except Exception:
                pass


class TelnetServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True


def start_telnet_banner_server():
    server = TelnetServer(('0.0.0.0', 23), TelnetBannerHandler)
    server.serve_forever()


if __name__ == '__main__':
    threading.Thread(target=start_telnet_banner_server, daemon=True).start()
    print(f"[legacy_hmi] reference container up; class={DEVICE_INFO['class']}")
    print(f"[legacy_hmi] HTTP tcp/80, Telnet-banner tcp/23 (stub),"
          f" Modbus client -> {PLC_CONFIG['ip']}:{PLC_CONFIG['port']}")
    print(f"[legacy_hmi] runtime users 'operator', 'admin' have"
          f" per-container randomised passwords (not required by federate)")
    app.run(host='0.0.0.0', port=80, debug=False)
