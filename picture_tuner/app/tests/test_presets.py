import http.server
import json
import os
import threading
from unittest import mock

from tuner import config, devices, supervisor

from .home import HomeCase


class PresetsTest(HomeCase):
    def setUp(self):
        super().setUp()
        self.app.set_model("G3")

    def presets(self, app=None):
        return (app or self.app).state()["presets"]

    def test_save_load_delete(self):
        self.app.preset("save", "  Film   night ")
        self.assertEqual(self.presets(), [{"name": "Film night", "signals": ["sdr"], "active": True}])
        before = dict(self.app.state()["picture"])
        self.assertEqual(self.app.preset("save", "Film night"), {"exists": True})
        self.app.set("pictureMode", "game")
        self.assertFalse(self.presets()[0]["active"])
        self.app.apply_advice()
        self.assertEqual(self.app.preset("load", "Film night")["refused"], [])
        self.assertEqual(self.app.state()["picture"], before)
        self.app.set("sharpness", 33)
        self.app.set("truMotionMode", "off")
        self.assertEqual(self.app.preset("load", "Film night"), {"applied": 2, "refused": []})
        self.app.undo_advice()
        self.assertEqual(self.app.state()["picture"]["sharpness"], "33")
        self.assertEqual([p["name"] for p in self.presets(self.start().app("tv1"))], ["Film night"])
        self.app.preset("delete", "Film night")
        self.assertNotIn("presets", json.loads((self.data / "config.json").read_text())["tvs"][0])

    def test_a_locked_setting_is_left_alone(self):
        self.app.preset("save", "x")
        self.app.set("sharpness", 33)
        self.app.set_lock("sharpness", True)
        self.app.preset("load", "x")
        self.assertEqual(self.app.state()["picture"]["sharpness"], "33")
        self.assertTrue(self.presets()[0]["active"])

    def test_one_set_per_signal(self):
        self.app.preset("save", "x")
        self.client.mode = "hdrFilmMaker"
        with self.refused("nothing for HDR"):
            self.app.preset("load", "x")
        self.assertEqual(self.client.mode, "hdrFilmMaker")
        self.assertEqual(self.app.preset("save", "x"), {})
        self.assertEqual(self.presets()[0]["signals"], ["sdr", "hdr"])

    def test_refusals(self):
        for name in ("", " ", "x" * 41, None, 5):
            with self.refused(name):
                self.app.preset("save", name)
        for do in ("load", "delete", "x"):
            with self.refused(do):
                self.app.preset(do, "nothing")
        for n in range(30):
            self.app.preset("save", f"p{n}")
        with self.refused("31st"):
            self.app.preset("save", "p30")
        self.client.ignored = {"color"}
        self.client.slot()["color"] = "12"
        self.assertEqual(self.app.preset("load", "p0")["refused"], ["color"])


class RemoveTest(HomeCase):
    TVS = {**HomeCase.TVS, "192.0.2.11": {"mode": "hdrGame", "app": "com.webos.app.hdmi1"}}

    def setUp(self):
        super().setUp()
        self.options, self.posts, self.fails = {"tv_ip": "192.0.2.10"}, [], False
        case = self

        class Supervisor(http.server.BaseHTTPRequestHandler):
            def out(self, body, code=200):
                self.send_response(code)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def do_GET(self): self.out({"data": {"options": case.options}}, 500 if case.fails else 200)

            def do_POST(self):
                case.posts.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.out({})

            def log_message(self, *args): pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Supervisor)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for patch in (mock.patch.object(supervisor, "URL", f"http://127.0.0.1:{server.server_port}/"),
                      mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch.object(devices, "SETTLE", 0)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_remove(self):
        self.home.state("tv1")
        self.app.set("sharpness", 3)
        self.app.apply_advice()
        self.assertTrue((self.data / "undo.json").exists() and (self.data / "seen-tv1.json").exists())
        for bad in ("tv9", None):
            with self.refused(bad):
                self.home.remove(bad)
        self.fails = True
        with self.refused("Home Assistant fails"):
            self.home.remove("tv1")
        self.assertEqual(len(config.load()["tvs"]), 2)
        self.fails = False
        self.home.remove("tv1")
        self.assertEqual(self.posts, [("/options", {"options": {"tv_ip": ""}})])
        self.assertEqual([t["id"] for t in config.load()["tvs"]], ["tv2"])
        self.assertEqual(self.home.state("tv1")["tv"], "tv2")
        self.assertEqual([f.name for f in self.data.iterdir() if "tv1" in f.name or f.name == "undo.json"], [])
        with self.refused("the last one"):
            self.home.remove("tv2")

    def test_another_address_in_the_options_stays(self):
        self.home.remove("tv2")
        self.assertEqual(self.posts, [])
