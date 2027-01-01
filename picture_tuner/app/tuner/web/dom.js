// Building the page: text always goes in as text, so a name from the TV can never become markup.
import { ui } from './lang/index.js';

/** el('button', { class, onclick, 'aria-label', focus }, children…). focus: a name by which the focus survives a redraw. */
export function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null) continue;
    if (k === 'class') e.className = v;
    else if (k === 'focus') e.dataset.focus = v;
    else if (k.includes('-') || k === 'role' || k === 'for') e.setAttribute(k, v);
    else e[k] = v;
  }
  e.append(...kids.flat(3).filter(k => k !== undefined && k !== null && k !== false && k !== ''));
  return e;
}

const ICONS = {
  now: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M9 10l2 2 4-4"/>',
  picture: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
  devices: '<path d="M7 8h10a5 5 0 0 1 4.6 7l-.6 1.4a2 2 0 0 1-3.3.5L16 15H8l-1.7 1.9a2 2 0 0 1-3.3-.5L2.4 15A5 5 0 0 1 7 8zM8 10.5v2M7 11.5h2M16 11.500h.01"/>',
  tv: '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M7 21h10"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  next: '<path d="M9 5l7 7-7 7"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
};
export function icon(name) {
  const s = el('span', { class: 'icon', 'aria-hidden': 'true' });
  s.innerHTML = `<svg viewBox="0 0 24 24">${ICONS[name]}</svg>`;
  return s;
}

export const card = (title, ...kids) => el('section', { class: 'card' }, title && el('h2', {}, title), ...kids);
export const note = text => el('p', {}, text);
export const small = text => text && el('small', {}, text);
export const row = (title, hint, control, props = {}) => el('div', { class: 'row', ...props }, el('span', { class: 'k' }, title, small(hint)), control);
export const button = (text, onclick, props = {}) => el('button', { type: 'button', class: 'small', onclick, ...props }, text);
export const mainButton = (text, onclick, props = {}) => el('button', { type: 'button', class: 'main', onclick, ...props }, text);

/** options: { value: text }. */
export function select(name, options, value, onchange, props = {}) {
  const s = el('select', { 'aria-label': name, focus: 'select ' + name, ...props },
    Object.entries(options).map(([v, text]) => el('option', { value: v, selected: v === value }, text)));
  s.onchange = () => onchange(s.value, s);
  return s;
}

export function toggle(name, on, onchange, props = {}) {
  return el('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(on), 'aria-label': name,
    focus: 'switch ' + name, onclick: e => onchange(!on, e.currentTarget), ...props });
}

/** A few choices side by side. options: [[value, text, badge]]. */
export function segments(name, options, value, onchoose) {
  return el('div', { class: 'seg', role: 'group', 'aria-label': name }, options.map(([v, text, badge]) =>
    el('button', { type: 'button', 'aria-pressed': String(v === value), focus: `seg ${name} ${v}`, onclick: e => onchoose(v, e.currentTarget) },
      text, badge ? el('span', { class: 'badge' }, badge) : '')));
}

export const list = items => el('ol', { class: 'steps' }, items.map(([title, detail]) => el('li', {}, title, small(detail))));

const folds = new Map();  // what the person opened or closed, kept across redraws
export function fold(id, summary, open, ...kids) {
  const d = el('details', { open: folds.get(id) ?? open }, el('summary', {}, summary), ...kids);
  d.ontoggle = () => folds.set(id, d.open);
  return d;
}

let asking = '', timer, calm;  // the button that waits for its second tap, and how to give it its own text back
/** Takes the question back: the time is up, or what it was about has changed. */
export function unask() {
  if (!asking) return;
  clearTimeout(timer);
  asking = '';
  calm();
}
/** A button that asks once more in its own text; without a second tap it goes back. needed: whether to ask at all. */
export function sureButton(id, text, question, work, needed = () => true) {
  const b = button(asking === id ? question : text, () => {
    if (asking !== id && needed()) {
      unask();
      asking = id; b.textContent = question;
      calm = () => {
        const now = document.querySelector(`[data-focus="${CSS.escape(id)}"]`);  // it may have been drawn anew
        if (now) now.textContent = text;
      };
      timer = setTimeout(unask, 5000);
      return;
    }
    unask();
    return work(b);
  }, { focus: id });
  return b;
}

/** The heading of a page. extra: what stands at its right; back: where the arrow goes. */
export const heading = (title, extra, back) => el('header', { class: 'top' },
  back && el('button', { type: 'button', class: 'back', 'aria-label': ui().back, onclick: back }, icon('back')), el('h1', {}, title), extra);
