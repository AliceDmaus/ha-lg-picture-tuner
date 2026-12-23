// Follows the TV while the page is visible, and says more about what is on.
Object.assign(I18N.en.ui, { pcMode: 'PC mode (chroma 4:4:4)', frameInfo: 'Frame rate, VRR, resolution', frameHint: 'only the TV itself can show them: this presses the green button several times',
  showOnTv: 'Show on TV', hideOnTv: 'Hide on TV', frameGone: 'Display closed', frameSent: 'Look at the TV' });
Object.assign(I18N.de.ui, { pcMode: 'PC-Modus (Chroma 4:4:4)', frameInfo: 'Bildrate, VRR, Auflösung', frameHint: 'kann nur der TV selbst anzeigen: drückt mehrmals die grüne Taste',
  showOnTv: 'Am TV zeigen', hideOnTv: 'Am TV ausblenden', frameGone: 'Einblendung geschlossen', frameSent: 'Schau auf den TV' });
const LIVE_SECONDS = 2, OFF_SECONDS = 30;  // a TV in standby refuses for longer when it is asked often
let lastState = '', touched = 0, frameInfo = false;  // frameInfo: LG's display is on, and stays until it is closed
for (const e of ['pointerdown', 'pointerup', 'keydown', 'input', 'change'])
  document.addEventListener(e, () => touched = Date.now(), true);

/** While the person moves a slider, has a list open or types, the page must not be drawn anew. */
function inUse() {
  const since = Date.now() - touched, on = document.activeElement;
  return since < 1500 || on?.type === 'text' || on?.tagName === 'SELECT' && since < 15000;
}

/** More rows for "now": what the TV tells about the picture of this input. */
function moreNow() {
  const input = now.input && inputs?.find(i => i.id === 'HDMI_' + now.input.port), hdr = dynamicRange(values.pictureMode) === 'HDR';
  return [
    [labelName('colorGamut'), values.colorGamut && optionName('colorGamut', values.colorGamut)],
    hdr ? ['Tone Mapping', values.hdrDynamicToneMapping && optionName('hdrDynamicToneMapping', values.hdrDynamicToneMapping)]
      : [labelName('gamma'), values.gamma && optionName('gamma', values.gamma)],
    [T.ui.pcMode, input && T.options[input.icon === 'pc' ? 'on' : 'off']],
  ];
}

function frameRow() {
  const b = el('button', { type:'button', textContent: frameInfo ? T.ui.hideOnTv : T.ui.showOnTv });
  b.style.cssText = 'padding:7px 12px;font-size:14px';
  const row = el('div', { className:'row' }, el('span', { className:'k', textContent: T.ui.frameInfo }, el('small', { textContent: T.ui.frameHint })), b);
  b.onclick = () => changing(row, async () => {
    status(T => T.ui.working);
    const on = !frameInfo;
    await api('/api/action', { action: on ? 'frame_info' : 'frame_info_off' });
    await new Promise(r => setTimeout(r, 700));  // the TV opens and closes it with a delay
    await show();
    status(T => on ? T.ui.frameSent : T.ui.frameGone);
  });
  return row;
}

async function live() {
  try {
    if (document.visibilityState === 'visible' && !changes && !inUse()) {
      const wasOn = !!values, s = await show(true);
      if (s?.online && !wasOn) status(T => s.error ? T.ui.partial + s.error : T.ui.tvOn, !!s.error);
    }
  } catch { /* the next round tries again */ }
  setTimeout(live, (values ? LIVE_SECONDS : OFF_SECONDS) * 1000);
}

