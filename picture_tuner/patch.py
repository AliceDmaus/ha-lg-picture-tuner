"""Adapts webOS Picture Tuner to Home Assistant Ingress and adds to it. Stops the build when a place no longer matches."""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
HERE = Path(__file__).resolve().parent
GERMAN = (HERE / "deutsch.js").read_text(encoding="utf-8")
INPUTS = (HERE / "inputs.js").read_text(encoding="utf-8")
ROOM = (HERE / "room.js").read_text(encoding="utf-8")
CHANGES = (HERE / "changes.js").read_text(encoding="utf-8")
LIVE = (HERE / "live.js").read_text(encoding="utf-8")
GROUPS = (HERE / "groups.js").read_text(encoding="utf-8")
EXTRAS = (HERE / "extras.js").read_text(encoding="utf-8")
PRESETS = (HERE / "presets.js").read_text(encoding="utf-8")
DEVICES = (HERE / "devices.js").read_text(encoding="utf-8")
PATCHES = {
    "server.py": [
        # Ingress shows the page in a frame on the same origin.
        ('"X-Frame-Options", "DENY"', '"X-Frame-Options", "SAMEORIGIN"'),
        # Only the Supervisor (Ingress) and the container itself may connect. This replaces the check of the host name.
        ('if allowed_host(self.headers.get("Host"), hosts):',
         'if self.client_address[0] in ("172.30.32.2", "127.0.0.1"):'),
        ('                "/api/action":',
         '                "/api/room": lambda: home.app(tv).set_room(body.get("room")),\n'
         '                "/api/device": lambda: home.app(tv).set_device(body.get("id"), body.get("kind"), body.get("style")),\n'
         '                "/api/lock": lambda: home.app(tv).set_lock(body.get("key"), body.get("locked")),\n'
         '                "/api/preset": lambda: home.app(tv).preset(body.get("do"), body.get("name"), body.get("replace")),\n'
         '                "/api/remove": lambda: home.remove(tv),\n'
         '                "/api/extra": lambda: home.app(tv).set_extras(body.get("values")),\n'
         '                "/api/pass444": lambda: home.app(tv).set_pass444(body.get("id"), body.get("on")),\n'
         '                "/api/perfect": lambda: home.app(tv).perfect(),\n'
         '                "/api/input": lambda: home.app(tv).set_input(body.get("id"), body.get("icon"), body.get("label")),\n'
         '                "/api/action":'),
    ],
    "tv.py": [
        # Icon and name of the HDMI inputs. The TV refuses the direct request, so it goes the way of the picture settings.
        ('        if not isinstance(app, Exception):\n            s["now"]',
         '        if isinstance(inputs, list):\n'
         '            s["inputs"] = [input_row(i) for i in inputs if str(i.get("id")).startswith("HDMI_")]\n'
         '        s["pass444"] = await self._pass444(client)\n'
         '        s["frameInfo"] = await self._frame_info(client)\n'
         '        if not isinstance(app, Exception):\n            s["now"]'),
        ("    def screen(self, on):\n",
         "    def frame_info(self):\n"
         '        """LG\'s own display of frame rate and VRR: the green button, pressed several times in a row."""\n'
         "        async def press(client):\n"
         "            for _ in range(FRAME_INFO_PRESSES):\n"
         '                await client.button("GREEN")\n'
         "                await asyncio.sleep(0.12)\n"
         "        self.run(self._ask(press, retry=False))\n\n"
         "    def frame_info_off(self):\n"
         "        self.run(self._ask(lambda c: c.request(CLOSE_APP, {\"id\": FRAME_INFO_APP})))\n\n"
         "    @staticmethod\n"
         "    async def _frame_info(client):\n"
         '        """Whether that display is on. It stays until it is closed."""\n'
         "        try:\n"
         '            apps = (await client.request(FOREGROUND, {"extraInfo": True})).get("foregroundAppInfo") or []\n'
         "        except Exception as e:\n"
         '            if type(e).__name__ != "PyLGTVCmdError":\n'
         "                raise\n"
         "            return False  # a model that does not tell\n"
         '        return any(a.get("appId") == FRAME_INFO_APP for a in apps)\n\n'
         "    def screen(self, on):\n"),
        ("        self._keys = None  #", "        self._no_444 = False\n        self._keys = None  #"),
        ("IDLE_SECONDS = 60\n", "IDLE_SECONDS = 60\nPASS_444 = \"444BypassHDMI\"\nFRAME_INFO_PRESSES = 7\n"
         'FRAME_INFO_APP = "com.webos.app.tvhotkey"\n'
         'FOREGROUND = "com.webos.applicationManager/getForegroundAppInfo"\n'
         'CLOSE_APP = "com.webos.applicationManager/closeByAppId"\n'),
        ("    def set_sound_mode(self, mode):\n",
         "    async def _pass444(self, client):\n"
         '        """{"HDMI_1": True, ...}: 4:4:4 Pass Through of each input; {} on a model that does not tell."""\n'
         "        if self._no_444:\n"
         "            return {}\n"
         "        try:\n"
         '            res = await client.request(GET_SETTINGS, {"category": "other", "keys": [PASS_444 + n for n in "1234"]})\n'
         "        except Exception as e:\n"
         '            if type(e).__name__ != "PyLGTVCmdError":\n'
         "                raise\n"
         "            self._no_444 = True\n"
         "            return {}\n"
         '        return {"HDMI_" + k[-1]: v == "on" for k, v in res["settings"].items()}\n\n'
         "    def pass444(self):\n"
         "        return self.run(self._ask(self._pass444))\n\n"
         "    def set_pass444(self, id, on):\n"
         '        self.set_extra("other", PASS_444 + id[-1], "on" if on else "off")\n\n'
         "    def set_extra(self, category, key, value):\n"
         '        """A setting outside the picture modes. The TV reports no error when it ignores one."""\n'
         "        self.run(self._ask(lambda c: c.set_settings(category, {key: value})))\n\n"
         "    def inputs(self):\n"
         "        rows = self.run(self._ask(lambda c: c.get_inputs()))\n"
         '        return [input_row(i) for i in rows if str(i.get("id")).startswith("HDMI_")]\n\n'
         "    def set_input(self, id, icon, label):\n"
         "        self.run(self._ask(lambda c: c.set_device_info_luna(id, icon or id, label)))\n\n"
         "    def set_sound_mode(self, mode):\n"),
        ("def input_key(app):\n",
         "def input_row(i):\n"
         '    """An HDMI input\'s name, icon and whether a picture arrives; no icon is the standard one."""\n'
         '    icon = str(i.get("icon") or "").rsplit("/", 1)[-1].rsplit(".", 1)[0]\n'
         '    return {"id": i["id"], "label": i.get("label") or "", "icon": "" if icon.upper().startswith("HDMI") else icon,\n'
         '            "signal": i.get("hdmiSignalExist") is not False}  # older models may not tell\n\n\n'
         "def input_key(app):\n"),
    ],
    # Brightness and gamma follow the room, and values the guide also allows count as right.
    "recommend.py": [
        ('r"OLED\\d\\d(LX|', 'r"OLED\\d\\d(LX|C6H|'),
        ("def advice(profile, picture):\n",
         'ROOM_GAMMA = {"dark": "high2", "bright": "medium"}  # BT.1886 and 2.2\n\n\n'
         "def room_values(profile, mode):\n"
         '    """(dark, bright): the OLED brightness for the room in this mode, or None. HDR always has the full brightness."""\n'
         '    kind = {"filmMaker": "film", "expert1": "film", "expert2": "film", "game": "game"}.get(mode)\n'
         '    return (profile or {}).get("room", {}).get(kind)\n\n\n'
         "def for_room(profile, picture, room):\n"
         '    """The profile with the OLED brightness and gamma for the room. In a bright one more brightness is right too."""\n'
         '    mode = picture.get("pictureMode")\n'
         "    both = room_values(profile, mode)\n"
         "    if not both:\n"
         "        return profile\n"
         '    value = both[0] if room == "dark" else max(both[1], int(picture.get("backlight") or 0))\n'
         '    return {**profile, "modes": {**profile["modes"], mode: {**profile["modes"][mode], "backlight": value,\n'
         '                                                             "gamma": ROOM_GAMMA[room]}}}\n\n\n'
         "def advice(profile, picture):\n"),
        ('            "options": year.get("options", {})', '            "room": model.get("room", {}), "peak": model.get("peak", []),\n            "options": year.get("options", {})'),
        ("    # Newer firmware has a second gamma 2.2",
         "    # For films the guide allows TruMotion off or cinematic movement.\n"
         '    film = profile and profile["year"] >= 2022 and not profile.get("gaming") and "ame" not in picture["pictureMode"]\n'
         '    if film and values.get("truMotionMode") == "off" and picture["truMotionMode"] == "cinemaClear":\n'
         '        values["truMotionMode"] = "cinemaClear"\n'
         "    # Newer firmware has a second gamma 2.2"),
    ],
    "app.py": [
        ('            s["advice"] = {"values": recommend.advice(self.profile, picture), "undo": bool(self.undo.values(key))}\n',
         '            inputs = s.get("inputs") or []\n'
         '            dev = self._device(s["now"]["key"], inputs)\n'
         "            guide = self._guide(picture, dev)\n"
         '            both = recommend.room_values(self.profile, picture.get("pictureMode")) if "backlight" in picture else None\n'
         '            s["room"] = {"now": self.room, "dark": both[0], "bright": both[1]} if both else None\n'
         '            s["advice"] = {"values": recommend.advice(guide, picture), "undo": bool(self.undo.values(key)),\n'
         '                           "changed": [c for c in self.undo.changes(key) if str(picture.get(c[0])) == str(c[2])],\n'
         '                           "kind": dev["kind"], "mode": devices.best_mode(self.profile, dev, picture.get("pictureMode"))}\n'
         "            # Without a signal the TV shows a mode of its own, which says nothing about the device.\n"
         '            dark = any(devices.input_id(i) == s["now"]["key"] and not i["signal"] for i in inputs)\n'
         '            if picture.get("pictureMode") and not dark:\n'
         '                self.seen.note(s["now"]["key"], picture)\n'
         '            s["locked"] = self.locked\n'
         '            s["presets"] = self.presets.overview(picture, self.locked)\n'
         '            if picture.get("pictureMode"):\n'
         '                s["extras"] = extras.overview(self.sent, schema.signal(picture["pictureMode"]), self._year())\n'
         '            s["devices"], s["size"] = self._overview(inputs, s["now"]["key"], {} if dark else picture), self._screen_size()\n'),
        ("    def apply_advice(self):\n"
         "        self._identify()  # the page may be older than this server's start\n"
         "        with self._changing:\n"
         "            picture = self.tv.picture()\n"
         "            diff = recommend.differences(self.profile, picture)\n"
         '            return self._apply(self._slot(picture), picture, diff) if diff else {"applied": 0, "refused": []}\n',
         "    def apply_advice(self, switch=False):\n"
         '        """switch: also change to the picture mode the guide prefers for this device."""\n'
         "        self._identify()  # the page may be older than this server's start\n"
         "        with self._changing:\n"
         "            picture = self.tv.picture()\n"
         "            dev = self._device(input_key(self.tv.app()), self.tv.inputs())\n"
         '            mode = switch and devices.best_mode(self.profile, dev, picture.get("pictureMode"))\n'
         "            if mode:\n"
         "                self._switch_mode(mode)\n"
         "                picture = self.tv.picture()\n"
         "            diff = recommend.differences(self._guide(picture, dev), picture)\n"
         '            return self._apply(self._slot(picture), picture, diff) if diff else {"applied": 0, "refused": []}\n\n'
         "    def perfect(self):\n"
         "        return self.apply_advice(switch=True)\n"),
        ("from . import recommend, schema\n", "from . import devices, extras, presets, recommend, schema\n"),
        ("model=None, save_model=lambda model: None, settle=SETTLE_SECONDS):\n",
         "model=None, save_model=lambda model: None, settle=SETTLE_SECONDS,\n"
         "                 room=None, save_room=lambda room: None, saved_devices=None, save_devices=lambda saved: None, seen=None,\n"
         "                 locked=None, save_locked=lambda locked: None, own=None,\n"
         "                 sent=None, save_sent=lambda sent: None):\n"),
        ("        self._changing = threading.Lock()",
         '        self.room, self._save_room = room if room in ROOMS else ROOMS[0], save_room\n'
         "        self.devices, self._save_devices = dict(saved_devices or {}), save_devices\n"
         "        self.locked, self._save_locked = [k for k in locked or [] if k in schema.PICTURE], save_locked\n"
         "        self.seen, self._size = seen or devices.Seen(), None\n"
         "        self.presets = own or presets.Presets()\n"
         "        self.sent, self._save_sent = {k: v for k, v in (sent or {}).items() if k in extras.ALL}, save_sent\n"
         "        self._changing = threading.Lock()"),
        ("    def _slot(self, picture):\n",
         "    def _guide(self, picture, dev):\n"
         '        """The advice for this device and room, without the settings the person wants left alone."""\n'
         '        profile = devices.for_device(self.profile, picture, dev["kind"])\n'
         "        profile = recommend.for_room(profile, picture, self.room)\n"
         '        mode = picture.get("pictureMode")\n'
         '        if not self.locked or mode not in (profile or {"modes": {}})["modes"]:\n'
         "            return profile\n"
         '        values = {k: v for k, v in profile["modes"][mode].items() if k not in self.locked}\n'
         '        return {**profile, "modes": {**profile["modes"], mode: values}}\n\n'
         "    def set_lock(self, key, locked):\n"
         '        """A locked setting is never adjusted by the advice or the room. By hand it still can be."""\n'
         "        if key not in schema.PICTURE or not isinstance(locked, bool):\n"
         '            raise ValueError("unknown setting")\n'
         "        with self._changing:\n"
         "            now = [k for k in self.locked if k != key] + ([key] if locked else [])\n"
         "            self._save_locked(now or None)\n"
         "            self.locked = now\n"
         "        return {}\n\n"
         "    def preset(self, do, name, replace=False):\n"
         '        """Saves, loads or deletes one of the person\'s own profiles. A locked setting is left alone when loading."""\n'
         "        with self._changing:\n"
         '            if do == "delete":\n'
         "                self.presets.delete(name)\n"
         "                return {}\n"
         "            picture = self.tv.picture()\n"
         '            if do == "save":\n'
         "                return self.presets.keep(name, picture, replace)\n"
         '            if do != "load":\n'
         '                raise ValueError("unknown action")\n'
         "            want = self.presets.values(name, picture)\n"
         '            mode = want.pop("pictureMode")\n'
         '            if mode != picture["pictureMode"]:\n'
         "                self._switch_mode(mode)\n"
         "                picture = self.tv.picture()\n"
         "            want = {k: v for k, v in want.items() if k in picture and k not in self.locked and str(picture[k]) != str(v)}\n"
         '            return self._apply(self._slot(picture), picture, want) if want else {"applied": 0, "refused": []}\n\n'
         "    def _device(self, key, inputs):\n"
         "        found = next((i for i in inputs if devices.input_id(i) == key), None)\n"
         '        return devices.device(found, self.devices, self.model) if found else {"kind": "", "style": None}\n\n'
         "    def _overview(self, inputs, now, current):\n"
         '        """Every input with its device and, per kind of signal, what differed from the guide when last seen."""\n'
         "        rows = []\n"
         "        for i in inputs:\n"
         "            key, dev, signals = devices.input_id(i), devices.device(i, self.devices, self.model), []\n"
         '            for signal in ("sdr", "hdr", "dolby"):\n'
         '                on = key == now and current.get("pictureMode") and schema.signal(current["pictureMode"]) == signal\n'
         "                picture = current if on else self.seen.get(key, signal)\n"
         '                if not picture and signal not in devices.SIGNALS.get(dev["kind"], ("sdr", "hdr")):\n'
         "                    continue\n"
         '                one = {"signal": signal, "seen": bool(picture)}\n'
         "                if picture:\n"
         "                    guide = self._guide(picture, dev)\n"
         '                    one["mode"] = devices.best_mode(self.profile, dev, picture["pictureMode"])\n'
         '                    one["advised"] = bool(recommend.advice(guide, picture))\n'
         '                    one["differs"] = [[k, picture[k], v] for k, v in recommend.differences(guide, picture).items()]\n'
         "                signals.append(one)\n"
         '            rows.append({"id": i["id"], "label": i["label"], "guessed": i["id"] not in self.devices,\n'
         '                         "current": key == now, "signals": signals, **dev})\n'
         "        return rows\n\n"
         "    def _screen_size(self):\n"
         '        """65 from "OLED65G39LA"; 0 when the TV does not tell. The HDR peak depends on it."""\n'
         "        if self._size is None:\n"
         "            try:\n"
         '                name = self.tv.about().get("modelName") or ""\n'
         "            except Exception as e:  # the next reading asks again\n"
         '                log.info("could not ask the TV for its size: %r", e)\n'
         "                return 0\n"
         '            digits = name[4:6] if name.upper().startswith("OLED") else ""\n'
         "            self._size = int(digits) if digits.isdigit() else 0\n"
         "        return self._size\n\n"
         "    def set_device(self, id, kind, style):\n"
         '        """Remembers what is connected to an input. Changes nothing on the TV."""\n'
         "        if kind not in devices.KINDS or style not in (None, *devices.STYLES):\n"
         '            raise ValueError("unknown device")\n'
         "        with self._changing:\n"
         '            if id not in [i["id"] for i in self.tv.inputs()]:\n'
         '                raise ValueError("unknown input")\n'
         '            saved = {**self.devices, id: {"kind": kind, **({"style": style} if style else {})}}\n'
         "            self._save_devices(saved)\n"
         "            self.devices = saved\n"
         "        return {}\n\n"
         "    def set_room(self, room):\n"
         '        """Remembers how bright the room is and sets the OLED brightness and gamma of the current mode for it."""\n'
         "        if room not in ROOMS:\n"
         '            raise ValueError("unknown room")\n'
         "        self._identify()\n"
         "        with self._changing:\n"
         "            picture = self.tv.picture()\n"
         '            both = recommend.room_values(self.profile, picture.get("pictureMode"))\n'
         "            if not both:\n"
         '                raise ValueError("no brightness for this picture mode")\n'
         "            value, refused = both[ROOMS.index(room)], []\n"
         '            want = {"backlight": value, "gamma": recommend.ROOM_GAMMA[room]}\n'
         '            if want["gamma"] == "medium" and picture.get("gamma") == "mediumHavingLevel":  # that is 2.2 too\n'
         '                want.pop("gamma")\n'
         "            want = {k: v for k, v in want.items() if k in picture and k not in self.locked and str(picture[k]) != str(v)}\n"
         "            if want:\n"
         '                refused = self._apply(self._slot(picture), picture, want)["refused"]\n'
         "            self._save_room(room)\n"
         "            self.room = room\n"
         '        return {"refused": refused}\n\n'
         "    def _year(self):\n"
         '        return self.profile["year"] if self.profile else None\n\n'
         "    def set_extras(self, values):\n"
         '        """Sends settings the TV does not tell, and remembers each one that went out."""\n'
         "        self._identify()\n"
         "        values = extras.checked(values, self._year())\n"
         "        with self._changing:\n"
         "            for n, (key, value) in enumerate(values.items()):\n"
         "                if n:\n"
         "                    time.sleep(EXTRA_PAUSE)\n"
         "                self.tv.set_extra(extras.ALL[key][0], key, value)\n"
         "                self.sent = extras.after(self.sent, key, value)\n"
         "                self._save_sent(self.sent)\n"
         "        return {}\n\n"
         "    def set_pass444(self, id, on):\n"
         "        if not isinstance(on, bool):\n"
         '            raise ValueError("on is true or false")\n'
         "        with self._changing:\n"
         "            if id not in self.tv.pass444():\n"
         '                raise ValueError("unknown input")\n'
         "            self.tv.set_pass444(id, on)\n"
         "            now = self._wait(lambda all: all.get(id) == on, self.tv.pass444)\n"
         '        return {"refused": [] if now.get(id) == on else [id]}\n\n'
         "    def set_input(self, id, icon, label):\n"
         '        """Changes the icon and name of an HDMI input. The icon \\"pc\\" is the TV\'s PC mode."""\n'
         "        if icon not in INPUT_ICONS:\n"
         '            raise ValueError("unknown icon")\n'
         "        if not isinstance(label, str) or not 0 < len(label.strip()) <= 30:\n"
         '            raise ValueError("a name is text of 1 to 30 characters")\n'
         '        want = {"id": id, "label": label.strip(), "icon": icon}\n'
         "        with self._changing:\n"
         '            if id not in [i["id"] for i in self.tv.inputs()]:\n'
         '                raise ValueError("unknown input")\n'
         '            self.tv.set_input(id, icon, want["label"])\n'
         "            now = self._wait(lambda inputs: want in inputs, self.tv.inputs)\n"
         '        return {"refused": [] if want in now else [id]}\n\n'
         "    def _slot(self, picture):\n"),
        ('"sources": p["sources"]} for k, p in', '"sources": p["sources"], "peak": p.get("peak", [])} for k, p in'),
        ('"screen_on": lambda', '"frame_info": self.tv.frame_info, "frame_info_off": self.tv.frame_info_off,\n                   "screen_on": lambda'),
        # Taking a TV off the list. The last one stays: without any there is no page.
        ("save_name=lambda tv, name: None):\n        self.apps,", "save_name=lambda tv, name: None, forget=lambda tv, ip: None):\n        self._forget, self._removing = forget, threading.Lock()\n        self.apps,"),
        ("    def set_name(self, tv, name):\n",
         "    def remove(self, tv):\n"
         "        with self._removing:\n"
         "            if not tv or tv not in self.apps:\n"
         '                raise ValueError("this TV is not in the list any more; reload the page")\n'
         "            if len(self.apps) < 2:\n"
         '                raise ValueError("the only TV cannot be removed")\n'
         "            self._forget(tv, self.apps[tv].tv.ip)\n"
         "            self.apps = {k: app for k, app in self.apps.items() if k != tv}  # others may be reading the old one\n"
         "        return {}\n\n"
         "    def set_name(self, tv, name):\n"),
        ("MAX_NAME = 40\n",
         'MAX_NAME = 40\nEXTRA_PAUSE = 0.7  # seconds between two, as it was tried on a G3\nROOMS = ("dark", "bright")\nINPUT_ICONS = ("", "pc", "gameconsole", "streamingbox", "settopbox", "satellite", "bluray", "dvd", "hometheater",\n'
         '               "camera", "mobile")\n'),
    ],
    "undo.py": [
        ("    def changed_by_hand(",
         "    def changes(self, key):\n"
         '        """[[setting, value before, value written]] of what can be undone."""\n'
         "        with self._lock:\n"
         "            before = self.values(key)\n"
         '            wrote = self._slots[key]["wrote"] if before else {}\n'
         "            return [[k, v, wrote[k]] for k, v in before.items() if k in wrote and str(v) != str(wrote[k])]\n\n"
         "    def changed_by_hand("),
    ],
    # The room, the devices, the locked settings and the person's own profiles are kept per TV, next to its model.
    "config.py": [
        ('"model": tv.get("model")}\n', '"model": tv.get("model"),\n            **{k: tv[k] for k in ("room", "devices", "locked", "presets", "sent") if tv.get(k)}}\n'),
    ],
    "__main__.py": [
        ("config.update_tv(tv_id, model=model))\n",
         "config.update_tv(tv_id, model=model),\n"
         '                             room=tv.get("room"),\n'
         '                             save_room=lambda room, tv_id=tv["id"]: config.update_tv(tv_id, room=room),\n'
         '                             saved_devices=tv.get("devices"),\n'
         '                             save_devices=lambda saved, tv_id=tv["id"]: config.update_tv(tv_id, devices=saved),\n'
         '                             locked=tv.get("locked"),\n'
         '                             save_locked=lambda locked, tv_id=tv["id"]: config.update_tv(tv_id, locked=locked),\n'
         '                             own=Presets(tv.get("presets"), lambda saved, tv_id=tv["id"]: config.update_tv(tv_id, presets=saved)),\n'
         '                             sent=tv.get("sent"),\n'
         '                             save_sent=lambda sent, tv_id=tv["id"]: config.update_tv(tv_id, sent=sent),\n'
         '                             seen=Seen(data / f"seen-{tv[\'id\']}.json"))\n'),
        ("from .app import App, Home\n", "from .app import App, Home\nfrom .devices import Seen\nfrom .presets import Presets\nfrom .supervisor import forget_address\n"),
        ("def home_of(tvs):\n",
         "def forget(tv_id, ip):\n"
         '    """Its files go too: the next TV that is added may get the same id."""\n'
         "    forget_address(ip)\n"
         "    config.remove_tv(ip)\n"
         '    for name in ("undo.json" if tv_id == "tv1" else f"undo-{tv_id}.json", f"seen-{tv_id}.json"):\n'
         "        (config.data_dir() / name).unlink(missing_ok=True)\n\n\n"
         "def home_of(tvs):\n"),
        ("config.update_tv(tv_id, name=name))\n", "config.update_tv(tv_id, name=name), forget)\n"),
    ],
    # The pretend TV of --demo can do it too.
    "fake_tv.py": [
        ("    async def request(self, uri, payload):\n        await self._step()\n",
         "    async def request(self, uri, payload):\n        await self._step()\n"
         '        if uri.startswith("com.webos.applicationManager/"):\n'
         "            return await self.foreground(uri, payload)\n"
         '        if payload.get("category") == "other":\n'
         "            if self.refused & set(payload['keys']):\n"
         '                raise PyLGTVCmdError("500 Application error")\n'
         '            return {"settings": {k: self.other.get(k, "off") for k in payload["keys"]}}\n'),
        ('        if category == "sound":\n            if "soundMode" not in',
         '        if category in ("other", "aiPicture") or {"logoLuminanceAdjust", "aiPicture", "ambientLightCompensation"} & set(settings):\n'
         "            self.other.update({k: v for k, v in settings.items() if k not in self.ignored})\n"
         "            return\n"
         '        if category == "sound":\n            if "soundMode" not in'),
        ("        self.values = {}\n", "        self.values, self.other = {}, {}\n"),
        ("    async def get_inputs(self): return INPUTS\n",
         "    async def get_inputs(self): return INPUTS\n"
         "    async def button(self, name): self.pressed = getattr(self, 'pressed', []) + [name]\n"
         "    async def foreground(self, uri, payload):\n"
         '        if uri.endswith("closeByAppId"):\n'
         "            self.pressed = []\n"
         '        shown = len(getattr(self, "pressed", [])) >= 7\n'
         '        return {"foregroundAppInfo": [{"appId": "com.webos.app.tvhotkey"}] if shown else []}\n'
         "    async def set_device_info_luna(self, id, icon, label):\n"
         '        next(i for i in INPUTS if i["id"] == id).update(icon=f"http://tv/{icon}.png", label=label)\n'),
    ],
    # Ingress serves the page under a sub-path, hence relative paths.
    "web/index.html": [
        ('href="/icon.png"', 'href="icon.png"'),
        ('href="/apple-touch-icon.png"', 'href="apple-touch-icon.png"'),
        ('href="/manifest.json"', 'href="manifest.json"'),
        ("const r = await fetch(path, body", "const r = await fetch(path.slice(1), body"),
        # German texts from deutsch.js. The page picks them by itself on a German device.
        ("const I18N = {\n", "const I18N = {\n" + GERMAN),
        ('<button type="button" data-lang="ru">RU</button>',
         '<button type="button" data-lang="de">DE</button>'),
        # Home Assistant turns the TV on and off. The switches stay in the page, hidden, because its script uses them.
        ('  <h2 data-i18n="power"></h2>\n  <div class="card">', '  <h2 data-i18n="power" hidden></h2>\n  <div class="card" hidden>'),
        # The picture settings in the groups of the TV's menu, from groups.js.
        ('<h2 data-i18n="picture"></h2><div class="card" id="picture"></div>', '<div id="picture"></div>'),
        ("function optionName(key, o) { return ", "function optionName(key, o) { return key === 'colorTemperature' ? warmth(o) : "),
        ("el('output', { textContent: current })", "el('output', { textContent: optionName(key, current) })"),
        ("  inp.oninput = () => out.textContent = inp.value;\n", "  inp.oninput = () => out.textContent = optionName(key, inp.value);\n"),
        ("    if (values) out.textContent = inp.value = values[key];\n",
         "    if (values) out.textContent = optionName(key, inp.value = values[key]);\n"),
        # Room for "Filmische Bewegung".
        ('  select { font:inherit; padding:6px 8px; border-radius:8px; border:1px solid var(--line); background:var(--bg); color:var(--fg); max-width:55%; }\n', '  select { font:inherit; padding:6px 8px; border-radius:8px; border:1px solid var(--line); background:var(--bg); color:var(--fg); max-width:62%; }\n'),
        # The card with the HDMI inputs, from inputs.js.
        ('  <div id="aboutBox" hidden>',
         '  <div id="careBox" hidden><h2 data-i18n="screenCare"></h2><div class="card" id="care"></div></div>\n'
         '  <div id="inputsBox" hidden><h2 data-i18n="inputs"></h2><div class="card" id="inputs"></div></div>\n'
         '  <div id="aboutBox" hidden>'),
        ("const LANG_KEY = 'tv-lang';\n", INPUTS + ROOM + CHANGES + PRESETS + EXTRAS + DEVICES + LIVE + GROUPS + "const LANG_KEY = 'tv-lang';\n"),
        # The page follows the TV: a quiet reading draws only what is new, and not under the person's fingers.
        ("async function show() {\n", "async function show(quiet) {\n"),
        ("  if (started !== epoch) return;\n  lastLoad",
         "  if (started !== epoch) return;\n"
         "  const text = JSON.stringify(s);\n"
         "  if (quiet && (text === lastState || inUse())) return;\n"
         "  lastState = text;\n"
         "  lastLoad"),
        ("applyLang();\nload().catch(e => status(T => T.ui.error + e.message, true));\n",
         "applyLang();\nload().catch(e => status(T => T.ui.error + e.message, true)).finally(() => setTimeout(live, LIVE_SECONDS * 1000));\n"),
        ("    [T.ui.soundMode, values.soundMode &&", "    ...moreNow(),\n    [T.ui.soundMode, values.soundMode &&"),
        ("  $('#nowBox').hidden = false;\n", "  if (now.input) $('#now').append(frameRow());\n  $('#nowBox').hidden = false;\n"),
        ("  tvs = s.tvs; tv = s.tv;\n", "  tvs = s.tvs; tv = s.tv; inputs = s.inputs; pass444 = s.pass444;\n"),
        ("  $('#aboutBox').hidden = true;\n", "  $('#aboutBox').hidden = $('#inputsBox').hidden = true;\n"),
        ("$('#nowBox').hidden = true; }\n", "$('#nowBox').hidden = $('#devicesBox').hidden = $('#presetsBox').hidden = $('#gameBox').hidden = $('#careBox').hidden = true; }\n"),
        ("...(model ? [modelRow()] : []));\n", "...(model ? [modelRow()] : []), ...(tvs.length > 1 ? [removeRow()] : []));\n"),
        ('  <div id="pinnedBox" hidden>',
         '  <div id="presetsBox" hidden><h2 data-i18n="presets"></h2><div class="card" id="presets"></div></div>\n\n'
         '  <div id="devicesBox" hidden><h2 data-i18n="devices"></h2><div class="card" id="devices"></div></div>\n\n'
         '  <div id="gameBox" hidden><h2 data-i18n="gameMenu"></h2><div class="card" id="game"></div></div>\n\n'
         '  <div id="pinnedBox" hidden>'),
        ("  if (!model?.key) $('#advice span').textContent = T.ui.modelNeeded;\n",
         "  if (advice?.kind) $('#advice span').textContent = deviceName(advice.kind) + ': ' + $('#advice span').textContent;\n"
         "  if (!model?.key) $('#advice span').textContent = T.ui.modelNeeded;\n"),
        ("  $('#advice').hidden = !n && !advice?.undo && !!model?.key;\n",
         "  const mode = advice?.mode;\n"
         "  for (const hint of document.querySelectorAll('label[data-key=pictureMode] .advised')) {\n"
         "    hint.hidden = !mode;\n"
         "    if (mode) hint.textContent = T.ui.advised + optionName('pictureMode', mode);\n"
         "  }\n"
         "  $('#bestMode').hidden = !mode;\n"
         "  if (mode) $('#bestMode').textContent = T.ui.perfect.replace('%', optionName('pictureMode', mode));\n"
         "  $('#bestMode').onclick = perfect;\n"
         "  $('#advice').hidden = !n && !mode && !advice?.undo && !!model?.key;\n"
         "  if (mode) $('#apply').textContent = T.ui.applyHere;\n"
         "  renderChanges(wanted);\n"),
        ('id="undo"></button></div>', 'id="undo"></button><div id="changes" style="flex-basis:100%"></div></div>'),
        ("  const pinned = pins.filter", "  for (const [k, r] of rows) if (k in options) addLock(r, k);\n  const pinned = pins.filter"),
        ('<button type="button" id="apply"></button>',
         '<button type="button" id="bestMode" style="text-align:left" hidden></button><button type="button" id="apply"></button>'),
        ("  advice = s.advice;\n", "  advice = s.advice; room = s.room; devices = s.devices; size = s.size; frameInfo = s.frameInfo; locked = s.locked || []; presets = s.presets || []; extras = s.extras;\n"),
        ("  $('#picture').replaceChildren(...rest(k => !isMode(k)));\n",
         "  $('#picture').replaceChildren(...groupCards([...rows].filter(([k]) => !pins.includes(k) && !isMode(k))));\n"),
        ("function renderAbout() {\n", "function renderAbout() {\n  renderInputs(); renderPresets(); renderDevices(); renderExtras();\n"),
    ],
}
for name, changes in PATCHES.items():
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    for old, new in changes:
        if text.count(old) != 1:
            sys.exit(f"{name}: found {text.count(old)} times instead of once: {old}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")

