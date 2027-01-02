# Changelog

## 2027.1.2.2

- The app now ends cleanly when Home Assistant stops or updates it. Until now the Supervisor log said that it "did not handle SIGTERM".
- The TV address that was saved in the app's options until 2027.1.1.4 is removed when the app starts. The Supervisor log no longer repeats "Option 'tv_ip' does not exist in the schema". Your TVs stay connected.

## 2027.1.2.1

- The app asks Home Assistant's Supervisor for the network through its new socket instead of over TCP, which Home Assistant will remove. It no longer gets a token for the Supervisor. Nothing changes on the page, and older Supervisor versions still work.

## 2027.1.1.5

- **Connect your TV on the page itself:** search for it or enter its address, and accept the request on the TV. The address in the app's **Configuration** tab is gone; a TV that is connected already stays.
- **A TV with a new address** is changed on the "TV" page and keeps its profiles, locks and devices.
- A TV that was reset, or whose permission was deleted, can be connected again from the page.
- **Now is tidier:** it shows the picture, the room, your pinned settings and your profiles as buttons, and what is still open on other devices. The details (color gamut, gamma, sound and so on) are gone. The button for LG's frame rate display moved to the page of the device that is on.
- The app may now ask Home Assistant in which network it is. It needs that to search.

## 2027.1.1.4

- **New page with four tabs:** Now, Picture, Devices and TV, instead of one very long page. On a computer the tabs are at the side and the cards in two columns.
- **Now** says in one line whether the picture is right, with one button to apply the advice and one to undo it.
- **Each device has a page of its own** with its steps, LG's game menu and, for a PC, the exact menus of the NVIDIA, AMD and Intel drivers. Devices and steps can be read while the TV is off, too.
- A tap on a setting's name explains it, sets the advised value, pins it or locks it. Contrast, color, tint and sharpness are explained now as well.
- "No signal" is shown when the device is off, instead of comparing a picture mode that is not its own.
- Moving a slider quickly no longer makes it jump back: values are sent one after the other, and the newest one counts.
- After a reset of the TV, or when its permission for the app was deleted, a restart of the app asks the TV again.
- An input with an icon the page does not know can be renamed.
- Steps for PC and consoles: when the TV does not tell its size, the peak brightness says which sizes it is for.
- The app stands on its own now: it no longer downloads the original project while it is built. Your pairing, profiles, locks and sent values stay.

## 2027.1.1.3

- My devices: the mark for SDR or HDR no longer turns orange because the TV was in another picture mode for a moment, as happens while the signal changes. A new mode counts once it has lasted eight seconds, and never while the device sends no picture. A wrong mark from before goes away the next time the device sends that signal.

## 2027.1.1.2

- Game menu, AI and logo: the value sent last now stands next to the words "Sent last", not only at the slider.

## 2027.1.1.1

- **New: LG's game menu.** Game genre, black and white stabilizer, game contrast, game black level, fine tuning of dark areas and Prevent Input Delay can be set from the page, one by one or all to the guide's values. Shown while a PC or console is on.
- **New: AI picture functions off** with one tap, and a choice for the logo dimming.
- **New: 4:4:4 Pass Through** as a switch for each game device, on TVs that tell its value.
- Every model from 2019 on gets what its year has: the whole game menu from 2022, most of it in 2021, and for 2019 and 2020 the dark areas, AI functions and logo.
- The TV does not tell the values of the game menu, the AI functions and the logo. The page shows what it sent last and says so.

## 2026.12.31.1

- **New: your own profiles.** Save the current picture mode with all its values under a name and load it with one tap. A profile can hold one set each for SDR, HDR and Dolby Vision: save it again under the same name while the other signal is on. Locked settings are left alone, and what was changed can be undone. ([#1](https://github.com/AliceDmaus/ha-lg-picture-tuner/issues/1))
- **New: remove a TV** that you added, at the bottom of the page under "This TV". The button appears when there is more than one.
- More of the guide's steps under "My devices": brightness inside the game, frame rate limit on the PC, 4:4:4 Pass Through, Prevent Input Delay, and what to turn off once in the TV menu.
- A hint for HDR games in a bright room.
- New model in the list: C6H, which is brighter than the C6 and needs lower OLED brightness values.

## 2026.12.23.7

- Picture settings grouped like the TV's own menu, with the TV's German names.
- Dynamic Color, Motion Eye Care and Energy Saving are always advised off and only show up while one of them is on.

## 2026.12.23.6

- LG's frame rate display can be closed again from the page.
- Removed the power switches and the Russian texts.

## 2026.12.23.5

- The page follows the TV live and shows more about the current picture.
- Button for LG's own display of frame rate, VRR and resolution.

## 2026.12.23.4

- "My devices": advice per HDMI input, with an overview and the steps for the device itself.
- Every change is listed with its old and new value. Single settings can be locked.

## 2026.12.23.3

- Pairing with newer LG firmware now comes from the original project.

## 2026.12.23.2

- Advice for models from 2022 on comes from the Recommended Settings Guide for LG OLED TV.
- Dark or bright room with one tap.
- Ready-made images: Home Assistant no longer builds the app itself.
