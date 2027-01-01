// What the page knows about the TV, and how it asks for and changes it.
import { ui, optionName, labelName } from './lang/index.js';

export const S = {
  online: undefined,  // undefined until the first answer
  tvs: [],            // [{ id, name: what the person called it or null, label }]
  tv: '',             // the one shown; '' is the first
  locked: [], presets: [], devices: [], size: 0,
};

const TV_KEY = 'tv-chosen';
try { S.tv = localStorage.getItem(TV_KEY) || ''; } catch { /* storage may be blocked */ }

/** Set by app.js: how to draw the page, how to tell something, and how to start following the TV anew. */
export const page = { draw() {}, say() {}, follow() {} };
export const say = (text, bad) => page.say(text, bad);

export async function api(path, body) {
  // Every call says which TV it is for.
  if (body) body = { ...body, tv: S.tv }; else if (S.tv && path === 'state') path += '?tv=' + encodeURIComponent(S.tv);
  const r = await fetch('api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  const answer = await r.json();
  if (answer.ok === false) throw new Error(answer.error);
  return answer;
}

let changes = 0;     // running now
let epoch = 0;       // grows with every change, so that a reading started before one is known to be old
let lastState = '';
const newest = new Map();  // what the person wants last of each setting that is being sent
export const isSending = () => newest.size > 0;
export const isChanging = () => changes > 0;

/** Runs a change of the TV. While one runs, readings of the old state are not shown. */
export async function changing(target, work) {
  changes++; epoch++;
  document.body.classList.add('working');
  target?.classList.add('busy');
  try { await work(); }
  catch (e) { say(ui().failed + e.message, true); }
  finally {
    changes--; epoch++;
    target?.classList.remove('busy');
    document.body.classList.toggle('working', changes > 0);
    page.draw();  // after a failure too: then it shows what the TV still has
  }
}

/** For a control that can be moved again while its last value is still on its way: one value at a time, and then only the
 * newest, so that an older one never arrives last. */
export async function latest(key, value, send) {
  const tv = S.tv, id = tv + ' ' + key, running = newest.has(id);
  newest.set(id, value);
  if (running) return;
  try {
    let sent;
    do { sent = newest.get(id); await send(sent); } while (S.tv === tv && newest.get(id) !== sent);
  } finally {
    newest.delete(id);
    page.draw();
  }
}

/** Reads the TV and draws it. Returns nothing when a change made the reading old: that change reads for itself. */
export async function show() {
  S.schema ??= await api('schema');
  const started = epoch, s = await api('state');
  if (started !== epoch) return;
  const text = JSON.stringify(s);
  if (text === lastState) return s;
  lastState = text;
  Object.assign(S, {
    online: s.online, error: s.error, tvs: s.tvs, tv: s.tv || '', pairing: s.pairing, unpaired: s.unpaired, model: s.model, now: s.now, options: s.options, modes: s.pictureModes,
    inputs: s.inputs, pass444: s.pass444, advice: s.advice, room: s.room, size: s.size, frameInfo: s.frameInfo, extras: s.extras,
    devices: s.devices || S.devices, locked: s.locked || [], presets: s.presets || [],
    values: s.online ? { ...s.picture, soundMode: s.soundMode } : undefined,
  });
  page.draw();
  return s;
}

/** While a change runs its own reading, the one that counts is that of the change. */
async function showNow() {
  epoch++;
  await show();
}

const refusedText = (keys, name = labelName) => ui().refused + keys.map(name).join(', ');

/** One call that changes something, then the new state and a word about it. text: what to say when it worked. */
export function call(target, path, body, text, name) {
  return changing(target, async () => {
    say(ui().changing);
    const { refused } = await api(path, body);
    await showNow();
    refused?.length ? say(refusedText(refused, name), true) : say(typeof text === 'function' ? text() : text);
  });
}

export const change = (key, value, target) => latest('set ' + key, value, newest => set(key, newest, target));

function set(key, value, target) {
  const tv = S.tv;
  return changing(target, async () => {
    say(ui().changing);
    const { refused } = await api('set', { key, value });
    if (S.tv !== tv) return;  // the person went on to another TV meanwhile
    if (refused?.length || key === 'pictureMode') {  // each mode has its own values; and show what the TV has instead
      await showNow();
    } else {
      S.values[key] = key === 'backlight' ? +value : value;
      lastState = '';
    }
    refused?.length ? say(refusedText(refused), true) : say(`${ui().done}${labelName(key)} = ${optionName(key, value)}`);
  });
}

export function chooseTv(id) {
  S.tv = id;
  try { localStorage.setItem(TV_KEY, id); } catch { /* then only for now */ }
  epoch++;  // a reading of the other TV that is still on its way must not be shown
  lastState = '';
  Object.assign(S, { online: undefined, values: undefined, error: undefined, unpaired: undefined, devices: [], inputs: undefined, extras: undefined, now: undefined });
  page.draw(true);
  return show().catch(e => say(ui().error + e.message, true)).finally(() => page.follow());
}

/** "sdr", "hdr" or "dolby", read from the picture mode: the TV has separate modes for each and switches by the signal. */
export function signalOf(mode) {
  return /^dolbyHdr/.test(mode) ? 'dolby' : /^(hdr|technicolorHdr)/.test(mode) ? 'hdr' : 'sdr';
}

/** [[key, value now, advised value]] of the current picture. */
export function differing() {
  return Object.entries(S.advice?.values || {}).filter(([k, v]) => S.values && k in S.values && String(S.values[k]) !== String(v))
    .map(([k, v]) => [k, S.values[k], v]);
}

export const currentDevice = () => S.devices.find(d => d.current);
