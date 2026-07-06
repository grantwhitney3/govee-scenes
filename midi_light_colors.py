#!/usr/bin/env python3
"""Set Govee bulb colors from MIDI notes via LAN UDP."""

from __future__ import annotations

import json
import socket
import sys

import mido

# Prefer rtmidi when available; fall back to pygame (works on Windows without a C compiler).
try:
    import rtmidi  # noqa: F401
except ImportError:
    mido.set_backend("mido.backends.pygame")

# Exact port name from mido.get_input_names(); empty = first available.
#MIDI_INPUT_DEVICE = "Arturia KeyStep 32"
MIDI_INPUT_DEVICE = "In From Midi Yoke NG:  1"

IPS = [
    "192.168.0.60",
    "192.168.0.46",
    "192.168.0.47",
    "192.168.0.48",
    "192.168.0.65",
    "192.168.0.66",
    "192.168.0.67"
]
PORT = 4003
NOTE_BRIGHTNESS = 100  # Govee brightness 1-100 while a note is held
DIM_BRIGHTNESS = 1  # brightness on note-off (when no notes remain)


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


def update_all_lights(
    sock: socket.socket, r: int, g: int, b: int, brightness: int
) -> None:
    for ip in IPS:
        send(sock, ip, turn_on_payload())
        send(sock, ip, color_payload(r, g, b))
        send(sock, ip, brightness_payload(brightness))


def hsv_to_rgb(hue: float, saturation: float, value: float) -> tuple[int, int, int]:
    """Convert HSV (hue 0-360, sat/val 0-1) to RGB (0-255)."""
    hue = hue % 360
    c = value * saturation
    x = c * (1 - abs((hue / 60) % 2 - 1))
    m = value - c

    if hue < 60:
        r, g, b = c, x, 0
    elif hue < 120:
        r, g, b = x, c, 0
    elif hue < 180:
        r, g, b = 0, c, x
    elif hue < 240:
        r, g, b = 0, x, c
    elif hue < 300:
        r, g, b = x, 0, c
    else:
        r, g, b = c, 0, x

    return (
        int((r + m) * 255),
        int((g + m) * 255),
        int((b + m) * 255),
    )


def note_to_rgb(note: int) -> tuple[int, int, int]:
    """Map MIDI note to RGB using pitch-class hue."""
    hue = (note % 12) / 12 * 360
    return hsv_to_rgb(hue, 1.0, 1.0)


def velocity_to_brightness(velocity: int) -> int:
    return max(DIM_BRIGHTNESS, int(NOTE_BRIGHTNESS * velocity / 127))


def list_midi_ports() -> list[str]:
    ports = mido.get_input_names()
    if not ports:
        print("No MIDI input ports found.", file=sys.stderr)
        return []
    print("Available MIDI input ports:")
    for index, name in enumerate(ports):
        print(f"  [{index}] {name}")
    return ports


def resolve_midi_port() -> str:
    ports = mido.get_input_names()
    if not ports:
        print(
            "Error: No MIDI input ports found. Connect a MIDI device and try again.",
            file=sys.stderr,
        )
        sys.exit(1)

    if not MIDI_INPUT_DEVICE:
        print("MIDI_INPUT_DEVICE is empty. Available ports:")
        for index, name in enumerate(ports):
            print(f"  [{index}] {name}")
        print(f"\nUsing first available port: {ports[0]!r}")
        print("Set MIDI_INPUT_DEVICE in midi_light_colors.py to pick a specific device.")
        return ports[0]

    if MIDI_INPUT_DEVICE in ports:
        return MIDI_INPUT_DEVICE

    print(f"Error: MIDI port not found: {MIDI_INPUT_DEVICE!r}", file=sys.stderr)
    list_midi_ports()
    print(
        "\nSet MIDI_INPUT_DEVICE to one of the names above (exact match).",
        file=sys.stderr,
    )
    sys.exit(1)


def main() -> None:
    port_name = resolve_midi_port()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # note -> velocity; insertion order tracks most recently pressed held notes
    active_notes: dict[int, int] = {}
    last_color = (255, 255, 255)

    print(f"Listening on MIDI port: {port_name}")
    print(f"Lights: {', '.join(IPS)}")
    print("Press Ctrl+C to stop.")

    try:
        with mido.open_input(port_name) as port:
            for msg in port:
                if msg.type == "note_on" and msg.velocity > 0:
                    # Re-insert so this note becomes the most recent.
                    active_notes.pop(msg.note, None)
                    active_notes[msg.note] = msg.velocity
                    last_color = note_to_rgb(msg.note)
                    brightness = velocity_to_brightness(msg.velocity)
                    update_all_lights(sock, *last_color, brightness)
                    print(
                        f"note_on  {msg.note:3d} vel={msg.velocity:3d} "
                        f"RGB{last_color} brightness={brightness}"
                    )
                    continue

                if msg.type == "note_off" or (
                    msg.type == "note_on" and msg.velocity == 0
                ):
                    active_notes.pop(msg.note, None)
                    if active_notes:
                        latest_note = next(reversed(active_notes))
                        velocity = active_notes[latest_note]
                        last_color = note_to_rgb(latest_note)
                        brightness = velocity_to_brightness(velocity)
                        update_all_lights(sock, *last_color, brightness)
                        print(
                            f"note_off {msg.note:3d} -> hold {latest_note} "
                            f"RGB{last_color} brightness={brightness}"
                        )
                    else:
                        update_all_lights(sock, *last_color, DIM_BRIGHTNESS)
                        print(
                            f"note_off {msg.note:3d} -> dim "
                            f"RGB{last_color} brightness={DIM_BRIGHTNESS}"
                        )
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        sock.close()


if __name__ == "__main__":
    main()
