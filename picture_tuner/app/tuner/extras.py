"""Settings the TV takes but does not tell: LG's game menu, the AI picture functions and the logo dimming.

The page can only show what was sent from here last. What each year has comes from bscpylgtv's lists (C9, CX, C1, C2, G3
to G6). On a G3 each one was compared with the TV's menu after sending, except ai_Picture."""

NEWEST = 9999  # a TV whose year is not known gets everything; it ignores what it does not have
GENRES = ["Standard", "FPS", "RPG", "RTS", "Sports", "USER"]
# key -> (category, first year, last year, ("enum", options) or ("range", min, max)), in the order of the TV's menu
GAME = {
    "gameGenre": ("other", 2021, NEWEST, ("enum", GENRES)),
    "blackStabilizer": ("other", 2021, NEWEST, ("range", 0, 20)),
    "whiteStabilizer": ("other", 2021, NEWEST, ("range", 0, 20)),
    "gameAdjustContrast": ("other", 2022, NEWEST, ("range", 0, 100)),
    "gameBlackLevel": ("other", 2022, NEWEST, ("range", 0, 100)),
    "inputOptimization": ("other", 2021, NEWEST, ("enum", ["auto", "on"])),
    "lowLevelAdjustment": ("other", 2019, NEWEST, ("range", -30, 30)),
}
AI = {
    "aiPicture": ("picture", 2019, 2019, ("enum", ["off", "on"])),
    "ambientLightCompensation": ("picture", 2019, 2019, ("enum", ["off", "on"])),
    "ai_Picture": ("aiPicture", 2020, NEWEST, ("enum", ["off", "on"])),
    "ai_Brightness": ("aiPicture", 2020, NEWEST, ("enum", ["off", "on"])),
    "ai_Genre": ("aiPicture", 2020, NEWEST, ("enum", ["off", "on"])),
}
LOGO = {"logoLuminanceAdjust": ("picture", 2019, NEWEST, ("enum", ["off", "light", "strong"]))}
ALL = {**GAME, **AI, **LOGO}
# The genre may keep its own values for these, so after another genre theirs are not known any more.
BY_GENRE = ("blackStabilizer", "whiteStabilizer", "gameAdjustContrast", "gameBlackLevel")


def _spec(key, year):
    """The choices on a TV of this year (None: not known), or None when it does not have the setting."""
    _, first, last, spec = ALL[key]
    if not first <= (year or NEWEST) <= last:
        return None
    return ("enum", GENRES[:4]) if key == "gameGenre" and year == 2021 else spec


def advice(signal):
    """The guide's values for the game menu. All but the delay and the SDR contrast are the neutral ones, so they fit
    the years before the guide too."""
    return {"gameGenre": "Standard", "blackStabilizer": 10, "whiteStabilizer": 10,
            "gameAdjustContrast": 85 if signal == "sdr" else 100, "gameBlackLevel": 50, "inputOptimization": "on",
            "lowLevelAdjustment": 0}


def checked(values, year):
    """{key: value} in the order to send, the genre first, or ValueError."""
    if not isinstance(values, dict) or not values or any(k not in ALL or not _spec(k, year) for k in values):
        raise ValueError("unknown setting")
    for k, v in values.items():
        spec = _spec(k, year)
        if spec[0] == "enum" and v not in spec[1]:
            raise ValueError(f"unknown option for {k}: {v}")
        if spec[0] == "range" and (type(v) is not int or not spec[1] <= v <= spec[2]):
            raise ValueError(f"{k} must be a number between {spec[1]} and {spec[2]}")
    return {k: values[k] for k in ALL if k in values}


def after(sent, key, value):
    """What is known to have been sent once this went out too."""
    left = {k: v for k, v in sent.items() if k != key and not (key == "gameGenre" and k in BY_GENRE)}
    return {**left, key: value}


def overview(sent, signal, year):
    """For the page: what a TV of this year has, with choices and advice, and what was sent last."""
    want = advice(signal)
    return {"game": [{"key": k, "spec": _spec(k, year), "advice": want[k]} for k in GAME if _spec(k, year)],
            "logo": LOGO["logoLuminanceAdjust"][3], "ai": {k: "off" for k in AI if _spec(k, year)}, "sent": sent,
            "sure": bool(year)}
