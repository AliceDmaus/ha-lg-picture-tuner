"""What the page can ask for, on top of the TV, the advice and what can be undone."""
import logging
import threading
import time

from . import devices, extras, presets, recommend, schema
from .config import clean_ip
from .tv import NotPaired, Offline, input_key

log = logging.getLogger("tuner")

MAX_NAME = 40
EXTRA_PAUSE = 0.7  # seconds between two, as it was tried on a G3
ROOMS = ("dark", "bright")
INPUT_ICONS = ("", "pc", "gameconsole", "streamingbox", "settopbox", "satellite", "bluray", "dvd", "hometheater",
               "camera", "mobile")
NO_MODEL = "none"   # the person's TV is not in the list: no advice
SETTLE_SECONDS = 4  # a written setting can take a moment to show up when read back


class App:
    def __init__(self, tv, undo, profiles, model=None, save_model=lambda model: None, settle=SETTLE_SECONDS,
                 room=None, save_room=lambda room: None, saved_devices=None, save_devices=lambda saved: None, seen=None,
                 locked=None, save_locked=lambda locked: None, own=None,
                 sent=None, save_sent=lambda sent: None, last=None, save_last=lambda last: None):
        """model: the one the person chose earlier, or NO_MODEL; None to go by what the TV says."""
        self.tv, self.undo, self.profiles, self.settle = tv, undo, profiles, settle
        self.model, self._save_model = model if model in (*profiles, NO_MODEL) else None, save_model
        self.sure = self.model is not None
        self._asked = self.sure
        self.room, self._save_room = room if room in ROOMS else ROOMS[0], save_room
        self.devices, self._save_devices = dict(saved_devices or {}), save_devices
        self.locked, self._save_locked = [k for k in locked or [] if k in schema.PICTURE], save_locked
        self.seen, self._size = seen or devices.Seen(), None
        self.presets = own or presets.Presets()
        self.sent, self._save_sent = {k: v for k, v in (sent or {}).items() if k in extras.ALL}, save_sent
        # What the TV told last, so that the devices and their steps can be shown while it is off.
        self.last, self._save_last = last or {"inputs": [], "size": 0, "signals": False}, save_last
        self._changing = threading.Lock()  # one change at a time: two phones must not mix up two modes

    @property
    def profile(self):
        return self.profiles.get(self.model)

    def set_model(self, model):
        if model not in (*self.profiles, NO_MODEL):
            raise ValueError("unknown model")
        self._save_model(model)
        self.model, self.sure, self._asked = model, True, True
        return {}

    def _identify(self):
        """Asks the TV once what it is. What it says is not saved: only the person's own choice is."""
        if self._asked:
            return
        try:
            model, sure = recommend.identify(self.profiles, self.tv.about())
        except Exception as e:  # the page works without it; the next reading asks again
            log.info("could not ask the TV for its model: %r", e)
            return
        if not self._asked:
            self.model, self.sure, self._asked = model, sure, True

    def state(self):
        s = self.tv.state()
        if s["online"]:
            self._identify()
        s["model"] = {"key": self.model, "sure": self.sure}
        s["locked"] = self.locked
        if not s["online"]:
            s["devices"], s["size"] = self._overview(self.last["inputs"], None, {}), self.last["size"]
            return s
        s["options"], s["pictureModes"] = schema.for_model(self.profile)
        picture = s.get("picture")
        if picture and s.get("now"):
            key = f'{s["now"]["key"]}/{picture.get("pictureMode")}'
            inputs, size = s.get("inputs") or [], self._screen_size()
            if inputs:
                self._remember(inputs, size)
            dev = self._device(s["now"]["key"], inputs)
            guide = self._guide(picture, dev)
            both = recommend.room_values(self.profile, picture.get("pictureMode")) if "backlight" in picture else None
            s["room"] = {"now": self.room, "dark": both[0], "bright": both[1]} if both else None
            s["advice"] = {"values": recommend.advice(guide, picture), "undo": bool(self.undo.values(key)),
                           "changed": [c for c in self.undo.changes(key) if str(picture.get(c[0])) == str(c[2])],
                           "kind": dev["kind"], "mode": devices.best_mode(self.profile, dev, picture.get("pictureMode"))}
            # Without a signal the TV shows a mode of its own, which says nothing about the device.
            dark = self.last["signals"] and any(devices.input_id(i) == s["now"]["key"] and i["signal"] is False for i in inputs)
            s["now"]["signal"] = not dark
            if picture.get("pictureMode") and not dark:
                self.seen.note(s["now"]["key"], picture)
            s["presets"] = self.presets.overview(picture, self.locked)
            if picture.get("pictureMode"):
                s["extras"] = extras.overview(self.sent, schema.signal(picture["pictureMode"]), self._year())
            s["devices"], s["size"] = self._overview(inputs, s["now"]["key"], {} if dark else picture), size
        return s

    def set(self, key, value):
        """{"refused": [key]} when the TV kept its old value: it reports no error for that."""
        if key == "pictureMode":
            with self._changing:
                return self._switch_mode(value)
        if key == "soundMode":
            if value not in schema.SOUND_MODES:
                raise ValueError("unknown sound mode")
            self.tv.set_sound_mode(value)
            now = self._wait(lambda mode: mode == value, self.tv.sound_mode)
            return {"refused": [] if now == value else [key]}
        value = schema.picture_value(key, value)
        with self._changing:
            slot = self._slot(self.tv.picture())
            refused = self._write({key: value})
            if not refused:
                self.undo.changed_by_hand(slot, key)
        return {"refused": refused}

    def _guide(self, picture, dev):
        """The advice for this device and room, without the settings the person wants left alone."""
        profile = devices.for_device(self.profile, picture, dev["kind"])
        profile = recommend.for_room(profile, picture, self.room)
        mode = picture.get("pictureMode")
        if not self.locked or mode not in (profile or {"modes": {}})["modes"]:
            return profile
        values = {k: v for k, v in profile["modes"][mode].items() if k not in self.locked}
        return {**profile, "modes": {**profile["modes"], mode: values}}

    def set_lock(self, key, locked):
        """A locked setting is never adjusted by the advice or the room. By hand it still can be."""
        if key not in schema.PICTURE or not isinstance(locked, bool):
            raise ValueError("unknown setting")
        with self._changing:
            now = [k for k in self.locked if k != key] + ([key] if locked else [])
            self._save_locked(now or None)
            self.locked = now
        return {}

    def preset(self, do, name, replace=False):
        """Saves, loads or deletes one of the person's own profiles. A locked setting is left alone when loading."""
        with self._changing:
            if do == "delete":
                self.presets.delete(name)
                return {}
            picture = self.tv.picture()
            if do == "save":
                return self.presets.keep(name, picture, replace)
            if do != "load":
                raise ValueError("unknown action")
            want = self.presets.values(name, picture)
            mode = want.pop("pictureMode")
            if mode != picture["pictureMode"]:
                self._switch_mode(mode)
                picture = self.tv.picture()
            want = {k: v for k, v in want.items() if k in picture and k not in self.locked and str(picture[k]) != str(v)}
            return self._apply(self._slot(picture), picture, want) if want else {"applied": 0, "refused": []}

    def _device(self, key, inputs):
        found = next((i for i in inputs if devices.input_id(i) == key), None)
        return devices.device(found, self.devices, self.model) if found else {"kind": "", "style": None}

    def _overview(self, inputs, now, current):
        """Every input with its device and, per kind of signal, what differed from the guide when last seen."""
        rows = []
        for i in inputs:
            key, dev, signals = devices.input_id(i), devices.device(i, self.devices, self.model), []
            for signal in ("sdr", "hdr", "dolby"):
                on = key == now and current.get("pictureMode") and schema.signal(current["pictureMode"]) == signal
                picture = current if on else self.seen.get(key, signal)
                if not picture and signal not in devices.SIGNALS.get(dev["kind"], ("sdr", "hdr")):
                    continue
                one = {"signal": signal, "seen": bool(picture)}
                if picture:
                    guide = self._guide(picture, dev)
                    one["mode"] = devices.best_mode(self.profile, dev, picture["pictureMode"])
                    one["advised"] = bool(recommend.advice(guide, picture))
                    one["differs"] = [[k, picture[k], v] for k, v in recommend.differences(guide, picture).items()]
                signals.append(one)
            rows.append({"id": i["id"], "label": i["label"], "guessed": i["id"] not in self.devices,
                         "current": key == now, "signals": signals, **dev})
        return rows

    def _remember(self, inputs, size):
        """signals: whether this TV tells at all that an input has a picture. One that never does says "no" to all."""
        now = {"inputs": [{k: i[k] for k in ("id", "label", "icon")} for i in inputs], "size": size or self.last["size"],
               "signals": self.last["signals"] or any(i["signal"] is True for i in inputs)}
        if now != self.last:
            self.last = now
            self._save_last(now)

    def _screen_size(self):
        """65 from "OLED65G39LA"; 0 when the TV does not tell. The HDR peak depends on it."""
        if self._size is None:
            try:
                name = self.tv.about().get("modelName") or ""
            except Exception as e:  # the next reading asks again
                log.info("could not ask the TV for its size: %r", e)
                return 0
            digits = name[4:6] if name.upper().startswith("OLED") else ""
            self._size = int(digits) if digits.isdigit() else 0
        return self._size

    def set_device(self, id, kind, style):
        """Remembers what is connected to an input. Changes nothing on the TV."""
        if kind not in devices.KINDS or style not in (None, *devices.STYLES):
            raise ValueError("unknown device")
        with self._changing:
            if id not in [i["id"] for i in self.tv.inputs()]:
                raise ValueError("unknown input")
            saved = {**self.devices, id: {"kind": kind, **({"style": style} if style else {})}}
            self._save_devices(saved)
            self.devices = saved
        return {}

    def set_room(self, room):
        """Remembers how bright the room is and sets the OLED brightness and gamma of the current mode for it."""
        if room not in ROOMS:
            raise ValueError("unknown room")
        self._identify()
        with self._changing:
            picture = self.tv.picture()
            both = recommend.room_values(self.profile, picture.get("pictureMode"))
            if not both:
                raise ValueError("no brightness for this picture mode")
            value, refused = both[ROOMS.index(room)], []
            want = {"backlight": value, "gamma": recommend.ROOM_GAMMA[room]}
            if want["gamma"] == "medium" and picture.get("gamma") == "mediumHavingLevel":  # that is 2.2 too
                want.pop("gamma")
            want = {k: v for k, v in want.items() if k in picture and k not in self.locked and str(picture[k]) != str(v)}
            if want:
                refused = self._apply(self._slot(picture), picture, want)["refused"]
            self._save_room(room)
            self.room = room
        return {"refused": refused}

    def _year(self):
        return self.profile["year"] if self.profile else None

    def set_extras(self, values):
        """Sends settings the TV does not tell, and remembers each one that went out."""
        self._identify()
        values = extras.checked(values, self._year())
        with self._changing:
            for n, (key, value) in enumerate(values.items()):
                if n:
                    time.sleep(EXTRA_PAUSE)
                self.tv.set_extra(extras.ALL[key][0], key, value)
                self.sent = extras.after(self.sent, key, value)
                self._save_sent(self.sent)
        return {}

    def set_pass444(self, id, on):
        if not isinstance(on, bool):
            raise ValueError("on is true or false")
        with self._changing:
            if id not in self.tv.pass444():
                raise ValueError("unknown input")
            self.tv.set_pass444(id, on)
            now = self._wait(lambda all: all.get(id) == on, self.tv.pass444)
        return {"refused": [] if now.get(id) == on else [id]}

    def set_input(self, id, icon, label):
        """Changes the icon and name of an HDMI input. The icon \"pc\" is the TV's PC mode."""
        if not isinstance(icon, str) or not isinstance(label, str):
            raise ValueError("icon and name are text")
        with self._changing:
            now = next((i for i in self.tv.inputs() if i["id"] == id), None)
            if not now:
                raise ValueError("unknown input")
            # What the input has already is fine, even when it is not one of ours: only the other one is to change.
            if icon not in (*INPUT_ICONS, now["icon"]):
                raise ValueError("unknown icon")
            if label != now["label"]:
                label = label.strip()
                if not 0 < len(label) <= 30:
                    raise ValueError("a name is text of 1 to 30 characters")
            want = {"id": id, "label": label, "icon": icon}
            self.tv.set_input(id, icon, want["label"])
            done = lambda inputs: any(want.items() <= i.items() for i in inputs)
            now = self._wait(done, self.tv.inputs)
        return {"refused": [] if done(now) else [id]}

    def _slot(self, picture):
        """ "hdmi3/filmMaker": the TV keeps a mode's values for each input apart."""
        return f'{input_key(self.tv.app())}/{picture["pictureMode"]}'

    def _switch_mode(self, mode):
        """Only switches. The TV brings back the mode's own values, and it does not say whether the person set them
        or the factory did, so the guide is never applied by itself: the page shows what differs."""
        if mode not in sum(schema.PICTURE_MODES.values(), []):
            raise ValueError("unknown picture mode")
        self.tv.set_picture({"pictureMode": mode})
        if self._wait(lambda p: p.get("pictureMode") == mode).get("pictureMode") != mode:
            raise RuntimeError("the TV did not switch to this mode; it may not suit the current signal")
        return {}

    def _wait(self, good, read=None):
        """Reads the picture settings (or what read gives) until they are as asked, or the time is up; returns the last
        reading."""
        end = time.monotonic() + self.settle
        while True:
            got = (read or self.tv.picture)()
            if good(got) or time.monotonic() > end:
                return got
            time.sleep(0.25)

    def _write(self, values):
        """Writes picture settings and reads them back; returns the names of those the TV did not take."""
        def missing(picture):
            return [k for k, v in values.items() if str(picture.get(k)) != str(v)]
        self.tv.set_picture(values)
        return missing(self._wait(lambda picture: not missing(picture)))

    def _apply(self, slot, picture, values):
        """Writes the values; the old ones are saved first, so that a failure half way can still be undone."""
        self.undo.keep(slot, {k: picture[k] for k in values}, values)
        refused = self._write(values)
        return {"applied": len(values) - len(refused), "refused": refused}

    def apply_advice(self, switch=False):
        """switch: also change to the picture mode the guide prefers for this device."""
        self._identify()  # the page may be older than this server's start
        with self._changing:
            picture = self.tv.picture()
            dev = self._device(input_key(self.tv.app()), self.tv.inputs())
            mode = switch and devices.best_mode(self.profile, dev, picture.get("pictureMode"))
            if mode:
                self._switch_mode(mode)
                picture = self.tv.picture()
            diff = recommend.differences(self._guide(picture, dev), picture)
            return self._apply(self._slot(picture), picture, diff) if diff else {"applied": 0, "refused": []}

    def perfect(self):
        return self.apply_advice(switch=True)

    def undo_advice(self):
        with self._changing:
            slot = self._slot(self.tv.picture())
            before = self.undo.values(slot)
            if not before:
                raise ValueError("nothing to undo for this mode")
            refused = self._write(before)
            self.undo.restored(slot, refused)
        return {"applied": len(before) - len(refused), "refused": refused}

    def action(self, name):
        actions = {"on": self.tv.turn_on, "off": self.tv.turn_off,
                   "frame_info": self.tv.frame_info, "frame_info_off": self.tv.frame_info_off,
                   "screen_on": lambda: self.tv.screen(True), "screen_off": lambda: self.tv.screen(False)}
        if name not in actions:
            raise ValueError("unknown action")
        actions[name]()
        return {}


