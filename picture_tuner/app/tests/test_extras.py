from tuner import extras

from .home import HomeCase


class ExtrasTest(HomeCase):
    def setUp(self):
        super().setUp()
        self.app.set_model("G3")
        self.client.mode, self.log, write = "hdrFilmMaker", [], self.client.set_settings

        async def record(category, settings, current_app=None):
            self.log.append((category, dict(settings)))
            return await write(category, settings, current_app)
        self.client.set_settings = record

    def extras(self, app=None):
        return (app or self.app).state()["extras"]

    def test_what_each_year_has(self):
        has = {}
        for key, profile in self.app.profiles.items():
            self.app.set_model(key)
            e = self.extras()
            has.setdefault(profile["year"], set()).add((len(e["game"]), len(e["ai"])))
        self.assertEqual(has, {2019: {(1, 2)}, 2020: {(1, 3)}, 2021: {(5, 3)}, **{y: {(7, 3)} for y in range(2022, 2027)}})
        self.app.set_model("none")
        self.assertEqual((len(self.extras()["game"]), self.extras()["sure"]), (7, False))
        for model, values in (("CX", {"blackStabilizer": 5}), ("C1", {"gameGenre": "Sports"})):
            self.app.set_model(model)
            with self.refused(model):
                self.app.set_extras(values)

    def test_send_the_guide(self):
        before = self.app.state()["picture"]
        guide = {g["key"]: g["advice"] for g in self.extras()["game"]}
        self.assertEqual(guide["gameAdjustContrast"], 100)
        self.app.set_extras(dict(reversed(list(guide.items()))))
        self.assertEqual([next(iter(s)) for _, s in self.log], list(extras.GAME))  # the genre first
        self.assertEqual((self.extras()["sent"], self.app.state()["picture"]), (guide, before))
        self.assertEqual(self.start().app("tv1").sent, guide)
        self.app.set_extras({"gameGenre": "RPG"})
        self.assertEqual(self.extras()["sent"], {"inputOptimization": "on", "lowLevelAdjustment": 0, "gameGenre": "RPG"})
        self.client.mode = "filmMaker"
        self.assertEqual([g["advice"] for g in self.extras()["game"] if g["key"] == "gameAdjustContrast"], [85])

    def test_categories(self):
        self.app.set_extras({"ai_Genre": "off", "logoLuminanceAdjust": "strong"})
        self.assertEqual(self.log, [("aiPicture", {"ai_Genre": "off"}), ("picture", {"logoLuminanceAdjust": "strong"})])

    def test_refusals(self):
        for values in ({}, None, [], {"x": 1}, {"blackStabilizer": 21}, {"blackStabilizer": "5"}, {"blackStabilizer": True},
                       {"gameGenre": "x"}, {"gameGenre": ["FPS"]}, {"lowLevelAdjustment": -31}, {"pictureMode": "eco"}):
            with self.refused(values):
                self.app.set_extras(values)
        self.assertEqual(self.log, [])

    def test_pass_through(self):
        self.assertEqual(self.app.set_pass444("HDMI_3", True), {"refused": []})
        self.assertTrue(self.app.state()["pass444"]["HDMI_3"])
        self.client.ignored = {"444BypassHDMI1"}
        self.assertEqual(self.app.set_pass444("HDMI_1", True), {"refused": ["HDMI_1"]})
        for bad in (("HDMI_9", True), ("HDMI_1", 1)):
            with self.refused(bad):
                self.app.set_pass444(*bad)
        self.client.refused = {"444BypassHDMI1"}  # a TV without it
        state = self.start().app("tv1").state()
        self.assertEqual((state["online"], state["pass444"], bool(state["picture"])), (True, {}, True))
