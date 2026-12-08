'use strict';
const punctuationSample = '雨停了。街上的燈亮了。她說：「我們走吧。」\n第12頁，數字是 3.5%。';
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
function missing(text, font, quick=false) {
  const singles = new Set(quick ? font.quickCps : font.cps);
  const pairs = new Set((quick ? font.quickUvs : font.uvs).map(pair => pair.join('/')));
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
  document.querySelector('#type-count').textContent = textBox.value.length + ' / ' + textBox.maxLength;
  document.querySelector('#cards').className = document.querySelector('#mode').value;
  document.querySelectorAll('#cards article').forEach((card, i) => {
    const sample = card.querySelector('.sample');
    sample.textContent = textBox.value;
    sample.style.fontVariationSettings = Object.entries(sliders).map(([tag,s]) => '"'+tag+'" '+s.value).join(',');
    const face = i ? 'F' : 'N';
    const font = specimen.fonts[face];
    const gaps = missing(textBox.value, font);
    const needsExtended = missing(textBox.value, font, true).length > gaps.length;
    sample.style.fontFamily = 'Y'+face+(needsExtended ? '-Try' : '')+', sans-serif';
    card.querySelector('.coverage').textContent = gaps.length ? '以下字元或異體序列不在展示字集，可能使用系統字型：' + gaps.slice(0,12).join('、') + (gaps.length > 12 ? '…' : '') : textBox.value ? '這段文字在展示字集內' : '輸入文字後即可試排';
  });
}
textBox.addEventListener('input', render);
function useSample(value) {
  textBox.value = value;
  render();
  textBox.focus();
  document.querySelectorAll('#cards .sample').forEach(box => box.scrollTo(0, 0));
}
document.querySelector('#punctuation').addEventListener('click', () => useSample(punctuationSample));
document.querySelector('#reset').addEventListener('click', () => useSample(specimen.text));
document.querySelector('#mode').onchange = render;
render();
