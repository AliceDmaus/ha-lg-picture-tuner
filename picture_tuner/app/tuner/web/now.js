// "Now": what is on, whether its picture is as advised, and what one needs every day.
import { S, api, call, changing, currentDevice, differing, say, show, signalOf } from './core.js';
import { button, card, el, fold, icon, mainButton, note, row, small, sureButton, unask } from './dom.js';
import { SIGNALS, T, labelName, optionName, ui } from './lang/index.js';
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
  const signal = signalOf(S.values.pictureMode);
  const rows = S.presets.map(p => {
    const fits = p.signals.includes(signal);
    const hint = [p.signals.map(s => SIGNALS[s]).join(', '), p.active ? ui().active : !fits && ui().notForSignal.replace('%', SIGNALS[signal])].filter(Boolean).join(' · ');
    const r = row(p.name, hint, [
      button(ui().load, () => presetCall(r, { do: 'load', name: p.name }, ui().presetLoaded), { disabled: !fits, 'aria-label': `${ui().load}: ${p.name}`, focus: 'load ' + p.name }),
      sureButton('delete ' + p.name, ui().erase, ui().really, () => presetCall(r, { do: 'delete', name: p.name }, ui().presetDeleted))]);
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
  return card(ui().presets, note(ui().presetsText), rows, line);
}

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

function detailsCard() {
  const { now, values: v } = S, input = now?.input && S.inputs?.find(i => i.id === 'HDMI_' + now.input.port);
  const out = now?.soundOutput && (T().soundOutputs[now.soundOutput] || now.soundOutput)
    + (now.soundOutput === 'external_arc' && now.arcDevice ? ', ' + now.arcDevice : '');
  const key = v.pictureMode && signalOf(v.pictureMode) === 'hdr' ? 'hdrDynamicToneMapping' : 'gamma';
  const rows = [[labelName('colorGamut'), v.colorGamut && optionName('colorGamut', v.colorGamut)], [labelName(key), v[key] && optionName(key, v[key])],
    [ui().pcMode, input && (input.icon === 'pc' ? ui().on : ui().off), ui().pcModeHint],
    [labelName('soundMode'), v.soundMode && optionName('soundMode', v.soundMode)], [ui().soundTo, out]];
  return card(ui().details, rows.filter(([, value]) => value).map(([k, value, hint]) => row(k, hint, el('span', { class: 'v' }, value))), now?.input && frameRow());
}

export function nowView() {
  if (!S.online) {
    const waiting = S.online === undefined && !S.error;
    return [title(ui().tabNow), [el('section', { class: 'card hero' }, el('div', { class: 'in' }, el('p', { class: 'big' }, waiting ? ui().loading : ui().offTitle),
      !waiting && note(S.error ? ui().error + S.error : ui().offText)))], []];
  }
  const pins = pinned();
  return [title(ui().tabNow), [S.error && card('', note(ui().partial + S.error)), hero(), roomCard(),
    pins.length > 0 && card(ui().pinned, pins.map(k => setting(k, 'now')))], [S.values.pictureMode && presetsCard(), detailsCard()]];
}
