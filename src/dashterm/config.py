"""User configuration, read from a TOML file.

Windows: %APPDATA%\\dashterm\\config.toml
Elsewhere: ~/.config/dashterm/config.toml

A missing file means defaults. Bad values fall back to their defaults and are
reported in `Config.warnings` instead of stopping the app.
"""

import os
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    theme: str | None = None  # None means the built-in default
    use_24h: bool = True
    system_refresh_seconds: float = 2.0
    public_ip_refresh_seconds: float = 300.0
    todo_start_hidden: bool = False
    todo_hide_done: bool = True  # completed tasks leave the list at once (kept in history)
    data_dir: Path | None = None  # where todos.json and history.jsonl live
    volume_step: int = 5  # percent per key press
    snooze_minutes: int = 5
    max_suggestions: int = 5
    aliases: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def config_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "dashterm" / "config.toml"


def _number(section: dict, key: str, default, kind, minimum, where: str, warnings: list[str]):
    if key not in section:
        return default
    value = section[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < minimum:
        warnings.append(f"{where}.{key} must be a number >= {minimum}; using {default}")
        return default
    return kind(value)


def parse_config(data: dict) -> Config:
    cfg = Config()
    w = cfg.warnings

    if "theme" in data:
        if isinstance(data["theme"], str) and data["theme"].strip():
            cfg.theme = data["theme"].strip()
        else:
            w.append("theme must be a theme name such as \"synthwave\"; using the default")

    clock = data.get("clock", {})
    if "use_24h" in clock:
        if isinstance(clock["use_24h"], bool):
            cfg.use_24h = clock["use_24h"]
        else:
            w.append("clock.use_24h must be true or false; using true")

    storage = data.get("storage", {})
    if "data_dir" in storage:
        value = storage["data_dir"]
        if isinstance(value, str) and value.strip():
            cfg.data_dir = Path(os.path.expandvars(value.strip())).expanduser()
        else:
            w.append("storage.data_dir must be a folder path; using the default")

    todo = data.get("todo", {})
    if "start_hidden" in todo:
        if isinstance(todo["start_hidden"], bool):
            cfg.todo_start_hidden = todo["start_hidden"]
        else:
            w.append("todo.start_hidden must be true or false; using false")

    if "hide_done" in todo:
        if isinstance(todo["hide_done"], bool):
            cfg.todo_hide_done = todo["hide_done"]
        else:
            w.append("todo.hide_done must be true or false; using true")

    cfg.system_refresh_seconds = _number(
        data.get("system", {}), "refresh_seconds", cfg.system_refresh_seconds, float, 0.5, "system", w
    )
    cfg.public_ip_refresh_seconds = _number(
        data.get("network", {}), "public_ip_refresh_seconds", cfg.public_ip_refresh_seconds,
        float, 10, "network", w,
    )

    cfg.volume_step = _number(
        data.get("sound", {}), "volume_step", cfg.volume_step, int, 1, "sound", w
    )
    if cfg.volume_step > 50:
        w.append("sound.volume_step must be 50 or less; using 5")
        cfg.volume_step = 5

    cfg.snooze_minutes = _number(
        data.get("alarm", {}), "snooze_minutes", cfg.snooze_minutes, int, 1, "alarm", w
    )
    if cfg.snooze_minutes > 120:
        w.append("alarm.snooze_minutes must be 120 or less; using 5")
        cfg.snooze_minutes = 5

    launcher = data.get("launcher", {})
    cfg.max_suggestions = _number(
        launcher, "max_suggestions", cfg.max_suggestions, int, 1, "launcher", w
    )
    aliases = launcher.get("aliases", {})
    if not isinstance(aliases, dict):
        w.append("launcher.aliases must be a table of name = \"target\"; ignoring")
        aliases = {}
    for name, target in aliases.items():
        if isinstance(target, str) and target.strip() and name.strip():
            cfg.aliases[name.strip()] = target.strip()
        else:
            w.append(f"launcher.aliases.{name} must be a non-empty string; skipped")
    return cfg


def load_config(path: Path | None = None) -> Config:
    path = path or config_path()
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return Config()
    except OSError as exc:
        return Config(warnings=[f"Could not read {path}: {exc}"])
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return Config(warnings=[f"{path.name} is not valid TOML ({exc}); using defaults"])
    return parse_config(data)
