# LG Picture Tuner for Home Assistant

The picture settings of your LG OLED in the Home Assistant sidebar: what is on, whether its picture is as the guide for your model advises, and one tap to set it, or to take that back.

![Four pages: Now, Picture, Devices and TV](docs/screenshot.png)

It began as a package of [webOS Picture Tuner](https://github.com/Chekushkin/webos-picture-tuner) by Eduard Macarov, whose TV connection, pairing and undo it still uses. Since 2027 it is developed on its own here. The TV control comes from [bscpylgtv](https://github.com/chros73/bscpylgtv).

## The four pages

- **Now:** the device that is on, its signal, and either "All perfect" or what differs, with one button to apply it and one to undo. Below that the room, your pinned settings, your profiles and what is still open on other devices.
- **Picture:** every setting, grouped like the TV's own menu. A tap on a name explains it, pins it to "Now" or locks it.
- **Devices:** each HDMI input with a page of its own: whether SDR, HDR and Dolby Vision match the guide, the steps for the PC or console itself, and LG's game menu. Can be read while the TV is off, too.
- **TV:** AI functions and logo dimming, names and icons of the inputs, your model, more TVs, and the language.

## What it does

- **Runs in Home Assistant** behind its login (Ingress), for admins only. No open port.
- **HDMI inputs:** change the icon and name of each input. The icon "PC" turns on the TV's PC mode, for full color resolution (chroma 4:4:4) on a computer.
- **Advice:** for models from 2022 on, the values come from the [Recommended Settings Guide for LG OLED TV](https://docs.google.com/spreadsheets/d/e/2PACX-1vQ_-y8FEqZwFatfvwnScaiu89WJkYx0M_8UsKqiOlx7e6HpWJ8swTGBu1pg-jqTSewuLPkRrd-n5qkN/pubhtml), as of December 2026 ([lg-oled.json](picture_tuner/app/profiles/lg-oled.json)). It aims at accurate colors. Models from 2019 to 2021 follow other guides, named there and on the "TV" page.
- **My devices:** each HDMI input is a PC, Switch 2, PS5, Xbox, other console or film source, guessed from its name and icon and changeable. The advice follows the device, for example HGIG in HDR for games. Per device you see whether SDR, HDR and Dolby Vision match the guide. The TV only tells the picture mode in use, so each signal has to run once, for a few seconds with the page open. A mode the TV is in only for a moment, or without a picture from the device, does not count.
- **My profiles:** save the current picture mode and all its values under a name and load them with one tap. A profile can hold one set each for SDR, HDR and Dolby Vision, because the TV has separate picture modes for them. Profiles belong to one TV.
- **Several TVs:** to add one, search for it or enter its address on the "TV" page. There you also change the address of a TV that got a new one, and remove a TV you no longer want. The TV itself keeps the permission until you delete it there.
- **One tap, but never by itself:** a button switches to the recommended picture mode and sets all its values. Nothing is changed without a tap.
- **Every change is listed** with its old and new value, before and after.
- **Never adjust:** the lock next to a setting keeps the advice and the room button away from it.
- **Follows the TV live** while the page is open: input, signal and values changed with the remote show up within seconds.
- **Frame rate, VRR and resolution:** the TV does not tell them to other programs. A button on the device's page opens LG's own display on the TV instead, by pressing the green button several times, and closes it again. Tried on a G3.
- **Game menu:** LG's own game settings (genre, black and white stabilizer, game contrast and black level, dark areas, Prevent Input Delay) from the page, with the guide's values one tap away. The TV does not tell what they are set to, so the page shows what it sent last; changes with the remote do not show up. What appears depends on the model's year: everything from 2022 on, most of it in 2021, only the dark areas in 2019 and 2020. On a G3 the black stabilizer visibly works in Filmmaker too, not only in Game Optimizer.
- **AI and logo:** turn LG's AI picture functions off with one tap, and choose how much the TV dims still logos. Also shown as sent last.
- **4:4:4 Pass Through** per input as a switch, on TVs that tell it (seen on a G3).
- **What to set on the device:** the guide's steps for the console or PC, including the menus of the NVIDIA, AMD and Intel drivers, with the HDR numbers for your model and screen size.
- **Filmmaker or Game Optimizer** for games, per device. On the G3 and G4 Filmmaker is the default because it is brighter; elsewhere it is Game Optimizer, which the guide generally prefers. The TV's own menu offers HGIG only in Game Optimizer, but a G3 accepts it in Filmmaker too when it is set from here, and then shows it in its menu.
- **Dark or bright room:** one tap sets the OLED brightness (about 100 or 200 nits) and gamma (BT.1886 or 2.2) of the current SDR mode to the guide's values, and the advice follows. HDR always stays at full brightness. Shown for the models whose brightness the guide names.
- **Grouped like the TV's own menu:** Brightness, Color and Clarity, in the same order. Dynamic Color, Motion Eye Care and Energy Saving are always advised off and only show up while one of them is on.
- **English and German.**
- **No power switches** on the page. Home Assistant's own LG webOS TV integration can turn the TV on and off.

## Install

You need Home Assistant OS or Supervised.

1. Open the app store in Home Assistant, choose **Repositories** in the menu and add
   `https://github.com/AliceDmaus/ha-lg-picture-tuner`
2. Install **LG Picture Tuner**.
3. Start it, turn on **Show in sidebar** and open it.
4. Turn the TV on, search for it or enter its IP address, and **accept the request on the TV** within 90 seconds. Reserve that address in your router so that it does not change.

The search asks each address in Home Assistant's own network (the 254 that share its first three numbers) once. Network monitoring or a honeypot may report that; entering the address asks the TV only.

Newer LG firmware refuses the signature that many LG tools send. The app then asks again without it, so if you decline, the request appears a second time.

If you missed the request, start again on the page.

## Tested with

LG G3 (OLED65G39LA) on Home Assistant OS, amd64: pairing, reading and changing picture settings. aarch64 (Raspberry Pi) and other TVs are untested. There is advice for LG OLEDs from 2019 to 2026. The game menu, AI and logo settings were compared with the menu of the G3 only, except AI Picture Pro; for other years they follow [bscpylgtv's lists](https://github.com/chros73/bscpylgtv/tree/master/docs) and are untested.

## Limits

- The German names follow the menu of a G3. Those of the Expert and sound modes were not compared.
- The app's data holds the key that controls your TV, and it is part of Home Assistant backups.

## Working on it

Everything is in [picture_tuner/app](picture_tuner/app): Python in `tuner`, the page in `tuner/web` (plain JavaScript modules, no build step), the advice in `profiles`.

```sh
cd picture_tuner/app
pip install -r requirements.txt playwright
python -m tuner --demo --port 8099   # the page with two pretend TVs, http://localhost:8099
python -m unittest                   # needs no TV
playwright install chromium-headless-shell && python -m unittest tests.browser
```

## License

[MIT](LICENSE). Parts are by Eduard Macarov, from webOS Picture Tuner. Not affiliated with LG or Home Assistant.
