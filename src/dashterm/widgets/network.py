import socket
import urllib.request

from textual import work
from textual.widgets import Static

PUBLIC_IP_URL = "https://api.ipify.org"

def get_local_ip() -> str | None:
    """Return the IP of the interface used for outbound traffic, or None."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # no packet is actually sent
            return s.getsockname()[0]
    except OSError:
        return None


def get_public_ip(url: str = PUBLIC_IP_URL, timeout: float = 5) -> str | None:
    """Fetch the public IP, or None when offline."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.read().decode().strip() or None
    except (OSError, ValueError):
        return None


def format_network(local: str | None, public: str | None, loading: bool = False) -> str:
    public_text = "checking..." if loading and public is None else (public or "offline")
    return f"Local   {local or 'unavailable'}\nPublic  {public_text}"


class NetworkPanel(Static):
    """Local and public IP addresses."""

    def on_mount(self) -> None:
        self.border_title = "Network"
        self.local_ip: str | None = None
        self.public_ip: str | None = None
        self.render_text(loading=True)
        self.refresh_local()
        self.refresh_public()
        self.set_interval(self.app.config.public_ip_refresh_seconds, self.refresh_public)
        self.set_interval(30, self.refresh_local)

    def render_text(self, loading: bool = False) -> None:
        self.update(format_network(self.local_ip, self.public_ip, loading))

    def refresh_local(self) -> None:
        self.local_ip = get_local_ip()
        self.render_text()

    @work(thread=True, exclusive=True)
    def refresh_public(self) -> None:
        ip = get_public_ip()
        try:
            self.app.call_from_thread(self.set_public_ip, ip)
        except RuntimeError:
            pass  # the app was closed during the lookup

    def set_public_ip(self, ip: str | None) -> None:
        self.public_ip = ip
        self.render_text()
