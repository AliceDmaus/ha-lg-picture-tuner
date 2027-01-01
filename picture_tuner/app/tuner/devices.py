"""What is connected to each HDMI input, what the guide advises for it, and how its picture was set when last seen."""
import json
import re
import threading
import time

from . import schema

KINDS = ("", "pc", "switch2", "ps5", "xbox", "console", "video")  # "": no advice of its own, not in the overview
GAMING = ("pc", "switch2", "ps5", "xbox", "console")
STYLES = ("film", "game")
SETTLE = 8  # seconds a picture mode must last: while HDMI starts a new signal the TV is briefly in another one
GAP = 15  # seconds without a reading, after which nobody knows what was on in between
NAMES = (("switch2", r"switch"), ("ps5", r"ps ?[45]|playstation"), ("xbox", r"xbox"),
         ("video", r"shield|apple ?tv|fire ?tv|chromecast|google ?tv|roku|blu-?ray|stream"), ("pc", r"\bpc\b|computer"))
ICONS = {"pc": "pc", "gameconsole": "console", "streamingbox": "video", "settopbox": "video", "satellite": "video",
         "bluray": "video", "dvd": "video"}
SIGNALS = {"xbox": ("sdr", "hdr", "dolby"), "video": ("sdr", "hdr", "dolby")}  # the others: SDR and HDR
FILM = {"sdr": "filmMaker", "hdr": "hdrFilmMaker", "dolby": "dolbyHdrCinema"}
GAME = {"sdr": "game", "hdr": "hdrGame", "dolby": "dolbyHdrGame"}
BRIGHTER_IN_FILM = ("G3", "G4")  # there Filmmaker is brighter than the game mode


def input_id(i):
    """ "HDMI_3" -> "hdmi3", as the current input is called."""
    return i["id"].replace("_", "").lower()


def guess(i):
    """The kind of device by the input's name, or else by its icon."""
    return next((kind for kind, name in NAMES if re.search(name, i["label"], re.I)), ICONS.get(i["icon"], ""))


def device(i, saved, model):
    """{kind, style}: what the person chose, or a guess."""
    own = saved.get(i["id"], {})
    kind = own.get("kind", guess(i))
    style = own.get("style") or ("film" if model in BRIGHTER_IN_FILM else "game")
    return {"kind": kind, "style": style if kind in GAMING else None}


def for_device(profile, picture, kind):
    """The profile with the advice for a game device in the current mode: no film processing, and HGIG in HDR."""
    mode = picture.get("pictureMode")
    values = (profile or {"modes": {}})["modes"].get(mode)
    if not values or kind not in GAMING:
        return profile
    values = {**values, "realCinema": "off", "truMotionMode": "off"}
    if schema.signal(mode) == "hdr":
        values["hdrDynamicToneMapping"] = "HGIG"
    if kind == "switch2" and str(picture.get("sharpness")) == "10":  # the guide allows it below 4K
        values["sharpness"] = "10"
    return {**profile, "modes": {**profile["modes"], mode: values}, "gaming": True}


def best_mode(profile, dev, mode):
    """The better picture mode for this device, or None when the current one is right."""
    if not dev["kind"] or not mode or not profile or profile["year"] < 2022:
        return None
    game = dev["style"] == "game"
    want = (GAME if game else FILM)[schema.signal(mode)]
    fits = mode == want if game else mode in profile["modes"] and "game" not in mode.lower()
    return None if fits or want not in profile["modes"] else want


class Seen:
    """The picture settings of each input and kind of signal, as last read. The TV tells only the current ones."""

    def __init__(self, path=None):
        self._path, self._lock, self._pictures = path, threading.Lock(), {}
        self._on = self._since = self._last = None  # the input and mode on now, since when, and the last reading
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            self._pictures = {k: dict(v) for k, v in data.items() if isinstance(v.get("pictureMode"), str)}
        except (OSError, ValueError, AttributeError, TypeError):
            pass  # missing or damaged: nothing seen yet

    def note(self, key, picture):
        """Remembers the picture; one in another mode than before only once that mode has lasted."""
        mode, now = picture["pictureMode"], time.monotonic()
        slot = f"{key}/{schema.signal(mode)}"
        with self._lock:
            if self._on != (key, mode) or now - self._last > GAP:
                self._on, self._since = (key, mode), now
            self._last = now
            old = self._pictures.get(slot)
            if old == picture or (not old or old["pictureMode"] != mode) and now - self._since < SETTLE:
                return
            self._pictures[slot] = dict(picture)
            if self._path:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self._path.with_suffix(".tmp")
                tmp.write_text(json.dumps(self._pictures, indent=1), encoding="utf-8")
                tmp.replace(self._path)

    def get(self, key, signal):
        with self._lock:
            return self._pictures.get(f"{key}/{signal}")
