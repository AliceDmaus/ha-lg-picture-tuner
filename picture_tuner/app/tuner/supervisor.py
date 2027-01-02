"""What Home Assistant's Supervisor tells this app."""
import http.client
import ipaddress
import json
import logging
import os
import socket

log = logging.getLogger("tuner")

TIMEOUT = 10
FAILED = (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError)


class SocketConnection(http.client.HTTPConnection):
    """HTTP through the Unix socket that the Supervisor puts into the container. It knows the app by it, without a token."""

    def __init__(self, path):
        super().__init__("localhost", timeout=TIMEOUT)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def ask(path, send=None):
    """The "data" of the Supervisor's answer, None outside of Home Assistant. With send, it is posted as JSON."""
    unix, token = os.environ.get("SUPERVISOR_SOCKET"), os.environ.get("SUPERVISOR_TOKEN")
    if unix:
        connection, headers = SocketConnection(unix), {}
    elif token:  # Supervisor before 2026.11.1 has no socket
        connection, headers = http.client.HTTPConnection("supervisor", timeout=TIMEOUT), {"Authorization": "Bearer " + token}
    else:
        return None
    try:
        if send is None:
            connection.request("GET", path, headers=headers)
        else:
            connection.request("POST", path, json.dumps(send), {**headers, "Content-Type": "application/json"})
        reply = connection.getresponse()
        if reply.status != 200:
            raise OSError(f"{path}: {reply.status} {reply.reason}")
        return json.load(reply)["data"]
    finally:
        connection.close()


def addresses():
    """Home Assistant's own addresses in the home network; this container only sees Docker's. [] when it is not told."""
    try:
        network = ask("/network/info")
        if network is None:
            return []
        all = [ipaddress.ip_interface(a).ip for i in network["interfaces"] for a in (i.get("ipv4") or {}).get("address") or []]
        return [str(ip) for ip in all if ip.is_private and not ip.is_loopback and not ip.is_link_local]
    except FAILED as e:
        log.warning("Home Assistant did not tell its network: %r", e)
        return []


def drop_old_options():
    """Until 2027.1.1.4 the TV's address was an option. The Supervisor keeps it and warns about it again and again, and
    without any options left there is no form in which one could delete it."""
    try:
        if "tv_ip" in ((ask("/addons/self/info") or {}).get("options") or {}):
            ask("/addons/self/options", {"options": {}})
            log.info("Removed the TV address from the app's old options. The TV stays connected.")
    except FAILED as e:
        log.warning("The app's old options could not be removed: %r", e)
