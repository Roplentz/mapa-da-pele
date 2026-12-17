import {lateral,fundir} from '../app/multivista.js';
import assert from 'node:assert/strict';
function modelo(graus,delta=0){
 const v=Array.from({length:468},()=>[0,0,0]);
 v[33]=[-60,0,0];v[263]=[60,0,0];v[10]=[0,-60,0];v[152]=[0,120,0];v[1]=[0,30,-30+delta];
 const a=graus*Math.PI/180;
 return v.map(([u,b,c])=>({x:150+u*Math.cos(a)-c*Math.sin(a),y:150+b,z:u*Math.sin(a)+c*Math.cos(a)}));
}
const f=modelo(0),a=lateral(f,modelo(45,5)),b=lateral(f,modelo(-45,5));
assert.equal(fundir(f,[]),f);
assert.ok(fundir(f,[a,b])[1].z>fundir(f,[a])[1].z);
assert.equal(f[1].z,-30);
assert.throws(()=>lateral(f,modelo(0)));
assert.throws(()=>lateral(f,modelo(80)));
assert.throws(()=>lateral(f,[]));
assert.throws(()=>lateral(modelo(35),f));
