// LG's game menu, the AI picture functions and the logo dimming. The TV takes them but never tells their values, so the
// page shows what it sent last. 4:4:4 Pass Through is different: the TV tells it.
Object.assign(I18N.en.ui, { gameMenu: 'Game menu', gameMenuHint: 'The TV does not tell these values. You see what this page sent last; changes with the remote do not show here.',
  sendGuide: 'The guide’s values', send: 'Send', willSend: 'Sends: ', sentLast: 'Sent last: ', unknownNow: 'Sent last: –', sent: 'Sent: ', guideSays: 'Guide: ',
  notSure: 'Your model is not known here, so a TV may ignore some of these.', genreNote: 'another genre may bring its own values for the picture settings below', screenCare: 'AI and logo', aiOff: 'AI picture functions', turnOff: 'Turn off',
  logoHint: 'dims still logos. Off is more accurate, but still images can burn in sooner',
  pass444: '4:4:4 Pass Through', pass444Pc: 'full color resolution, right for a PC', pass444Film: 'leave it off if you also watch films on the console' });
Object.assign(I18N.de.ui, { gameMenu: 'Spiele-Menü', gameMenuHint: 'Der TV verrät diese Werte nicht. Du siehst, was diese Seite zuletzt gesendet hat. Änderungen mit der Fernbedienung erscheinen hier nicht.',
  sendGuide: 'Empfohlene Werte', send: 'Senden', willSend: 'Sendet: ', sentLast: 'Zuletzt gesendet: ', unknownNow: 'Zuletzt gesendet: –', sent: 'Gesendet: ', guideSays: 'Empfohlen: ',
  notSure: 'Dein Modell ist hier nicht bekannt, der TV ignoriert davon vielleicht etwas.', genreNote: 'ein anderes Genre kann eigene Werte für die Bildeinstellungen darunter mitbringen', screenCare: 'AI und Logo', aiOff: 'AI-Bildfunktionen', turnOff: 'Ausschalten',
  logoHint: 'dunkelt stehende Logos ab. Aus ist genauer, aber Standbilder können eher einbrennen',
  pass444: '4:4:4-Durchleitung', pass444Pc: 'volle Farbauflösung, richtig für den PC', pass444Film: 'lass sie aus, wenn du an der Konsole auch Filme schaust' });
const EXTRA_NAMES = {
  en: { gameGenre: 'Game Genre', blackStabilizer: 'Black Stabilizer', whiteStabilizer: 'White Stabilizer', gameAdjustContrast: 'Game Contrast',
    gameBlackLevel: 'Game Black Level', inputOptimization: 'Prevent Input Delay', lowLevelAdjustment: 'Fine Tune Dark Areas',
    aiPicture: 'AI Picture', ambientLightCompensation: 'AI Brightness', ai_Picture: 'AI Picture Pro', ai_Brightness: 'AI Brightness', ai_Genre: 'AI Genre Selection', logoLuminanceAdjust: 'Adjust Logo Brightness' },
  de: { gameGenre: 'Spielgenre', blackStabilizer: 'Schwarz-Stabilisator', whiteStabilizer: 'Weiß-Stabilisator', gameAdjustContrast: 'Game Kontrast',
    gameBlackLevel: 'Game Schwarzwert', inputOptimization: 'Verhindert Eingabeverzögerung', lowLevelAdjustment: 'Feineinstellung dunkler Bereiche',
    aiPicture: 'AI-Bild', ambientLightCompensation: 'AI-Helligkeit', ai_Picture: 'AI-Bild Pro', ai_Brightness: 'AI-Helligkeit', ai_Genre: 'AI-Genre-Auswahl', logoLuminanceAdjust: 'Helligkeit des Logos' },
};
const EXTRA_OPTIONS = {
  en: { inputOptimization: { auto: 'Standard', on: 'Boost' }, gameGenre: { Sports: 'Sports', USER: 'User' }, any: { off: 'Off', on: 'On', light: 'Low', strong: 'High' } },
  de: { inputOptimization: { auto: 'Standard', on: 'Boost' }, gameGenre: { Sports: 'Sport', USER: 'Benutzer' }, any: { off: 'Aus', on: 'Ein', light: 'Niedrig', strong: 'Hoch' } },
};
let extras, pass444;  // both from /api/state; missing when the model or its year is not known, or the TV does not tell

const extraName = k => EXTRA_NAMES[lang][k] || k;
const extraValue = (k, v) => String(EXTRA_OPTIONS[lang][k]?.[v] ?? EXTRA_OPTIONS[lang].any[v] ?? v);
const extraText = values => Object.entries(values).map(([k, v]) => `${extraName(k)} ${extraValue(k, v)}`).join(', ');

