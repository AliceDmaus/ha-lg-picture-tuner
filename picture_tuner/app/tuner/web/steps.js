// What to set on the PC or console itself, from the guide's "Settings - PC/Console" tab: [[title, detail]].
import { S } from './core.js';
import { pick } from './lang/index.js';

const PS5_CLICKS = { 800: 14, 1000: 16, 1500: 18, 2500: 22 };

/** The HDR peak of this TV: [[text for the size or '', nits]]; several when the TV does not tell its size. */
function peaks() {
  const all = S.schema?.models.find(m => m.key === S.model?.key)?.peak || [];
  const own = S.size ? all.filter(([from, to]) => S.size >= from && S.size <= to) : all;
  return own.map(([from, to, nits]) => [S.size || own.length < 2 ? '' : from === to ? ` (${from}″)` : ` (${from}–${to}″)`, nits]);
}

/** "1500 nits" for this TV; without a known peak the guide's rule by eye. */
function peak(text, unknown = { en: 'until the symbol just disappears', de: 'bis das Symbol gerade verschwindet' }) {
  return peaks().map(([where, nits]) => text(nits) + where).join(', ') || pick(unknown);
}
const nits = () => pick({ en: 'nits', de: 'Nits' });
const clicks = () => pick({ en: 'clicks from the minimum', de: 'Klicks ab Minimum' });

const STEPS = {
  pc: () => pick({
    en: [['Turn on HDR in Windows', 'HDR and Auto HDR on, SDR content brightness 0 %, variable refresh rate on'],
      ['Run the Windows HDR Calibration app', `Minimum 0, both maximum values ${calibration()}, saturation unchanged`],
      ['Limit the frame rate in the driver', '116 fps at 120 Hz, 138 at 144 Hz, 157 at 165 Hz. Vertical sync on in the driver, off in the game'],
      ['Only if you want RTX HDR instead of Auto HDR', `Peak ${peak(n => `${n} nits`)}, middle grey 44, contrast +25, saturation −25`]],
    de: [['HDR in Windows einschalten', 'HDR und Auto HDR an, Helligkeit für SDR-Inhalte 0 %, variable Bildwiederholrate an'],
      ['App „Windows HDR Calibration“ ausführen', `Minimum 0, beide Maximalwerte ${calibration()}, Sättigung unverändert`],
      ['Bildrate im Treiber begrenzen', '116 fps bei 120 Hz, 138 bei 144 Hz, 157 bei 165 Hz. VSync im Treiber an, im Spiel aus'],
      ['Nur wenn du RTX HDR statt Auto HDR willst', `Spitze ${peak(n => `${n} Nits`)}, Mittelgrau 44, Kontrast +25, Sättigung −25`]],
  }),
  switch2: () => pick({
    en: [['Resolution and RGB range: Automatic', '120 Hz output: On'], ['HDR output: Compatible software only'],
      ['Adjust HDR, then press Y', `Screen 1: ${switchPeak()}. Screen 2: ${switchWhite()}`]],
    de: [['Auflösung und RGB-Bereich: Automatisch', '120-Hz-Ausgabe: Ein'], ['HDR-Ausgabe: Nur kompatible Software'],
      ['HDR anpassen, dann Y drücken', `Bild 1: ${switchPeak()}. Bild 2: ${switchWhite()}`]],
  }),
  ps5: () => pick({
    en: [['Resolution and 120 Hz output: Automatic'], ['HDR: On when supported', 'Deep color and RGB range: Automatic'],
      ['Adjust HDR', `Screens 1 and 2: ${peak(n => `${PS5_CLICKS[n]} ${clicks()}`)}. Screen 3: minimum`]],
    de: [['Auflösung und 120-Hz-Ausgabe: Automatisch'], ['HDR: Ein, wenn unterstützt', 'Deep Color und RGB-Bereich: Automatisch'],
      ['HDR anpassen', `Bild 1 und 2: ${peak(n => `${PS5_CLICKS[n]} ${clicks()}`)}. Bild 3: Minimum`]],
  }),
  xbox: () => pick({
    en: [['4K UHD and 120 Hz', 'Color depth 10-bit, color space PC RGB'], ['Allow HDR10 and Auto HDR: On', 'Allow YCC 4:2:2: Off'],
      ['Dolby Vision for gaming: Off', 'HDR10 is generally better'], ['Calibrate HDR for games', `Minimum 0, both maximum values ${peak(n => `${n} nits`)}`]],
    de: [['4K UHD und 120 Hz', 'Farbtiefe 10 Bit, Farbraum PC-RGB'], ['HDR10 und Auto HDR: Ein', 'YCC 4:2:2 zulassen: Aus'],
      ['Dolby Vision für Spiele: Aus', 'HDR10 ist meist besser'], ['HDR für Spiele kalibrieren', `Minimum 0, beide Maximalwerte ${peak(n => `${n} Nits`)}`]],
  }),
  video: () => pick({
    en: [['Do not give this input the icon “PC”', 'That turns off the film processing']],
    de: [['Gib diesem Eingang nicht das Symbol „PC“', 'Das schaltet die Filmverarbeitung ab']],
  }),
};
const calibration = () => peak(n => n > 2000 ? `2050 (${pick({ en: 'stands for', de: 'steht für' })} ${n} ${nits()})` : `${n} ${nits()}`);
const switchPeak = () => peak(n => `${n} ${nits()}, ${(n - 80) / 10} ${clicks()}`);
const switchWhite = () => `${peak(n => `${n < 900 ? 6 : 5} ${clicks()}`)} (200 ${nits()})`;

