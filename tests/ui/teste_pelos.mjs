// Execute com node tests/ui/teste_pelos.mjs. Compara regiões sintéticas, sem fotos.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
const html=readFileSync(new URL('../../app/index.html',import.meta.url),'utf8');
const bloco=(inicio,fim)=>html.slice(html.indexOf('function '+inicio+'('),html.indexOf('function '+fim+'('));
const mascara=runInNewContext(bloco('boxes','pct')+bloco('mascaraPelos','luzLocal')+';mascaraPelos');
const w=160,h=120,n=w*h;
const regiao=new Uint8Array(n).fill(12),pele=new Uint8Array(n).fill(1);
const tom=new Float32Array(n).fill(54);
assert.equal(mascara(tom,pele,regiao,w,h).some(Boolean),false);
for(const brilho of [16,92]){
  const l=tom.slice();
  for(let y=22;y<98;y++)for(let x=30;x<130;x+=3)l[y*w+x]=brilho;
  const m=mascara(l,pele,regiao,w,h);
  assert.equal(m[60*w+80],1);
  assert.equal(m[60*w+5],0);
  assert.equal(mascara(l,pele,new Uint8Array(n).fill(1),w,h).some(Boolean),false);
  const recorte=pele.slice();recorte[60*w+80]=0;
  assert.equal(mascara(l,recorte,regiao,w,h)[60*w+80],0);
}
console.log('Máscara sintética aprovada para fundo uniforme, fios claros e escuros e áreas protegidas.');
