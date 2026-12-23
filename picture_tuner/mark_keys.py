"""Once after an update: up to version 2026.12.23.2 this app always paired without LG's signature. The original now
decides per TV by a mark next to the key; without it these TVs would get the signature and refuse the connection."""
from pathlib import Path

from tuner import config
from tuner.tv import _unsigned_mark

DATA = config.data_dir()
DONE, KEYS = DATA / "keys-marked", DATA / "keys.sqlite"


def mark():
    from sqlitedict import SqliteDict
    with SqliteDict(str(KEYS), "unnamed") as db:  # the table bscpylgtv uses
        ips = [k for k in db.keys() if " " not in k]
        for ip in ips:
            db[_unsigned_mark(ip)] = True
        db.commit()
    return len(ips)


if not DONE.exists():
    if KEYS.exists():
        print(f"Kept the pairing of {mark()} TV(s) from before the update.")
    DONE.touch()  # only now: keys from later pairings get their mark from the original, or none
