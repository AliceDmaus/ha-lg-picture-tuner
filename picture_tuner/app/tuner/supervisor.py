"""What Home Assistant's Supervisor tells this app."""
import ipaddress
import json
import logging
import os
import urllib.request

log = logging.getLogger("tuner")

URL = "http://supervisor/network/info"


def addresses():
    """Home Assistant's own addresses in the home network; this container only sees Docker's. [] when it is not told."""
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        return []
    try:
        request = urllib.request.Request(URL, headers={"Authorization": "Bearer " + token})
        with urllib.request.urlopen(request, timeout=10) as reply:
            interfaces = json.load(reply)["data"]["interfaces"]
        all = [ipaddress.ip_interface(a).ip for i in interfaces for a in (i.get("ipv4") or {}).get("address") or []]
        return [str(ip) for ip in all if ip.is_private and not ip.is_loopback and not ip.is_link_local]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        log.warning("Home Assistant did not tell its network: %r", e)
        return []
