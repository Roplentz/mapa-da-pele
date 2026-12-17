// Referencial local em unidades da distância entre os cantos externos dos olhos.
const sub=(a,b)=>[a.x-b.x,a.y-b.y,a.z-b.z];
const dot=(a,b)=>a.reduce((r,x,i)=>r+x*b[i],0);
const cruz=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function unit(v){
  const n=Math.hypot(...v);
  if(n<1e-6)throw Error('Rosto sem referências suficientes.');
  return v.map(x=>x/n);
}
export function alinhar(p){
  if(!p||p.length<468||!p.every(v=>[v.x,v.y,v.z].every(Number.isFinite)))throw Error('Use uma foto nítida com o rosto inteiro.');
  const olhos=sub(p[263],p[33]), escala=Math.hypot(...olhos);
  if(escala<50)throw Error('Aproxime o rosto da câmera.');
  const x=unit(olhos),z=unit(cruz(x,sub(p[152],p[10]))),y=cruz(z,x);
  const giro=Math.atan2(x[2],x[0])*180/Math.PI;
  if(z[2]<0.35||Math.abs(x[1])>.27||Math.abs(y[2])>.32)throw Error('Mantenha a cabeça nivelada, sem inclinar.');
  const pontos=p.map(v=>[x,y,z].map(e=>dot(sub(v,p[33]),e)/escala));
  return {pontos,giro,escala};
}
export function lateral(base,p){
  const a=alinhar(base),b=alinhar(p);
  if(Math.abs(a.giro)>15)throw Error('Comece com uma foto de frente.');
  if(Math.abs(b.giro)<20||Math.abs(b.giro)>60)throw Error('Gire o rosto entre 20° e 60° e mantenha os dois olhos visíveis.');
  const ids=[10,152,1,133,362,61,291,168];
  if(ids.some(i=>Math.hypot(...a.pontos[i].map((x,k)=>x-b.pontos[i][k]))>.28))
    throw Error('Alinhamento insuficiente. Repita com a mesma expressão.');
  return b;
}
export function fundir(base,vistas){
  if(!vistas.length)return base;
  const a=alinhar(base);
  return base.map((p,i)=>{
    if(i>=468)return p;
    let soma=0,peso=1;
    for(const b of vistas){
      const w=Math.max(.1,Math.min(1,.55-Math.sign(b.giro)*(a.pontos[i][0]-.5)));
      const dz=b.pontos[i][2]-a.pontos[i][2];
      soma+=w*Math.max(-.12,Math.min(.12,dz));peso+=w;
    }
    return {...p,z:p.z+a.escala*soma/peso};
  });
}
