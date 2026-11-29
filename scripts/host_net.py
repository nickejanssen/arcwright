"""Home-network helpers for the scripts that serve phones on the same Wi-Fi."""

from __future__ import annotations

import socket
import sys


def lan_ip() -> str:
    """This PC's home-network address, or a 127.x address when offline."""
    # Connecting a UDP socket selects the local interface without sending data.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 1))
            return str(probe.getsockname()[0])
        except OSError:
            try:
                return socket.gethostbyname(socket.gethostname())
            except OSError:
                return "127.0.0.1"


def port_busy(port: int) -> bool:
    """Whether another process already holds the port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        # On Unix a just-stopped server leaves closing connections that must not
        # count. On Windows that same option would let the probe take a port that
        # is in use, so ask for the port exclusively instead.
        if sys.platform != "win32":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        elif hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind(("0.0.0.0", port))
        except OSError:
            return True
    return False
