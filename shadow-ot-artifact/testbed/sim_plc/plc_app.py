# -*- coding: utf-8 -*-
"""
Simulated PLC for the Shadow-OT testbed (public release).
"""

from flask import Flask, request, jsonify
import socket
import struct
import threading
import time
import random

app = Flask(__name__)

DEVICE_INFO = {
    "class": "sim_plc_reference",
    "role": "benchmark Modbus responder",
}

REGISTERS = {
    0: 250,
    1: 450,
    2: 35,
    3: 67,
    4: 1,
    5: 1,
    6: 45,
    7: 78,
    8: 0,
    9: 0,
    100: 1,
    101: 1,
    102: 1,
    103: 1,
    104: 1,
    105: 1,
}

COILS = {i: 1 for i in range(200)}


def modbus_server():
    """Modbus TCP server on port 502. Preserved as the federate's measurement surface."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 502))
    server.listen(5)
    print("[PLC] Modbus responder ready on tcp/502")

    while True:
        try:
            client, addr = server.accept()
            while True:
                data = client.recv(256)
                if not data or len(data) < 8:
                    break
                trans_id = struct.unpack('>H', data[0:2])[0]
                proto_id = struct.unpack('>H', data[2:4])[0]
                length = struct.unpack('>H', data[4:6])[0]
                unit_id = data[6]
                function = data[7]

                if function == 3:
                    address = struct.unpack('>H', data[8:10])[0]
                    count = struct.unpack('>H', data[10:12])[0]
                    byte_count = count * 2
                    resp_pdu = struct.pack('BB', function, byte_count)
                    for i in range(count):
                        val = REGISTERS.get(address + i, 0)
                        resp_pdu += struct.pack('>H', val)
                    resp_len = len(resp_pdu) + 1
                    resp_mbap = struct.pack('>HHHB', trans_id, proto_id, resp_len, unit_id)
                    client.send(resp_mbap + resp_pdu)

                elif function == 6:
                    address = struct.unpack('>H', data[8:10])[0]
                    value = struct.unpack('>H', data[10:12])[0]
                    REGISTERS[address] = value
                    client.send(data[:12])

                elif function == 1:
                    address = struct.unpack('>H', data[8:10])[0]
                    count = struct.unpack('>H', data[10:12])[0]
                    byte_count = (count + 7) // 8
                    coil_bytes = bytearray(byte_count)
                    for i in range(count):
                        if COILS.get(address + i, 0):
                            coil_bytes[i // 8] |= (1 << (i % 8))
                    resp_pdu = struct.pack('BB', function, byte_count) + bytes(coil_bytes)
                    resp_len = len(resp_pdu) + 1
                    resp_mbap = struct.pack('>HHHB', trans_id, proto_id, resp_len, unit_id)
                    client.send(resp_mbap + resp_pdu)

                elif function == 5:
                    address = struct.unpack('>H', data[8:10])[0]
                    value = struct.unpack('>H', data[10:12])[0]
                    COILS[address] = 1 if value == 0xFF00 else 0
                    client.send(data[:12])

                else:
                    error_pdu = struct.pack('BB', function | 0x80, 1)
                    resp_len = len(error_pdu) + 1
                    resp_mbap = struct.pack('>HHHB', trans_id, proto_id, resp_len, unit_id)
                    client.send(resp_mbap + error_pdu)
            client.close()
        except Exception as e:
            print(f"[PLC] modbus error: {e}")


def process_simulation():
    while True:
        REGISTERS[0] = max(0, min(500, REGISTERS[0] + random.randint(-2, 2)))
        REGISTERS[1] = max(0, min(1000, REGISTERS[1] + random.randint(-5, 5)))
        REGISTERS[2] = max(0, min(100, REGISTERS[2] + random.randint(-1, 1)))
        time.sleep(1)


@app.route('/')
def index():
    return ("<html><body><h1>Reference PLC (sim_plc)</h1>"
            "<p>Class: sim_plc_reference</p>"
            "<p>Modbus TCP responder on port 502.</p>"
            "</body></html>")


@app.route('/api/registers')
def api_registers():
    return jsonify({"registers": REGISTERS})


@app.route('/api/coils')
def api_coils():
    return jsonify({"coils": COILS})


@app.route('/api/write', methods=['POST'])
def api_write():
    data = request.get_json() or {}
    address = int(data.get('address', 0))
    value = int(data.get('value', 0))
    REGISTERS[address] = value
    return jsonify({"status": "success", "address": address, "value": value})


@app.route('/api/coil', methods=['POST'])
def api_coil():
    data = request.get_json() or {}
    address = int(data.get('address', 0))
    value = int(data.get('value', 1))
    COILS[address] = value
    return jsonify({"status": "success", "address": address, "value": value})


if __name__ == '__main__':
    threading.Thread(target=modbus_server, daemon=True).start()
    threading.Thread(target=process_simulation, daemon=True).start()
    print(f"[PLC] sim_plc_reference up; HTTP on tcp/80, Modbus on tcp/502")
    app.run(host='0.0.0.0', port=80, debug=False)
