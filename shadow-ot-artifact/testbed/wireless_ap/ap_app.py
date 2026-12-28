# -*- coding: utf-8 -*-
"""
Wireless AP reference container (public release).
"""

from flask import Flask, request, jsonify
import os
import secrets
import socket
import threading

app = Flask(__name__)

DEVICE_INFO = {
    "class": "wireless_ap_reference_class",
    "role": "unmanaged wireless management surface (testbed reference)",
}

# Per-build / per-run randomised credential. Captured once at startup; the
# federate does not need to authenticate to measure reachability, so the
# value never has to leave the container. Released stub: no default creds.
ADMIN_USER = "admin"
ADMIN_PASS = secrets.token_urlsafe(24)

WIRELESS_CLIENTS = [
    {"mac": "00:00:00:00:00:01", "ip": "192.168.95.150", "hostname": "client-A"},
    {"mac": "00:00:00:00:00:02", "ip": "192.168.95.151", "hostname": "client-B"},
]


@app.route('/')
def index():
    return ("<html><body>"
            "<h1>Wireless AP (reference class)</h1>"
            f"<p>Class: {DEVICE_INFO['class']}</p>"
            "<p><a href='/api/config'>Configuration</a></p>"
            "<p><a href='/api/clients'>Connected Clients</a></p>"
            "</body></html>")


@app.route('/api/config')
def config():
    return jsonify({
        "device": DEVICE_INFO,
        "wireless": {
            "ssid": "ot-network-reference",
            "security": "WPA2-PSK",
        },
        "network": {
            "ip": os.environ.get("AP_IP", "192.168.95.105"),
            "vlan": 95,
        },
        "auth": {
            "scheme": "form_post",
            "note": "Released stub: credentials are generated per container start"
                    " and are not exposed via this endpoint.",
        },
    })


@app.route('/api/clients')
def clients():
    return jsonify({"clients": WIRELESS_CLIENTS})


@app.route('/api/exec', methods=['POST'])
def api_exec():
    """Released stub. The internal version of this endpoint executed a shell
    command; in the public release this is replaced by a static response that
    preserves the route shape so the cyber federate still observes that the
    surface is reachable, without actually granting execution."""
    return jsonify({"status": "service available", "version": "stub"})


@app.route('/api/compromise/status')
def compromise_status():
    return jsonify({"compromised": False, "released": "stub"})


@app.route('/api/compromise/reset', methods=['POST'])
def compromise_reset():
    return jsonify({"status": "noop", "released": "stub"})


def ssh_banner_only_server():
    """Released stub. The internal version of this thread implemented a
    Telnet/SSH-style cleartext shell. The public release advertises the
    banner so reachability instrumentation still observes the open port, and
    closes the connection without authenticating or executing anything."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 22))
    server.listen(5)
    while True:
        try:
            client, _addr = server.accept()
            try:
                client.send(b"wireless_ap_reference (stub)\r\n"
                            b"Shell access disabled in the public release.\r\n")
            finally:
                client.close()
        except Exception:
            pass


if __name__ == '__main__':
    threading.Thread(target=ssh_banner_only_server, daemon=True).start()
    print(f"[wireless_ap] reference container up; class={DEVICE_INFO['class']}")
    print(f"[wireless_ap] HTTP tcp/80, SSH-banner tcp/22 (stub), SNMP udp/161 (stub)")
    print(f"[wireless_ap] runtime admin user '{ADMIN_USER}' "
          f"with generated password (printed for reference; not required by federate)")
    print(f"[wireless_ap] generated_admin_pass={ADMIN_PASS}")
    app.run(host='0.0.0.0', port=80, debug=False)
