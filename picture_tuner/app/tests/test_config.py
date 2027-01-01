import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tuner import config


class ConfigTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"TUNER_DATA": tmp.name})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("PORT", None)

    def test_no_tv_yet(self):
        self.assertEqual(config.load(), {"port": 8080, "tvs": []})

    def test_file_and_environment(self):
        self.write({"tvs": [{"id": "tv1", "ip": "192.0.2.5", "mac": "AA-BB-CC-00-11-22"}, {"id": "tv2", "ip": "192.0.2.7"}]})
        first = {"id": "tv1", "name": None, "ip": "192.0.2.5", "mac": "aa:bb:cc:00:11:22", "model": None}
        self.assertEqual(config.load(), {"port": 8080, "tvs": [
            first, {"id": "tv2", "name": None, "ip": "192.0.2.7", "mac": None, "model": None}]})
        with mock.patch.dict(os.environ, {"PORT": "9000"}):
            loaded = config.load()
        self.assertEqual(([tv["ip"] for tv in loaded["tvs"]], loaded["port"]), (["192.0.2.5", "192.0.2.7"], 9000))

    def write(self, values):
        (self.dir / "config.json").write_text(json.dumps(values))

    def test_the_file_of_the_first_version(self):
        self.write({"ip": "192.0.2.5", "mac": "aa:bb:cc:00:11:22", "model": "C2", "port": 8090})
        self.assertEqual(config.load()["tvs"], [
            {"id": "tv1", "name": None, "ip": "192.0.2.5", "mac": "aa:bb:cc:00:11:22", "model": "C2"}])
        config.update_tv(config.add_tv("192.0.2.7")["id"], name="Bedroom")
        loaded = config.load()
        self.assertEqual([(tv["id"], tv["name"], tv["model"]) for tv in loaded["tvs"]],
                         [("tv1", None, "C2"), ("tv2", "Bedroom", None)])
        self.assertEqual(loaded["port"], 8090)

    def test_update_and_remove(self):
        config.add_tv("192.0.2.5")
        config.add_tv("192.0.2.6")
        config.add_tv("192.0.2.7")
        config.update_tv("tv2", model="C5", name="Kitchen")
        config.update_tv("tv2", name=None)
        self.assertEqual([(tv["model"], tv["name"]) for tv in config.load()["tvs"]], [(None, None), ("C5", None), (None, None)])
        self.assertTrue(config.remove_tv("192.0.2.5"))
        self.assertFalse(config.remove_tv("192.0.2.5"))
        config.add_tv("192.0.2.8")
        self.assertEqual([tv["id"] for tv in config.load()["tvs"]], ["tv2", "tv3", "tv1"])

    def test_bad_values(self):
        for values in ({"tvs": [{"id": "a", "ip": "192.0.2.5"}, {"id": "a", "ip": "192.0.2.6"}]}, {"ip": "tv"}, {"ip": "192.0.2.5", "mac": "12:34"}, {"ip": "192.0.2.5", "port": "x"}):
            (self.dir / "config.json").write_text(json.dumps(values))
            with self.assertRaises(config.ConfigError):
                config.load()
        (self.dir / "config.json").write_text("{")
        with self.assertRaises(config.ConfigError):
            config.load()
