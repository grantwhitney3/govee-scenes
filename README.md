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

## Optional: Govee Sync Wizard

The `govee-python` package includes an interactive wizard for exploring devices and scenes:

```bash
govee-sync
```

On Windows, if export fails with `UnicodeEncodeError`, your device or scene names likely contain non-ASCII characters (emoji, etc.). Enable UTF-8 mode first:

```powershell
$env:PYTHONUTF8 = "1"
govee-sync
```

**Important:** Do not run `govee-sync` from this project directory unless export succeeds. A partial `govee/` folder will break `apply_scenes.py` by shadowing the installed package. Prefer running `govee-sync` from another folder, or use `--list-scenes` below instead of exporting modules.

This script does not require exported Python modules; it resolves devices and scenes dynamically from your config.

## Troubleshooting

- **Device not found** — Run `--list-devices` and copy the exact name into `config.yaml`.
- **Scene not found** — Confirm the scene exists for that device model in the Govee Home app. Built-in and DIY scenes are device-specific.
- **API errors** — Verify your API key and that devices are linked to the same Govee account.
