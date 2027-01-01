"""A home with pretend TVs and real files in a folder of its own, for the tests."""
import contextlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tuner import __main__ as main
from tuner import app, config, fake_tv
from tuner.fake_tv import FakeClient


class HomeCase(unittest.TestCase):
    TVS = {"192.0.2.10": {"mode": "filmMaker", "app": "com.webos.app.hdmi1"}}

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        self.clients = {ip: FakeClient(**how) for ip, how in self.TVS.items()}
        for c in self.clients.values():
            c.inputs[0].update(label="Switch2", icon="x/gameconsole.png")
            c.inputs[2].update(label="PC", icon="x/pc.png")
        for patch in (mock.patch.dict(os.environ, {"TUNER_DATA": folder.name}), mock.patch.object(main, "TV", self.tv),
                      mock.patch.object(app, "EXTRA_PAUSE", 0)):
            patch.start()
            self.addCleanup(patch.stop)
        for ip in self.TVS:
            config.save_tv(ip)
        self.home = self.start()
        self.app, self.client = self.home.app("tv1"), next(iter(self.clients.values()))

    def tv(self, ip, mac, keys):
        tv = fake_tv.fake_tv(self.clients[ip])
        tv.ip = ip
        self.addCleanup(tv.close)
        return tv

    def start(self):
        """The server as after a restart."""
        home = main.home_of(config.load()["tvs"])
        for a in home.apps.values():
            a.settle = 0.3
        return home

    @contextlib.contextmanager
    def refused(self, *what):
        with self.subTest(str(what)), self.assertRaises((ValueError, RuntimeError)):
            yield
