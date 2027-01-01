// What is connected to each input: its device, how much of the guide is set, and what to set on the device itself.
// The steps come from the guide's "Settings - PC/Console" tab. Nothing here changes the TV except the button "perfect".
Object.assign(I18N.en.ui, { devices: 'My devices', perfect: 'Switch to % and set everything', device: 'Device', style: 'Picture for games',
  film: 'Filmmaker', game: 'Game Optimizer', styleHint: 'Game Optimizer has the least delay; on the G3 and G4 Filmmaker is brighter',
  notSeen: 'not seen yet', deviceSteps: 'Set on the device', guessedDevice: 'guessed, please check', wrongMode: 'other picture mode',
  notSeenHint: 'The TV only shows the picture mode in use. Start something with this signal once, then its values can be set.',
  noAdvice: 'no advice', deviceSaved: 'Device saved' });
Object.assign(I18N.de.ui, { devices: 'Meine Geräte', perfect: 'Zu % wechseln und alles einstellen', device: 'Gerät', style: 'Bild für Spiele',
  film: 'Filmmaker', game: 'Game Optimizer', styleHint: 'Game Optimizer hat die geringste Verzögerung, am G3 und G4 ist Filmmaker heller',
  notSeen: 'noch nicht gesehen', deviceSteps: 'Am Gerät einstellen', guessedDevice: 'geraten, bitte prüfen', wrongMode: 'anderer Bildmodus',
  notSeenHint: 'Der TV zeigt nur den Bildmodus, der gerade läuft. Starte einmal etwas mit diesem Signal, dann lassen sich die Werte setzen.',
  noAdvice: 'keine Empfehlung', deviceSaved: 'Gerät gespeichert' });
const DEVICE_NAMES = {
  en: { '': 'not listed', pc: 'PC', switch2: 'Switch 2', ps5: 'PS5', xbox: 'Xbox Series', console: 'Other console', video: 'Films and streaming' },
  de: { '': 'keins davon', pc: 'PC', switch2: 'Switch 2', ps5: 'PS5', xbox: 'Xbox Series', console: 'Andere Konsole', video: 'Filme und Streaming' },
};
const PS5_CLICKS = { 800: 14, 1000: 16, 1500: 18, 2500: 22 };
let devices, size;            // from /api/state; size is 0 when the TV does not tell it
const openDevices = new Set();  // rows that are open, kept across re-renders

function deviceName(kind) { return DEVICE_NAMES[lang][kind] || kind; }

/** The HDR peak of this TV: [[text for the size or '', nits]]; several when the TV does not tell its size. */
function peaks() {
  const all = schema.models.find(m => m.key === model?.key)?.peak || [];
  const own = size ? all.filter(([from, to]) => size >= from && size <= to) : all;
  return own.map(([from, to, nits]) => [size || own.length < 2 ? '' : from === to ? ` (${from}″)` : ` (${from}–${to}″)`, nits]);
}

/** "1500 nits = 142 clicks"; without a known peak the guide's rule by eye. */
function forPeak(text, unknown) {
  const byEye = unknown || { en: 'until the symbol just disappears', de: 'bis das Symbol gerade verschwindet' }[lang];
  return peaks().map(([where, nits]) => text(nits) + where).join(', ') || byEye;
}

