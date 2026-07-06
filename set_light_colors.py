#!/usr/bin/env python3
"""Set random colors and brightness on multiple Govee bulbs via LAN UDP."""

import json
import random
import socket
import time

IPS = [
    "192.168.0.60",
    "192.168.0.65",
    "192.168.0.66",
    "192.168.0.67",
]
PORT = 4003
INTERVAL = 0.8


def turn_on_payload() -> dict:
    return {"msg": {"cmd": "turn", "data": {"value": 1}}}


def color_payload(r: int, g: int, b: int) -> dict:
    return {
        "msg": {
            "cmd": "colorwc",
            "data": {
                "color": {"r": r, "g": g, "b": b},
                "colorTemInKelvin": 0,
            },
        }
    }


def brightness_payload(value: int) -> dict:
    return {"msg": {"cmd": "brightness", "data": {"value": value}}}


def send(sock: socket.socket, ip: str, payload: dict) -> None:
    sock.sendto(json.dumps(payload).encode("utf-8"), (ip, PORT))


def update_light(sock: socket.socket, ip: str) -> tuple[int, int, int, int]:
    r = random.randint(0, 255)
    g = random.randint(0, 255)
    b = random.randint(0, 255)
    brightness = random.randint(1, 100)

    send(sock, ip, turn_on_payload())
    send(sock, ip, color_payload(r, g, b))
    send(sock, ip, brightness_payload(brightness))
    return r, g, b, brightness


def main() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        while True:
            for ip in IPS:
                r, g, b, brightness = update_light(sock, ip)
                print(f"{ip}: RGB({r}, {g}, {b}) brightness={brightness}")
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        sock.close()


if __name__ == "__main__":
    main()
