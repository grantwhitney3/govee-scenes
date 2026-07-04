# Govee Scene Application Script

Apply built-in or DIY Govee scenes to multiple smart lights from a simple YAML config file.

## Prerequisites

- Python 3.8+
- A Govee API key from the Govee Home app: **Settings → About Us → Apply for API Key**

## Setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Copy the example env file and add your API key:

   ```bash
   copy .env.example .env
   ```

   Set `GOVEE_API_KEY` in `.env` or as an environment variable.

3. Copy and edit the config:

   ```bash
   copy config.example.yaml config.yaml
   ```

4. Discover your exact device names:

   ```bash
   python apply_scenes.py --list-devices
   ```

5. Edit `config.yaml` with your device and scene names.

## Config Format

```yaml
lights:
  - device: "Living Room Light"
    scene: "Sunset Glow"
    type: builtin

  - device: "Bedroom Lamp"
    scene: "My Custom Scene"
    type: diy
```

- `device` — Name returned by Govee Cloud (use `--list-devices` to find it)
- `scene` — Built-in or DIY scene name
- `type` — `builtin` or `diy`

Each light can have a different scene. Scene names are matched case-sensitively.

## Usage

Apply all configured scenes (runs in parallel):

```bash
python apply_scenes.py
```

Use a custom config path:

```bash
python apply_scenes.py --config path/to/config.yaml
```

List discovered devices:

```bash
python apply_scenes.py --list-devices
```

List available scenes for one device:

```bash
python apply_scenes.py --list-scenes "Living Room Light"
python apply_scenes.py --list-scenes "Living Room Light" --type diy
```

Test LAN control with a known IP (no API key; find the IP in your router DHCP list):

```bash
python test_lan.py 192.168.1.50
python test_lan.py 192.168.1.50 --toggle
python test_lan.py 192.168.1.50 --on
python test_lan.py 192.168.1.50 --off
```

## Optional: Govee Sync Wizard

The `govee-python` package includes an interactive wizard for exploring devices and scenes:

```bash
govee-sync
```

On Windows, `govee-sync` can fail with `UnicodeEncodeError` when device or scene names contain non-ASCII characters. Use the project wrapper, which forces UTF-8 writes:

```powershell
python run_govee_sync.py
```

Or set UTF-8 mode and run the stock command:

```powershell
$env:PYTHONUTF8 = "1"
govee-sync
```

**Important:** `govee-sync` exports into a local `govee/` folder. That folder shadows the installed `govee-python` package and breaks `apply_scenes.py`. After exporting, remove it:

```powershell
Remove-Item -Recurse -Force govee
```

Prefer `--list-devices` / `--list-scenes` below if you only need names for `config.yaml`.

This script does not require exported Python modules; it resolves devices and scenes dynamically from your config.

## Troubleshooting

- **Device not found** — Run `--list-devices` and copy the exact name into `config.yaml`.
- **Scene not found** — Confirm the scene exists for that device model in the Govee Home app. Built-in and DIY scenes are device-specific.
- **API errors** — Verify your API key and that devices are linked to the same Govee account.
