// The language of the page, and the names of what the TV calls "hdrFilmMaker" or "cinemaClear".
import de from './de.js';
import en from './en.js';

const ALL = { de, en }, KEY = 'tv-lang';
export const LANGS = { de: 'Deutsch', en: 'English' };

function detect() {
  let saved;
  try { saved = localStorage.getItem(KEY); } catch { /* storage may be blocked */ }
  return [saved, ...(navigator.languages || [navigator.language || '']).map(l => l.toLowerCase().split('-')[0])].find(l => Object.hasOwn(ALL, l)) || 'en';
}
export let lang = detect();
document.documentElement.lang = lang;

export function setLang(l) {
  lang = document.documentElement.lang = l;
  try { localStorage.setItem(KEY, l); } catch { /* then only for now */ }
}

export const T = () => ALL[lang];
export const ui = () => ALL[lang].ui;
export const pick = texts => texts[lang];

export const SIGNALS = { sdr: 'SDR', hdr: 'HDR', dolby: 'Dolby Vision' };
export const labelName = key => T().labels[key]?.[0] || key;

/** "Warm 50" for -50, as the TV writes the color temperature. */
const warmth = v => +v ? `${+v < 0 ? ui().warm : ui().cool} ${Math.abs(v)}` : '0';
export const optionName = (key, o) => key === 'colorTemperature' ? warmth(o) : T().keyOptions[key]?.[o] || T().options[o] || String(o);

export const extraName = k => T().extras[k] || k;
export const extraValue = (k, v) => String(T().extraOptions[k]?.[v] ?? T().extraOptions.any[v] ?? v);
export const extraText = values => Object.entries(values).map(([k, v]) => `${extraName(k)} ${extraValue(k, v)}`).join(', ');
export const deviceName = kind => T().devices[kind] || kind;
