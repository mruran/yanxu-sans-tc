'use strict';
const textBox = document.querySelector('#text');
textBox.value = specimen.text;
const sliders = {};
const labelNames = { wght: '字重', wdth: '字寬', IDSP: '漢字增距' };
for (const [tag, [min, initial, max]] of Object.entries(specimen.fonts.N.axes)) {
  const label = document.createElement('label');
  const out = document.createElement('output');
  const slider = document.createElement('input');
  slider.type = 'range'; slider.min = min; slider.max = max; slider.value = initial;
  slider.id = tag; out.value = initial; sliders[tag] = slider;
  label.append(labelNames[tag] + ' ', out, slider);
  document.querySelector('#axes').append(label);
  slider.oninput = () => { out.value = slider.value; render(); };
}
function missing(text, font) {
  const singles = new Set(font.cps);
  const pairs = new Set(font.uvs.map(pair => pair.join('/')));
  const points = Array.from(text, ch => ch.codePointAt(0));
  const gaps = new Set();
  const hex = cp => 'U+' + cp.toString(16).toUpperCase().padStart(4, '0');
  const selector = cp => (cp >= 0xfe00 && cp <= 0xfe0f) || (cp >= 0xe0100 && cp <= 0xe01ef);
  for (let i = 0; i < points.length; i++) {
    const cp = points[i];
    if ([9,10,13].includes(cp)) continue;
    if (selector(points[i+1]) && !selector(cp)) {
      const vs = points[++i];
      if (!pairs.has(cp + '/' + vs)) gaps.add(hex(cp) + '+' + hex(vs));
    } else if (!singles.has(cp)) gaps.add(hex(cp));
  }
  return [...gaps];
}
function render() {
  document.querySelector('#cards').className = document.querySelector('#mode').value;
  document.querySelectorAll('article').forEach((card, i) => {
    const sample = card.querySelector('.sample');
    sample.textContent = textBox.value;
    sample.style.fontVariationSettings = Object.entries(sliders).map(([tag,s]) => '"'+tag+'" '+s.value).join(',');
    const gaps = missing(textBox.value, specimen.fonts[i ? 'F':'N']);
    card.querySelector('.coverage').textContent = gaps.length ? '子集未收錄：'+gaps.join('、') : '輸入碼位與異體序列均收錄';
  });
}
textBox.oninput = render;
document.querySelector('#mode').onchange = render;
render();
