// Icon and name of each HDMI input. The icon "PC" turns on the TV's PC mode (chroma 4:4:4).
Object.assign(I18N.en.ui, { inputs: 'HDMI inputs', pcGames: 'PC games', switchTo: 'Switch to %', inputName: 'Name of', inputIcon: 'Icon of',
  inputHint: '“PC” gives full color resolution (chroma 4:4:4) for a computer. That mode keeps its own picture settings. Home Assistant uses the names as sources, so check your automations before renaming.' });
Object.assign(I18N.de.ui, { inputs: 'HDMI-Eingänge', pcGames: 'PC-Spiele', switchTo: 'Zu %', inputName: 'Name von', inputIcon: 'Symbol von',
  inputHint: '„PC“ bringt am Computer die volle Farbauflösung (Chroma 4:4:4). Dieser Modus hat eigene Bildwerte. Home Assistant nutzt die Namen als Quellen, prüfe vor dem Umbenennen deine Automationen.' });
Object.assign(I18N.ru.ui, { inputs: 'Входы HDMI', pcGames: 'Игры на ПК', switchTo: 'Включить %', inputName: 'Название', inputIcon: 'Значок',
  inputHint: '«ПК» даёт компьютеру полное цветовое разрешение (4:4:4). У этого режима свои настройки изображения. Home Assistant использует названия как источники: перед переименованием проверьте автоматизации.' });
const INPUT_ICONS = {
  en: { '': 'Standard', pc: 'PC', gameconsole: 'Game console', streamingbox: 'Streaming box', settopbox: 'Set-top box',
    satellite: 'Satellite', bluray: 'Blu-ray', dvd: 'DVD', hometheater: 'Home theater', camera: 'Camera', mobile: 'Mobile device' },
  de: { '': 'Standard', pc: 'PC', gameconsole: 'Spielkonsole', streamingbox: 'Streaming-Box', settopbox: 'Set-Top-Box',
    satellite: 'Satellit', bluray: 'Blu-ray', dvd: 'DVD', hometheater: 'Heimkino', camera: 'Kamera', mobile: 'Mobilgerät' },
  ru: { '': 'Стандартный', pc: 'ПК', gameconsole: 'Игровая консоль', streamingbox: 'Медиаплеер', settopbox: 'Приставка',
    satellite: 'Спутник', bluray: 'Blu-ray', dvd: 'DVD', hometheater: 'Домашний кинотеатр', camera: 'Камера', mobile: 'Телефон' },
};
let inputs;  // [{ id: 'HDMI_1', label, icon: 'pc' or '' for the standard one }]

function inputRow(i) {
  const port = i.id.replace('_', ' ');
  const name = el('input', { type:'text', className:'input-name', maxLength: 30, value: i.label, autocomplete:'off',
    enterKeyHint:'done', ariaLabel: `${T.ui.inputName} ${port}` });
  const icon = el('select', { ariaLabel: `${T.ui.inputIcon} ${port}` });
  const names = INPUT_ICONS[lang];
  for (const k of i.icon in names ? Object.keys(names) : [i.icon, ...Object.keys(names)])
    icon.append(el('option', { value: k, textContent: names[k] ?? k, selected: k === i.icon }));
  const row = el('div', { className:'row' }, el('span', { textContent: port }), name, icon);
  row.style.flexWrap = 'nowrap';
  name.style.cssText = 'flex:1;min-width:0;max-width:none'; icon.style.cssText = 'flex:1;min-width:0;max-width:none';
  const save = label => changing(row, async () => {
    status(T => T.ui.changing);
    const { refused } = await api('/api/input', { id: i.id, icon: icon.value, label });
    await show();
    status(T => refused.length ? T.ui.refused + port : T.ui.done + port, !!refused.length);
  }).then(() => { if (inputs?.includes(i)) renderInputs(); });  // failed: show what the TV has
  name.onkeydown = e => { if (e.key === 'Enter') name.blur(); };
  name.onchange = () => name.value.trim() ? save(name.value.trim()) : name.value = i.label;
  icon.onchange = () => save(icon.value === 'pc' && i.label === port ? 'PC' : !icon.value && i.label === 'PC' ? port : i.label);
  return row;
}

function renderInputs() {
  $('#inputsBox').hidden = !inputs?.length;
  if (!inputs?.length || document.activeElement?.className === 'input-name') return;
  $('#inputs').replaceChildren(...inputs.map(inputRow), el('div', { className:'row' }, el('small', { textContent: T.ui.inputHint })));
}

