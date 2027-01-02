import asyncio
import http.server
import json
import os
import socket
import signal
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from tests.home import HomeCase
from tuner import __main__ as main
from tuner import config, pairing, supervisor
from tuner.fake_tv import FakeClient, PyLGTVCmdError, TryAgainLater
from tuner.pairing import PairError
from tuner.tv import real_client, unsigned_mark


class PyLGTVPairException(Exception):
    pass


class PairTest(unittest.TestCase):
    """The library's own client and key file, with a pretend TV at the other end."""

    def setUp(self):
        from pathlib import Path
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.keys = Path(folder.name) / "keys.sqlite"
        self.sent, self.knows = [], set()  # [(key, signed or not)] that reached the TV, and the keys it accepts
        self.takes_signature, self.accepts, self.busy = True, True, 0
        patch = mock.patch.object(pairing, "BUSY_PAUSE", 0)
        patch.start()
        self.addCleanup(patch.stop)

    async def client(self, ip, key_file):
        client, state = await real_client(ip, key_file), {"on": False}

        async def connect():
            signed = "signed" in client.manifest
            self.sent.append((client.client_key, signed))
            if self.busy:
                self.busy -= 1
                raise TryAgainLater("received 1008 (policy violation) Try Again Later (EWS)")
            if client.client_key is None:
                if signed and not self.takes_signature or self.accepts is False:
                    raise PyLGTVPairException("Unable to pair")
                if self.accepts is None:
                    await asyncio.sleep(60)
                client.client_key = "new"
                self.knows.add("new")
                await client.storage.set_key(ip, "new")
            state["on"] = True

        async def power():
            if client.client_key not in self.knows:
                raise PyLGTVCmdError("401 insufficient permissions (not registered)")
            return {"state": "Active"}

        async def disconnect():
            state["on"] = False

        async def software():
            return {"product_name": "DEMO"}

        async def system():
            return {}
        client.connect, client.disconnect, client.is_connected = connect, disconnect, lambda: state["on"]
        client.get_power_state, client.get_software_info, client.get_system_info = power, software, system
        return client

    def pair(self, ip="192.0.2.7", old=None, answers=True):
        async def reach(ip):
            return answers
        return asyncio.run(pairing.pair(ip, self.keys, old, self.client, reach))

    def key(self, ip):
        async def read():
            storage = (await real_client(ip, self.keys)).storage
            return await storage.get_key(ip), bool(await storage.get_key(unsigned_mark(ip)))
        return asyncio.run(read())

    def fails(self, code, **how):
        with self.assertRaises(PairError) as e:
            self.pair(**how)
        self.assertEqual(e.exception.code, code)

    def test_first_time(self):
        self.assertEqual(self.pair()["model"], "DEMO")
        self.assertEqual((self.sent, self.key("192.0.2.7")), ([(None, True)], ("new", False)))
        self.assertEqual(self.keys.stat().st_mode & 0o777, 0o600)

    def test_without_the_signature_and_busy_in_between(self):
        self.takes_signature, self.busy = False, 1
        self.pair()
        self.assertEqual(self.sent, [(None, True), (None, True), (None, False)])
        self.assertEqual(self.key("192.0.2.7"), ("new", True))

    def test_what_can_go_wrong(self):
        self.fails("silent", answers=False)
        self.accepts = False
        self.fails("refused")
        self.accepts = None
        with mock.patch.object(pairing, "PAIR_SECONDS", 0.05):
            self.fails("timeout")
        self.busy = 99
        self.fails("busy")
        self.assertEqual(self.key("192.0.2.7"), (None, False))

    def test_a_tv_with_a_new_address_need_not_ask(self):
        self.takes_signature = False
        self.pair()
        self.sent.clear()
        self.pair("192.0.2.8", "192.0.2.7")
        self.assertEqual(self.sent, [("new", False)])
        self.assertEqual(self.key("192.0.2.8"), ("new", True))

    def test_a_tv_that_forgot_the_key_is_asked(self):
        self.pair()
        self.knows.clear()
        self.sent.clear()
        self.pair(old="192.0.2.7")
        self.assertEqual(self.sent, [("new", True), (None, True)])

    def test_another_tv_at_the_new_address_is_asked(self):
        self.pair()
        self.knows.clear()
        self.sent.clear()
        self.pair("192.0.2.8", "192.0.2.7")
        self.assertEqual(self.sent, [("new", True), (None, True)])


