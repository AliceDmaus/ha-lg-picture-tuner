// "TV": what is set once, and the small things every page shares about the TV itself.
import { S, api, call, changing, chooseTv, page, say } from './core.js';
import { card, el, heading, note, row, select, segments, sureButton } from './dom.js';
import { careCard } from './devices.js';
import { addCard, addressRow, pairStatus } from './find.js';
import { LANGS, T, lang, setLang, ui } from './lang/index.js';

const LINKS = { manual: 'https://www.notice-facile.com/en/manual/1735884/lg+webos-tv', lists: 'https://github.com/chros73/bscpylgtv/tree/master/docs' };

/** The heading with the TV's name, or with several the list to choose from. */
export function title(text, extra) {
  const one = S.tvs.find(t => t.id === S.tv);
  return heading(text, S.tvs.length > 1 ? select(ui().chooseTv, Object.fromEntries(S.tvs.map(t => [t.id, t.label])), S.tv, chooseTv)
    : el('small', {}, [one?.name || one?.label, extra].filter(Boolean).join(' · ')));
}

/** The TV rarely says which model it is, so a guess is marked until the person confirms or changes it. */
export function modelSelect() {
  const { key, sure } = S.model, models = S.schema.models, guess = models.find(m => m.key === key);
  const s = el('select', { 'aria-label': ui().model, focus: 'model' },
    !sure && el('option', { value: '', disabled: true, selected: true }, guess ? guess.name + ' ?' : ui().chooseModel),
    [...models, { key: 'none', name: ui().noModel }].map(m => el('option', { value: m.key, selected: sure && m.key === key }, m.name)));
  s.onchange = () => call(s, 'model', { model: s.value }, () => ui().modelSaved);
  return s;
}

const textInput = (value, name, max, placeholder = '') => {
  const i = el('input', { type: 'text', value, maxLength: max, placeholder, autocomplete: 'off', enterKeyHint: 'done', 'aria-label': name, focus: 'text ' + name });
  i.onkeydown = e => { if (e.key === 'Enter') i.blur(); };
  return i;
};

function inputsCard() {
  if (!S.inputs?.length) return card(ui().inputs, note(ui().inputsOff));
  return card(ui().inputs, S.inputs.map(i => {
    const port = i.id.replace('_', ' '), names = i.icon in T().icons ? T().icons : { [i.icon]: i.icon, ...T().icons };
    const save = (icon, label) => call(line, 'input', { id: i.id, icon, label }, () => ui().done + port, () => port);
    const name = textInput(i.label, `${ui().inputName} ${port}`, 30);
    name.onchange = () => name.value.trim() ? save(i.icon, name.value.trim()) : name.value = i.label;
    // A PC should be called so, unless it has a name already.
    const icon = select(`${ui().inputIcon} ${port}`, names, i.icon, v => save(v, v === 'pc' && i.label === port ? 'PC' : !v && i.label === 'PC' ? port : i.label));
    const line = el('div', { class: 'row input' }, el('span', {}, port), name, icon);
    return line;
  }), note(ui().inputHint));
}

function aboutCard() {
  const one = S.tvs.find(t => t.id === S.tv), name = textInput(one?.name || '', ui().name, 40, one?.label || '');
  name.onchange = () => call(name.closest('.row'), 'name', { name: name.value }, () => ui().named);
  const remove = row(ui().removeTv, ui().removeHint, sureButton('remove ' + S.tv, ui().remove, ui().really, async b => {
    let gone = false;
    await changing(b.closest('.row'), async () => { await api('remove', {}); gone = true; });
    if (gone) { await chooseTv(''); say(ui().tvRemoved); }
  }));
  return card(ui().about, S.model && row(ui().model, S.model.key && !S.model.sure ? ui().modelGuessed : ui().modelWhere, modelSelect()),
    S.size > 0 && row(ui().size, '', el('span', { class: 'v' }, `${S.size}″`)), row(ui().name, '', name),
    one && addressRow(ui().movedHint, ui().change, one), pairStatus(S.tv), remove);
}

function appCard() {
  const link = (text, url) => el('li', {}, el('a', { href: url, target: '_blank', rel: 'noopener' }, text));
  const sources = S.schema?.models.find(m => m.key === S.model?.key)?.sources || [];
  return card(ui().app, segments(ui().language, Object.entries(LANGS), lang, l => { setLang(l); page.draw(true); }),
    el('h3', {}, ui().sources), el('ul', { class: 'links' }, sources.map(s => link(s.name, s.url)), link(ui().manual, LINKS.manual), link(ui().lists, LINKS.lists)),
    note(ui().disclaimer));
}

export const tvView = () => [title(ui().tabTv), [careCard(), inputsCard()], [S.schema && S.tvs.length > 0 && aboutCard(), addCard(), appCard()]];
