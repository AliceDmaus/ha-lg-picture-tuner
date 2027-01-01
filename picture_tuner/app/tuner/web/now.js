// "Now": what is on, whether its picture is as advised, and what one needs every day.
import { S, api, call, changing, currentDevice, differing, page, say, show, signalOf } from './core.js';
import { chips } from './devices.js';
import { button, card, el, fold, icon, mainButton, note, row, sureButton, unask } from './dom.js';
import { unpairedCard } from './find.js';
import { SIGNALS, labelName, optionName, ui } from './lang/index.js';
import { pinned, setLock, setting } from './settings.js';
import { modelSelect, title } from './tv.js';

const APPS = { netflix: 'Netflix', 'youtube.leanback.v4': 'YouTube', amazon: 'Prime Video', 'com.disney.disneyplus-prod': 'Disney+',
  'com.webos.app.livetv': 'Live TV', 'com.webos.app.home': 'Home' };
const count = (n, one, many) => n === 1 ? one : many.replace('%', n);

/** Eleven steps from black to white, as on a test picture. */
const wedge = () => el('div', { class: 'wedge', 'aria-hidden': 'true' },
  Array.from({ length: 11 }, (_, n) => { const i = el('i'); i.style.background = `rgb(${Array(3).fill(Math.round(n * 25.5))})`; return i; }));

const changeRow = ([key, from, to], lock) => el('li', {}, el('span', {}, labelName(key)),
  el('span', { class: 'change' }, el('s', {}, optionName(key, from)), ' → ', el('b', {}, optionName(key, to))),
  lock && el('button', { type: 'button', class: 'lock', title: `${ui().lock}: ${labelName(key)}`, 'aria-label': `${ui().lock}: ${labelName(key)}`,
    onclick: e => setLock(key, true, e.currentTarget.closest('li')) }, icon('lock')));
const changeList = (changes, lock) => el('ul', { class: 'changes' }, changes.map(c => changeRow(c, lock)));

const applyText = { done: () => ui().applied, undone: () => ui().undone };
const act = (path, text) => e => call(e.currentTarget.closest('.card'), path, {}, text);

function verdict() {
  const a = S.advice, wanted = differing(), n = wanted.length, mode = a?.mode;
  const big = (text, kind) => el('p', { class: 'big ' + (kind || '') }, text);
  const apply = act('recommend/apply', applyText.done);
  if (!S.model?.key) return [big(ui().modelNeeded), note(ui().modelNeededText), modelSelect()];
  if (mode) {
    const name = optionName('pictureMode', mode);
    return [big(ui().otherMode, 'todo'), note(ui().otherModeText.replace('%', name)),
      mainButton(ui().switchMode.replace('%', name), act('perfect', applyText.done), { focus: 'perfect' }),
      n > 0 && fold('here', count(n, ui().hereOne, ui().hereMany), false, button(ui().applyHere, apply, { focus: 'apply' }), changeList(wanted, true))];
  }
  if (!a || !Object.keys(a.values).length) return [big(ui().noAdviceTitle), note(ui().noAdviceText)];
  if (!n) return [big(ui().perfect, 'ok'), note(ui().perfectText)];
  return [big(count(n, ui().offOne, ui().offMany), 'todo'), mainButton(ui().applyAll, apply, { focus: 'apply' }), note(ui().willChange),
    changeList(wanted, true)];
}

function hero() {
  const input = S.now?.input, mode = S.values.pictureMode, signal = S.now?.signal !== false;
  const name = input ? currentDevice()?.label || input.name : APPS[S.now?.app] || S.now?.app || '';
  const after = !!S.advice?.undo && [button(ui().undo, act('recommend/undo', applyText.undone), { focus: 'undo' }),
    S.advice.changed.length > 0 && fold('changed', ui().wasChanged, true, changeList(S.advice.changed))];
  const body = [verdict(), after, S.locked.length > 0 && note(`${ui().never}: ${S.locked.map(labelName).join(', ')}`)];
  return el('section', { class: 'card hero' }, wedge(), el('div', { class: 'in' },
    el('div', { class: 'source' }, el('b', {}, name), input && el('span', {}, `HDMI ${input.port}`),
      signal && mode && el('span', { class: 'chip' }, SIGNALS[signalOf(mode)]), signal && mode && el('span', {}, optionName('pictureMode', mode))),
    signal ? body : [el('p', { class: 'big' }, ui().noSignal), note(ui().noSignalText), fold('anyway', ui().showAnyway, false, body)]));
}

