const runtime = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
const sha = async bytes => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
  b=>b.toString(16).padStart(2,'0')).join('');
const fetchOK = async url => {
  const r = await fetch(url,{credentials:'omit'});
  if(!r.ok) throw Error('下載失敗（HTTP '+r.status+'）');
  return r;
};
const status = text => self.postMessage({type:'status',text});
self.onmessage = async ({data:{font, license, target, coords, local}}) => {
  try {
    status(local?'核對你選取的完整來源 TTF…':'下載完整來源 TTF（約 60 MB）…');
    let raw;
    try { raw=local?await local.arrayBuffer():await (await fetchOK(font.url)).arrayBuffer(); }
    catch { throw Error('無法下載完整版。可先從 Release 解壓可變 TTF，再在下方選取。'); }
    if (raw.byteLength!==font.bytes || await sha(raw)!==font.sha)
      throw Error('來源不符。請使用對應版本的完整可變 TTF，不是靜態版、OTF 或網站子集。');
    const [rights, program] = await Promise.all([
      fetchOK(license.url).then(r=>r.arrayBuffer()),
      fetchOK(new URL('instance.py',self.location.href)).then(r=>r.text()),
    ]);
    if (await sha(rights)!==license.sha) throw Error('授權檔校驗失敗，已停止。');
    status('首次啟動字型引擎，需下載約 13 MB…');
    const {loadPyodide}=await import(runtime+'pyodide.mjs');
    const py=await loadPyodide({indexURL:runtime});
    await py.loadPackage('fonttools');
    py.FS.writeFile('/original.ttf',new Uint8Array(raw)); raw=null;
    py.FS.writeFile('/OFL.txt',new Uint8Array(rights));
    py.globals.set('sourceTarget',target);
    py.globals.set('axisJSON',JSON.stringify(coords));
    status('正把軸值固定到完整字型，可能需要一至數分鐘。你可以繼續試字或取消。');
    const result=py.runPython(program+'\nconvert("/original.ttf","/font.ttf",sourceTarget,axisJSON)');
    py.globals.set('resultJSON',result);
    status('已核對字集與異體序列，正在打包…');
    py.runPython('pack("/font.ttf","/OFL.txt","/download.zip",resultJSON)');
    const out=py.FS.readFile('/download.zip');
    self.postMessage({type:'result',info:JSON.parse(result),data:out.buffer},[out.buffer]);
  } catch(e) {
    const msg=String(e.message||e).split('\n').filter(Boolean).at(-1);
    self.postMessage({type:'error',text:msg});
  }
};
