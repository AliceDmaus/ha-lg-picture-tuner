"""python -m tuner [--demo] [--port N]"""
import argparse
import asyncio
import logging
import signal
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import config, pairing, recommend, supervisor
from .app import App, Home
from .devices import Seen
from .presets import Presets
from .server import serve
from .tv import TV
from .undo import UndoLog

log = logging.getLogger("tuner")


def demo():
    """Two pretend TVs, so that the list of TVs can be seen too."""
    from .fake_tv import FakeClient, fake_tv
    folder, profiles = Path(tempfile.mkdtemp()), recommend.load_profiles()
    second = FakeClient(mode="hdrGame", app="com.webos.app.hdmi1", board="HE_DTV_W24G_AFABATAA")
    tvs = {"tv1": fake_tv(), "tv2": fake_tv(second)}
    tvs["tv2"].ip = "192.0.2.2"
    for n, label, icon in ((0, "Switch 2", "gameconsole"), (2, "PC", "pc")):
        tvs["tv1"].fake.inputs[n].update(label=label, icon=f"x/{icon}.png")
    return Home({k: App(tv, UndoLog(folder / f"undo-{k}.json"), profiles) for k, tv in tvs.items()},
                {"tv1": "Living room", "tv2": "Bedroom"}, links=DemoLinks(folder, profiles))


def forget(tv_id, ip):
    """Its files go too: the next TV that is added may get the same id."""
    config.remove_tv(ip)
    for name in ("undo.json" if tv_id == "tv1" else f"undo-{tv_id}.json", f"seen-{tv_id}.json"):
        (config.data_dir() / name).unlink(missing_ok=True)


def app_of(tv, profiles):
    data = config.data_dir()

    def save(key):
        return lambda value: config.update_tv(tv["id"], **{key: value})
    # The first TV's file keeps the name it had when there could be only one.
    undo = UndoLog(data / ("undo.json" if tv["id"] == "tv1" else f"undo-{tv['id']}.json"))
    return App(TV(tv["ip"], tv["mac"], data / "keys.sqlite"), undo, profiles, model=tv["model"], save_model=save("model"),
               room=tv.get("room"), save_room=save("room"), saved_devices=tv.get("devices"), save_devices=save("devices"),
               locked=tv.get("locked"), save_locked=save("locked"), own=Presets(tv.get("presets"), save("presets")),
               sent=tv.get("sent"), save_sent=save("sent"), last=tv.get("last"), save_last=save("last"),
               seen=Seen(data / f"seen-{tv['id']}.json"))


class Links:
    """Finding and connecting TVs, for Home."""

    def __init__(self, profiles):
        self.profiles = profiles

    def find(self, known):
        """known: addresses of TVs in the list. They may be in another network than Home Assistant."""
        own = supervisor.addresses() or [a for a in [pairing.own_address()] if a]
        around = asyncio.run(pairing.scan(own))
        there = [ip for ip in known if ip not in around and asyncio.run(pairing.port_open(ip))]
        return [*around, *there]

    def pair(self, ip, old_ip):
        config.data_dir().mkdir(parents=True, exist_ok=True)
        asyncio.run(pairing.pair(ip, config.data_dir() / "keys.sqlite", old_ip))

    def add(self, ip):
        tv = config.add_tv(ip)
        return tv["id"], app_of(tv, self.profiles)

    def move(self, tv_id, ip):
        config.update_tv(tv_id, ip=ip)


class DemoLinks:
    def __init__(self, folder, profiles):
        self.folder, self.profiles = folder, profiles

    def find(self, known):
        time.sleep(1)
        return [*known, "192.0.2.30"]

    def pair(self, ip, old_ip):
        time.sleep(3)
        if ip.endswith(".99"):
            raise pairing.PairError("silent", "no answer")

    def add(self, ip):
        from .fake_tv import fake_tv
        tv = fake_tv()
        tv.ip = ip
        return "tv" + ip, App(tv, UndoLog(self.folder / f"undo-{ip}.json"), self.profiles)

    def move(self, tv_id, ip):
        pass


def home_of(tvs):
    profiles = recommend.load_profiles()
    return Home({tv["id"]: app_of(tv, profiles) for tv in tvs}, {tv["id"]: tv["name"] for tv in tvs},
                lambda tv_id, name: config.update_tv(tv_id, name=name), forget, Links(profiles), profiles)


def run(args):
    if args.demo:
        home, settings = demo(), {"port": config.DEFAULT_PORT}
    else:
        settings = config.load()
        home = home_of(settings["tvs"])
    port = args.port or settings["port"]
    server = serve(home, port)
    if not args.demo:
        threading.Thread(target=supervisor.drop_old_options, daemon=True).start()
    log.info("The page is ready." if home.apps else "The page is ready. Connect your TV there.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser(prog="python -m tuner", description="Picture settings of an LG TV as a web page")
    parser.add_argument("--demo", action="store_true", help="run with a pretend TV")
    parser.add_argument("--port", type=int, help="port for the page (default 8080)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # Home Assistant stops the app with SIGTERM and wants exit code 0.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        run(args)
    except config.ConfigError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
