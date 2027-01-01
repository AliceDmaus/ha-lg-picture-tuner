"""The page in a real browser, with two pretend TVs: python -m unittest tests.browser
Needs playwright and its Chromium; CHROMIUM names another one. SHOTS is a folder for pictures of every page."""
import asyncio
import os
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from tuner import __main__ as main
from tuner import app, devices, server

SHOTS = os.environ.get("SHOTS")


class PageCase(unittest.TestCase):
    SIZE, LANG = {"width": 390, "height": 800}, "de-DE"

    @classmethod
    def setUpClass(cls):
        cls.play = sync_playwright().start()
        cls.addClassCleanup(cls.play.stop)
        cls.browser = cls.play.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        app.EXTRA_PAUSE, devices.SETTLE = 0, 0
        self.home = main.demo()
        self.home._forget = lambda tv, ip: None
        for a in self.home.apps.values():
            a.settle = 0.3
        self.home.app("tv1").set_model("G3")
        self.client = self.home.app("tv1").tv.fake
        web = server.serve(self.home, 0, address="127.0.0.1")
        threading.Thread(target=web.serve_forever, daemon=True).start()
        self.addCleanup(web.server_close)
        self.addCleanup(web.shutdown)
        self.base = f"http://127.0.0.1:{web.server_port}/"
        self.open()

    def open(self, hash="", **how):
        context = self.browser.new_context(**{"locale": self.LANG, "viewport": self.SIZE, "device_scale_factor": 2, **how})
        self.addCleanup(context.close)
        self.page, self.errors = context.new_page(), []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.addCleanup(lambda: self.assertEqual(self.errors, []))
        self.page.goto(self.base + hash)
        self.page.wait_for_selector(".hero .source b, .top select, .top small")

    def tab(self, name):
        self.page.locator("nav button", has_text=name).click()

    def card(self, title):
        return self.page.locator(".card", has=self.page.locator("h2", has_text=title))

    def says(self, text):
        self.page.locator("#toast button", has_text=text).wait_for(timeout=8000)

    def shows(self, text, inside="#view"):
        self.page.locator(inside).get_by_text(text).first.wait_for(timeout=8000)

    def shot(self, name):
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "scrolls sideways: " + name)
        if SHOTS:
            self.page.screenshot(path=Path(SHOTS) / f"{name}.png", full_page=True)


