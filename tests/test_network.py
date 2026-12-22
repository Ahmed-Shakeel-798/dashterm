from unittest.mock import patch

from dashterm.app import DashtermApp
from dashterm.widgets import network
from dashterm.widgets.network import NetworkPanel, format_network


def test_format_network():
    assert format_network("192.168.1.5", "8.8.8.8") == "Local   192.168.1.5\nPublic  8.8.8.8"
    assert "offline" in format_network("192.168.1.5", None)
    assert "checking" in format_network("192.168.1.5", None, loading=True)
    assert "unavailable" in format_network(None, None)


def test_get_local_ip_handles_failure():
    with patch.object(network.socket, "socket", side_effect=OSError):
        assert network.get_local_ip() is None


def test_get_public_ip_offline():
    with patch.object(network.urllib.request, "urlopen", side_effect=OSError):
        assert network.real_get_public_ip() is None


async def test_network_panel_shows_ips():
    with patch.object(network, "get_local_ip", return_value="10.0.0.2"), patch.object(
        network, "get_public_ip", return_value="203.0.113.7"
    ):
        app = DashtermApp()
        async with app.run_test() as pilot:
            await pilot.pause(0.3)
            text = str(app.query_one(NetworkPanel).render())
            assert "10.0.0.2" in text
            assert "203.0.113.7" in text
