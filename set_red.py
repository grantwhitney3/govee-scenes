#!/usr/bin/env python3
"""Send Govee LAN UDP packets to set a bulb to red (255, 0, 0)."""

import json
import socket
import time
import random

IP = "192.168.0.66"
PORT = 4003

turn_on = {"msg": {"cmd": "turn", "data": {"value": 1}}}
set_color = {
    "msg": {
        "cmd": "colorwc",
        "data": {
            "color": {"r": random.randint(0, 255)   , "g": random.randint(0, 255), "b": random.randint(0, 255)},
            "colorTemInKelvin": 0,
        },
    }
}

set_brightness = {
    "msg": {
        "cmd": "brightness",
         "data": {
             "value": random.randint(0, 100)
        },
    }
}


while True:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto(json.dumps(turn_on).encode("utf-8"), (IP, PORT))
    sock.sendto(json.dumps(set_color).encode("utf-8"), (IP, PORT))
    sock.sendto(json.dumps(set_brightness).encode("utf-8"), (IP, PORT))
    sock.close()
    print(f"Sent turn on + red (255, 0, 0) to {IP}:{PORT}")
    time.sleep(0.25)

    set_color = {
        "msg": {
            "cmd": "colorwc",
            "data": {
                "color": {"r": random.randint(0, 255)   , "g": random.randint(0, 255), "b": random.randint(0, 255)},
                "colorTemInKelvin": 0,
            },
        }
    }

    
    set_brightness = {
        "msg": {
            "cmd": "brightness",
            "data": {
                "value": random.randint(0, 100)
            },
        }
    }