const STEPS = {
  en: {
    switch2: () => ['Resolution: Automatic, 120 Hz output: On, RGB range: Automatic', 'HDR output: Compatible software only',
      `Adjust HDR, press Y. Screen 1: ${forPeak(n => `${n} nits (${(n - 80) / 10} clicks from the minimum)`)}`,
      `Screen 2: ${forPeak(n => `${n < 900 ? 6 : 5} clicks from the minimum`)} (200 nits)`],
    ps5: () => ['Resolution and 120 Hz output: Automatic', 'HDR: On when supported. Deep color and RGB range: Automatic',
      `Adjust HDR. Screens 1 and 2: ${forPeak(n => `${PS5_CLICKS[n]} clicks from the minimum`)}`, 'Screen 3: minimum'],
    xbox: () => ['4K UHD, 120 Hz, color depth 10-bit, color space PC RGB', 'Allow HDR10 and Auto HDR: On. Allow YCC 4:2:2: Off. Dolby Vision for gaming: Off, because HDR10 is generally better',
      `Calibrate HDR for games. Minimum 0, both maximum values: ${forPeak(n => `${n} nits`)}`],
    pc: () => ['Windows: HDR and Auto HDR on, SDR content brightness 0 %, variable refresh rate on', 'Graphics driver: RGB, full range, 10 bit',
      `Windows HDR Calibration app. Minimum 0, both maximum values: ${forPeak(n => n > 2000 ? `2050 (stands for ${n} nits)` : `${n} nits`)}, saturation unchanged`,
      `RTX HDR instead of Auto HDR, if you want it. Peak: ${forPeak(n => `${n} nits`)}, middle grey 44, contrast +25, saturation −25`,
      'Limit the frame rate in the driver: 116 fps at 120 Hz, 138 at 144 Hz, 157 at 165 Hz. Vertical sync on in the driver, off in the game'],
    video: () => ['Do not give this input the icon “PC”: that turns off the film processing'],
    game: 'TV menu for this input, where your model has it: HDMI Deep Color 4K, VRR, ALLM and Quick Frame Transport on, Quick Media Switching off, Prevent Input Delay: Boost',
    pass444: kind => '4:4:4 Pass Through: on' + (kind === 'pc' ? '' : '. Leave it off if you also watch films on the console'),
    inGame: () => `In the game, if it asks: highest brightness ${forPeak(n => `${n} nits`, 'as calibrated on the device')}, paper white 203 nits`,
    hgig: 'The numbers are for HGiG, which this page sets in HDR. If the TV refuses it, set % instead.',
    bright: 'HDR games too dark in a bright room? Set Dynamic Tone Mapping to on, which is less accurate, and % on the device.',
    once: 'Once in the TV menu: turn off Adjust Logo Brightness, AI Picture Pro, AI Genre Selection and AI Brightness. Without the logo dimming, still images can burn in sooner.',
  },
  de: {
    switch2: () => ['Auflösung: Automatisch, 120-Hz-Ausgabe: Ein, RGB-Bereich: Automatisch', 'HDR-Ausgabe: Nur kompatible Software',
      `HDR anpassen, dann Y drücken. Bild 1: ${forPeak(n => `${n} Nits (${(n - 80) / 10} Klicks ab Minimum)`)}`,
      `Bild 2: ${forPeak(n => `${n < 900 ? 6 : 5} Klicks ab Minimum`)} (200 Nits)`],
    ps5: () => ['Auflösung und 120-Hz-Ausgabe: Automatisch', 'HDR: Ein, wenn unterstützt. Deep Color und RGB-Bereich: Automatisch',
      `HDR anpassen. Bild 1 und 2: ${forPeak(n => `${PS5_CLICKS[n]} Klicks ab Minimum`)}`, 'Bild 3: Minimum'],
    xbox: () => ['4K UHD, 120 Hz, Farbtiefe 10 Bit, Farbraum PC-RGB', 'HDR10 und Auto HDR: Ein. YCC 4:2:2 zulassen: Aus. Dolby Vision für Spiele: Aus, weil HDR10 meist besser ist',
      `HDR für Spiele kalibrieren. Minimum 0, beide Maximalwerte: ${forPeak(n => `${n} Nits`)}`],
    pc: () => ['Windows: HDR und Auto HDR an, Helligkeit für SDR-Inhalte 0 %, variable Bildwiederholrate an', 'Grafiktreiber: RGB, voller Bereich, 10 Bit',
      `App „Windows HDR Calibration“. Minimum 0, beide Maximalwerte: ${forPeak(n => n > 2000 ? `2050 (steht für ${n} Nits)` : `${n} Nits`)}, Sättigung unverändert`,
      `Wenn du RTX HDR statt Auto HDR willst. Spitze: ${forPeak(n => `${n} Nits`)}, Mittelgrau 44, Kontrast +25, Sättigung −25`,
      'Bildrate im Treiber begrenzen: 116 fps bei 120 Hz, 138 bei 144 Hz, 157 bei 165 Hz. VSync im Treiber an, im Spiel aus'],
    video: () => ['Gib diesem Eingang nicht das Symbol „PC“, das schaltet die Filmverarbeitung ab'],
    game: 'TV-Menü für diesen Eingang, soweit dein Modell es hat: HDMI Deep Color 4K, VRR, ALLM und Quick Frame Transport ein, Quick Media Switching aus, Eingabeverzögerung verhindern: Boost',
    pass444: kind => '4:4:4-Durchleitung: ein' + (kind === 'pc' ? '' : '. Lass sie aus, wenn du an der Konsole auch Filme schaust'),
    inGame: () => `Im Spiel, falls es danach fragt: höchste Helligkeit ${forPeak(n => `${n} Nits`, 'wie am Gerät kalibriert')}, Paper White 203 Nits`,
    hgig: 'Die Zahlen gelten mit HGiG, das diese Seite bei HDR setzt. Lehnt der TV es ab, stell stattdessen % ein.',
    bright: 'HDR-Spiele im hellen Raum zu dunkel? Stell Dynamic Tone Mapping auf Ein, das ist weniger genau, und am Gerät % ein.',
    once: 'Einmal im TV-Menü ausschalten: Logo-Helligkeit anpassen, KI-Bild, KI-Genreauswahl und KI-Helligkeit. Ohne die Logo-Abdunklung können Standbilder eher einbrennen.',
  },
};

