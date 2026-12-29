from dashterm.config import Config, config_path, load_config, parse_config


def write(tmp_path, text):
    p = tmp_path / "config.toml"
    p.write_text(text, encoding="utf-8")
    return p


def test_missing_file_gives_defaults(tmp_path):
    cfg = load_config(tmp_path / "nope.toml")
    assert cfg == Config()
    assert cfg.warnings == []


def test_full_config(tmp_path):
    cfg = load_config(write(tmp_path, '''
[clock]
use_24h = false
[system]
refresh_seconds = 1
[network]
public_ip_refresh_seconds = 60
[launcher]
max_suggestions = 3
[launcher.aliases]
notes = "C:\\\\Notes\\\\notes.txt"
gh = "https://github.com"
'''))
    assert cfg.use_24h is False
    assert cfg.system_refresh_seconds == 1.0
    assert cfg.public_ip_refresh_seconds == 60.0
    assert cfg.max_suggestions == 3
    assert cfg.aliases == {"notes": "C:\\Notes\\notes.txt", "gh": "https://github.com"}
    assert cfg.warnings == []


def test_bad_values_fall_back_with_warnings():
    cfg = parse_config({
        "clock": {"use_24h": "yes"},
        "system": {"refresh_seconds": 0},
        "network": {"public_ip_refresh_seconds": "fast"},
        "launcher": {"max_suggestions": True, "aliases": {"ok": "x", "bad": 5, "blank": " "}},
    })
    assert cfg.use_24h is True
    assert cfg.system_refresh_seconds == 2.0
    assert cfg.public_ip_refresh_seconds == 300.0
    assert cfg.max_suggestions == 5
    assert cfg.aliases == {"ok": "x"}
    assert len(cfg.warnings) == 6


def test_todo_start_hidden(tmp_path):
    assert Config().todo_start_hidden is False
    assert load_config(write(tmp_path, "[todo]\nstart_hidden = true\n")).todo_start_hidden is True
    bad = parse_config({"todo": {"start_hidden": "yes"}})
    assert bad.todo_start_hidden is False and len(bad.warnings) == 1


def test_invalid_toml_gives_defaults_and_warning(tmp_path):
    cfg = load_config(write(tmp_path, "this is [not toml"))
    assert cfg.use_24h is True
    assert len(cfg.warnings) == 1 and "not valid TOML" in cfg.warnings[0]


def test_config_path_uses_platform_dirs(monkeypatch):
    monkeypatch.setattr("dashterm.config.sys.platform", "win32")
    monkeypatch.setenv("APPDATA", r"C:\Users\me\AppData\Roaming")
    assert config_path().name == "config.toml"
    assert config_path().parent.name == "dashterm"
    monkeypatch.setattr("dashterm.config.sys.platform", "linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", "/tmp/xdg")
    assert str(config_path()).replace("\\", "/") == "/tmp/xdg/dashterm/config.toml"


def test_storage_data_dir(tmp_path, monkeypatch):
    from pathlib import Path

    assert Config().data_dir is None
    monkeypatch.setenv("MYBASE", "/data")
    cfg = parse_config({"storage": {"data_dir": "$MYBASE/dash"}})
    assert cfg.data_dir == Path("/data/dash")
    home = parse_config({"storage": {"data_dir": "~/dash"}})
    assert home.data_dir == Path.home() / "dash"
    for bad in (5, "  ", ["x"]):
        cfg = parse_config({"storage": {"data_dir": bad}})
        assert cfg.data_dir is None and len(cfg.warnings) == 1


def test_todo_hide_done(tmp_path):
    assert Config().todo_hide_done is True  # default: finished tasks leave at once
    assert load_config(write(tmp_path, "[todo]\nhide_done = false\n")).todo_hide_done is False
    bad = parse_config({"todo": {"hide_done": "no"}})
    assert bad.todo_hide_done is True and len(bad.warnings) == 1


def test_theme_setting():
    assert Config().theme is None
    assert parse_config({"theme": " dracula "}).theme == "dracula"
    for bad in (5, "  ", ["x"]):
        cfg = parse_config({"theme": bad})
        assert cfg.theme is None and len(cfg.warnings) == 1


def test_volume_step():
    assert Config().volume_step == 5
    assert parse_config({"sound": {"volume_step": 10}}).volume_step == 10
    for bad in (0, 99, "big", True):
        cfg = parse_config({"sound": {"volume_step": bad}})
        assert cfg.volume_step == 5 and len(cfg.warnings) == 1


def test_snooze_minutes():
    assert Config().snooze_minutes == 5
    assert parse_config({"alarm": {"snooze_minutes": 10}}).snooze_minutes == 10
    for bad in (0, 500, "long", True):
        cfg = parse_config({"alarm": {"snooze_minutes": bad}})
        assert cfg.snooze_minutes == 5 and len(cfg.warnings) == 1
