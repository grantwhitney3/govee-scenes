#!/usr/bin/env python3
"""Test LAN connectivity to a Govee light at a known IP.

Does not use the Cloud API or an API key. Sends UDP commands directly
to the device (commands to port 4003).

Usage:
    python test_lan.py 192.168.1.50
    python test_lan.py 192.168.1.50 --toggle
    python test_lan.py 192.168.1.50 --on
    python test_lan.py 192.168.1.50 --off
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import time

SEND_PORT = 4003


def send_command(ip: str, payload: dict, timeout: float) -> dict | None:
    """Send a Govee LAN UDP command and return the response data, if any."""
    message = json.dumps(payload).encode("utf-8")
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", 0))
    sock.settimeout(timeout)
    try:
        sock.sendto(message, (ip, SEND_PORT))
        response_data, _addr = sock.recvfrom(1024)
        response = json.loads(response_data.decode("utf-8"))
        return response.get("msg", {}).get("data")
    except socket.timeout:
        return None
    finally:
        sock.close()


def get_status(ip: str, timeout: float) -> dict | None:
    return send_command(ip, {"msg": {"cmd": "devStatus", "data": {}}}, timeout)


def set_power(ip: str, on: bool, timeout: float) -> None:
    # Power commands are fire-and-forget; devices often do not reply.
    payload = {"msg": {"cmd": "turn", "data": {"value": 1 if on else 0}}}
    message = json.dumps(payload).encode("utf-8")
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(message, (ip, SEND_PORT))
    finally:
        sock.close()


def format_status(status: dict) -> str:
    on_off = status.get("onOff")
    power_label = {0: "OFF", 1: "ON"}.get(on_off, f"unknown ({on_off})")
    brightness = status.get("brightness")
    color = status.get("color") or {}
    kelvin = status.get("colorTemInKelvin")

    lines = [
        f"  Power:      {power_label}",
        f"  Brightness: {brightness}",
    ]
    if color:
        lines.append(
            f"  Color:      RGB({color.get('r')}, {color.get('g')}, {color.get('b')})"
        )
    if kelvin:
        lines.append(f"  Kelvin:     {kelvin}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Test Govee LAN status/power for a known device IP."
    )
    parser.add_argument("ip", help="Device IP address (from your router DHCP list)")
    parser.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        help="UDP timeout in seconds (default: 2.0)",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--on", action="store_true", help="Turn the device on")
    group.add_argument("--off", action="store_true", help="Turn the device off")
    group.add_argument(
        "--toggle",
        action="store_true",
        help="Flip power state (reads status first)",
    )
    args = parser.parse_args()

    print(f"Querying status at {args.ip} (timeout {args.timeout}s)...")
    try:
        status = get_status(args.ip, args.timeout)
    except OSError as exc:
        print(f"FAILED: network error talking to {args.ip}: {exc}", file=sys.stderr)
        return 1

    if status is None:
        print(
            f"FAILED: no LAN response from {args.ip}.\n"
            "Check that:\n"
            "  - The IP is correct (router DHCP list)\n"
            "  - LAN Control is enabled in the Govee app\n"
            "  - PC and bulb are on the same network (not guest/IoT/VPN)\n"
            "  - Windows Firewall allows Python UDP traffic",
            file=sys.stderr,
        )
        return 1

    print("Status OK:")
    print(format_status(status))

    if not (args.on or args.off or args.toggle):
        print("\nLAN status query succeeded.")
        return 0

    if args.on:
        target_on = True
    elif args.off:
        target_on = False
    else:
        target_on = status.get("onOff") != 1

    action = "ON" if target_on else "OFF"
    print(f"\nSending power {action}...")
    try:
        set_power(args.ip, target_on, args.timeout)
    except OSError as exc:
        print(f"FAILED: power command error: {exc}", file=sys.stderr)
        return 1

    time.sleep(0.5)
    print(f"Re-querying status at {args.ip}...")
    new_status = get_status(args.ip, args.timeout)
    if new_status is None:
        print("Power command sent, but could not re-read status.")
        return 0

    print("Status after power command:")
    print(format_status(new_status))

    expected = 1 if target_on else 0
    if new_status.get("onOff") == expected:
        print(f"\nLAN power control succeeded ({action}).")
        return 0

    print(
        f"\nWARNING: expected power {action}, got onOff={new_status.get('onOff')}.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
