"""Sanitized copy of client.py for sharing. Use your real client.py locally."""

import os
import random
import time

from dotenv import load_dotenv
from govee import GoveeClient

load_dotenv()
api_key = os.environ.get("GOVEE_API_KEY", "your-api-key-here")
client = GoveeClient(api_key=api_key)

# Discover devices
devices = client.discover_devices()
device = client.get_device("Your Device Name Here")
device2 = client.get_device("Another Device Name Here")
device3 = client.get_device("Third Device Name Here")
device4 = client.get_device("Fourth Device Name Here")
device5 = client.get_device("Fifth Device Name Here")
device6 = client.get_device("Sixth Device Name Here")

# Power control
client.power(device, on=True)
client.power(device, on=False)

# Brightness (1-100%)
client.set_brightness(device, 50)

# Colors
# client.set_color(device, Colors.RED)
while True:
    client.set_color(
        device,
        (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
    )
    client.set_color(
        device2,
        (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
    )
    client.set_color(
        device3,
        (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
    )
    client.set_color(
        device4,
        (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
    )
    client.set_color(
        device5,
        (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
    )
    client.set_color(
        device6,
        (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)),
    )
    time.sleep(0.04)

# Color temperature (2000-9000K)
# client.set_color_temperature(device, 4000)
