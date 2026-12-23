// What would change or was changed, setting by setting, and the settings the person never wants adjusted.
Object.assign(I18N.en.ui, { willChange: 'Would change', willChangeHere: 'Would change if you stay in this mode', applyHere: 'Apply in this mode only', wasChanged: 'Changed', never: 'Never adjusted', lock: 'Never adjust', unlock: 'Adjust again',
  afterSwitch: 'The other picture mode has its own values. What changed there is listed here afterwards.' });
Object.assign(I18N.de.ui, { willChange: 'Würde geändert', willChangeHere: 'Würde geändert, wenn du in diesem Modus bleibst', applyHere: 'Nur in diesem Modus übernehmen', wasChanged: 'Geändert', never: 'Wird nie angepasst', lock: 'Nie anpassen', unlock: 'Wieder anpassen',
  afterSwitch: 'Der andere Bildmodus hat eigene Werte. Was dort geändert wurde, steht danach hier.' });
Object.assign(I18N.ru.ui, { willChange: 'Изменится', willChangeHere: 'Изменится, если остаться в этом режиме', applyHere: 'Применить только в этом режиме', wasChanged: 'Изменено', never: 'Никогда не менять', lock: 'Никогда не менять', unlock: 'Снова менять',
  afterSwitch: 'У другого режима свои значения. Что в нём изменилось, будет показано здесь.' });
const LOCK = '<svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>';
const UNLOCKED = LOCK.replace('0v4', '0');
let locked = [];  // from /api/state

function changeText([key, from, to]) { return `${labelName(key)}: ${optionName(key, String(from))} → ${optionName(key, String(to))}`; }

function setLock(key, on, target) {
  return changing(target, async () => {
    await api('/api/lock', { key, locked: on });
    await show();
    status(T => (on ? T.ui.never : T.ui.unlock) + ': ' + labelName(key));
  });
}

function lockButton(key) {
  const on = locked.includes(key), text = `${on ? T.ui.unlock : T.ui.lock}: ${labelName(key)}`;
  const b = el('button', { type:'button', className: 'info' + (on ? ' on' : ''), title: text, ariaLabel: text, ariaPressed: String(on) });
  b.innerHTML = on ? LOCK : UNLOCKED;
  b.querySelector('svg').style.fill = 'none';
  b.onclick = () => setLock(key, !on, b.closest('.row'));
  return b;
}

/** Next to the setting's name, where it takes no room from it. */
function addLock(row, key) {
  const label = row.querySelector('label[data-key]'), hint = label.querySelector('small');
  label.insertBefore(lockButton(key), hint);
}

function changeList(title, changes, button) {
  const list = el('ul');
  list.style.cssText = 'margin:2px 0 8px;padding-left:18px';
  for (const c of changes) {
    const li = el('li', { textContent: changeText(c) + ' ' });
    if (button) {
      const b = el('button', { type:'button', textContent: T.ui.lock, ariaLabel: `${T.ui.lock}: ${labelName(c[0])}` });
      b.style.cssText = 'font-size:12px;margin-left:6px;text-decoration:underline;color:var(--muted)';
      b.onclick = () => setLock(c[0], true, $('#changes'));
      li.append(b);
    }
    list.append(li);
  }
  return [el('b', { textContent: title }), list];
}

/** Under the advice: what differs now, what was changed (as long as it can be undone), and what is left alone. */
function renderChanges(wanted) {
  const box = $('#changes');
  box.replaceChildren();
  if (advice?.mode) box.append(el('div', { textContent: T.ui.afterSwitch }));
  if (wanted.length) box.append(...changeList(advice?.mode ? T.ui.willChangeHere : T.ui.willChange, wanted.map(([k, v]) => [k, values[k], v]), true));
  if (advice?.changed?.length) box.append(...changeList(T.ui.wasChanged, advice.changed));
  if (locked.length) box.append(el('div', { textContent: `${T.ui.never}: ${locked.map(labelName).join(', ')}` }));
}

