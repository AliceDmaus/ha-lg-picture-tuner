// The person's own profiles, and taking a TV off the list.
Object.assign(I18N.en.ui, { presets: 'My profiles', presetName: 'Name of the new profile', presetHint: 'saves the picture mode and all picture values as they are now',
  presetExample: 'for example Film night', save: 'Save', load: 'Load', del: 'Delete', really: 'Really?', overwrite: 'Overwrite?', active: 'active',
  notForSignal: 'nothing saved for %', presetSaved: 'Profile saved: ', presetLoaded: 'Profile loaded: ', presetDeleted: 'Profile deleted: ',
  removeTv: 'Remove this TV', removeHint: 'only from this list, nothing changes on the TV', remove: 'Remove', tvRemoved: 'TV removed' });
Object.assign(I18N.de.ui, { presets: 'Meine Profile', presetName: 'Name des neuen Profils', presetHint: 'merkt sich den Bildmodus und alle Bildwerte, wie sie gerade sind',
  presetExample: 'zum Beispiel Filmabend', save: 'Speichern', load: 'Laden', del: 'Löschen', really: 'Wirklich?', overwrite: 'Überschreiben?', active: 'aktiv',
  notForSignal: 'für % nichts gespeichert', presetSaved: 'Profil gespeichert: ', presetLoaded: 'Profil geladen: ', presetDeleted: 'Profil gelöscht: ',
  removeTv: 'Diesen Fernseher entfernen', removeHint: 'nur aus dieser Liste, am Fernseher ändert sich nichts', remove: 'Entfernen', tvRemoved: 'Fernseher entfernt' });
const SIGNAL_NAMES = { sdr: 'SDR', hdr: 'HDR', dolby: 'Dolby Vision' };
let presets = [];     // [{ name, signals: ['sdr', …], active }] from /api/state
let presetName = '';  // typed but not saved yet, kept across re-renders
let asking = '';      // the button that waits for its second tap

/** A button that asks once more in its own text; without a second tap it goes back. */
function sureButton(id, text, question, needed, work) {
  const b = el('button', { type:'button', textContent: asking === id ? question : text });
  b.style.cssText = 'padding:7px 12px;font-size:14px';
  b.onclick = () => {
    if (needed() && asking !== id) {
      asking = id; b.textContent = question;
      return setTimeout(() => { if (asking === id) { asking = ''; b.textContent = text; } }, 5000);
    }
    asking = '';
    return work();
  };
  return b;
}

function presetCall(row, body, text) {
  return changing(row, async () => {
    status(T => T.ui.changing);
    const res = await api('/api/preset', body);
    if (body.do === 'save' && !res.exists) presetName = '';
    await show();
    status(T => (res.exists ? T.ui.overwrite + ' ' : T.ui[text]) + body.name + refusedNames(T, res.refused), !!(res.exists || res.refused?.length));
  }).then(renderPresets);
}

function presetRow(p, signal) {
  const fits = p.signals.includes(signal), names = p.signals.map(s => SIGNAL_NAMES[s]).join(', ');
  const hint = names + (p.active ? ' · ' + T.ui.active : fits ? '' : ' · ' + T.ui.notForSignal.replace('%', SIGNAL_NAMES[signal]));
  const row = el('div', { className:'row' }), k = el('span', { className:'k', textContent: p.name }, el('small', { textContent: hint }));
  k.style.overflowWrap = 'anywhere';
  const load = el('button', { type:'button', textContent: T.ui.load, disabled: !fits, ariaLabel: `${T.ui.load}: ${p.name}` });
  load.style.cssText = 'padding:7px 12px;font-size:14px' + (fits ? '' : ';opacity:.45');
  load.onclick = () => presetCall(row, { do:'load', name: p.name }, 'presetLoaded');
  const del = sureButton('del ' + p.name, T.ui.del, T.ui.really, () => true, () => presetCall(row, { do:'delete', name: p.name }, 'presetDeleted'));
  row.append(k, load, del);
  return row;
}

function renderPresets() {
  $('#presetsBox').hidden = !values?.pictureMode;
  if (!values?.pictureMode || document.activeElement?.id === 'presetName' && !changes) return;
  const signal = { SDR:'sdr', HDR:'hdr' }[dynamicRange(values.pictureMode)] || 'dolby';
  const row = el('div', { className:'row' }), name = el('input', { type:'text', id:'presetName', maxLength: 40, value: presetName,
    placeholder: T.ui.presetExample, autocomplete:'off', enterKeyHint:'done', ariaLabel: T.ui.presetName });
  const clean = () => presetName.trim().replace(/\s+/g, ' ');
  const taken = () => presets.some(p => p.name === clean() && p.signals.includes(signal));
  const save = sureButton('save', T.ui.save, T.ui.overwrite, taken, () => {
    if (!clean()) return name.focus();
    name.blur();
    return presetCall(row, { do:'save', name: clean(), replace: taken() }, 'presetSaved');
  });
  name.oninput = () => { presetName = name.value; if (asking === 'save') { asking = ''; save.textContent = T.ui.save; } };
  name.onkeydown = e => { if (e.key === 'Enter') save.click(); };
  name.style.cssText = 'flex:1;min-width:0;max-width:none';
  const hint = el('small', { textContent: T.ui.presetHint });
  hint.style.cssText = 'flex-basis:100%;color:var(--muted);font-size:12px';
  row.append(name, save, hint);
  $('#presets').replaceChildren(...presets.map(p => presetRow(p, signal)), row);
}

function removeRow() {
  const row = el('div', { className:'row' }, el('span', { className:'k', textContent: T.ui.removeTv }, el('small', { textContent: T.ui.removeHint })));
  row.append(sureButton('tv ' + tv, T.ui.remove, T.ui.really, () => true, async () => {
    let gone = false;
    await changing(row, async () => { await api('/api/remove', {}); gone = true; });
    if (gone) { chooseTv(''); status(T => T.ui.tvRemoved); }
  }));
  return row;
}

