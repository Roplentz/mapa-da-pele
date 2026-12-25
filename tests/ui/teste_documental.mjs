import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const html = fs.readFileSync(path.join(root,'pilot-documental/index.html'),'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
assert.match(html,/connect-src 'none'/);
assert.doesNotMatch(html,/<(?:script|img|link)[^>]+(?:src|href)=/i);
assert.doesNotMatch(script,/\b(?:fetch|XMLHttpRequest|localStorage|indexedDB|navigator\.share|sendBeacon)\b/);
const canvasContext = new Proxy({}, {get:(_t,k)=>k==='canvas'?{}:()=>{},set:()=>true});
class El{
 constructor(dataset={}){this.dataset=dataset;this.hidden=false;this.disabled=false;this.checked=false;this.textContent='';this.value='';this.handlers={};this.attrs={};}
 addEventListener(k,fn){this.handlers[k]=fn;}
 setAttribute(k,v){this.attrs[k]=v;}
 getContext(){return canvasContext;}
 getBoundingClientRect(){return {left:0,top:0,width:320,height:400};}
 fire(k,e={}){if(k!=='click'||!this.disabled)this.handlers[k]?.({currentTarget:this,...e});}
}
const ids=Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],new El()]));
const checks=Array.from({length:4},()=>new El());
const nav=['capture','mark','report'].map(step=>new El({step}));
const sessions=['0','1'].map(session=>new El({session}));
const regions=['Testa','Região dos olhos','Bochecha D','Bochecha E','Queixo'].map(region=>new El({region}));
const collections={'#checklist input':checks,'[data-step]':nav,'[data-session]':sessions,'[data-region]':regions};
let printed=0;
const context=vm.createContext({document:{getElementById:id=>ids[id],querySelectorAll:s=>collections[s]},window:{print:()=>printed++}});
vm.runInContext(script,context);
assert.equal(ids.start.disabled,true);
checks.forEach(c=>{c.checked=true;c.fire('change')});
assert.equal(ids.start.disabled,false);
ids.start.fire('click');assert.equal(ids.mark.hidden,false);
regions[0].fire('click');assert.match(ids.marklist.textContent,/Testa/);
sessions[1].fire('click');assert.match(ids.marklist.textContent,/Nenhuma/);
regions[4].fire('click');ids.undo.fire('click');assert.match(ids.marklist.textContent,/Nenhuma/);
regions[3].fire('click');ids.markcanvas.fire('click',{clientX:100,clientY:150});
ids.note.value='<img src=x> Registro fictício';ids.note.fire('input');
ids.prepare.fire('click');assert.equal(ids.report.hidden,false);
assert.match(ids.reportMarks0.textContent,/Testa/);assert.match(ids.reportMarks1.textContent,/Bochecha E.*Ponto livre/);assert.equal(ids.reportNote.textContent,ids.note.value);
ids.print.fire('click');assert.equal(printed,1);
ids.edit.fire('click');ids.clear.fire('click');assert.match(ids.marklist.textContent,/Nenhuma/);
ids.prepare.fire('click');ids.reset.fire('click');assert.equal(ids.start.disabled,true);assert.equal(ids.note.value,'');
assert.equal(nav[1].disabled,true);assert.equal(nav[2].disabled,true);
console.log('OK: fluxo documental simulado, sessões independentes, texto seguro, impressão explícita, reset e ausência de APIs de rede/persistência.');
