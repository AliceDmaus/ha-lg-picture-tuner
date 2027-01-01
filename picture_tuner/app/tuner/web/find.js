// Finding a TV and connecting it: the first one, one more, or one that has a new address or forgot this app.
import { S, api, chooseTv, page, say } from './core.js';
import { button, card, el, fold, heading, mainButton, note, row, segments, small } from './dom.js';
import { LANGS, lang, setLang, ui } from './lang/index.js';

const IP = /^(\d{1,3}\.){3}\d{1,3}$/;
const typed = new Map();  // address typed but not used yet, by TV; '' for a new one
let found, searching = false;
let watching = false;     // whether this page is waiting for the answer
let failed;               // { tv, text } of the last attempt

const errorText = p => ({ silent: ui().pairSilent, timeout: ui().pairTimeout, busy: ui().pairBusy, refused: ui().pairRefused })[p.error] || ui().failed + p.text;

/** tv: the one in the list that is at this address now; none for a new TV. */
export async function connect(address, tv) {
  const ip = address.trim();
  document.activeElement?.blur();  // the page is not drawn anew while somebody types
  if (!IP.test(ip)) return say(ui().badAddress, true);
  if (S.tvs.some(t => t.ip === ip && t.id !== tv)) return say(ui().addressTaken, true);
  failed = undefined;
  say('');
  try {
    S.pairing = (await api('pair', { ip, new: !tv })).pairing;
    watching = true;
  } catch (e) { say(ui().failed + e.message, true); }
  page.draw();
  page.follow();
}

/** After each reading: has the TV that is being connected answered? */
export async function pairingNews() {
  const p = S.pairing;
  if (p?.status === 'waiting') watching = true;  // also when the page was opened anew meanwhile
  if (!watching || !p || p.status === 'waiting') return;
  watching = false;
  if (p.status === 'done') {
    typed.clear();
    found = undefined;
    await chooseTv(p.tv);
    say(ui().connected);
  } else {
    failed = { tv: p.tv, text: errorText(p) };
    page.draw();
  }
}

async function search() {
  searching = true; found = failed = undefined;
  page.draw();
  try { found = (await api('find', {})).found; }
  catch (e) { say(ui().failed + e.message, true); }
  searching = false;
  page.draw();
}

/** How connecting goes, where it was started; undefined when there is nothing to say. */
export function pairStatus(tv = null) {
  if (S.pairing?.status === 'waiting') {
    return S.pairing.tv === tv && el('div', { class: 'more status', role: 'status' }, el('b', {}, ui().lookAtTv), el('div', {}, ui().lookAtTvText));
  }
  return failed?.tv === tv && el('div', { class: 'more status bad', role: 'alert' }, failed.text);
}
const busy = () => S.pairing?.status === 'waiting';

/** The line to type an address in. tv: whose address it is; none for a new TV. */
export function addressRow(hint, action, tv) {
  const key = tv?.id || '', go = () => connect(input.value, tv?.id);
  const input = el('input', { type: 'text', inputMode: 'decimal', maxLength: 15, value: typed.get(key) ?? tv?.ip ?? '', placeholder: '192.168.1.50', autocomplete: 'off',
    enterKeyHint: 'go', 'aria-label': tv ? ui().address : ui().newAddress, focus: 'address ' + key, disabled: busy() });
  input.oninput = () => typed.set(key, input.value);
  input.onkeydown = e => { if (e.key === 'Enter') go(); };
  return el('div', { class: 'address' }, el('span', {}, ui().address, small(hint)), el('div', { class: 'line' }, input,
    button(action, go, { disabled: busy(), focus: 'connect ' + key })));
}

function foundRow({ ip, tv }) {
  const known = S.tvs.find(t => t.id === tv), one = S.tvs.find(t => t.id === S.tv);
  if (known) return row(known.label, ip, el('span', { class: 'v' }, ui().inList));
  // The one shown does not answer, and there is a TV nobody knows: most likely it has a new address.
  const moved = one && S.online === false;
  return el('div', { class: 'row found' }, el('span', { class: 'k' }, 'LG TV', small(ip)), el('span', { class: 'chips' },
    moved && button(ui().thisIs.replace('%', () => one.label), () => connect(ip, one.id), { disabled: busy() }),
    button(moved ? ui().newTv : ui().connect, () => connect(ip), { disabled: busy() })));
}

const finder = () => [pairStatus(),
  mainButton(searching ? ui().searching : ui().search, search, { disabled: searching || busy(), focus: 'search' }), note(ui().searchText),
  found && (found.some(f => !f.tv) || S.tvs.length > 0 && found.length > 0 ? found.map(foundRow) : note(ui().noneFound)),
  addressRow(ui().addressHint, ui().connect)];

export const addCard = () => card('', fold('add', ui().addTv, false, note(ui().turnOnFirst), finder()));

/** The whole page while there is no TV yet. */
export const welcomeView = () => [heading(ui().title), [card(ui().welcome, note(ui().turnOnFirst), finder())],
  [card(ui().language, segments(ui().language, Object.entries(LANGS), lang, l => { setLang(l); page.draw(true); }))]];

/** For a TV that refuses this app: after a reset, or when its permission was deleted. */
export function unpairedCard() {
  const one = S.tvs.find(t => t.id === S.tv);
  return el('section', { class: 'card hero' }, el('div', { class: 'in' }, el('p', { class: 'big todo' }, ui().unpaired), note(ui().unpairedText),
    pairStatus(S.tv), mainButton(ui().pairAgain, () => connect(one.ip, one.id), { disabled: busy(), focus: 'pair again' })));
}