class Home:
    """The TVs of this home; the page shows one at a time. Without an id it is the first."""

    def __init__(self, apps, names=None, save_name=lambda tv, name: None, forget=lambda tv, ip: None, links=None,
                 profiles=None):
        """links: how to find, pair, add and move a TV, as in __main__."""
        self._forget, self._links, self._listing = forget, links, threading.Lock()
        self.apps, self._names, self._save_name = apps, dict(names or {}), save_name
        self._profiles = profiles or next(iter(apps.values())).profiles
        self.pairing = None  # the last attempt to connect a TV; n counts them

    def id(self, tv):
        if tv and tv not in self.apps:
            raise ValueError("this TV is not in the list any more; reload the page")
        if not self.apps:
            raise ValueError("there is no TV yet")
        return tv or next(iter(self.apps))

    def app(self, tv):
        return self.apps[self.id(tv)]

    def schema(self):
        return {"soundModes": schema.SOUND_MODES,
                "models": [{"key": k, "name": p["name"], "sources": p["sources"], "peak": p.get("peak", [])} for k, p in
                           sorted(self._profiles.items(), key=lambda kp: -kp[1]["year"])]}

    def tvs(self):
        """What to call each: the name the person gave it, or its model. The same name twice gets a number."""
        labels, seen = [], {}
        for tv, app in self.apps.items():
            label = self._names.get(tv) or (app.profile["name"] if app.profile else "LG TV")
            seen[label] = seen.get(label, 0) + 1
            labels.append({"id": tv, "name": self._names.get(tv), "ip": app.tv.ip,
                           "label": label if seen[label] == 1 else f"{label} · {seen[label]}"})
        return labels

    def state(self, tv):
        """One TV's state with the list of all. A TV that fails, or is not in the list any more, must not take the list
        away: it is how the person gets to another one."""
        apps, common = self.apps, {"tvs": self.tvs(), "pairing": self.pairing}
        if not apps:
            return {"online": False, "tv": None, **common}
        tv = tv if tv in apps else next(iter(apps))
        try:
            state = apps[tv].state()
        except NotPaired:
            state = {"online": False, "unpaired": True}
        except Exception as e:
            log.warning("state of %s: %r", tv, e)
            state = {"online": False, "error": str(e) or type(e).__name__}
        return {**state, "tv": tv, **common}

    def remove(self, tv):
        with self._listing:
            if not tv or tv not in self.apps:
                raise ValueError("this TV is not in the list any more; reload the page")
            if self._waiting() and self.pairing["tv"] == tv:
                raise ValueError("this TV is just being connected")
            self._forget(tv, self.apps[tv].tv.ip)
            self.apps = {k: app for k, app in self.apps.items() if k != tv}  # others may be reading the old one
            self._names.pop(tv, None)  # the next one may get the same id
        return {}

    # --- finding and connecting a TV

    def find(self):
        """Every LG TV that is on, with its id when it is in the list."""
        known = {app.tv.ip: tv for tv, app in self.apps.items()}
        found = self._links.find(list(known))
        return {"found": [{"ip": ip, "tv": known.get(ip)} for ip in found]}

    def _waiting(self):
        return bool(self.pairing) and self.pairing["status"] == "waiting"

    def pair(self, tv, ip, new=False):
        """Starts connecting a TV; state() tells how it goes, because the person has to accept it on the TV first.
        new: one more TV. Otherwise tv itself, at this address: again at its old one, or at a new one."""
        ip = clean_ip(ip)
        with self._listing:
            if self._waiting():
                raise ValueError("a TV is just being connected")
            there = next((k for k, app in self.apps.items() if app.tv.ip == ip), None)
            tv = there if new else self.id(tv)
            if there not in (None, tv):
                raise ValueError("another TV in the list has this address")
            self.pairing = {"n": (self.pairing or {"n": 0})["n"] + 1, "status": "waiting", "tv": tv, "ip": ip}
        threading.Thread(target=self._pair, args=(tv, ip), daemon=True).start()
        return {"pairing": self.pairing}

    def _pair(self, tv, ip):
        app = self.apps.get(tv)
        now = old = app.tv.ip if app else None
        try:
            if app:
                app.tv.pause()
            self._links.pair(ip, old)
            if not app:
                tv, added = self._links.add(ip)
                with self._listing:
                    self.apps = {**self.apps, tv: added}
            elif ip != old:
                self._links.move(tv, ip)
                now = ip
            result = {"status": "done", "tv": tv}
        except Exception as e:
            log.warning("connecting %s: %r", ip, e)
            result = {"status": "failed", "error": getattr(e, "code", None), "text": str(e) or type(e).__name__}
        if app:
            app.tv.resume(now)
        self.pairing = {**self.pairing, **result}

    def set_name(self, tv, name):
        if not isinstance(name, str) or len(name.strip()) > MAX_NAME:
            raise ValueError(f"a name is text of at most {MAX_NAME} characters")
        tv, name = self.id(tv), " ".join(name.split()) or None
        self._save_name(tv, name)
        self._names[tv] = name
        return {}


__all__ = ["App", "Home", "Offline"]
