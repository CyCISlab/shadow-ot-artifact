# -*- coding: utf-8 -*-
"""
Smoke test for the Shadow-OT testbed.

Usage:
    docker compose up -d
    python smoke_test.py
"""

from __future__ import annotations
import json
import socket
import struct
import sys
import time
import urllib.error
import urllib.request


HTTP_ENDPOINTS = [
    ("legacy_hmi",       "http://localhost:8040/",  "legacy_hmi_reference_class"),
    ("printer",          "http://localhost:8030/",  "printer_reference_class"),
    ("protocol_gateway", "http://localhost:8050/",  "protocol_gateway_reference_class"),
    ("ip_camera",        "http://localhost:8020/",  "ip_camera_reference_class"),
    ("wireless_ap",      "http://localhost:8060/",  "wireless_ap_reference_class"),
    ("sim_plc",          "http://localhost:8580/",  "Reference PLC"),
]

# Each (label, URL, JSON-body, expected key in response).
MODBUS_FORWARD_ENDPOINTS = [
    ("protocol_gateway", "http://localhost:8050/api/modbus/read?address=0&count=4", None,  "registers"),
    ("ip_camera",        "http://localhost:8020/api/modbus/forward",
        {"target": "192.168.95.2", "port": 502, "function": 3, "address": 0, "count": 4},  "registers"),
    ("printer",          "http://localhost:8030/api/modbus",
        {"ip": "192.168.95.2", "port": 502, "function": 3, "address": 0, "count": 4},      "registers"),
    ("legacy_hmi",       "http://localhost:8040/api/read?address=0&count=4", None,         "registers"),
]


def http_get(url, timeout=5):
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")


def http_post_json(url, payload, timeout=5):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")


def direct_modbus_read(host, port, address, count, unit_id=1, timeout=3):
    """Issue a raw Modbus TCP FC03 directly. Bypasses Flask."""
    pdu = struct.pack(">BHH", 3, address, count)
    mbap = struct.pack(">HHHB", 1, 0, len(pdu) + 1, unit_id)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    sock.connect((host, port))
    sock.send(mbap + pdu)
    response = sock.recv(256)
    sock.close()
    if len(response) < 9:
        return None
    # Modbus FC03 response layout: MBAP(7) + function(1) + byte_count(1) + data
    # response[8] is byte_count; response[9:] is the register bytes.
    data = response[8:]
    byte_count = data[0] if data else 0
    registers = []
    for i in range(1, byte_count + 1, 2):
        if i + 1 < len(data):
            registers.append(struct.unpack(">H", data[i:i+2])[0])
    return registers


def main():
    print("Shadow-OT testbed smoke test")
    print("=" * 60)
    print("Waiting 3s for containers to settle...")
    time.sleep(3)

    results = []

    # ---- Phase 1: HTTP roots ----
    print("\n[1/4] HTTP root surface probes")
    for name, url, expected in HTTP_ENDPOINTS:
        try:
            status, body = http_get(url, timeout=5)
            ok = status == 200 and expected in body
            verdict = "PASS" if ok else "FAIL"
            print(f"   {verdict:4s}  {name:<18s}  status={status}  expected='{expected}' "
                  f"{'present' if expected in body else 'MISSING'}")
            results.append(("http", name, ok))
        except (urllib.error.URLError, ConnectionRefusedError, OSError) as e:
            print(f"   FAIL  {name:<18s}  {type(e).__name__}: {e}")
            results.append(("http", name, False))

    # ---- Phase 2: Direct Modbus to sim_plc ----
    print("\n[2/4] Direct Modbus FC03 to sim_plc (localhost:8502)")
    try:
        regs = direct_modbus_read("127.0.0.1", 8502, 0, 4)
        if regs is not None and len(regs) == 4:
            print(f"   PASS  sim_plc            registers[0..3] = {regs}")
            results.append(("modbus_direct", "sim_plc", True))
            sim_plc_regs = regs
        else:
            print(f"   FAIL  sim_plc            unexpected response: {regs}")
            results.append(("modbus_direct", "sim_plc", False))
            sim_plc_regs = None
    except (ConnectionRefusedError, OSError) as e:
        print(f"   FAIL  sim_plc            {type(e).__name__}: {e}")
        results.append(("modbus_direct", "sim_plc", False))
        sim_plc_regs = None

    # ---- Phase 3: Modbus forwarders through each device ----
    print("\n[3/4] Modbus forwarding through each shadow device")
    for name, url, payload, expected_key in MODBUS_FORWARD_ENDPOINTS:
        try:
            if payload is None:
                status, body = http_get(url, timeout=5)
            else:
                status, body = http_post_json(url, payload, timeout=5)
            data = json.loads(body)
            regs = data.get(expected_key)
            ok = status == 200 and isinstance(regs, list) and len(regs) > 0
            if ok and sim_plc_regs is not None:
                matches = regs[:len(sim_plc_regs)] == sim_plc_regs
                marker = "match" if matches else "differ"
                # The PLC registers drift over time due to the simulator's
                # noise loop, so non-exact match across the two reads is OK
                # as long as both return register data of the right shape.
                print(f"   PASS  {name:<18s}  registers={regs}  vs sim_plc={sim_plc_regs} ({marker})")
            elif ok:
                print(f"   PASS  {name:<18s}  registers={regs}")
            else:
                print(f"   FAIL  {name:<18s}  status={status}  body={body[:120]}")
            results.append(("modbus_forward", name, ok))
        except (urllib.error.URLError, ConnectionRefusedError, OSError, ValueError) as e:
            print(f"   FAIL  {name:<18s}  {type(e).__name__}: {e}")
            results.append(("modbus_forward", name, False))

    # ---- Phase 4: Stub surfaces respond ----
    print("\n[4/4] Stubbed exec surfaces respond (route preservation)")
    stub_endpoints = [
        ("legacy_hmi/api/cmd",       "http://localhost:8040/api/cmd"),
        ("protocol_gateway/exec",    "http://localhost:8050/api/exec"),
        ("printer/api/exec",         "http://localhost:8030/api/exec"),
        ("ip_camera/api/exec",       "http://localhost:8020/api/exec"),
        ("wireless_ap/api/exec",     "http://localhost:8060/api/exec"),
    ]
    for name, url in stub_endpoints:
        try:
            status, body = http_post_json(url, {"cmd": "id"}, timeout=3)
            data = json.loads(body)
            ok = data.get("status") == "service available" and data.get("version") == "stub"
            verdict = "PASS" if ok else "FAIL"
            print(f"   {verdict:4s}  {name:<26s}  response={body[:80]}")
            results.append(("stub", name, ok))
        except (urllib.error.URLError, ValueError, OSError) as e:
            print(f"   FAIL  {name:<26s}  {type(e).__name__}: {e}")
            results.append(("stub", name, False))

    # ---- Summary ----
    print("\n" + "=" * 60)
    total = len(results)
    passed = sum(1 for _, _, ok in results if ok)
    print(f"SUMMARY: {passed} / {total} checks passed")
    if passed == total:
        print("Testbed measurement surfaces verified.")
        print("Next: run a federate smoke composition and diff against")
        print("per_breaker_reachability.csv. See VERIFICATION.md step 4.")
        return 0
    print("One or more measurement surfaces failed.")
    print("cannot be expected to reproduce per_breaker_reachability.csv")
    print("until these are fixed. See VERIFICATION.md troubleshooting.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
