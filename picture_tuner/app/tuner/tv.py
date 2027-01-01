"""The TV over one shared connection, opened when needed and closed after a minute without use."""
import asyncio
import logging
import socket
import threading
import time

from . import schema

log = logging.getLogger("tuner")

TV_PORT = 3001
GET_SETTINGS = "settings/getSystemSettings"
REACH_TIMEOUT = 1.5    # a TV that is off never answers; do not wait for it longer than this
REQUEST_TIMEOUT = 6
CONNECT_TIMEOUT = 8
IDLE_SECONDS = 60
REFUSED_SECONDS = 600   # how long a refused setting is not asked for; some depend on what is on
PASS_444 = "444BypassHDMI"
FRAME_INFO_PRESSES = 7
FRAME_INFO_APP = "com.webos.app.tvhotkey"
FOREGROUND = "com.webos.applicationManager/getForegroundAppInfo"
CLOSE_APP = "com.webos.applicationManager/closeByAppId"
OFF_STATES = (None, "Power Off", "Suspend", "Active Standby")


class Offline(Exception):
    pass


class NotPaired(Exception):
    pass


NOT_PAIRED = ("the TV does not allow this app to control it. Turn the TV on, restart the app in Home Assistant and accept "
              "the request on the TV")


def key_refused(error):
    """Whether the TV no longer knows the key, after a reset for example. The library connects all the same, and then the
    TV refuses every command: "401 insufficient permissions (not registered)"."""
    return type(error).__name__ == "PyLGTVCmdError" and "not registered" in str(error)


def closed_by_tv(error):
    """Whether the TV itself ended the connection. In standby, and after too many connections in a row, it accepts one
    and closes it at once with "Try Again Later (EWS)"."""
    return type(error).__module__.startswith("websockets")


async def port_open(ip, timeout=REACH_TIMEOUT):
    try:
        _, writer = await asyncio.wait_for(asyncio.open_connection(ip, TV_PORT), timeout)
    except (OSError, asyncio.TimeoutError):
        return False
    writer.close()
    return True


def wake(mac):
    """Wake-on-LAN: the standard magic packet, sent a few times because UDP may lose one."""
    if not mac:
        raise ValueError("the TV's MAC address is not set, so it cannot be turned on from here")
    packet = b"\xff" * 6 + bytes.fromhex(mac.replace(":", "")) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(3):
            s.sendto(packet, ("255.255.255.255", 9))


def unsigned(manifest):
    """The library's list of permissions without its signature. Newer firmware refuses that signature ("403 Pairing
    rejected: blacklisted certificate detected") before it shows a request. Without it, the person's Accept grants the
    permissions, so those that stood in the signed part have to move to the ordinary list."""
    rest = {k: v for k, v in manifest.items() if k not in ("signed", "signatures")}
    signed = manifest.get("signed", {}).get("permissions", [])
    return {**rest, "permissions": list(dict.fromkeys([*manifest["permissions"], *signed]))}


async def real_client(ip, key_file):
    from bscpylgtv import WebOsClient
    client = await WebOsClient.create(ip, key_file_path=str(key_file), states=[], connect_retry_attempts=2)
    if await client.storage.get_key(_unsigned_mark(ip)):
        client.manifest = unsigned(client.manifest)
    return client


def _unsigned_mark(ip):
    return f"{ip} unsigned"


async def connect_new(client, ip):
    """Connects for pairing: with the signature first, as the library does, and without it when that fails. The library
    does not say why the TV refused, so a person who declines sees the request a second time. Which way worked is kept
    next to the key, so that the TV gets the same list of permissions on every later connection."""
    may_retry = not client.is_registered() and "signed" in client.manifest
    try:
        await client.connect()
    except Exception as e:
        if type(e).__name__ != "PyLGTVPairException" or not may_retry:
            raise
        await client.disconnect()  # the first connection may still be closing; a new one would get its error again
        client.manifest = unsigned(client.manifest)
        await client.connect()
    # Not only after a refusal in this call: the TV may have been busy in between, and then this is the next call.
    if "signed" not in client.manifest:
        await client.storage.set_key(_unsigned_mark(ip), True)


