"""Adapts webOS Picture Tuner to Home Assistant Ingress and to newer LG firmware. Stops the build when a place no longer matches."""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
GERMAN = (Path(__file__).resolve().parent / "deutsch.js").read_text(encoding="utf-8")
PATCHES = {
    "server.py": [
        # Ingress shows the page in a frame on the same origin.
        ('"X-Frame-Options", "DENY"', '"X-Frame-Options", "SAMEORIGIN"'),
        # Only the Supervisor (Ingress) and the container itself may connect. This replaces the check of the host name.
        ('if allowed_host(self.headers.get("Host"), hosts):',
         'if self.client_address[0] in ("172.30.32.2", "127.0.0.1"):'),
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
