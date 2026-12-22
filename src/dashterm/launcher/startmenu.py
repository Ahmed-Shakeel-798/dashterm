import json
import subprocess
import sys

from dashterm.launcher.models import AppEntry

COMMAND = ["powershell", "-NoProfile", "-Command", "Get-StartApps | ConvertTo-Json"]


def parse_start_apps(output: str) -> list[AppEntry]:
    """Parse the JSON printed by Get-StartApps into entries."""
    if not output.strip():
        return []
    data = json.loads(output)
    if isinstance(data, dict):  # PowerShell emits a bare object for a single app
        data = [data]
    entries = {}
    for item in data:
        name, app_id = item.get("Name"), item.get("AppID")
        if name and app_id:
            entries.setdefault(name.lower(), AppEntry(name, f"shell:AppsFolder\\{app_id}", "app"))
    return sorted(entries.values(), key=lambda e: e.name.lower())


def list_start_apps() -> list[AppEntry]:
    """Installed apps from the Start Menu. Empty off Windows or on failure."""
    if sys.platform != "win32":
        return []
    try:
        result = subprocess.run(COMMAND, capture_output=True, text=True, timeout=30, check=True)
        return parse_start_apps(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
