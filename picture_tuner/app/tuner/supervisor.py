"""The app's own settings in Home Assistant. An app may read and change them without extra rights."""
import json
import os
import urllib.request

URL = "http://supervisor/addons/self/"


def _call(path, body=None):
    request = urllib.request.Request(URL + path, json.dumps(body).encode() if body else None, {
        "Authorization": "Bearer " + os.environ["SUPERVISOR_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as reply:
        return json.load(reply).get("data") or {}


def forget_address(ip):
    """Empties the TV address in the app's settings if it is this one: the next start would add the TV again."""
    if not os.environ.get("SUPERVISOR_TOKEN"):
        return  # not in Home Assistant
    try:
        options = _call("info").get("options") or {}
        if (options.get("tv_ip") or "").strip() == ip:
            _call("options", {"options": {**options, "tv_ip": ""}})
    except (OSError, ValueError) as e:
        raise RuntimeError(f"Home Assistant did not empty the TV address in the app's settings: {e}") from None