function roomCard() {
  return S.room && card(ui().room, note(ui().roomText), el('div', { class: 'seg', role: 'group', 'aria-label': ui().room }, ['dark', 'bright'].map(r =>
    el('button', { type: 'button', 'aria-pressed': String(S.room.now === r), focus: 'room ' + r,
      onclick: e => call(e.currentTarget.parentNode, 'room', { room: r }, () => `${ui().room}: ${ui()[r]}`) }, `${ui()[r]}, ${S.room[r]}`))));
}

let presetName = '';  // typed but not saved yet, kept across redraws
const cleanName = () => presetName.trim().replace(/\s+/g, ' ');

function presetCall(target, body, text) {
  return changing(target, async () => {
    say(ui().changing);
    const res = await api('preset', body);
    if (res.exists) return say(`${ui().overwrite} ${body.name}`, true);
    if (body.do === 'save') presetName = '';
    await show();
    say(text + body.name + (res.refused?.length ? `. ${ui().refused}${res.refused.map(labelName).join(', ')}` : ''), !!res.refused?.length);
  });
}

function presetsCard() {
  const signal = signalOf(S.values.pictureMode), fits = p => p.signals.includes(signal);
  const load = p => button(p.name, e => presetCall(e.currentTarget.closest('.card'), { do: 'load', name: p.name }, ui().presetLoaded),
    { disabled: !fits(p), 'aria-pressed': String(!!p.active), 'aria-label': `${ui().load}: ${p.name}`, focus: 'load ' + p.name });
  const rows = S.presets.map(p => {
    const r = row(p.name, [p.signals.map(s => SIGNALS[s]).join(', '), !fits(p) && ui().notForSignal.replace('%', SIGNALS[signal])].filter(Boolean).join(' · '),
      sureButton('delete ' + p.name, ui().erase, ui().really, () => presetCall(r, { do: 'delete', name: p.name }, ui().presetDeleted)));
    return r;
  });
  const name = el('input', { type: 'text', maxLength: 40, value: presetName, placeholder: ui().presetExample, autocomplete: 'off', enterKeyHint: 'done',
    'aria-label': ui().presetName, focus: 'preset name' });
  const taken = () => S.presets.some(p => p.name === cleanName() && p.signals.includes(signal));
  const save = sureButton('preset save ' + signal, ui().save, ui().overwrite, () => {
    if (!cleanName()) return name.focus();
    name.blur();
    return presetCall(line, { do: 'save', name: cleanName(), replace: taken() }, ui().presetSaved);
  }, taken);
  name.oninput = () => { presetName = name.value; unask(); };  // the question was about the other name
  name.onkeydown = e => { if (e.key === 'Enter') save.click(); };
  const line = el('div', { class: 'row' }, name, save);
  return card(ui().presets, S.presets.length > 0 && el('div', { class: 'chips profiles' }, S.presets.map(load)),
    fold('presets', S.presets.length ? ui().managePresets : ui().firstPreset, false, note(ui().presetsText), line, rows));
}

/** What is open at the devices that are not on; each leads to its page. */
function othersCard() {
  const open = S.devices.filter(d => !d.current && d.kind && d.signals.some(s => s.mode || s.differs?.length));
  return open.length > 0 && card(ui().alsoOpen, open.map(d => el('button', { type: 'button', class: 'row link', focus: 'open ' + d.id, onclick: () => page.go('devices', d.id) },
    el('span', { class: 'k' }, d.label || d.id.replace('_', ' ')), chips(d, true), icon('next'))));
}

export function nowView() {
  if (S.unpaired) return [title(ui().tabNow), [unpairedCard()], []];
  if (!S.online) {
    const waiting = S.online === undefined && !S.error;
    return [title(ui().tabNow), [el('section', { class: 'card hero' }, el('div', { class: 'in' }, el('p', { class: 'big' }, waiting ? ui().loading : ui().offTitle),
      !waiting && note(S.error ? ui().error + S.error : ui().offText)))], []];
  }
  const pins = pinned();
  return [title(ui().tabNow), [S.error && card('', note(ui().partial + S.error)), hero()], [roomCard(),
    pins.length > 0 && card(ui().pinned, pins.map(k => setting(k, 'now'))), S.values.pictureMode && presetsCard(), othersCard()]];
}
