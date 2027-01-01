// One picture setting: its name and value, the control, and behind a tap on the name what it does, the pin and the lock.
import { S, call, change, page } from './core.js';
import { button, el, icon, small } from './dom.js';
import { T, labelName, optionName, ui } from './lang/index.js';

const PINS_KEY = 'tv-pins';  // in the order they were pinned, kept in this browser only
let pins = [];
try { pins = JSON.parse(localStorage.getItem(PINS_KEY)) || []; } catch { /* none */ }
export const pinned = () => pins.filter(k => S.values?.[k] !== undefined && (k in S.options || k === 'pictureMode' || k === 'soundMode'));

const open = new Set();  // `${place} ${key}` of the settings whose explanation is open

function togglePin(key) {
  pins = pins.includes(key) ? pins.filter(k => k !== key) : [...pins, key];
  try { localStorage.setItem(PINS_KEY, JSON.stringify(pins)); } catch { /* then only for now */ }
  page.draw();
}

export const setLock = (key, on, target) =>
  call(target, 'lock', { key, locked: on }, () => `${on ? ui().never : ui().unlock}: ${labelName(key)}`);

/** The values to choose from. On an HDR signal the TV offers only its HDR modes. */
function choices(key) {
  if (key === 'soundMode') return ['enum', S.schema.soundModes];
  if (key === 'pictureMode') return ['enum', Object.values(S.modes).find(m => m.includes(S.values.pictureMode)) || []];
  return S.options[key];
}

/** place: where on the page, since a pinned setting is on two of them. */
export function setting(key, place) {
  const [kind, ...spec] = choices(key), value = S.values[key], name = labelName(key), hint = T().labels[key]?.[1];
  const mode = key === 'pictureMode', advised = mode ? S.advice?.mode : S.advice?.values[key];
  const isLocked = S.locked.includes(key), off = advised !== undefined && advised !== null && String(advised) !== String(value);
  const id = `${place} ${key}`, isOpen = open.has(id), focus = `set ${id}`;
  const box = el('div', { class: 'set' });
  const now = el('b', { class: off ? 'off' : '' }, optionName(key, value));
  const head = el('button', { type: 'button', class: 'name', 'aria-expanded': String(isOpen), focus: focus + ' name',
    onclick: () => { isOpen ? open.delete(id) : open.add(id); page.draw(); } },
  el('span', {}, name, isLocked && icon('lock'), small(hint)), now);

  let control;
  if (kind === 'range') {
    control = el('input', { type: 'range', min: spec[0], max: spec[1], value, 'aria-label': name, focus: focus + ' control' });
    control.oninput = () => { now.textContent = optionName(key, control.value); };
    control.onchange = () => change(key, control.value, box);
  } else if (spec[0].length === 2 && ['on', 'off', value].every(o => spec[0].includes(o))) {
    control = el('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(value === 'on'), 'aria-label': name,
      focus: focus + ' control', onclick: () => change(key, value === 'on' ? 'off' : 'on', box) });
  } else {
    const all = spec[0].includes(value) ? spec[0] : [value, ...spec[0]];
    control = el('select', { 'aria-label': name, focus: focus + ' control' },
      all.map(o => el('option', { value: o, selected: o === value }, optionName(key, o))));
    control.onchange = () => change(key, control.value, box);
  }
  const isSwitch = control.className === 'switch';
  box.append(...(isSwitch ? [el('div', { class: 'line' }, head, control)] : [head, control]));
  if (off) box.append(small(ui().advised + optionName(key, advised)));
  if (isOpen) {
    const text = T().info[key] && el('div');
    if (text) text.innerHTML = T().info[key];  // our own text, never the TV's
    box.append(el('div', { class: 'more' }, text, el('div', { class: 'chips' },
      off && !mode && button(ui().setTo.replace('%', () => optionName(key, advised)), () => change(key, advised, box)),
      button(pins.includes(key) ? ui().unpin : ui().pin, () => togglePin(key), { focus: focus + ' pin' }),
      key in S.options && button(isLocked ? ui().unlock : ui().lock, () => setLock(key, !isLocked, box), { focus: focus + ' lock' }))));
  }
  return box;
}