# Only English and German.
path = ROOT / "web/index.html"
text = path.read_text(encoding="utf-8")
start, end = text.index("  ru: {\n    ui: {"), text.index("  en: {\n    ui: {")
path.write_text(text[:start] + text[end:], encoding="utf-8")

# The advice from guide.json for the models from 2022 on. The older ones keep the original's.
path = ROOT.parent / "profiles" / "lg-oled.json"
raw = json.loads(path.read_text(encoding="utf-8"))
guide = json.loads((HERE / "guide.json").read_text(encoding="utf-8"))
raw["blocks"].update(guide["blocks"])
raw["sources"]["sheet"] = guide["source"]
for year, spec in raw["years"].items():
    if int(year) >= 2022:
        for key in ("like", "change"):
            spec.pop(key, None)
        spec.update(sources=["sheet"], modes=guide["modes"])
        if int(year) >= guide["warm"]["from"]:
            spec["change"] = {", ".join(guide["modes"]): {"colorTemperature": guide["warm"]["colorTemperature"]}}
raw["models"].update(guide["models"])
for name, model in raw["models"].items():
    model["peak"] = guide["peak"].get(name, [])
    if model["year"] >= 2022:
        for key in ("source", "change", "note"):
            model.pop(key, None)
        model["room"] = guide["room"].get(name, {})
path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
for name in ("devices.py", "extras.py", "presets.py", "supervisor.py"):
    (ROOT / name).write_text((HERE / name).read_text(encoding="utf-8"), encoding="utf-8")
print("patched")
