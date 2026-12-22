import pytest

from dashterm.widgets import network


_REAL_GET_PUBLIC_IP = network.get_public_ip


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    """Keep app tests from calling the public IP service."""
    monkeypatch.setattr(network, "get_public_ip", lambda *a, **k: "203.0.113.1")
    monkeypatch.setattr(network, "real_get_public_ip", _REAL_GET_PUBLIC_IP, raising=False)


@pytest.fixture(autouse=True)
def isolated_config_dir(monkeypatch, tmp_path):
    """Never read the developer's real config file during tests."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