/** The guide's value for tone mapping on or off: 4000 nits. The PS5 shows no nits, only clicks. */
function withoutHgig(kind) {
  const clicks = { switch2: 392, ps5: 25 }[kind], nits = { en: '4000 nits', de: '4000 Nits' }[lang];
  const word = { en: 'clicks from the minimum', de: 'Klicks ab Minimum' }[lang];
  return kind === 'ps5' ? `${clicks} ${word}` : clicks ? `${nits} (${clicks} ${word})` : nits;
}

/** "SDR ✓", "HDR 5", "Dolby Vision –" with the long form for screen readers and as a tooltip. */
function signalChip(s) {
  const name = { sdr: 'SDR', hdr: 'HDR', dolby: 'Dolby Vision' }[s.signal], forms = T.ui.differs;
  const n = s.differs?.length;
  const [mark, text] = !s.seen ? ['–', T.ui.notSeen] : s.mode ? ['!', T.ui.wrongMode] : !s.advised ? ['–', T.ui.noAdvice]
    : n ? [n, (forms[new Intl.PluralRules(lang).select(n)] || forms.other || forms.many).replace('%', n)] : ['✓', T.ui.adviceDone];
  const chip = el('span', { textContent: `${name} ${mark}`, title: text, ariaLabel: `${name}: ${text}` });
  chip.setAttribute('role', 'img');
  const good = mark === '✓', todo = mark === '!' || !!n;
  chip.style.cssText = `white-space:nowrap;font-size:13px;border:1px solid;border-radius:99px;padding:2px 9px;color:${good ? '#16a34a' : todo ? '#d97706' : 'var(--muted)'}`;
  return [chip, text, name];
}

