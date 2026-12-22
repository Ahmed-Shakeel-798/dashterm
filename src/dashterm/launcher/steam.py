import re
import sys
from pathlib import Path

from dashterm.launcher.models import AppEntry

# Steam tools that appear as installed "apps" but are not games.
IGNORED_APP_IDS = {"228980"}  # Steamworks Common Redistributables

_PATH_RE = re.compile(r'"path"\s+"([^"]+)"')
_APPID_RE = re.compile(r'"appid"\s+"(\d+)"')
_NAME_RE = re.compile(r'"name"\s+"([^"]+)"')


def parse_library_paths(vdf_text: str) -> list[Path]:
    """Library folders listed in libraryfolders.vdf."""
    return [Path(p.replace("\\\\", "\\")) for p in _PATH_RE.findall(vdf_text)]


def parse_manifest(text: str) -> AppEntry | None:
    """One appmanifest_*.acf as a launchable entry, or None."""
    appid, name = _APPID_RE.search(text), _NAME_RE.search(text)
    if not appid or not name or appid.group(1) in IGNORED_APP_IDS:
        return None
    return AppEntry(name.group(1), f"steam://rungameid/{appid.group(1)}", "steam")


def find_steam_root() -> Path | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            root = Path(winreg.QueryValueEx(key, "SteamPath")[0])
            if root.exists():
                return root
    except OSError:
        pass
    fallback = Path(r"C:\Program Files (x86)\Steam")
    return fallback if fallback.exists() else None


def list_steam_games(root: Path | None = None) -> list[AppEntry]:
    """Installed Steam games across all library folders."""
    root = root or find_steam_root()
    if root is None:
        return []
    libraries = [root]
    vdf = root / "steamapps" / "libraryfolders.vdf"
    try:
        libraries += parse_library_paths(vdf.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        pass
    games: dict[str, AppEntry] = {}
    for lib in libraries:
        for manifest in (lib / "steamapps").glob("appmanifest_*.acf"):
            try:
                entry = parse_manifest(manifest.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            if entry:
                games.setdefault(entry.target, entry)
    return sorted(games.values(), key=lambda e: e.name.lower())