class TV:
    """Every public method is called from the web server's threads; the work runs on one asyncio loop."""

    def __init__(self, ip, mac, key_file, make_client=real_client, reachable=port_open, wake=wake):
        self.ip, self.mac, self.key_file = ip, mac, key_file
        self._make_client, self._reachable, self._wake = make_client, reachable, wake
        self._client = None
        self._idle = None
        self._no_444 = 0  # until when not to ask for it
        self._keys, self._keys_until = None, 0  # picture keys the TV took, once it had refused one
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()
        self._connecting = self.run(self._new_lock())

    @staticmethod
    async def _new_lock():
        return asyncio.Lock()

    def run(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result()

    def close(self):
        self.run(self._drop())
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join()
        self._loop.close()

    # --- connection

    async def _connected(self):
        async with self._connecting:
            if self._client and self._client.is_connected():
                self._stay()
                return self._client
            if not await self._reachable(self.ip):
                raise Offline("the TV does not answer")
            if self._client is None:
                self._client = await self._make_client(self.ip, self.key_file)
            if not self._client.is_registered():
                raise NotPaired(NOT_PAIRED)
            try:
                await asyncio.wait_for(self._client.connect(), CONNECT_TIMEOUT)
            except (OSError, asyncio.TimeoutError) as e:
                await self._drop()
                raise Offline(f"could not connect to the TV: {e or 'timed out'}") from None
            except Exception as e:
                if not closed_by_tv(e):
                    raise
                await self._drop()
                raise Offline("the TV is in standby or busy") from None
            self._stay()
            return self._client

    def _stay(self):
        if self._idle:
            self._idle.cancel()
        self._idle = self._loop.call_later(IDLE_SECONDS, lambda: self._loop.create_task(self._drop()))

    async def _drop(self, failed=None):
        """failed: only if it is still this connection; another request may have opened a new one already."""
        if failed and failed is not self._client:
            return
        client, self._client = self._client, None
        if self._idle:
            self._idle.cancel()
            self._idle = None
        if client and client.is_connected():
            try:
                await asyncio.wait_for(client.disconnect(), 3)
            except Exception as e:  # a broken connection may fail to close; it is gone either way
                log.debug("disconnect: %r", e)

    async def _ask(self, call, retry=True):
        """Runs call(client). A connection that died (the TV slept, Wi-Fi dropped) is opened again once."""
        for last in ((False, True) if retry else (True,)):
            client = await self._connected()
            try:
                return await asyncio.wait_for(call(client), REQUEST_TIMEOUT)
            except (OSError, asyncio.TimeoutError, asyncio.CancelledError):
                pass
            except Exception as e:
                if key_refused(e):
                    await self._drop(client)
                    raise NotPaired(NOT_PAIRED) from None
                if not closed_by_tv(e) and client.is_connected():
                    raise
            await self._drop(client)
            if last:
                raise Offline("the TV stopped answering")

    # --- reading

    async def _picture(self, client):
        """All picture settings. A model that lacks one refuses the whole list, so then ask one by one."""
        picture, motion = await asyncio.gather(self._plain_picture(client), self._motion(client))
        return {**picture, **motion}

    async def _plain_picture(self, client):
        if self._keys and time.monotonic() > self._keys_until:
            self._keys = None
        keys = self._keys or [k for k in (*schema.PICTURE, "pictureMode") if k != "truMotionMode"]
        try:
            return await client.get_picture_settings(keys)
        except Exception as e:
            if type(e).__name__ != "PyLGTVCmdError" or self._keys:
                raise
        found = await asyncio.gather(*(client.get_picture_settings([k]) for k in keys), return_exceptions=True)
        for r in found:  # only a refusal says that the setting is missing
            if isinstance(r, BaseException) and type(r).__name__ != "PyLGTVCmdError":
                raise r
        values = {k: v for r in found if isinstance(r, dict) for k, v in r.items()}
        if "pictureMode" not in values:
            raise next(r for r in found if isinstance(r, BaseException))
        self._keys, self._keys_until = list(values), time.monotonic() + REFUSED_SECONDS
        return values

    async def _motion(self, client):
        """TruMotion is kept per app, and the TV finds it only when asked for the current one. The library's own
        method cannot say that, hence the bare request. {} on a model without it."""
        try:
            res = await client.request(GET_SETTINGS, {
                "category": "picture", "keys": ["truMotionMode"], "current_app": True})
            return res["settings"]
        except Exception as e:
            if type(e).__name__ != "PyLGTVCmdError":
                raise
            return {}

    @staticmethod
    async def _about(client):
        """The model and firmware. Some TVs do not let a paired program read one or the other. Only that refusal counts
        for the firmware: after another error App asks again."""
        try:
            software = await client.get_software_info()
        except Exception as e:
            if type(e).__name__ != "PyLGTVCmdError" or "insufficient permissions" not in str(e):
                raise
            software = {}
        try:
            model = (await client.get_system_info()).get("modelName")
        except Exception as e:
            if type(e).__name__ != "PyLGTVCmdError":
                raise
            model = None
        return {"model": model or software.get("product_name") or "LG TV", "modelName": model,
                "board": software.get("model_name"),
                "firmware": f'{software["major_ver"]}.{software.get("minor_ver")}' if "major_ver" in software else None}

    async def _state(self, client):
        power = (await client.get_power_state()).get("state")
        if power in OFF_STATES:
            return {"online": False}
        picture, sound, app, output, inputs = await asyncio.gather(
            self._picture(client), client.get_system_settings("sound", ["soundMode"]), client.get_current_app(),
            client.get_sound_output(), client.get_inputs(), return_exceptions=True)
        for r in (picture, sound, app, output, inputs):  # a lost connection is not a missing setting
            if isinstance(r, BaseException) and not type(r).__name__.startswith("PyLGTV"):
                raise r
        s = {"online": True, "power": power}
        errors = [str(r) for r in (picture, sound) if isinstance(r, Exception)]
        if errors:
            s["error"] = "; ".join(errors)
        if isinstance(picture, dict):
            s["picture"] = picture
        if isinstance(sound, dict):
            s["soundMode"] = sound.get("settings", {}).get("soundMode")
        if isinstance(inputs, list):
            s["inputs"] = [input_row(i) for i in inputs if str(i.get("id")).startswith("HDMI_")]
        s["pass444"] = await self._pass444(client)
        s["frameInfo"] = await self._frame_info(client)
        if not isinstance(app, Exception):
            s["now"] = describe(app, None if isinstance(output, Exception) else output,
                                inputs if isinstance(inputs, list) else [])
        return s

    def state(self):
        """What the page shows; {"online": False} within two seconds when the TV is off."""
        try:
            return self.run(self._ask(self._state))
        except Offline:
            return {"online": False}

    def picture(self):
        return self.run(self._ask(self._picture))

    def sound_mode(self):
        res = self.run(self._ask(lambda c: c.get_system_settings("sound", ["soundMode"])))
        return res.get("settings", {}).get("soundMode")

    def about(self):
        return self.run(self._ask(self._about))

    def app(self):
        return self.run(self._ask(lambda c: c.get_current_app()))

    # --- changing

    def set_picture(self, values):
        """Writes picture settings. TruMotion goes apart: the TV wants it tied to the current app."""
        rest = {k: v for k, v in values.items() if k != "truMotionMode"}
        if rest:
            self.run(self._ask(lambda c: c.set_settings("picture", rest)))
        if "truMotionMode" in values:
            motion = {"truMotionMode": values["truMotionMode"]}
            self.run(self._ask(lambda c: c.set_settings("picture", motion, True)))

    async def _pass444(self, client):
        """{"HDMI_1": True, ...}: 4:4:4 Pass Through of each input; {} on a model that does not tell."""
        if time.monotonic() < self._no_444:
            return {}
        try:
            res = await client.request(GET_SETTINGS, {"category": "other", "keys": [PASS_444 + n for n in "1234"]})
        except Exception as e:
            if type(e).__name__ != "PyLGTVCmdError":
                raise
            self._no_444 = time.monotonic() + REFUSED_SECONDS
            return {}
        return {"HDMI_" + k[-1]: v == "on" for k, v in res["settings"].items()}

    def pass444(self):
        return self.run(self._ask(self._pass444))

    def set_pass444(self, id, on):
        self.set_extra("other", PASS_444 + id[-1], "on" if on else "off")

    def set_extra(self, category, key, value):
        """A setting outside the picture modes. The TV reports no error when it ignores one."""
        self.run(self._ask(lambda c: c.set_settings(category, {key: value})))

    def inputs(self):
        rows = self.run(self._ask(lambda c: c.get_inputs()))
        return [input_row(i) for i in rows if str(i.get("id")).startswith("HDMI_")]

    def set_input(self, id, icon, label):
        self.run(self._ask(lambda c: c.set_device_info_luna(id, icon or id, label)))

    def set_sound_mode(self, mode):
        self.run(self._ask(lambda c: c.set_settings("sound", {"soundMode": mode})))

    def turn_on(self):
        self._wake(self.mac)  # does not touch the connection, so it never waits for a TV that is off

    def turn_off(self):
        try:
            self.run(self._ask(lambda c: c.power_off(), retry=False))  # asked twice, some models turn back on
        except Offline:
            pass  # it may switch off before it answers
        self.run(self._drop())

    def frame_info(self):
        """LG's own display of frame rate and VRR: the green button, pressed several times in a row."""
        async def press(client):
            for _ in range(FRAME_INFO_PRESSES):
                await client.button("GREEN")
                await asyncio.sleep(0.12)
        self.run(self._ask(press, retry=False))

    def frame_info_off(self):
        self.run(self._ask(lambda c: c.request(CLOSE_APP, {"id": FRAME_INFO_APP})))

    @staticmethod
    async def _frame_info(client):
        """Whether that display is on. It stays until it is closed."""
        try:
            apps = (await client.request(FOREGROUND, {"extraInfo": True})).get("foregroundAppInfo") or []
        except Exception as e:
            if type(e).__name__ != "PyLGTVCmdError":
                raise
            return False  # a model that does not tell
        return any(a.get("appId") == FRAME_INFO_APP for a in apps)

    def screen(self, on):
        self.run(self._ask(lambda c: c.turn_screen_on() if on else c.turn_screen_off()))


def input_row(i):
    """An HDMI input's name, icon and whether a picture arrives; no icon is the standard one."""
    icon = str(i.get("icon") or "").rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return {"id": i["id"], "label": i.get("label") or "", "icon": "" if icon.upper().startswith("HDMI") else icon,
            "signal": i.get("hdmiSignalExist")}  # None: the TV does not tell


def input_key(app):
    """"com.webos.app.hdmi3" -> "hdmi3"; the TV keeps a mode's values per input, apps keep their own id."""
    prefix = "com.webos.app.hdmi"
    return "hdmi" + app[len(prefix):] if app and app.startswith(prefix) else (app or "unknown")


def describe(app, output, inputs):
    """The current app or HDMI input (with the device's own name) and where the sound goes."""
    def device(i):
        subs = i.get("subList") or []
        return next((d.get("osdName") for d in subs if d.get("id") == "SIMPLINK"), None) or i.get("label")
    src = next((i for i in inputs if i.get("appId") == app), None)
    arc = next((i for i in inputs if any(d.get("connectedInput") == "ARC" for d in i.get("subList") or [])), None)
    return {
        "app": app,
        "key": input_key(app),
        "input": src and {"port": src.get("port"), "name": device(src)},
        "soundOutput": output,
        "arcDevice": arc and device(arc),
    }
