// "Devices": what is connected to each input, whether its picture fits, and a page of its own for each.
import { S, api, call, changing, latest, page, say, show } from './core.js';
import { button, card, el, heading, icon, list, mainButton, note, row, segments, select, small, toggle } from './dom.js';
import { SIGNALS, T, deviceName, extraName, extraText, extraValue, labelName, optionName, ui } from './lang/index.js';
import { DRIVERS, notesFor, stepsFor } from './steps.js';
import { title } from './tv.js';

const port = d => d.id.replace('_', ' ');
let driver = 'NVIDIA';

function chip(s) {
  const n = s.differs?.length, [text, kind] = !s.seen ? [ui().notSeen, ''] : s.mode ? [ui().wrongMode, 'todo'] : !s.advised ? [ui().noAdvice, '']
    : n ? [n === 1 ? ui().open : ui().openMany, 'todo'] : [ui().fits, 'ok'];
  return el('span', { class: 'chip ' + kind }, text.replace('%', SIGNALS[s.signal]).replace('#', n));
}
/** open: only the signals where something differs. */
export const chips = (d, open) => el('span', { class: 'chips' }, d.kind ? d.signals.filter(s => !open || s.mode || s.differs?.length).map(chip)
  : el('span', { class: 'chip' }, ui().noDevice));

export function devicesView() {
  return [title(ui().tabDevices), [S.devices.length ? S.devices.map(d => el('button', { type: 'button', class: 'card device', focus: 'device ' + d.id,
    onclick: () => page.go('devices', d.id) },
  el('span', { class: 'line' }, el('span', { class: 'k' }, el('b', {}, d.label || port(d)),
    small([port(d), d.kind && deviceName(d.kind) !== d.label && deviceName(d.kind), d.current && ui().now].filter(Boolean).join(', '))), icon('next')), chips(d)))
    : card('', note(S.online === undefined ? ui().loading : ui().noDevicesYet))], []];
}

/** LG's own display of frame rate, VRR and resolution: the TV does not tell them to this page. */
function frameRow() {
  const on = !S.frameInfo;
  const r = row(ui().frameInfo, ui().frameHint, button(on ? ui().showOnTv : ui().hideOnTv, () => changing(r, async () => {
    say(ui().working);
    await api('action', { action: on ? 'frame_info' : 'frame_info_off' });
    await new Promise(done => setTimeout(done, 700));  // the TV opens and closes it with a delay
    await show();
    say(on ? ui().frameSent : ui().frameGone);
  }), { focus: 'frame info' }));
  return r;
}

function setupCard(d) {
  const save = (body, target) => call(target.closest('.row'), 'device', { id: d.id, kind: d.kind, style: d.style, ...body }, () => ui().deviceSaved);
  const disabled = !S.online, now = S.pass444?.[d.id];
  const kinds = { '': T().devices[''], ...T().devices };
  return card('', el('div', { class: 'row' }, chips(d)),
    row(ui().device, d.guessed && ui().guessedDevice, select(ui().device, kinds, d.kind, (kind, s) => save({ kind, style: null }, s), { disabled })),
    d.style && row(ui().style, ui().styleHint, select(ui().style, { film: ui().film, game: ui().game }, d.style, (style, s) => save({ style }, s), { disabled })),
    d.style && now !== undefined && row(ui().pass444, d.kind === 'pc' ? ui().pass444Pc : ui().pass444Film, toggle(ui().pass444, now, (on, b) =>
      call(b.closest('.row'), 'pass444', { id: d.id, on }, () => `${ui().done}${ui().pass444} = ${on ? ui().on : ui().off}`, () => ui().pass444))),
    d.current && frameRow(), !d.kind && note(ui().noDeviceText));
}