function sendExtras(row, values) {
  return changing(row, async () => {
    status(T => T.ui.working);
    await api('/api/extra', { values });
    await show();
    status(T => T.ui.sent + extraText(values));
  }).then(renderExtras);
}

/** One setting: what was sent last, or nothing chosen while that is not known. */
function extraRow(key, spec, hint) {
  const last = extras.sent[key], known = last !== undefined, row = el('div', { className:'row' });
  const small = el('small', { textContent: [known ? T.ui.sentLast + extraValue(key, last) : T.ui.unknownNow, hint].filter(Boolean).join(' · ') });
  row.append(el('span', { className:'k', textContent: extraName(key) }, small));
  if (spec[0] === 'enum') {
    const sel = el('select', { ariaLabel: extraName(key) });
    if (!known) sel.append(el('option', { value:'', textContent: '–', disabled: true, selected: true }));
    for (const o of spec[1]) sel.append(el('option', { value: o, textContent: extraValue(key, o), selected: o === last }));
    sel.onchange = () => sendExtras(row, { [key]: sel.value });
    row.append(sel);
  } else {
    const from = known ? last : extras.game.find(g => g.key === key).advice;
    const out = el('output', { textContent: known ? last : '–' });
    const inp = el('input', { type:'range', min: spec[1], max: spec[2], value: from, ariaLabel: extraName(key) });
    if (!known) inp.style.opacity = '.45';
    inp.oninput = () => { out.textContent = inp.value; inp.style.opacity = ''; };
    inp.onchange = () => sendExtras(row, { [key]: +inp.value });
    row.append(inp, out);
  }
  return row;
}

function buttonRow(title, hint, text, values) {
  const b = el('button', { type:'button', textContent: text }), row = el('div', { className:'row' },
    el('span', { className:'k', textContent: title }, el('small', { textContent: hint })), b);
  b.style.cssText = 'padding:7px 12px;font-size:14px';
  b.onclick = () => sendExtras(row, values);
  return row;
}

function renderExtras() {
  const gaming = !!extras?.game.length && !!devices?.find(d => d.current)?.style;
  $('#gameBox').hidden = !gaming;
  $('#careBox').hidden = !extras;
  if (!extras) return;
  if (gaming) {
    const guide = Object.fromEntries(extras.game.map(g => [g.key, g.advice]));
    $('#game').replaceChildren(buttonRow(T.ui.sendGuide, T.ui.willSend + extraText(guide), T.ui.send, guide),
      ...extras.game.map(g => extraRow(g.key, g.spec, T.ui.guideSays + extraValue(g.key, g.advice) + (g.key === 'gameGenre' ? ' · ' + T.ui.genreNote : ''))),
      el('div', { className:'row' }, el('small', { textContent: T.ui.gameMenuHint + (extras.sure ? '' : ' ' + T.ui.notSure) })));
  }
  const off = Object.keys(extras.ai).every(k => extras.sent[k] === 'off');
  $('#care').replaceChildren(
    buttonRow(T.ui.aiOff, (off ? T.ui.sentLast : T.ui.willSend) + extraText(extras.ai), T.ui.turnOff, extras.ai),
    extraRow('logoLuminanceAdjust', extras.logo, T.ui.guideSays + extraValue('logoLuminanceAdjust', 'off') + ' · ' + T.ui.logoHint));
}

/** The switch for one input; null when the TV does not tell it. */
function pass444Row(d) {
  const now = pass444?.[d.id];
  if (now === undefined) return null;
  const row = el('div', { className:'row' }, el('span', { className:'k', textContent: T.ui.pass444 },
    el('small', { textContent: d.kind === 'pc' ? T.ui.pass444Pc : T.ui.pass444Film })));
  const inp = el('input', { type:'checkbox', role:'switch', checked: now, ariaLabel: `${T.ui.pass444} ${d.id.replace('_', ' ')}` });
  inp.onchange = () => changing(row, async () => {
    status(T => T.ui.changing);
    const { refused } = await api('/api/pass444', { id: d.id, on: inp.checked });
    await show();
    status(T => refused.length ? T.ui.refused + T.ui.pass444 : T.ui.done + T.ui.pass444 + ' = ' + T.options[pass444?.[d.id] ? 'on' : 'off'], !!refused.length);
  }).then(renderDevices);
  row.append(el('label', { className:'switch' }, inp, el('span')));
  return row;
}
