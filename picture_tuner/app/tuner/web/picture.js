// "Picture": every setting, in the groups of the TV's own menu (Picture > Advanced Settings, seen on a G3).
import { S, differing, page, signalOf } from './core.js';
import { card, note, segments } from './dom.js';
import { SIGNALS, ui } from './lang/index.js';
import { setting } from './settings.js';
import { title } from './tv.js';

const GROUPS = {
  groupBrightness: ['backlight', 'contrast', 'brightness', 'dynamicContrast', 'hdrDynamicToneMapping', 'peakBrightness', 'gamma'],
  groupColor: ['color', 'tint', 'colorGamut', 'colorTemperature'],
  groupClarity: ['sharpness', 'superResolution', 'noiseReduction', 'mpegNoiseReduction', 'smoothGradation', 'realCinema', 'truMotionMode'],
};
// Automatic picture changes nobody wants here: shown only while one is on, or locked so that it can be unlocked.
const ALWAYS_OFF = ['dynamicColor', 'motionEyeCare', 'energySaving'];
const NAMED = [...Object.values(GROUPS).flat(), ...ALWAYS_OFF];
let group = 'groupBrightness';

export function pictureView() {
  if (!S.values?.pictureMode) return [title(ui().tabPicture), [card('', note(S.online ? ui().partial + (S.error || '') : ui().offPicture))], []];
  const has = k => k in S.options && S.values[k] !== undefined, wrong = differing().map(([k]) => k);
  const rows = keys => keys.map(k => setting(k, 'picture'));
  const unwanted = ALWAYS_OFF.filter(k => has(k) && (S.values[k] !== 'off' || S.locked.includes(k)));
  const other = Object.keys(S.options).filter(k => has(k) && !NAMED.includes(k));  // so that a new setting is never lost
  return [title(ui().tabPicture, SIGNALS[signalOf(S.values.pictureMode)]), [
    segments(ui().tabPicture, Object.entries(GROUPS).map(([g, keys]) => [g, ui()[g], wrong.filter(k => keys.includes(k)).length]), group,
      g => { group = g; page.draw(); }),
    card('', rows(GROUPS[group].filter(has)))], [
    unwanted.length > 0 && card(ui().groupOff, rows(unwanted)),
    other.length > 0 && card(ui().groupOther, rows(other)),
    card(ui().modes, rows(['pictureMode', 'soundMode'].filter(k => S.values[k] !== undefined))),
    note(ui().tapHint)]];
}
