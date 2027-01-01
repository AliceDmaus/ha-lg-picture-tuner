from unittest import mock

from tuner import devices
from tuner.devices import Seen

from .home import HomeCase


class DevicesTest(HomeCase):
    def setUp(self):
        super().setUp()
        self.clock = 1000.0
        patch = mock.patch.object(devices.time, "monotonic", lambda: self.clock)
        patch.start()
        self.addCleanup(patch.stop)
        self.app._wait = lambda good, read=None: (read or self.app.tv.picture)()  # the clock stands still
        self.app.set_model("G3")

    def watch(self, mode, seconds, signal=True, hdmi=1):
        """The page is open for so long while this is on; returns the input's signals."""
        self.client.mode, self.client.current = mode, f"com.webos.app.hdmi{hdmi}"
        for i in self.client.inputs:
            i["hdmiSignalExist"] = signal if i["port"] == hdmi else False
        for _ in range(seconds // 2):
            self.clock += 2
            state = self.app.state()
        return {s["signal"]: s for s in state["devices"][hdmi - 1]["signals"]}

    def test_guessed_by_name_and_icon(self):
        rows = self.app.state()["devices"]
        self.assertEqual([(d["id"], d["kind"], d["style"]) for d in rows],
                         [("HDMI_1", "switch2", "film"), ("HDMI_2", "", None), ("HDMI_3", "pc", "film")])
        self.app.set_model("C4")
        self.assertEqual(self.app.state()["devices"][0]["style"], "game")

    def test_the_best_mode_and_all_its_values(self):
        self.client.mode = "game"
        self.assertEqual(self.app.state()["advice"]["mode"], "filmMaker")
        self.app.set_lock("truMotionMode", True)
        self.assertEqual(self.app.perfect()["refused"], [])
        state = self.app.state()
        self.assertEqual((self.client.mode, state["advice"]["mode"]), ("filmMaker", None))
        self.assertEqual({k: state["picture"][k] for k in ("backlight", "gamma", "realCinema", "truMotionMode")},
                         {"backlight": 20, "gamma": "high2", "realCinema": "off", "truMotionMode": "cinemaClear"})
        self.assertNotIn("truMotionMode", [c[0] for c in state["advice"]["changed"]])
        self.app.undo_advice()
        self.assertEqual(self.app.state()["picture"]["backlight"], 80)

    def test_games_get_hgig_and_films_do_not(self):
        self.client.mode = "hdrFilmMaker"
        self.assertEqual(self.app.state()["advice"]["values"]["hdrDynamicToneMapping"], "HGIG")
        self.app.set_device("HDMI_1", "video", None)
        self.assertEqual(self.app.state()["advice"]["values"]["hdrDynamicToneMapping"], "off")
        self.app.set_device("HDMI_1", "ps5", "game")
        self.assertEqual(self.app.state()["advice"]["mode"], "hdrGame")
        self.assertEqual(self.start().app("tv1").state()["devices"][0]["kind"], "ps5")
        for bad in (("HDMI_9", "pc", None), ("HDMI_1", "tv", None), ("HDMI_1", "pc", "x")):
            with self.refused(bad):
                self.app.set_device(*bad)

    def test_the_room(self):
        self.app.set_room("bright")
        picture = self.app.state()["picture"]
        self.assertEqual((picture["backlight"], picture["gamma"]), (47, "medium"))
        self.app.set_lock("gamma", True)
        self.app.set_room("dark")
        picture = self.app.state()["picture"]
        self.assertEqual((picture["backlight"], picture["gamma"]), (20, "medium"))

    def test_a_short_jump_is_not_remembered(self):
        self.watch("filmMaker", 12)
        self.watch("hdrFilmMaker", 12)
        self.watch("eco", 4)
        self.assertIsNone(self.watch("hdrFilmMaker", 4)["sdr"]["mode"])

    def test_without_a_signal_nothing_is_remembered(self):
        self.watch("filmMaker", 12)
        self.assertIsNone(self.watch("eco", 60, signal=False)["sdr"]["mode"])
        self.assertFalse(self.app.state()["now"]["signal"])

    def test_a_lasting_change_is_remembered(self):
        self.watch("filmMaker", 12)
        self.assertEqual(self.watch("eco", 12)["sdr"]["mode"], "filmMaker")
        self.assertEqual(self.watch("hdrFilmMaker", 4)["sdr"]["mode"], "filmMaker")
        self.assertIsNone(self.watch("filmMaker", 2)["sdr"]["mode"])  # what is on is shown at once

    def test_a_tv_that_never_tells_a_signal(self):
        for says in (None, False):
            self.watch("filmMaker", 12, signal=says)
            self.assertTrue(self.app.state()["now"]["signal"])
            self.assertTrue(self.watch("hdrFilmMaker", 12, signal=says)["sdr"]["seen"])

    def test_shown_while_the_tv_is_off(self):
        self.watch("filmMaker", 12)
        self.client.on = self.client.connected = False
        for app in (self.app, self.start().app("tv1")):
            state = app.state()
            self.assertEqual((state["online"], [d["label"] for d in state["devices"]]), (False, ["Switch2", "Sound Bar", "PC"]))
            self.assertTrue(state["devices"][0]["signals"][0]["seen"])
            self.assertFalse(any(d["current"] for d in state["devices"]))

    def test_rename_an_input(self):
        self.assertEqual(self.app.set_input("HDMI_2", "pc", " Laptop "), {"refused": []})
        self.assertEqual(self.app.tv.inputs()[1], {"id": "HDMI_2", "label": "Laptop", "icon": "pc", "signal": None})
        for bad in (("HDMI_9", "pc", "x"), ("HDMI_1", "x", "x"), ("HDMI_1", "pc", " ")):
            with self.refused(bad):
                self.app.set_input(*bad)

    def test_rename_an_input_with_an_icon_or_name_of_its_own(self):
        self.client.inputs[1].update(icon="http://tv/soundbar.png", label="")
        self.assertEqual(self.app.set_input("HDMI_2", "soundbar", "Bar"), {"refused": []})
        self.client.inputs[1].update(label="")
        self.assertEqual(self.app.set_input("HDMI_2", "pc", ""), {"refused": []})
        with self.refused("the icon of another input"):
            self.app.set_input("HDMI_1", "soundbar", "x")


class SeenTest(HomeCase):
    def test_times(self):
        clock, path = [100.0], self.data / "seen.json"
        with mock.patch.object(devices.time, "monotonic", lambda: clock[0]):
            seen = Seen(path)

            def run(mode, secs, key="hdmi1", **more):
                for _ in range(secs // 2):
                    clock[0] += 2
                    seen.note(key, {"pictureMode": mode, **more})

            def mode(key="hdmi1"):
                return (seen.get(key, "sdr") or {}).get("pictureMode")
            run("filmMaker", 6)
            self.assertIsNone(mode())
            run("filmMaker", 6)
            self.assertEqual(mode(), "filmMaker")
            run("filmMaker", 2, gamma="high2")
            self.assertEqual(seen.get("hdmi1", "sdr")["gamma"], "high2")
            run("eco", 2)
            clock[0] += 600  # the page was closed in between
            run("eco", 2)
            self.assertEqual(mode(), "filmMaker")
            run("eco", 6, key="hdmi3")
            run("eco", 6)
            self.assertEqual((mode("hdmi3"), mode()), (None, "filmMaker"))
        self.assertEqual(Seen(path).get("hdmi1", "sdr")["pictureMode"], "filmMaker")
        path.write_text("{broken")
        self.assertIsNone(Seen(path).get("hdmi1", "sdr"))