class PhoneTest(PageCase):
    def test_apply_and_undo(self):
        self.shows("Werte weichen ab")
        self.assertEqual(self.page.locator("nav .dot").count(), 1)
        self.shot("now")
        before = dict(self.client.slot())
        self.page.get_by_role("button", name="Alles übernehmen").click()
        self.says("Empfohlene Werte übernommen")
        self.shows("Alles perfekt")
        self.assertEqual(self.client.slot()["gamma"], "high2")
        self.assertEqual(self.page.locator("nav .dot").count(), 0)
        self.shot("now-perfect")
        self.page.get_by_role("button", name="Rückgängig machen").click()
        self.says("Wieder wie vorher")
        self.assertEqual({k: str(v) for k, v in self.client.slot().items()}, {k: str(v) for k, v in before.items()})

    def test_another_mode_is_advised(self):
        self.client.mode = "eco"
        self.shows("Anderer Bildmodus empfohlen")
        self.shot("now-mode")
        self.page.get_by_role("button", name="Zu FILMMAKER MODE wechseln").click()
        self.shows("Alles perfekt")
        self.assertEqual(self.client.mode, "filmMaker")

    def test_refused_by_the_tv(self):
        self.client.ignored = {"sharpness"}
        self.page.get_by_role("button", name="Alles übernehmen").click()
        self.says("Vom Fernseher nicht angenommen: Schärfe anpassen")
        self.shows("1 Wert weicht ab")

    def test_no_signal_and_off(self):
        for i in self.client.inputs:
            i["hdmiSignalExist"] = i["port"] == 3
        self.page.wait_for_timeout(2500)
        for i in self.client.inputs:
            i["hdmiSignalExist"] = False
        self.shows("Kein Signal")
        self.assertEqual(self.page.locator("nav .dot").count(), 0)
        self.client.on = self.client.connected = False
        self.shows("Der TV ist aus")
        self.shot("off")
        self.tab("Geräte")
        self.page.locator(".device", has_text="PC").click()
        self.shows("NVIDIA App")
        self.shot("off-device")
        self.tab("Bild")
        self.shows("während der Fernseher läuft")
        self.tab("TV")
        self.shows("Schalte den TV ein")

    def test_room_pins_and_locks(self):
        self.page.get_by_role("button", name="Hell, 47").click()
        self.says("Raum: Hell")
        self.assertEqual((self.client.slot()["backlight"], self.client.slot()["gamma"]), (47, "medium"))
        self.tab("Bild")
        self.shot("picture")
        self.page.get_by_role("button", name="Kontrast anpassen").click()
        self.page.get_by_role("button", name="Bei „Jetzt“ anheften").click()
        self.page.get_by_role("button", name="Nie anpassen").click()
        self.says("Wird nie angepasst: Kontrast anpassen")
        self.shot("picture-open")
        self.assertEqual(self.home.app("tv1").locked, ["contrast"])
        self.tab("Jetzt")
        self.shows("Kontrast anpassen", ".card:has(h2:text('Angeheftet'))")

    def test_change_settings(self):
        self.tab("Bild")
        slider = self.page.get_by_role("slider", name="Schwarzwert")
        slider.focus()
        self.page.keyboard.press("ArrowRight")
        self.says("Schwarzwert = 51")
        self.assertEqual(str(self.client.slot()["brightness"]), "51")
        self.assertEqual(self.page.evaluate("document.activeElement.getAttribute('aria-label')"), "Schwarzwert")  # the focus stays
        self.page.get_by_role("button", name="Klarheit").click()
        self.page.get_by_role("switch", name="Echtes Kino").click()
        self.says("Echtes Kino = Aus")
        self.page.get_by_label("TruMotion").and_(self.page.locator("select")).select_option("off")
        self.says("TruMotion = Aus")
        self.page.locator("select[aria-label=Bildmodus]").select_option("game")
        self.says("Bildmodus = Spiele-Optimierer")
        self.client.slot()["truMotionMode"] = "smooth"  # with the remote
        self.shows("Glatte Bewegung", ".set:has([aria-label=TruMotion]) b")

    def test_not_drawn_under_the_fingers(self):
        self.tab("Bild")
        box = self.page.get_by_role("slider", name="Schwarzwert").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.page.mouse.move(x, y)
        self.page.mouse.down()
        self.client.slot()["contrast"] = 12  # meanwhile on the TV
        self.page.wait_for_timeout(2600)
        self.page.mouse.move(x + 60, y, steps=4)
        self.page.mouse.up()
        self.says("Schwarzwert = ")
        self.assertGreater(int(self.client.slot()["brightness"]), 60)
        self.shows("12", ".set:has([aria-label='Kontrast anpassen']) b")

    def test_profiles(self):
        self.page.get_by_text("Erstes Profil speichern").click()
        name, card = self.page.get_by_label("Name des neuen Profils"), self.card("Meine Profile")
        name.fill("Filmabend")
        self.page.wait_for_timeout(2500)
        self.assertEqual(name.input_value(), "Filmabend")
        card.get_by_role("button", name="Speichern").click()
        self.says("Profil gespeichert: Filmabend")
        load = card.get_by_role("button", name="Laden: Filmabend")
        self.page.wait_for_function("document.querySelector('.profiles [aria-pressed=true]')")
        self.shot("now-profiles")
        self.assertEqual(name.input_value(), "")
        name.fill("Filmabend")
        name.press("Enter")
        card.get_by_role("button", name="Überschreiben?").click()
        self.says("Profil gespeichert: Filmabend")
        self.client.mode = "eco"
        self.shows("Anderer Bildmodus empfohlen")
        load.click()
        self.says("Profil geladen: Filmabend")
        self.assertEqual(self.client.mode, "filmMaker")
        card.get_by_role("button", name="Löschen").click()
        card.get_by_role("button", name="Wirklich?").click()
        self.says("Profil gelöscht: Filmabend")
        self.assertEqual(card.get_by_role("button", name="Löschen").count(), 0)

    def test_overwriting_is_asked_for_each_name(self):
        self.page.get_by_text("Erstes Profil speichern").click()
        name, card = self.page.get_by_label("Name des neuen Profils"), self.card("Meine Profile")
        save = card.get_by_role("button", name="Speichern")
        for one in ("Film", "Filmabend"):
            name.fill(one)
            save.click()
            self.says("Profil gespeichert: " + one)
            self.page.wait_for_function("!document.querySelector('.working')")
        presets = self.home.app("tv1").presets
        before = repr(presets.overview(self.client.slot() | {"pictureMode": self.client.mode}, []))
        self.client.slot()["contrast"] = 33
        name.fill("Film")
        save.click()
        ask = card.get_by_role("button", name="Überschreiben?")
        self.assertEqual(ask.count(), 1)
        name.press("End")
        self.page.keyboard.type("abend")
        self.assertEqual((name.input_value(), ask.count()), ("Filmabend", 0))
        save.click()
        self.assertEqual(ask.count(), 1)
        self.client.slot()["contrast"] = "85"
        self.assertEqual(repr(presets.overview(self.client.slot() | {"pictureMode": self.client.mode}, [])), before)

    def test_fast_steps_on_a_slider(self):
        sent, real = [], self.client.set_settings

        async def slow(category, settings, current_app=None):
            sent.extend(settings.values())
            await asyncio.sleep(0.25)
            await real(category, settings, current_app)
        self.client.set_settings = slow
        self.tab("Bild")
        slider = self.page.get_by_role("slider", name="Schwarzwert")
        slider.focus()
        for n in range(1, 13):
            self.page.keyboard.press("ArrowRight")
            self.page.wait_for_timeout(60)
            self.assertEqual(slider.input_value(), str(50 + n))  # never jumps back
        self.says("Schwarzwert = 62")
        self.page.wait_for_function("!document.querySelector('.working')")
        self.assertEqual((slider.input_value(), str(self.client.slot()["brightness"])), ("62", "62"))
        self.assertEqual(sent, sorted(sent))
        self.assertLess(len(sent), 12)

    def test_goes_on_after_a_right_click(self):
        self.tab("Bild")
        self.page.get_by_role("slider", name="Schwarzwert").click(button="right")
        self.page.evaluate("dispatchEvent(new PointerEvent('pointerdown', {isPrimary: true, button: 0}))")
        self.client.slot()["contrast"] = 12
        self.shows("12", ".set:has([aria-label='Kontrast anpassen']) b")

    def test_from_a_tv_that_is_off_to_one_that_is_on(self):
        pick = self.page.locator(".top select")
        self.client.on = self.client.connected = False
        self.shows("Der TV ist aus")
        pick.select_option("tv2")
        self.shows("Game Console")
        other = self.home.app("tv2").tv.fake
        other.mode = "eco"
        self.page.locator(".source").get_by_text("Autom. Energiesparen").first.wait_for(timeout=5000)

    def test_devices(self):
        self.tab("Geräte")
        self.shot("devices")
        self.page.locator(".device", has_text="PC").click()
        self.shows("1500 Nits")
        self.shows("Output Dynamic Range: Full")
        self.page.get_by_role("button", name="AMD").click()
        self.shows("Full RGB")
        self.page.get_by_role("switch", name="4:4:4-Durchleitung").click()
        self.says("4:4:4-Durchleitung = Ein")
        self.assertEqual(self.client.other["444BypassHDMI3"], "on")
        game = self.card("Spiele-Menü")
        self.assertIn("Zuletzt gesendet: –", game.inner_text())
        game.get_by_role("button", name="Empfohlene Werte senden").click()
        self.says("Gesendet: Spielgenre Standard")
        self.assertNotIn("Zuletzt gesendet: –", game.inner_text())
        self.assertIn("Empfohlen: 85", game.inner_text())  # SDR
        slider = game.get_by_role("slider", name="Schwarz-Stabilisator")
        slider.focus()
        self.page.keyboard.press("ArrowRight")
        self.says("Gesendet: Schwarz-Stabilisator 11")
        game.locator("select[aria-label=Spielgenre]").select_option("RPG")
        self.says("Gesendet: Spielgenre RPG")
        self.assertIn("Zuletzt gesendet: –", game.inner_text())
        self.shot("device")
        self.page.locator("select[aria-label='Bild für Spiele']").select_option("game")
        self.says("Gerät gespeichert")
        self.shows("anderer Bildmodus")
        self.page.go_back()
        self.assertEqual(self.page.locator(".device").count(), 3)
        self.page.locator(".device", has_text="Switch 2").click()
        self.shows("142 Klicks ab Minimum")
        self.shows("Starte dieses Gerät")
        self.page.get_by_role("button", name="Zurück").click()
        self.assertEqual(self.page.locator(".device").count(), 3)
        self.page.locator(".device", has_text="Sound Bar").click()
        self.shows("Wähle, was hier angeschlossen ist")
        self.page.locator("select[aria-label=Gerät]").select_option("ps5")
        self.says("Gerät gespeichert")
        self.shows("18 Klicks ab Minimum")

    def test_tv_page(self):
        self.tab("TV")
        self.shot("tv")
        care = self.card("AI und Logo")
        care.get_by_role("button", name="Ausschalten").click()
        self.says("Gesendet: AI-Bild Pro Aus")
        care.locator("select").select_option("light")
        self.says("Gesendet: Helligkeit des Logos Niedrig")
        name = self.page.get_by_label("Name von HDMI 2")
        name.fill("Anlage <b>")
        name.press("Enter")
        self.says("Fertig: HDMI 2")
        self.assertEqual(self.client.inputs[1]["label"], "Anlage <b>")
        self.page.get_by_label("Symbol von HDMI 2").select_option("hometheater")
        self.says("Fertig: HDMI 2")
        self.tab("Geräte")
        self.shows("Anlage <b>")
        self.tab("TV")
        self.page.locator("select[aria-label=Modell]").select_option("CX")
        self.says("Modell gespeichert")
        self.tab("Geräte")
        self.page.locator(".device", has_text="PC").click()
        self.tab("TV")
        self.page.locator("select[aria-label=Modell]").select_option("C5")
        self.says("Modell gespeichert")
        self.tab("Geräte")
        self.page.locator(".device", has_text="PC").click()
        self.shows("800 Nits (42–48″)")  # a bigger C5 has another peak, and this TV does not tell its size
        self.tab("TV")
        self.page.locator("select[aria-label=Modell]").select_option("CX")
        self.says("Modell gespeichert")
        self.tab("Geräte")
        self.page.locator(".device", has_text="PC").click()
        self.assertEqual(self.card("Spiele-Menü").locator(".set").count(), 1)  # a TV of 2020 has the dark areas only
        self.tab("TV")
        self.page.get_by_role("button", name="English").click()
        self.shows("HDMI inputs")
        self.page.reload()
        self.shows("HDMI inputs")

    def test_several_tvs(self):
        pick = self.page.locator(".top select")
        pick.select_option("tv2")
        self.shows("Game Console")
        self.page.reload()
        self.shows("Game Console")
        self.tab("TV")
        self.page.get_by_role("button", name="Entfernen").click()
        self.page.get_by_role("button", name="Wirklich?").click()
        self.says("Fernseher entfernt")
        self.assertEqual(pick.count(), 0)
        self.shows("Living room")
        self.page.get_by_role("button", name="Entfernen").click()
        self.page.get_by_role("button", name="Wirklich?").click()
        self.says("Fernseher entfernt")
        self.shows("Fernseher verbinden")  # the last one is gone

    def test_what_is_open_elsewhere(self):
        self.assertEqual(self.card("Bei anderen Geräten offen").count(), 0)
        self.client.mode, self.client.current = "eco", "com.webos.app.hdmi1"
        self.shows("Switch 2", ".source")
        self.page.wait_for_timeout(2500)
        self.client.current = "com.webos.app.hdmi3"
        self.shot("now-others")
        self.card("Bei anderen Geräten offen").get_by_role("button", name="Switch 2").click()
        self.shows("Was abweicht")
        self.page.go_back()
        self.shows("Bei anderen Geräten offen")

    def test_frame_rate_on_the_tv(self):
        self.tab("Geräte")
        self.page.locator(".device", has_text="läuft gerade").click()
        self.page.get_by_role("button", name="Am TV zeigen").click()
        self.says("Schau auf den TV")
        self.page.get_by_role("button", name="Am TV ausblenden").click()
        self.says("Einblendung geschlossen")

    def test_the_first_tv(self):
        for tv in list(self.home.apps):
            self.home.remove(tv)
        self.shows("Fernseher verbinden")
        self.assertFalse(self.page.locator("nav").is_visible())
        self.shot("welcome")
        self.page.get_by_role("button", name="TV suchen").click()
        self.shows("192.0.2.30")
        self.shot("welcome-found")
        self.page.locator(".found").get_by_role("button", name="Verbinden").click()
        self.shows("Schau auf den TV")
        self.shot("welcome-waiting")
        self.says("Fernseher verbunden")
        self.shows("Werte weichen ab")
        self.assertTrue(self.page.locator("nav").is_visible())
        self.assertEqual([t["ip"] for t in self.home.tvs()], ["192.0.2.30"])

    def test_one_more_tv_by_its_address(self):
        self.tab("TV")
        self.page.get_by_text("TV suchen oder hinzufügen").click()
        card = self.page.locator(".card", has_text="TV suchen oder hinzufügen")
        address = card.get_by_label("IP-Adresse des neuen Fernsehers")
        for wrong, text in (("fernseher", "Das ist keine IP-Adresse"), ("192.0.2.2", "Ein anderer Fernseher")):
            address.fill(wrong)
            address.press("Enter")
            self.says(text)
        address.fill("192.0.2.99")
        card.get_by_role("button", name="Verbinden").click()
        self.shows("Unter dieser Adresse antwortet kein Fernseher")
        self.shot("tv-failed")
        address.fill("192.0.2.40")
        address.press("Enter")
        self.shows("Schau auf den TV")
        self.page.reload()  # the page finds its way back
        self.says("Fernseher verbunden")
        self.assertEqual(self.page.locator(".top option").count(), 3)

    def test_a_new_address(self):
        self.tab("TV")
        about = self.card("Dieser Fernseher")
        about.get_by_label("IP-Adresse").fill("192.0.2.41")
        about.get_by_role("button", name="Ändern").click()
        self.shows("Schau auf den TV")
        self.says("Fernseher verbunden")
        self.assertEqual([t["ip"] for t in self.home.tvs()], ["192.0.2.41", "192.0.2.2"])
        self.client.on = self.client.connected = False
        self.page.get_by_text("TV suchen oder hinzufügen").click()
        self.page.get_by_role("button", name="TV suchen", exact=True).click()
        self.page.get_by_role("button", name="Das ist Living room").wait_for(timeout=8000)
        self.shot("tv-moved")
        self.client.on = True
        self.page.get_by_role("button", name="Das ist Living room").click()
        self.shows("Schau auf den TV")
        self.says("Fernseher verbunden")
        self.assertEqual(self.home.tvs()[0]["ip"], "192.0.2.30")

    def test_a_tv_that_forgot_the_app(self):
        self.client.paired = self.client.connected = False
        self.shows("Der TV erlaubt die Verbindung nicht mehr")
        self.shot("unpaired")
        self.page.get_by_role("button", name="Neu verbinden").click()
        self.shows("Schau auf den TV")
        self.client.paired = True
        self.says("Fernseher verbunden")
        self.shows("Werte weichen ab")

    def test_a_tv_without_a_known_model(self):
        self.home.app("tv1").model = None
        self.shows("Welchen Fernseher hast du?")
        self.page.locator(".hero select").select_option("G4")
        self.says("Modell gespeichert")
        self.shows("Werte weichen ab")
        self.home.app("tv1").set_model("none")
        self.shows("Keine Empfehlung")

    def test_the_server_goes_away(self):
        self.page.route("**/api/state*", lambda r: r.abort())
        self.says("Fehler: ")
        self.shows("Werte weichen ab")
        self.page.unroute("**/api/state*")
        self.page.locator("#toast button").wait_for(state="detached", timeout=8000)

    def test_dark(self):
        self.open(color_scheme="dark")
        for name, hash in (("Jetzt", "now"), ("Bild", "picture"), ("Geräte", "devices"), ("TV", "tv")):
            self.tab(name)
            self.shot("dark-" + hash)

    def test_small_phone(self):
        self.open(viewport={"width": 320, "height": 600})
        for name in ("Jetzt", "Bild", "Geräte", "TV"):
            self.tab(name)
            self.shot("small-" + name)


class WideTest(PageCase):
    SIZE, LANG = {"width": 1280, "height": 800}, "en-US"

    def test_every_page(self):
        self.shows("values differ")
        for name in ("Now", "Picture", "Devices", "TV"):
            self.tab(name)
            self.shot("wide-" + name)
        self.tab("Devices")
        self.page.locator(".device", has_text="PC").click()
        self.shows("1500 nits")
        self.shot("wide-PC")


del PageCase  # only its children are tests
