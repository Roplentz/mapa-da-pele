// Testes isolados do fluxo de compartilhamento; sem fotos, rede ou Supabase.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const html=readFileSync(new URL('../../app/index.html',import.meta.url),'utf8');
const start=html.indexOf('let PDFREQ=null,PDFSHARE=null');
const end=html.indexOf("$('bPdf').onclick",start);
assert(start>=0&&end>start);
const elements={};
const $=id=>elements[id]??={hidden:false,disabled:false,value:'',textContent:'',focus(){},addEventListener(event,fn){this[event]=fn}};
let compartilhados=[],avisos=[],construcao=0,abortar=false,permitir=true;
let desbloquear=null;
const ctx=vm.createContext({
  $,File,Blob,console,MODO:'comercial',PERFIL:{nome:'Teste'},esc:x=>x,
  lerMarca:()=>({}),openConta:()=>{},msg:t=>avisos.push(t),status:t=>avisos.push(t),window:{},
  document:{fonts:{load:async()=>{}}},
  navigator:{canShare:()=>permitir,share:async p=>{if(abortar)throw Object.assign(new Error('cancelado'),{name:'AbortError'});compartilhados.push(p.files[0])}},
  relAvaliacao:async()=>{construcao++;if(desbloquear)await desbloquear;return[]},
  relEvolucao:async()=>{construcao++;return[]},montarPDF:async()=>new Blob(['%PDF-1.4'],{type:'application/pdf'}),saveFile:async()=>true
});
vm.runInContext(html.slice(start,end),ctx);
const abrir=()=>vm.runInContext("pedirPDF({tipo:'avaliacao',s:{},desc:'Teste',titulo:'Teste',arquivo:'teste.pdf'})",ctx);
abrir();assert.equal($('pdfShare').hidden,false);
await $('pdfShare').onclick();assert.equal(construcao,1);assert.equal(compartilhados.length,0);assert.equal($('pdfShare').textContent,'Compartilhar PDF');
abortar=true;await $('pdfShare').onclick();assert.equal($('pdfdlg').hidden,false);assert.equal(compartilhados.length,0);
abortar=false;await $('pdfShare').onclick();assert.equal(compartilhados.length,1);assert.equal(compartilhados[0].name,'teste.pdf');assert.equal($('pdfdlg').hidden,true);
abrir();await $('pdfShare').onclick();$('pdfNome').value='Outro cliente';$('pdfNome').input();assert.equal($('pdfShare').textContent,'Preparar compartilhamento');await $('pdfShare').onclick();assert.equal(construcao,3);assert.equal(compartilhados.length,1);
abrir();let resolve;desbloquear=new Promise(r=>{resolve=r});const pendente=$('pdfShare').onclick();await new Promise(r=>setImmediate(r));$('pdfX').onclick();abrir();resolve();await pendente;desbloquear=null;assert.equal($('pdfShare').textContent,'Preparar compartilhamento');assert.equal(compartilhados.length,1);
permitir=false;abrir();assert.equal($('pdfShare').hidden,true);permitir=true;ctx.MODO='pesquisa';abrir();assert.equal($('pdfShare').hidden,true);
console.log('OK: preparo separado, cancelamento, compartilhamento, edição do nome, troca de relatório, modo pesquisa e navegador sem suporte.');
