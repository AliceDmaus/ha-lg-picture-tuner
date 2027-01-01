// Puts the pages together: which one is shown, when it is drawn anew, and that it follows the TV.
import { S, differing, isChanging, page, show } from './core.js';
import { deviceView, devicesView } from './devices.js';
import { el, icon } from './dom.js';
import { ui } from './lang/index.js';
import { nowView } from './now.js';
import { pictureView } from './picture.js';
import { tvView } from './tv.js';

const TABS = { now: nowView, picture: pictureView, devices: devicesView, tv: tvView };
const NAMES = { now: 'tabNow', picture: 'tabPicture', devices: 'tabDevices', tv: 'tabTv' };
const LIVE_SECONDS = 2, OFF_SECONDS = 30;  // a TV in standby refuses for longer when it is asked often
const $ = s => document.querySelector(s);

// --- Where we are: "#picture", "#devices/HDMI_1". A device is a step forward, so the phone's back button leaves it.
const route = () => { const [tab, sub] = location.hash.slice(1).split('/'); return [tab in TABS ? tab : 'now', sub && decodeURIComponent(sub)]; };
page.go = (tab, sub) => {
  history[sub ? 'pushState' : 'replaceState'](sub ? { sub } : null, '', `#${tab}${sub ? '/' + encodeURIComponent(sub) : ''}`);
  page.draw(true);
  scrollTo(0, 0);
};
page.back = () => history.state?.sub ? history.back() : page.go('devices');
addEventListener('popstate', () => { page.draw(true); scrollTo(0, 0); });

// --- While the person holds a slider, has a list open or types, the page must not be drawn anew.
let holding = false, listOpen = 0;
addEventListener('pointerdown', e => { holding = true; if (e.target.tagName === 'SELECT') listOpen = Date.now(); }, true);
for (const e of ['pointerup', 'pointercancel']) addEventListener(e, () => { holding = false; }, true);
addEventListener('keydown', e => { if (e.target.tagName === 'SELECT') listOpen = Date.now(); }, true);
for (const e of ['change', 'focusout']) addEventListener(e, () => { listOpen = 0; }, true);
const inUse = () => holding || document.activeElement?.type === 'text' || document.activeElement?.tagName === 'SELECT' && Date.now() - listOpen < 15000;

let waiting;
/** force: the person asked for another page, so what is being typed or held does not matter. */
page.draw = force => {
  clearTimeout(waiting);
  if (!force && inUse()) { waiting = setTimeout(page.draw, 300); return; }
  const [tab, sub] = route(), focus = document.activeElement?.dataset?.focus;
  const [head, left, right] = tab === 'devices' && sub ? deviceView(sub) : TABS[tab]();
  const one = S.tvs.find(t => t.id === S.tv);
  document.title = one && (one.name || S.tvs.length > 1) ? one.label : ui().title;
  const column = parts => { const kids = parts.flat().filter(Boolean); return kids.length > 0 && el('div', { class: 'column' }, kids); };
  $('#view').replaceChildren(head, el('div', { class: 'columns' }, column(left), column(right)));
  const todo = S.now?.signal !== false && (differing().length > 0 || S.advice?.mode);
  $('#nav').ariaLabel = ui().areas;
  $('#nav').replaceChildren(...Object.keys(TABS).map(k => el('button', { type: 'button', focus: 'tab ' + k, 'aria-current': k === tab ? 'page' : undefined, onclick: () => page.go(k) },
    el('span', { class: 'pill' }, icon(k), k === 'now' && todo && el('i', { class: 'dot' })), ui()[NAMES[k]])));
  if (focus) document.querySelector(`[data-focus="${CSS.escape(focus)}"]`)?.focus({ preventScroll: true });
};

// --- A word about what just happened. An error stays until it is tapped or something else is said.
let hide;
page.say = (text, bad = false) => {
  clearTimeout(hide);
  const t = el('button', { type: 'button', class: bad ? 'bad' : '', onclick: () => t.remove() }, text);
  $('#toast').setAttribute('role', bad ? 'alert' : 'status');
  $('#toast').replaceChildren(t);
  if (!bad) hide = setTimeout(() => t.remove(), 3500);
};

// --- Follows the TV while the page is visible.
let reading = false, lost = false;
async function read() {
  if (reading) return;
  reading = true;
  try {
    await show();
    if (lost) { lost = false; $('#toast').replaceChildren(); }
  } catch (e) {
    if (S.online === undefined) { S.error = e.message; page.draw(); }
    else if (!lost) page.say(ui().error + e.message, true);  // the last picture stays
    lost = true;
  } finally { reading = false; }
}
async function live() {
  if (document.visibilityState === 'visible' && !isChanging() && !holding) await read();
  setTimeout(live, (S.online || S.online === undefined ? LIVE_SECONDS : OFF_SECONDS) * 1000);
}
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && !isChanging()) read(); });

page.draw(true);
live();