function differsCard(d) {
  const wrong = d.signals.filter(s => s.seen && (s.mode || s.differs.length)), unseen = d.signals.some(s => !s.seen);
  if (!d.kind || !wrong.length && !unseen) return null;
  return card(wrong.length ? ui().differsTitle : '', wrong.map(s => el('div', { class: 'row' }, el('span', { class: 'k' }, el('b', {}, SIGNALS[s.signal]),
    s.mode ? small(ui().advised + optionName('pictureMode', s.mode))
      : s.differs.map(([k, from, to]) => small(`${labelName(k)}: ${optionName(k, from)} → ${optionName(k, to)}`))))),
  wrong.length > 0 && (d.current ? el('div', { class: 'row' }, button(ui().seeNow, () => page.go('now'))) : note(ui().startIt)),
  unseen && note(ui().notSeenHint));
}

const sendExtras = (target, values) => call(target, 'extra', { values }, () => ui().sent + extraText(values));

const sendExtra = (target, key, value) => latest('extra ' + key, value, newest => sendExtras(target, { [key]: newest }));

/** A setting the TV does not tell: what was sent last, or a dash. */
export function extraSetting(key, spec, advised, hint) {
  const last = S.extras.sent[key], known = last !== undefined, name = extraName(key), box = el('div', { class: 'set' });
  const value = el('b', {}, known ? extraValue(key, last) : '–');
  let control;
  if (spec[0] === 'enum') {
    control = el('select', { 'aria-label': name, focus: 'extra ' + key }, !known && el('option', { value: '', disabled: true, selected: true }, '–'),
      spec[1].map(o => el('option', { value: o, selected: o === last }, extraValue(key, o))));
    control.onchange = () => sendExtra(box, key, control.value);
  } else {
    control = el('input', { type: 'range', min: spec[1], max: spec[2], value: known ? last : advised, class: known ? '' : 'unknown', 'aria-label': name, focus: 'extra ' + key });
    control.oninput = () => { value.textContent = control.value; control.className = ''; };
    control.onchange = () => sendExtra(box, key, +control.value);
  }
  box.append(el('div', { class: 'name' }, el('span', {}, name), value), control,
    small(`${ui().sentLast}${known ? extraValue(key, last) : '–'} · ${ui().advised}${extraValue(key, advised)}`), small(hint) || '');
  return box;
}

function gameCard(d) {
  if (!d.style) return null;
  if (!d.current || !S.extras) return card(ui().gameMenu, note(ui().gameMenuOff));
  if (!S.extras.game.length) return null;
  const guide = Object.fromEntries(S.extras.game.map(g => [g.key, g.advice]));
  return card(ui().gameMenu, note([ui().gameMenuHint, ui().gameMenuInput, S.extras.sure ? '' : ui().notSure].join(' ')),
    mainButton(ui().sendGuide, e => sendExtras(e.currentTarget.closest('.card'), guide), { focus: 'send guide' }),
    S.extras.game.map(g => extraSetting(g.key, g.spec, g.advice, g.key === 'gameGenre' && ui().genreNote)));
}

export function deviceView(id) {
  const d = S.devices.find(x => x.id === id);
  if (!d) return devicesView();
  const asks444 = d.style && S.pass444?.[d.id] === undefined, steps = stepsFor(d, asks444);
  return [heading(d.label || port(d), el('small', {}, port(d) + (d.current ? ', ' + ui().now : '')), page.back), [
    setupCard(d), differsCard(d), gameCard(d)], [
    d.kind === 'pc' && card(ui().driver, segments(ui().driver, Object.keys(DRIVERS).map(k => [k, k]), driver, k => { driver = k; page.draw(); }), list(DRIVERS[driver])),
    steps.length > 0 && card(ui().steps, list(steps), notesFor(d).map(note))]];
}

export function careCard() {
  if (!S.extras) return card(ui().care, note(ui().careOff));
  const { ai, sent, logo } = S.extras, known = Object.keys(ai).every(k => sent[k] !== undefined);
  return card(ui().care, el('div', { class: 'row' }, el('span', { class: 'k' }, ui().aiOff, small(ui().aiText),
    small(ui().sentLast + (known ? extraText(Object.fromEntries(Object.keys(ai).map(k => [k, sent[k]]))) : '–'))),
  button(ui().turnOff, e => sendExtras(e.currentTarget.closest('.row'), ai), { focus: 'ai off' })),
  extraSetting('logoLuminanceAdjust', logo, 'off', ui().logoHint));
}
