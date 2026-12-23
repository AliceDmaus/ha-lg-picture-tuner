# LG Picture Tuner for Home Assistant

A Home Assistant app (add-on) that puts [webOS Picture Tuner](https://github.com/Chekushkin/webos-picture-tuner) by Eduard Macarov into the sidebar: the picture settings of your LG OLED on one page, with advice for your model that you can apply and undo with one tap.

This repository only packages it. All the real work is in the original project, and the TV control comes from [bscpylgtv](https://github.com/chros73/bscpylgtv).

## What is different from the original

- **Runs in Home Assistant** behind its login (Ingress), for admins only. No open port.
- **Pairs with newer LG firmware.** Current firmware rejects the signature that many LG tools send (`403 Pairing rejected: blacklisted certificate detected`), so no request ever shows up on the TV. Here the signature is left out and you grant the permissions on the TV yourself.
- **HDMI inputs:** change the icon and name of each input. The icon "PC" turns on the TV's PC mode, for full color resolution (chroma 4:4:4) on a computer.
- **Advice from another guide:** for models from 2022 on, the values come from the [Recommended Settings Guide for LG OLED TV](https://docs.google.com/spreadsheets/d/e/2PACX-1vQ_-y8FEqZwFatfvwnScaiu89WJkYx0M_8UsKqiOlx7e6HpWJ8swTGBu1pg-jqTSewuLPkRrd-n5qkN/pubhtml), as of December 2026 ([guide.json](picture_tuner/guide.json)). It aims at accurate colors. Older models keep the original's advice.
- **Dark or bright room:** one tap sets the OLED brightness of the current SDR mode to the guide's value for about 100 or 200 nits, and the advice follows. HDR always stays at full brightness. Shown for the models whose brightness the guide names.
- **Advice for PCs:** on an input with the icon "PC" the page follows the guide's PC table, for example HGIG in HDR instead of tone mapping off. On the G3 and G4 it also recommends Filmmaker mode, which is brighter than Game Optimizer; the guide itself generally prefers Game Optimizer. The TV's own menu offers HGIG only in Game Optimizer. Not yet confirmed on a real TV.
- **German translation**, next to English and Russian.

The version is pinned: the app downloads one fixed commit of the original while it is built.

## Install

You need Home Assistant OS or Supervised.

1. Open the app store in Home Assistant, choose **Repositories** in the menu and add
   `https://github.com/AliceDmaus/ha-lg-picture-tuner`
2. Install **LG Picture Tuner**.
3. Enter the TV's IP address in the **Configuration** tab. Reserve that address in your router so that it does not change.
4. Turn the TV on, start the app and **accept the request on the TV** within 90 seconds.
5. Turn on **Show in sidebar**.

If you missed the request, restart the app. The log says what happened.

## Tested with

LG G3 (OLED65G39LA) on Home Assistant OS, amd64: pairing, reading and changing picture settings. The very first pairing was started from the command line; the address field was tested afterwards with a TV that had already accepted. aarch64 (Raspberry Pi) and other TVs are untested. The original lists advice for LG OLEDs from 2019 to 2026.

## Limits

- **Turning the TV on from the page does not work**, because Wake-on-LAN broadcasts do not leave the app's network. Home Assistant's own LG webOS TV integration can do that.
- The German names were not compared with the TV's own menu.
- The app's data holds the key that controls your TV, and it is part of Home Assistant backups.

## License

[MIT](LICENSE), like the original. Not affiliated with LG or Home Assistant.