class ConnectTest(HomeCase):
    """Adding a TV and changing an address, as the page asks for it."""
    TVS = {**HomeCase.TVS, "192.0.2.11": {"mode": "hdrGame", "app": "com.webos.app.hdmi1"}}

    def setUp(self):
        super().setUp()
        self.paired, self.error = [], None

        def pair(ip, old):
            self.paired.append((ip, old))
            self.during = self.home.state("tv1")
            if self.error:
                raise self.error
        self.home._links.pair = pair

    def go(self, *args, **how):
        self.assertEqual(self.home.pair(*args, **how)["pairing"]["status"], "waiting")
        end = time.monotonic() + 5
        while self.home.pairing["status"] == "waiting" and time.monotonic() < end:
            time.sleep(0.01)
        return self.home.pairing

    def test_one_more(self):
        self.clients["192.0.2.12"] = FakeClient()
        done = self.go("tv1", " 192.0.2.12 ", new=True)
        self.assertEqual((done["status"], done["tv"], self.paired), ("done", "tv3", [("192.0.2.12", None)]))
        self.assertTrue(self.during["online"])  # the others go on
        self.assertTrue(self.home.state("tv3")["online"])
        self.assertEqual([t["ip"] for t in self.start().tvs()], ["192.0.2.10", "192.0.2.11", "192.0.2.12"])

    def test_a_new_address_keeps_everything(self):
        self.app.preset("save", "Film")
        self.app.set_lock("contrast", True)
        done = self.go("tv1", "192.0.2.13")
        self.assertEqual((done["status"], self.paired), ("done", [("192.0.2.13", "192.0.2.10")]))
        self.assertFalse(self.during["online"])  # left alone meanwhile
        self.clients["192.0.2.13"] = self.client
        for home in (self.home, self.start()):
            state = home.state("tv1")
            self.assertEqual((state["tvs"][0]["ip"], state["online"], state["locked"], state["presets"][0]["name"]),
                             ("192.0.2.13", True, ["contrast"], "Film"))

    def test_a_failure_changes_nothing(self):
        self.error = PairError("timeout", "nobody accepted")
        with self.assertLogs("tuner"):
            failed = self.go("tv1", "192.0.2.13")
            self.assertEqual((failed["status"], failed["error"], failed["n"]), ("failed", "timeout", 1))
            self.assertEqual(self.go("tv1", "192.0.2.14", new=True)["n"], 2)
        self.assertEqual([t["ip"] for t in config.load()["tvs"]], ["192.0.2.10", "192.0.2.11"])
        self.assertTrue(self.home.state("tv1")["online"])

    def test_again_at_the_same_address(self):
        self.client.paired = False
        state = self.home.state("tv1")
        self.assertEqual((state["online"], state["unpaired"], len(state["tvs"])), (False, True, 2))
        self.assertEqual(self.go("tv2", "192.0.2.10", new=True)["tv"], "tv1")  # it is in the list already
        self.assertEqual(self.paired, [("192.0.2.10", "192.0.2.10")])

    def test_bad_requests(self):
        for bad in ("tv", "", None, 5, "192.0.2.300", "192.0.2.11"):
            with self.refused(bad):
                self.home.pair("tv1", bad)
        self.home.pairing = {"n": 1, "status": "waiting", "tv": "tv1", "ip": "192.0.2.10"}
        with self.refused("two at once"):
            self.home.pair("tv2", "192.0.2.15")
        with self.refused("the one being connected"):
            self.home.remove("tv1")

    def test_the_first_tv(self):
        for tv in ("tv1", "tv2"):
            self.home.remove(tv)
        home = self.home = self.start()
        self.assertEqual((home.state(None)["tvs"], len(home.schema()["models"]) > 30), ([], True))
        with self.refused("nothing to change"):
            home.app(None)
        home._links.pair = lambda ip, old: None
        self.assertEqual(self.go(None, "192.0.2.10", new=True)["tv"], "tv1")
        self.assertTrue(home.state(None)["online"])

    def test_find(self):
        self.home._links.find = lambda known: [*known, "192.0.2.20"]
        self.assertEqual(self.home.find()["found"][1:], [{"ip": "192.0.2.11", "tv": "tv2"}, {"ip": "192.0.2.20", "tv": None}])


class FindTest(unittest.TestCase):
    def test_scan_keeps_only_lg_tvs(self):
        asked = []

        async def answers(ip):
            asked.append(ip)
            return ip in ("192.0.2.7", "192.0.2.9")

        async def lg(ip):
            return ip == "192.0.2.9"
        self.assertEqual(asyncio.run(pairing.scan(["192.0.2.50", "192.0.2.51"], answers, lg)), ["192.0.2.9"])
        self.assertEqual(len(asked), 252)
        self.assertNotIn("192.0.2.50", asked)
        self.assertEqual(asyncio.run(pairing.scan([], answers, lg)), [])

    def test_another_program_on_the_port_is_not_a_tv(self):
        async def run():
            server = await asyncio.start_server(lambda r, w: w.close(), "127.0.0.1", 0)
            async with server:
                return await pairing.is_lg("127.0.0.1", server.sockets[0].getsockname()[1])
        self.assertFalse(asyncio.run(run()))

    def test_a_known_tv_in_another_network_is_found_too(self):
        async def scan(own):
            return [own[0][:-1] + "7"]

        async def port_open(ip):
            return ip == "198.51.100.5"
        with mock.patch.object(supervisor, "addresses", lambda: ["192.0.2.1"]), mock.patch.object(pairing, "scan", scan), \
                mock.patch.object(pairing, "port_open", port_open):
            self.assertEqual(main.Links({}).find(["192.0.2.7", "198.51.100.5", "198.51.100.6"]), ["192.0.2.7", "198.51.100.5"])