/** asks444: when there is no switch for it here. */
const gaming = (kind, asks444) => pick({
  en: [['TV menu for this input, where your model has it', 'HDMI Deep Color 4K, VRR, ALLM and Quick Frame Transport on, Quick Media Switching off'],
    ...(asks444 ? [['TV menu: 4:4:4 Pass Through on', kind === 'pc' ? '' : 'Leave it off if you also watch films on the console']] : []),
    ['In the game, if it asks', `Highest brightness ${peak(n => `${n} nits`, { en: 'as calibrated on the device' })}, paper white 203 nits`]],
  de: [['TV-Menü für diesen Eingang, soweit dein Modell es hat', 'HDMI Deep Color 4K, VRR, ALLM und Quick Frame Transport ein, Quick Media Switching aus'],
    ...(asks444 ? [['TV-Menü: 4:4:4-Durchleitung ein', kind === 'pc' ? '' : 'Lass sie aus, wenn du an der Konsole auch Filme schaust']] : []),
    ['Im Spiel, falls es danach fragt', `Höchste Helligkeit ${peak(n => `${n} Nits`, { de: 'wie am Gerät kalibriert' })}, Paper White 203 Nits`]],
});

export const stepsFor = (d, asks444) => [...(STEPS[d.kind]?.() || []), ...(d.style ? gaming(d.kind, asks444) : [])];

/** The guide's value for tone mapping on or off: 4000 nits. The PS5 shows no nits, only clicks. */
function withoutHgig(kind) {
  if (kind === 'ps5') return `25 ${clicks()}`;
  return `4000 ${nits()}` + (kind === 'switch2' ? ` (392 ${clicks()})` : '');
}
export const notesFor = d => !d.style || d.kind === 'console' ? [] : pick({
  en: [`The HDR numbers are for HGiG, which this page sets in HDR. If the TV refuses it, set ${withoutHgig(d.kind)} instead.`,
    `HDR games too dark in a bright room? Set Dynamic Tone Mapping to on, which is less accurate, and ${withoutHgig(d.kind)} on the device.`],
  de: [`Die HDR-Zahlen gelten mit HGiG, das diese Seite bei HDR setzt. Lehnt der TV es ab, stell stattdessen ${withoutHgig(d.kind)} ein.`,
    `HDR-Spiele im hellen Raum zu dunkel? Stell Dynamic Tone Mapping auf Ein, das ist weniger genau, und am Gerät ${withoutHgig(d.kind)} ein.`],
});

/** The drivers' menus in their own words; they are the same in every language here. */
export const DRIVERS = {
  NVIDIA: [['NVIDIA App → System', 'Output Color Settings: NVIDIA'], ['Output Color Format: RGB'], ['Output Color Depth: 10 bpc'], ['Output Dynamic Range: Full']],
  AMD: [['AMD Software → Display'], ['Pixel Format: RGB 4:4:4 PC Standard (Full RGB)'], ['Color Depth: 10 bpc']],
  Intel: [['Intel Graphics Software'], ['Color Format: RGB'], ['Quantization Range: Full'], ['Color Depth: 10 bits']],
};
