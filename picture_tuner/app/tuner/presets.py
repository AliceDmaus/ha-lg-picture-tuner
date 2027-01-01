"""The person's own profiles: a name for the picture mode and all its values, one set per kind of signal."""
from . import schema

MAX_NAME, MAX_PRESETS = 40, 30
KEYS = ("pictureMode", *schema.PICTURE)


class Presets:
    def __init__(self, saved=None, save=lambda saved: None):
        """saved: {"Film night": {"sdr": {"pictureMode": "filmMaker", …}, "hdr": {…}}}"""
        self._all = {name: dict(sets) for name, sets in (saved or {}).items()}
        self._save = save

    def _store(self, changed):
        self._save(changed or None)
        self._all = changed

    def overview(self, picture, locked=()):
        """[{name, signals, active}]. Active: the picture is just as saved, apart from the locked settings."""
        now = self._signal(picture)
        rows = []
        for name, sets in self._all.items():
            own = sets.get(now)
            active = bool(own) and all(str(picture.get(k)) == str(v) for k, v in own.items() if k not in locked)
            rows.append({"name": name, "signals": [s for s in schema.PICTURE_MODES if s in sets], "active": active})
        return rows

    @staticmethod
    def _signal(picture):
        return schema.signal(picture["pictureMode"]) if picture.get("pictureMode") else None

    def keep(self, name, picture, replace=False):
        """Saves the picture under this name for its kind of signal. {"exists": True} when that is taken already."""
        name = " ".join(name.split()) if isinstance(name, str) else ""
        if not 0 < len(name) <= MAX_NAME:
            raise ValueError(f"a name is text of 1 to {MAX_NAME} characters")
        signal = self._signal(picture)
        if not signal:
            raise ValueError("the TV does not tell its picture mode")
        sets = self._all.get(name, {})
        if signal in sets and replace is not True:
            return {"exists": True}
        if name not in self._all and len(self._all) >= MAX_PRESETS:
            raise ValueError(f"at most {MAX_PRESETS} profiles")
        self._store({**self._all, name: {**sets, signal: {k: picture[k] for k in KEYS if picture.get(k) is not None}}})
        return {}

    def values(self, name, picture):
        """What is saved under this name for the signal that is on."""
        if name not in self._all:
            raise ValueError("this profile is not in the list any more")
        own = self._all[name].get(self._signal(picture))
        if not own:
            raise ValueError("this profile has nothing saved for the current signal")
        return dict(own)

    def delete(self, name):
        if name not in self._all:
            raise ValueError("this profile is not in the list any more")
        self._store({k: v for k, v in self._all.items() if k != name})
