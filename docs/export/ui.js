import {configuration} from './config.js';
const $ = id => document.getElementById(id);
const panel=$('static-export');
const select=$('export-face');
const go=$('export-start');
const cancel=$('export-cancel');
const message=$('export-status');
const download=$('export-download');
const previous=$('export-previous');
const local=$('export-source');
const coordsLabel=$('export-coords');
let worker, blobURL, timeout, ready;
for (const [id, face] of Object.entries(configuration.fonts)) select.add(new Option(face.label,id));
select.hidden=select.options.length===1;
const coordinates=()=>Object.fromEntries(Object.entries(configuration.axes).map(([tag,id])=>[tag,Number($(id).value)]));
const scopeOf=coords=>Object.entries(coords).map(([k,v])=>k+' '+v).join('／');
const update=()=>{
  const current=coordinates();
  coordsLabel.textContent=scopeOf(current);
  previous.hidden=!ready || (select.value===ready.target &&
    Object.entries(ready.coords).every(([tag,value])=>current[tag]===value));
};
select.addEventListener('change',update);
for (const id of Object.values(configuration.axes)) for(const event of ['change','input'])
  $(id).addEventListener(event,()=>queueMicrotask(update));
const named=$('named'), demo=$('demo550');
if(named) named.addEventListener('change',()=>queueMicrotask(update));
if(demo) demo.addEventListener('click',()=>queueMicrotask(update));
update();
const stop=()=>{
  clearTimeout(timeout);
  if(worker){worker.terminate();worker=null;}
  go.disabled=false;
  cancel.disabled=true;
};
const discard=()=>{
  ready=null;
  download.hidden=true;
  previous.hidden=true;
  if(blobURL){URL.revokeObjectURL(blobURL);blobURL=null;}
};
go.addEventListener('click',()=>{
  if (worker) return;
  const target=select.value, coords=coordinates();
  const font=configuration.fonts[target];
  if(!font) return;
  const label=font.label+'（'+scopeOf(coords)+'）';
  go.disabled=true;cancel.disabled=false;
  message.textContent='準備匯出 '+label+'…';
  try {
    worker=new Worker(new URL('worker.js',import.meta.url),{type:'module'});
    worker.onerror=()=>{message.textContent='瀏覽器無法啟動匯出。請改用桌面 Chrome 或下載既有靜態版。';stop();};
    worker.onmessage=({data:d})=>{
      if(d.type==='status'){message.textContent=label+'：'+d.text;return;}
      if(d.type==='result'){
        const next=URL.createObjectURL(new Blob([d.data],{type:'application/zip'}));
        discard();
        blobURL=next;
        ready={target,coords};
        download.href=blobURL;
        download.download=d.info.name.replace(/\.ttf$/,'.zip');
        download.textContent='下載靜態 TTF ZIP：'+label;
        download.hidden=false;
        update();
        message.textContent='完成 '+label+'：'+d.info.codepoints.toLocaleString()+' 個碼位、'+d.info.uvs+' 筆異體序列。ZIP 含靜態 TTF 與 OFL。';
      }else message.textContent='未生成：'+d.text;
      stop();
    };
    timeout=setTimeout(()=>{stop();message.textContent='匯出逾時。如果完整來源下載太慢，可改從本機選取，或改用桌面瀏覽器。';},300000);
    worker.postMessage({font,target,coords,license:configuration.license,local:local.files[0]||null});
  } catch {
    stop();
    message.textContent='這個瀏覽器無法啟動匯出，請使用桌面版或既有靜態下載。';
  }
});
cancel.addEventListener('click',()=>{stop();message.textContent='已取消匯出。';});
panel.hidden=false;
