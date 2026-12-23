// Dark or bright room: sets the OLED brightness and gamma of the current SDR mode and turns the advice for it.
Object.assign(I18N.en.ui, { room: 'Room', roomHint: 'sets OLED brightness and gamma', dark: 'Dark', bright: 'Bright' });
Object.assign(I18N.de.ui, { room: 'Raum', roomHint: 'stellt OLED-Helligkeit und Gamma ein', dark: 'Dunkel', bright: 'Hell' });
Object.assign(I18N.ru.ui, { room: 'Комната', roomHint: 'задаёт яркость OLED и гамму', dark: 'Тёмная', bright: 'Светлая' });
let room;  // { now: 'dark' | 'bright', dark: 20, bright: 47 }, or null where the guide has no such values

function roomRow() {
  const group = el('div', { className:'lang', role:'group', ariaLabel: T.ui.room });
  const row = el('div', { className:'row', id:'room' },
    el('span', { className:'k', textContent: T.ui.room }, el('small', { textContent: T.ui.roomHint })), group);
  for (const k of ['dark', 'bright']) {
    const b = el('button', { type:'button', className: room.now === k ? 'on' : '', textContent: `${T.ui[k]} · ${room[k]}`,
      ariaPressed: String(room.now === k) });
    b.style.padding = '9px 12px';
    b.onclick = () => changing(row, async () => {
      status(T => T.ui.changing);
      const { refused } = await api('/api/room', { room: k });
      await show();
      status(T => refused.length ? T.ui.refused + refused.map(labelName).join(', ') : T.ui.done + T.ui.room + ' = ' + T.ui[k], !!refused.length);
    });
    group.append(b);
  }
  return row;
}