function deviceRow(d) {
  const port = d.id.replace('_', ' '), row = el('details', { open: openDevices.has(d.id) });
  row.style.cssText = 'border-top:1px solid var(--line);padding:10px 0';
  row.ontoggle = () => row.open ? openDevices.add(d.id) : openDevices.delete(d.id);
  const head = el('summary'), line = el('span', {}, el('b', { textContent: d.label || port }),
    el('small', { textContent: `${port} · ${deviceName(d.kind)}${d.current ? ' · ' + T.ui.now : ''}` }));
  head.style.cssText = 'cursor:pointer';
  const box = el('span', {}, line);
  box.style.cssText = 'display:inline-flex;flex-wrap:wrap;align-items:center;gap:6px;width:calc(100% - 20px);vertical-align:middle';
  line.style.cssText = 'flex:1;min-width:130px';
  line.lastChild.style.cssText = 'display:block;color:var(--muted);font-size:12px';
  const chips = d.kind ? d.signals.map(signalChip) : [];
  box.append(...chips.map(([c]) => c)); head.append(box); row.append(head);

  const save = body => changing(row, async () => {
    await api('/api/device', { id: d.id, kind: d.kind, style: d.style, ...body });
    await show();
    status(T => T.ui.deviceSaved);
  }).then(() => { if (devices?.includes(d)) renderDevices(); });  // failed: show what is saved
  const choice = (title, hint, names, value, onchange) => {
    const sel = el('select', { ariaLabel: `${title} ${port}` });
    for (const [k, v] of Object.entries(names)) sel.append(el('option', { value: k, textContent: v, selected: k === value }));
    sel.onchange = () => onchange(sel.value);
    return el('div', { className:'row' }, el('span', { className:'k', textContent: title }, el('small', { textContent: hint })), sel);
  };
  row.append(choice(T.ui.device, d.guessed ? T.ui.guessedDevice : '', DEVICE_NAMES[lang], d.kind, kind => save({ kind, style: null })));
  if (d.style) row.append(choice(T.ui.style, T.ui.styleHint, { film: T.ui.film, game: T.ui.game }, d.style, style => save({ style })));

  const pass = d.style && pass444Row(d);
  if (pass) row.append(pass);

  if (d.kind) {
    const info = el('div', { className:'info-text' }), list = el('ul');
    list.style.cssText = 'margin:4px 0 0;padding-left:18px';
    chips.forEach(([, text, name], n) => {
      const li = el('li', { textContent: `${name}: ${text}` }), all = d.signals[n].differs || [];
      if (all.length && !d.signals[n].mode) {
        const sub = el('ul', {}, ...all.map(c => el('li', { textContent: changeText(c) })));
        sub.style.paddingLeft = '18px';
        li.append(sub);
      }
      list.append(li);
    });
    info.append(list);
    if (d.signals.some(s => !s.seen)) info.append(el('div', { textContent: T.ui.notSeenHint }));
    row.append(info);
    const steps = STEPS[lang][d.kind]?.() || [], gaming = !!d.style, own = el('div', { className:'info-text' });
    const todo = el('ol');
    todo.style.cssText = 'margin:4px 0;padding-left:20px';
    for (const s of [...steps, ...(gaming ? [STEPS[lang].inGame(), STEPS[lang].game, ...(pass444?.[d.id] === undefined ? [STEPS[lang].pass444(d.kind)] : [])] : [])]) todo.append(el('li', { textContent: s }));
    own.append(el('b', { textContent: T.ui.deviceSteps }), todo);
    if (gaming && d.kind !== 'console') own.append(...['hgig', 'bright'].map(t => el('div', { textContent: STEPS[lang][t].replace('%', withoutHgig(d.kind)) })));
    own.style.marginTop = '8px';
    row.append(own);
  }
  return row;
}

function renderDevices() {
  $('#devicesBox').hidden = !values || !devices?.length;
  if ($('#devicesBox').hidden || $('#devices').contains(document.activeElement) && document.activeElement.tagName === 'SELECT' && !changes) return;
  $('#devices').replaceChildren(...devices.map(deviceRow));
  $('#devices').firstChild.style.borderTop = '0';
  if (extras) return;  // then there are buttons for these
  const once = el('div', { className:'info-text', textContent: STEPS[lang].once });
  once.style.cssText = 'border-top:1px solid var(--line);padding:10px 0';
  $('#devices').append(once);
}

/** The picture mode the guide prefers for this device, then all its values. */
const perfect = () => changing($('#settings'), async () => {
  status(T => T.ui.changing);
  const res = await api('/api/perfect', {});
  await show();
  status(T => T.ui.applied + refusedNames(T, res.refused), !!res.refused?.length);
});

