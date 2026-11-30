// Query the exact painted text element of each atlas tile via the page's CDP endpoint.
import readline from 'node:readline';
const ws = new WebSocket(process.argv[2]);
const pending = new Map();
let sequence = 0;
ws.onmessage = ({data}) => {
  const msg = JSON.parse(data);
  if (!pending.has(msg.id)) return;
  const [resolve, reject] = pending.get(msg.id);
  pending.delete(msg.id);
  if (msg.error) reject(Error(msg.error.message)); else resolve(msg.result);
};
await new Promise((resolve,reject) => {ws.onopen=resolve;ws.onerror=reject;});
function send(method,params={}) {
  const id=++sequence;
  return new Promise((resolve,reject)=>{
    pending.set(id,[resolve,reject]);
    ws.send(JSON.stringify({id,method,params}));
  });
}
await send('DOM.enable'); await send('CSS.enable');
const {root} = await send('DOM.getDocument');
for await (const line of readline.createInterface({input:process.stdin})) {
  const {count,ps}=JSON.parse(line);
  const {nodeIds}=await send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'.cell'});
  if(nodeIds.length!==count) throw Error('Atlas tile count mismatch');
  const odd=[], empty=[], totals=new Map();
  for(let start=0;start<count;start+=128) {
    const group=await Promise.all(nodeIds.slice(start,start+128).map(nodeId=>send('CSS.getPlatformFontsForNode',{nodeId})));
    group.forEach(({fonts},i)=>{
      if(!fonts.length) empty.push(start+i);
      if(fonts.some(f=>!f.isCustomFont || f.postScriptName!==ps)) odd.push([start+i,fonts]);
      for(const f of fonts) totals.set(f.postScriptName,(totals.get(f.postScriptName)||0)+f.glyphCount);
    });
  }
  process.stdout.write(JSON.stringify({totals:Object.fromEntries(totals),odd,empty})+'\n');
}
ws.close();
