// The picture settings in groups, in the order of the TV's own menu (Picture > Advanced Settings, seen on a G3).
Object.assign(I18N.en.ui, { groupBrightness: 'Brightness', groupColor: 'Color', groupClarity: 'Clarity', groupOther: 'More', groupOff: 'Should be off' });
Object.assign(I18N.de.ui, { groupBrightness: 'Helligkeit', groupColor: 'Farbe', groupClarity: 'Klarheit', groupOther: 'Weitere', groupOff: 'Sollte aus sein' });
Object.assign(I18N.en.ui, { warm: 'Warm', cool: 'Cool' });
Object.assign(I18N.de.ui, { warm: 'Warm', cool: 'Kühl' });
for (const t of Object.values(I18N)) t.keyOptions.hdrDynamicToneMapping = { HGIG: 'HGiG' };

/** "Warm 50" for -50, as the TV writes the color temperature. */
function warmth(value) { return +value ? `${+value < 0 ? T.ui.warm : T.ui.cool} ${Math.abs(value)}` : '0'; }

const GROUPS = {
  groupBrightness: ['backlight', 'contrast', 'brightness', 'dynamicContrast', 'hdrDynamicToneMapping', 'peakBrightness', 'gamma'],
  groupColor: ['color', 'tint', 'colorGamut', 'colorTemperature'],
  groupClarity: ['sharpness', 'superResolution', 'noiseReduction', 'mpegNoiseReduction', 'smoothGradation', 'realCinema', 'truMotionMode'],
};
// Automatic picture changes nobody wants here: shown only while one is on, or locked so that it can be unlocked.
const ALWAYS_OFF = ['dynamicColor', 'motionEyeCare', 'energySaving'];

/** A heading and a card per group. What no group names comes last, so a new setting is never lost. The room buttons set the brightness. */
function groupCards(rows) {
  const left = new Map(rows), out = [];
  const card = (title, list) => list.length && out.push(el('h2', { textContent: T.ui[title] }), el('div', { className:'card' }, ...list));
  for (const [title, keys] of Object.entries(GROUPS)) {
    const mine = keys.filter(k => left.has(k)).map(k => left.get(k));
    keys.forEach(k => left.delete(k));
    card(title, title === 'groupBrightness' && room ? [roomRow(), ...mine] : mine);
  }
  card('groupOff', ALWAYS_OFF.filter(k => left.has(k) && (values[k] !== 'off' || locked.includes(k))).map(k => left.get(k)));
  ALWAYS_OFF.forEach(k => left.delete(k));
  card('groupOther', [...left.values()]);
  return out;
}

