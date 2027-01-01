// Puts the pages together: which one is shown, when it is drawn anew, and that it follows the TV.
import { S, differing, isChanging, isSending, page, show } from './core.js';
import { deviceView, devicesView } from './devices.js';
import { el, icon, unask } from './dom.js';
import { pairingNews, welcomeView } from './find.js';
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
// The end of holding can get lost (a menu, a drag, another window), so it also ends by itself.
const HOLD_MS = 15000;
let held = 0, listOpen = 0;
const holding = () => Date.now() - held < HOLD_MS;
addEventListener('pointerdown', e => {
  if (e.target.tagName === 'SELECT') listOpen = Date.now();
  else if (e.isPrimary && e.button === 0 && e.target.closest?.('button, input, summary, a')) held = Date.now();
}, true);
addEventListener('pointermove', e => { if (held) held = e.buttons ? Date.now() : 0; }, true);
for (const e of ['pointerup', 'pointercancel', 'contextmenu', 'dragend', 'change']) addEventListener(e, () => { held = 0; }, true);
addEventListener('blur', e => { if (e.target === window) held = 0; });
addEventListener('keydown', e => { if (e.target.tagName === 'SELECT') listOpen = Date.now(); }, true);
for (const e of ['change', 'focusout']) addEventListener(e, () => { listOpen = 0; }, true);
const inUse = () => holding() || isSending() || document.activeElement?.type === 'text' || document.activeElement?.tagName === 'SELECT' && Date.now() - listOpen < 15000;

let waiting;
/** force: the person asked for another page, so what is being typed or held does not matter. */
page.draw = force => {
  clearTimeout(waiting);
  if (!force && inUse()) { waiting = setTimeout(page.draw, 300); return; }
  if (force) unask();
  const [tab, sub] = route(), focus = document.activeElement?.dataset?.focus;
  const none = S.online === false && !S.tvs.length;
  const [head, left, right] = none ? welcomeView() : tab === 'devices' && sub ? deviceView(sub) : TABS[tab]();
  const one = S.tvs.find(t => t.id === S.tv);
  document.title = one && (one.name || S.tvs.length > 1) ? one.label : ui().title;
  const column = parts => { const kids = parts.flat().filter(Boolean); return kids.length > 0 && el('div', { class: 'column' }, kids); };
  $('#view').replaceChildren(head, el('div', { class: 'columns' }, column(left), column(right)));
  const todo = S.now?.signal !== false && (differing().length > 0 || S.advice?.mode);
  $('#nav').hidden = none;
  $('#nav').ariaLabel = ui().areas;
  $('#nav').replaceChildren(...Object.keys(TABS).map(k => el('button', { type: 'button', focus: 'tab ' + k, 'aria-current': k === tab ? 'page' : undefined, onclick: () => page.go(k) },
    el('span', { class: 'pill' }, icon(k), k === 'now' && todo && el('i', { class: 'dot' })), ui()[NAMES[k]])));
  if (focus) document.querySelector(`[data-focus="${CSS.escape(focus)}"]`)?.focus({ preventScroll: true });
};

// --- A word about what just happened; '' takes it away. An error stays until it is tapped or something else is said.
let hide;
page.say = (text, bad = false) => {
  clearTimeout(hide);
  if (!text) return $('#toast').replaceChildren();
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
    await pairingNews();
    if (lost) { lost = false; $('#toast').replaceChildren(); }
  } catch (e) {
    if (S.online === undefined) { S.error = e.message; page.draw(); }
    else if (!lost) page.say(ui().error + e.message, true);  // the last picture stays
    lost = true;
  } finally { reading = false; }
}
let next;
page.follow = () => {
  clearTimeout(next);
  next = setTimeout(live, (S.online || S.online === undefined || S.pairing?.status === 'waiting' ? LIVE_SECONDS : OFF_SECONDS) * 1000);
};
async function live() {
  if (document.visibilityState === 'visible' && !isChanging() && !holding()) await read();
  page.follow();
}
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && !isChanging()) read(); });

page.draw(true);
live();
