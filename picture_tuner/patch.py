"""Adapts webOS Picture Tuner to Home Assistant Ingress and to newer LG firmware. Stops the build when a place no longer matches."""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
HERE = Path(__file__).resolve().parent
GERMAN = (HERE / "deutsch.js").read_text(encoding="utf-8")
INPUTS = (HERE / "inputs.js").read_text(encoding="utf-8")
ROOM = (HERE / "room.js").read_text(encoding="utf-8")
PATCHES = {
    "server.py": [
        # Ingress shows the page in a frame on the same origin.
        ('"X-Frame-Options", "DENY"', '"X-Frame-Options", "SAMEORIGIN"'),
        # Only the Supervisor (Ingress) and the container itself may connect. This replaces the check of the host name.
        ('if allowed_host(self.headers.get("Host"), hosts):',
         'if self.client_address[0] in ("172.30.32.2", "127.0.0.1"):'),
        ('                "/api/action":',
         '                "/api/room": lambda: home.app(tv).set_room(body.get("room")),\n'
         '                "/api/input": lambda: home.app(tv).set_input(body.get("id"), body.get("icon"), body.get("label")),\n'
         '                "/api/action":'),
    ],
    # Without the signature the TV refuses to tell its firmware version (401). The model and picture settings still work.
    "tv.py": [
        ("        software = await client.get_software_info()\n",
         "        try:\n"
         "            software = await client.get_software_info()\n"
         "        except Exception as e:\n"
         "            if type(e).__name__ != \"PyLGTVCmdError\":\n"
         "                raise\n"
         "            software = {}\n"),
        # Icon and name of the HDMI inputs. The TV refuses the direct request, so it goes the way of the picture settings.
        ('        if not isinstance(app, Exception):\n            s["now"]',
         '        if isinstance(inputs, list):\n'
         '            s["inputs"] = [input_row(i) for i in inputs if str(i.get("id")).startswith("HDMI_")]\n'
         '        if not isinstance(app, Exception):\n            s["now"]'),
        ("    def set_sound_mode(self, mode):\n",
         "    def inputs(self):\n"
         "        rows = self.run(self._ask(lambda c: c.get_inputs()))\n"
         '        return [input_row(i) for i in rows if str(i.get("id")).startswith("HDMI_")]\n\n'
         "    def set_input(self, id, icon, label):\n"
         "        self.run(self._ask(lambda c: c.set_device_info_luna(id, icon or id, label)))\n\n"
         "    def set_sound_mode(self, mode):\n"),
        ("def input_key(app):\n",
         "def input_row(i):\n"
         '    """An HDMI input\'s name and icon; no icon is the standard one."""\n'
         '    icon = str(i.get("icon") or "").rsplit("/", 1)[-1].rsplit(".", 1)[0]\n'
         '    return {"id": i["id"], "label": i.get("label") or "", "icon": "" if icon.upper().startswith("HDMI") else icon}\n\n\n'
         "def input_key(app):\n"),
    ],
    # An input with the icon "PC" gets the advice for PCs, and values the guide also allows count as right.
    "recommend.py": [
        ("def advice(profile, picture):\n",
         "def for_pc(profile, picture):\n"
         '    """The profile with the advice for a PC in the current mode: no film processing, and HGIG in HDR."""\n'
         '    mode = picture.get("pictureMode")\n'
         '    values = (profile or {"modes": {}})["modes"].get(mode)\n'
         "    if not values:\n"
         "        return profile\n"
         '    values = {**values, "realCinema": "off", "truMotionMode": "off"}\n'
         '    if schema.signal(mode) == "hdr":\n'
         '        values["hdrDynamicToneMapping"] = "HGIG"\n'
         '    return {**profile, "modes": {**profile["modes"], mode: values}, "pc": True}\n\n\n'
         "def room_values(profile, mode):\n"
         '    """(dark, bright): the OLED brightness for the room in this mode, or None. HDR always has the full brightness."""\n'
         '    kind = {"filmMaker": "film", "expert1": "film", "expert2": "film", "game": "game"}.get(mode)\n'
         '    return (profile or {}).get("room", {}).get(kind)\n\n\n'
         "def for_room(profile, picture, room):\n"
         '    """The profile with the OLED brightness for the room. In a bright one more is right too."""\n'
         '    mode = picture.get("pictureMode")\n'
         "    both = room_values(profile, mode)\n"
         "    if not both:\n"
         "        return profile\n"
         '    value = both[0] if room == "dark" else max(both[1], int(picture.get("backlight") or 0))\n'
         '    return {**profile, "modes": {**profile["modes"], mode: {**profile["modes"][mode], "backlight": value}}}\n\n\n'
         "def pc_mode(model, mode):\n"
         '    """The better picture mode for PC games, or None. On the G3 and G4 Filmmaker is brighter than the game mode, and\n'
         '    HGIG works there too when it is set from outside the TV\'s menu."""\n'
         '    best = {"sdr": "filmMaker", "hdr": "hdrFilmMaker"}.get(schema.signal(mode or ""))\n'
         '    return best if model in ("G3", "G4") and mode and mode != best else None\n\n\n'
         "def advice(profile, picture):\n"),
        ('            "options": year.get("options", {})', '            "room": model.get("room", {}), "options": year.get("options", {})'),
        ("    # Newer firmware has a second gamma 2.2",
         "    # For films the guide allows TruMotion off or cinematic movement.\n"
         '    film = profile and profile["year"] >= 2022 and not profile.get("pc") and "ame" not in picture["pictureMode"]\n'
         '    if film and values.get("truMotionMode") == "off" and picture["truMotionMode"] == "cinemaClear":\n'
         '        values["truMotionMode"] = "cinemaClear"\n'
         "    # Newer firmware has a second gamma 2.2"),
    ],
    "app.py": [
        ('            s["advice"] = {"values": recommend.advice(self.profile, picture), "undo": bool(self.undo.values(key))}\n',
         '            pc = is_pc(s["now"]["key"], s.get("inputs") or [])\n'
         "            guide = self._guide(picture, pc)\n"
         '            both = recommend.room_values(self.profile, picture.get("pictureMode")) if "backlight" in picture else None\n'
         '            s["room"] = {"now": self.room, "dark": both[0], "bright": both[1]} if both else None\n'
         '            s["advice"] = {"values": recommend.advice(guide, picture), "undo": bool(self.undo.values(key)), "pc": pc,\n'
         '                           "mode": recommend.pc_mode(self.model, picture.get("pictureMode")) if pc else None}\n'),
        ("            diff = recommend.differences(self.profile, picture)\n",
         "            pc = is_pc(input_key(self.tv.app()), self.tv.inputs())\n"
         "            diff = recommend.differences(self._guide(picture, pc), picture)\n"),
        ("class App:\n",
         "def is_pc(key, inputs):\n"
         '    """Whether "hdmi1" is an input with the icon "PC"."""\n'
         '    return any(i["icon"] == "pc" and i["id"].replace("_", "").lower() == key for i in inputs)\n\n\n'
         "class App:\n"),
        ("model=None, save_model=lambda model: None, settle=SETTLE_SECONDS):\n",
         "model=None, save_model=lambda model: None, settle=SETTLE_SECONDS,\n"
         "                 room=None, save_room=lambda room: None):\n"),
        ("        self._changing = threading.Lock()",
         '        self.room, self._save_room = room if room in ROOMS else ROOMS[0], save_room\n'
         "        self._changing = threading.Lock()"),
        ("    def _slot(self, picture):\n",
         "    def _guide(self, picture, pc):\n"
         '        """The advice for this input and room."""\n'
         "        profile = recommend.for_pc(self.profile, picture) if pc else self.profile\n"
         "        return recommend.for_room(profile, picture, self.room)\n\n"
         "    def set_room(self, room):\n"
         '        """Remembers how bright the room is and sets the OLED brightness of the current mode for it."""\n'
         "        if room not in ROOMS:\n"
         '            raise ValueError("unknown room")\n'
         "        self._identify()\n"
         "        with self._changing:\n"
         "            picture = self.tv.picture()\n"
         '            both = recommend.room_values(self.profile, picture.get("pictureMode"))\n'
         "            if not both:\n"
         '                raise ValueError("no brightness for this picture mode")\n'
         "            value, refused = both[ROOMS.index(room)], []\n"
         '            if str(picture["backlight"]) != str(value):\n'
         '                refused = self._apply(self._slot(picture), picture, {"backlight": value})["refused"]\n'
         "            self._save_room(room)\n"
         "            self.room = room\n"
         '        return {"refused": refused}\n\n'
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
        ("MAX_NAME = 40\n",
         'MAX_NAME = 40\nROOMS = ("dark", "bright")\nINPUT_ICONS = ("", "pc", "gameconsole", "streamingbox", "settopbox", "satellite", "bluray", "dvd", "hometheater",\n'
         '               "camera", "mobile")\n'),
    ],
    # The room is kept per TV, next to its model.
    "config.py": [
        ('"model": tv.get("model")}\n', '"model": tv.get("model"),\n            **({"room": tv["room"]} if tv.get("room") else {})}\n'),
    ],
    "__main__.py": [
        ("config.update_tv(tv_id, model=model))\n",
         "config.update_tv(tv_id, model=model),\n"
         '                             room=tv.get("room"),\n'
         '                             save_room=lambda room, tv_id=tv["id"]: config.update_tv(tv_id, room=room))\n'),
    ],
    # The pretend TV of --demo can do it too.
    "fake_tv.py": [
        ("    async def get_inputs(self): return INPUTS\n",
         "    async def get_inputs(self): return INPUTS\n"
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
         '<button type="button" data-lang="de">DE</button><button type="button" data-lang="ru">RU</button>'),
        # The card with the HDMI inputs, from inputs.js.
        ('  <div id="aboutBox" hidden>',
         '  <div id="inputsBox" hidden><h2 data-i18n="inputs"></h2><div class="card" id="inputs"></div></div>\n'
         '  <div id="aboutBox" hidden>'),
        ("const LANG_KEY = 'tv-lang';\n", INPUTS + ROOM + "const LANG_KEY = 'tv-lang';\n"),
        ("  tvs = s.tvs; tv = s.tv;\n", "  tvs = s.tvs; tv = s.tv; inputs = s.inputs;\n"),
        ("  $('#aboutBox').hidden = true;\n", "  $('#aboutBox').hidden = $('#inputsBox').hidden = true;\n"),
        ("  if (!model?.key) $('#advice span').textContent = T.ui.modelNeeded;\n",
         "  if (advice?.pc) $('#advice span').textContent = T.ui.pcGames + ': ' + $('#advice span').textContent;\n"
         "  if (!model?.key) $('#advice span').textContent = T.ui.modelNeeded;\n"),
        ("  $('#advice').hidden = !n && !advice?.undo && !!model?.key;\n",
         "  const mode = advice?.mode;\n"
         "  for (const hint of document.querySelectorAll('label[data-key=pictureMode] .advised')) {\n"
         "    hint.hidden = !mode;\n"
         "    if (mode) hint.textContent = T.ui.advised + optionName('pictureMode', mode);\n"
         "  }\n"
         "  $('#bestMode').hidden = !mode;\n"
         "  if (mode) $('#bestMode').textContent = T.ui.switchTo.replace('%', optionName('pictureMode', mode));\n"
         "  $('#bestMode').onclick = () => change('pictureMode', mode, $('label[data-key=pictureMode]').closest('.row'));\n"
         "  $('#advice').hidden = !n && !mode && !advice?.undo && !!model?.key;\n"),
        ('<button type="button" id="apply"></button>',
         '<button type="button" id="bestMode" hidden></button><button type="button" id="apply"></button>'),
        ("  advice = s.advice;\n", "  advice = s.advice; room = s.room;\n"),
        ("  $('#picture').replaceChildren(...rest(k => !isMode(k)));\n",
         "  $('#picture').replaceChildren(...(room ? [roomRow()] : []), ...rest(k => !isMode(k)));\n"),
        ("function renderAbout() {\n", "function renderAbout() {\n  renderInputs();\n"),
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
for name, model in raw["models"].items():
    if model["year"] >= 2022:
        for key in ("source", "change", "note"):
            model.pop(key, None)
        model["room"] = guide["room"].get(name, {})
path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

# Newer LG firmware rejects the signature in bscpylgtv ("403 Pairing rejected: blacklisted certificate detected").
# Without it, the person grants the permissions through the request on the TV.
import bscpylgtv.manifest as manifest  # noqa: E402

path = Path(manifest.__file__)
text = path.read_text(encoding="utf-8")
if "Picture-Tuner-App" not in text:
    path.write_text(text + """

# Picture-Tuner-App: no signature, all permissions in the ordinary list
MANIFEST.pop("signatures")
MANIFEST["permissions"] = list(dict.fromkeys(MANIFEST["permissions"] + MANIFEST.pop("signed")["permissions"]))
""", encoding="utf-8")
print("patched")
