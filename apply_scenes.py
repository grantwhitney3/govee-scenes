#!/usr/bin/env python3
"""Apply configured Govee scenes to a list of smart lights."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

try:
    from govee import GoveeClient
except ImportError as exc:
    local_govee = Path(__file__).resolve().parent / "govee"
    if local_govee.is_dir():
        print(
            "Error: A local 'govee/' folder is shadowing the govee-python package.\n"
            "This is usually created by a failed govee-sync export.\n"
            "Remove it with: Remove-Item -Recurse -Force govee\n"
            "Or run govee-sync from a different directory.",
            file=sys.stderr,
        )
        sys.exit(1)
    raise exc

from govee.exceptions import GoveeDeviceNotFoundError, GoveeSceneNotFoundError
from govee.models import DIYScene

DEFAULT_CONFIG = Path("config.yaml")
VALID_SCENE_TYPES = {"builtin", "diy"}


@dataclass
class LightConfig:
    device: str
    scene: str
    scene_type: str


@dataclass
class AssignmentResult:
    device_name: str
    scene_name: str
    scene_type: str
    success: bool
    error: str | None = None


def load_api_key() -> str:
    load_dotenv()
    api_key = os.environ.get("GOVEE_API_KEY", "").strip()
    if not api_key:
        print(
            "Error: GOVEE_API_KEY is not set.\n"
            "Set it as an environment variable or in a .env file.\n"
            "See .env.example for the expected format.",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key


def load_config(config_path: Path) -> list[LightConfig]:
    if not config_path.exists():
        print(
            f"Error: Config file not found: {config_path}\n"
            "Copy config.example.yaml to config.yaml and edit it.",
            file=sys.stderr,
        )
        sys.exit(1)

    with config_path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    lights = data.get("lights")
    if not isinstance(lights, list) or not lights:
        print(
            f"Error: {config_path} must contain a non-empty 'lights' list.",
            file=sys.stderr,
        )
        sys.exit(1)

    entries: list[LightConfig] = []
    for index, item in enumerate(lights, start=1):
        if not isinstance(item, dict):
            print(f"Error: lights[{index}] must be a mapping.", file=sys.stderr)
            sys.exit(1)

        device = str(item.get("device", "")).strip()
        scene = str(item.get("scene", "")).strip()
        scene_type = str(item.get("type", "")).strip().lower()

        if not device or not scene or not scene_type:
            print(
                f"Error: lights[{index}] requires device, scene, and type.",
                file=sys.stderr,
            )
            sys.exit(1)

        if scene_type not in VALID_SCENE_TYPES:
            print(
                f"Error: lights[{index}] type must be one of: "
                f"{', '.join(sorted(VALID_SCENE_TYPES))}.",
                file=sys.stderr,
            )
            sys.exit(1)

        entries.append(LightConfig(device, scene, scene_type))

    return entries


def ensure_scenes_loaded(client: GoveeClient, entries: list[LightConfig]) -> None:
    """Fetch scene catalogs from Govee Cloud when the client cache is empty."""
    needs_builtin = any(entry.scene_type == "builtin" for entry in entries)
    needs_diy = any(entry.scene_type == "diy" for entry in entries)

    has_builtin = any(not isinstance(scene, DIYScene) for scene in client._scenes)
    has_diy = any(isinstance(scene, DIYScene) for scene in client._scenes)

    if needs_builtin and not has_builtin:
        print("Fetching built-in scenes from Govee Cloud...")
        client.discover_builtin_scenes()

    if needs_diy and not has_diy:
        print("Fetching DIY scenes from Govee Cloud...")
        client.discover_diy_scenes()


def resolve_scene(client: GoveeClient, entry: LightConfig, device):
    if entry.scene_type == "builtin":
        return client.get_scene(entry.scene, device)

    diy_scenes = client.get_diy_scenes(device)
    for scene in diy_scenes:
        if scene.name == entry.scene:
            return scene

    available = ", ".join(scene.name for scene in diy_scenes) or "(none)"
    raise ValueError(
        f"DIY scene '{entry.scene}' not found for device '{entry.device}'. "
        f"Available DIY scenes: {available}"
    )


def list_devices(client: GoveeClient) -> None:
    devices = client.discover_devices()
    if not devices:
        print("No Govee devices found.")
        return

    print("Discovered Govee devices:")
    for device in devices:
        print(f"  - {device.name}")


def list_scenes(client: GoveeClient, device_name: str, scene_type: str) -> None:
    client.discover_devices()
    device = client.get_device(device_name)

    dummy_entries = []
    if scene_type in ("builtin", "all"):
        dummy_entries.append(LightConfig(device_name, "", "builtin"))
    if scene_type in ("diy", "all"):
        dummy_entries.append(LightConfig(device_name, "", "diy"))
    ensure_scenes_loaded(client, dummy_entries)

    builtin = client.get_scenes(device)
    diy = client.get_diy_scenes(device)

    print(f"Scenes for {device.name} ({device.sku}):")

    if scene_type in ("builtin", "all"):
        print("\nBuilt-in:")
        if builtin:
            for scene in sorted(builtin, key=lambda item: item.name.lower()):
                print(f"  - {scene.name}")
        else:
            print("  (none)")

    if scene_type in ("diy", "all"):
        print("\nDIY:")
        if diy:
            for scene in sorted(diy, key=lambda item: item.name.lower()):
                print(f"  - {scene.name}")
        else:
            print("  (none)")


async def apply_scene_safe(client: GoveeClient, device, scene) -> None:
    await client.apply_scene(device, scene)


async def apply_all(client: GoveeClient, assignments: list[tuple]) -> list[AssignmentResult]:
    tasks = []
    metadata: list[tuple[str, str, str]] = []

    for device, scene, entry in assignments:
        metadata.append((entry.device, entry.scene, entry.scene_type))
        tasks.append(apply_scene_safe(client, device, scene))

    outcomes = await asyncio.gather(*tasks, return_exceptions=True)

    results: list[AssignmentResult] = []
    for (device_name, scene_name, scene_type), outcome in zip(metadata, outcomes):
        if isinstance(outcome, Exception):
            results.append(
                AssignmentResult(
                    device_name=device_name,
                    scene_name=scene_name,
                    scene_type=scene_type,
                    success=False,
                    error=str(outcome),
                )
            )
        else:
            results.append(
                AssignmentResult(
                    device_name=device_name,
                    scene_name=scene_name,
                    scene_type=scene_type,
                    success=True,
                )
            )

    return results


def print_summary(results: list[AssignmentResult]) -> None:
    print("\nResults:")
    for result in results:
        status = "OK" if result.success else "FAILED"
        line = (
            f"  [{status}] {result.device_name} -> "
            f"{result.scene_name} ({result.scene_type})"
        )
        if result.error:
            line += f": {result.error}"
        print(line)

    succeeded = sum(1 for result in results if result.success)
    print(f"\nApplied {succeeded}/{len(results)} scene(s).")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Apply Govee scenes to configured smart lights."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help=f"Path to config YAML (default: {DEFAULT_CONFIG})",
    )
    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="List discovered Govee device names and exit",
    )
    parser.add_argument(
        "--list-scenes",
        metavar="DEVICE",
        help="List available scenes for a device and exit",
    )
    parser.add_argument(
        "--type",
        choices=["builtin", "diy", "all"],
        default="all",
        help="Scene type to list with --list-scenes (default: all)",
    )
    args = parser.parse_args()

    api_key = load_api_key()
    client = GoveeClient(api_key=api_key, prefer_lan=True)

    if args.list_devices:
        list_devices(client)
        return

    if args.list_scenes:
        try:
            list_scenes(client, args.list_scenes, args.type)
        except GoveeDeviceNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)
        return

    entries = load_config(args.config)
    client.discover_devices()
    ensure_scenes_loaded(client, entries)

    assignments = []
    resolve_errors: list[AssignmentResult] = []

    for entry in entries:
        try:
            device = client.get_device(entry.device)
            scene = resolve_scene(client, entry, device)
            assignments.append((device, scene, entry))
            print(f"Resolved: {entry.device} -> {entry.scene} ({entry.scene_type})")
        except (GoveeDeviceNotFoundError, GoveeSceneNotFoundError, ValueError) as exc:
            resolve_errors.append(
                AssignmentResult(
                    device_name=entry.device,
                    scene_name=entry.scene,
                    scene_type=entry.scene_type,
                    success=False,
                    error=str(exc),
                )
            )

    if not assignments:
        if resolve_errors:
            print_summary(resolve_errors)
        print("\nNo scenes could be resolved. Nothing to apply.")
        sys.exit(1)

    print(f"\nApplying {len(assignments)} scene(s)...")
    apply_results = asyncio.run(apply_all(client, assignments))
    all_results = resolve_errors + apply_results
    print_summary(all_results)

    if any(not result.success for result in all_results):
        sys.exit(1)


if __name__ == "__main__":
    main()