class SupervisorTest(unittest.TestCase):
    INTERFACES = [{"ipv4": {"address": ["192.168.1.5/24", "169.254.1.1/16"]}}, {"ipv4": None}, {"ipv4": {"address": ["8.8.8.8/24"]}}]

    def setUp(self):
        self.status, self.answer, self.asked = 200, {"data": {"interfaces": self.INTERFACES}}, []
        self.posted = []
        test = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                test.asked.append((self.path, self.headers["Host"], self.headers["Authorization"]))
                self.reply()

            def do_POST(self):
                test.posted.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.reply()

            def reply(self):
                body = json.dumps(test.answer).encode()
                self.send_response(test.status)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass
        self.handler = Handler

    def serve(self, kind, address):
        server = kind(address, self.handler)
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def env(self, **names):
        patch = mock.patch.dict(os.environ, names)
        patch.start()
        self.addCleanup(patch.stop)
        for name in {"SUPERVISOR_SOCKET", "SUPERVISOR_TOKEN"} - set(names):
            os.environ.pop(name, None)

    def unix(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = folder.name + "/supervisor.sock"

        class Server(socketserver.ThreadingUnixStreamServer):
            def get_request(self):
                return super().get_request()[0], ("socket", 0)
        self.serve(Server, path)
        return path

    def test_through_the_socket_without_a_token(self):
        self.env(SUPERVISOR_SOCKET=self.unix())
        self.assertEqual(supervisor.addresses(), ["192.168.1.5"])
        self.assertEqual(self.asked, [("/network/info", "localhost", None)])

    def test_the_socket_comes_before_the_token(self):
        self.env(SUPERVISOR_SOCKET=self.unix(), SUPERVISOR_TOKEN="t")
        with mock.patch("socket.create_connection", side_effect=AssertionError("asked over TCP")):
            self.assertEqual(supervisor.addresses(), ["192.168.1.5"])

    def test_an_older_supervisor_is_asked_with_the_token(self):
        port = self.serve(http.server.ThreadingHTTPServer, ("127.0.0.1", 0)).server_port
        self.env(SUPERVISOR_TOKEN="t")
        connect, to = socket.create_connection, []

        def create(address, *args, **kwargs):
            to.append(address)
            return connect(("127.0.0.1", port), *args, **kwargs)
        with mock.patch("socket.create_connection", create):
            self.assertEqual(supervisor.addresses(), ["192.168.1.5"])
        self.assertEqual(to, [("supervisor", 80)])
        self.assertEqual(self.asked, [("/network/info", "supervisor", "Bearer t")])

    def test_no_useful_answer(self):
        self.env(SUPERVISOR_SOCKET=self.unix())
        for self.status, self.answer in ((200, {"data": {}}), (403, {"data": {"interfaces": self.INTERFACES}})):
            with self.assertLogs("tuner"):
                self.assertEqual(supervisor.addresses(), [])
        self.env(SUPERVISOR_SOCKET="/nowhere/supervisor.sock")
        with self.assertLogs("tuner"):
            self.assertEqual(supervisor.addresses(), [])

    def test_outside_of_home_assistant(self):
        self.env()
        self.assertEqual(supervisor.addresses(), [])
        supervisor.drop_old_options()

    def test_the_old_option_is_removed_once(self):
        self.env(SUPERVISOR_SOCKET=self.unix())
        self.answer = {"data": {"options": {"tv_ip": "192.0.2.1"}}}
        with self.assertLogs("tuner"):
            supervisor.drop_old_options()
        self.assertEqual(self.posted, [("/addons/self/options", {"options": {}})])
        for options in ({}, None):
            self.answer = {"data": {"options": options}}
            supervisor.drop_old_options()
        self.assertEqual(len(self.posted), 1)
        self.status = 403
        with self.assertLogs("tuner", "WARNING"):
            supervisor.drop_old_options()


class StopTest(unittest.TestCase):
    def test_sigterm_ends_the_app_cleanly(self):
        with socket.create_server(("127.0.0.1", 0)) as free:
            port = free.getsockname()[1]
        app = subprocess.Popen([sys.executable, "-m", "tuner", "--demo", "--port", str(port)], stderr=subprocess.PIPE, text=True)
        self.addCleanup(app.stderr.close)
        self.addCleanup(app.kill)
        self.assertIn("The page is ready.", app.stderr.readline())
        app.send_signal(signal.SIGTERM)
        self.assertEqual(app.wait(10), 0)
