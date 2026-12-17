// Malha ortográfica local. O buffer de profundidade também define a superfície selecionável.
const $=id=>document.getElementById(id);
const cross=(a,b,c)=>(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
const rad=Math.PI/180;
const norm=v=>(v%360+540)%360-180;
const limitar=(v,a,b)=>Math.max(a,Math.min(b,v));
function triangulos(edges){
  const f=[];
  for(let i=0;i<edges.length;i+=3){
    const a=edges[i],b=edges[i+1],c=edges[i+2];
    if(!c||a.end!==b.start||b.end!==c.start||c.end!==a.start)throw Error('Malha incompatível');
    f.push([a.start,a.end,b.end]);
  }
  // Completa visualmente os contornos abertos dos olhos e da boca com a textura observada.
  for(const arco of [[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246],
    [263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466],
    [78,95,88,178,87,14,317,402,318,324,308,415,310,311,312,13,82,81,80,191]]){
    for(let i=0;i<arco.length/2;i++){
      const [a,b,c,d]=[arco[i],arco[i+1],arco[arco.length-1-i],arco[(arco.length-i)%arco.length]];
      if(a!==d)f.push([a,b,d]);
      if(b!==c)f.push([b,c,d]);
    }
  }
  return f;
}
function projetar(s){
  const a=s.yaw*rad,b=s.pitch*rad,ca=Math.cos(a),sa=Math.sin(a),cb=Math.cos(b),sb=Math.sin(b);
  const k=Math.min(s.w/s.W,s.h/s.H)*s.zoom*.86;
  return s.vertices.map(v=>{
    const x=v.x-s.W/2,y=v.y-s.H/2,z=s.centre-v.z;
    const t=z*ca-x*sa;
    return {x:s.w/2+k*(x*ca+z*sa)+s.panX*s.w,y:s.h/2+k*(y*cb-t*sb)+s.panY*s.h,z:k*(y*sb+t*cb)};
  });
}
function renderizar(s){
  const {ctx,w,h,img,depth,face,vertices,tri,W,H,tex}=s;
  const v=s.proj=projetar(s),out=img.data;
  out.fill(0);depth.fill(-Infinity);face.fill(-1);
  const verso=Math.abs(s.yaw)>90;
  const modo=$('dStyle').value;
  const tons=modo==='relevo'?v.map(()=>[0,0,0]):null;
  if(tons){
    for(const [i,j,k] of tri){
      const a=v[i],b=v[j],c=v[k],sign=Math.sign(cross(vertices[i],vertices[j],vertices[k]));
      const nx=(b.y-a.y)*(c.z-a.z)-(c.y-a.y)*(b.z-a.z),ny=(b.z-a.z)*(c.x-a.x)-(c.z-a.z)*(b.x-a.x);
      for(const id of [i,j,k]){tons[id][0]+=sign*nx;tons[id][1]+=sign*ny;tons[id][2]+=sign*cross(a,b,c)}
    }
    for(let i=0;i<tons.length;i++){
      const [x,y,z]=tons[i];
      tons[i]=limitar(.44+.57*(.8*z-.38*x-.46*y)/(Math.hypot(x,y,z)||1),.14,1);
    }
  }
  for(let t=0;t<tri.length;t++){
    const [i,j,l]=tri[t],a=v[i],b=v[j],c=v[l],p=vertices[i],q=vertices[j],r=vertices[l];
    const area=cross(a,b,c),ori=cross(p,q,r);
    if(Math.abs(area)<.01||Math.abs(ori)<.01)continue;
    const atras=area*ori<0;
    const x0=Math.max(0,Math.floor(Math.min(a.x,b.x,c.x))),x1=Math.min(w-1,Math.ceil(Math.max(a.x,b.x,c.x)));
    const y0=Math.max(0,Math.floor(Math.min(a.y,b.y,c.y))),y1=Math.min(h-1,Math.ceil(Math.max(a.y,b.y,c.y)));
    for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
      const u=((b.x-x)*(c.y-y)-(b.y-y)*(c.x-x))/area;
      const m=((c.x-x)*(a.y-y)-(c.y-y)*(a.x-x))/area,n=1-u-m;
      if(u<-.00001||m<-.00001||n<-.00001)continue;
      const z=u*a.z+m*b.z+n*c.z,ix=y*w+x;
      if(z<=depth[ix])continue;
      depth[ix]=z;face[ix]=atras||verso?-1:t;
      const o=4*ix,borda=Math.min(u,m,n)<.035;
      if(atras||verso){out[o]=65;out[o+1]=169;out[o+2]=166;out[o+3]=borda?195:35;continue}
      if(tons){const luz=u*tons[i]+m*tons[j]+n*tons[l];out[o]=luz*164;out[o+1]=luz*231;out[o+2]=luz*221}
      else{
        const X=limitar(Math.floor(u*p.x+m*q.x+n*r.x),0,W-1),Y=limitar(Math.floor(u*p.y+m*q.y+n*r.y),0,H-1);
        const jx=4*(Y*W+X);
        out[o]=tex[jx];out[o+1]=tex[jx+1];out[o+2]=tex[jx+2];
        if(modo==='rede'&&borda){out[o]*=.68;out[o+1]=out[o+1]*.68+81;out[o+2]=out[o+2]*.68+74}
      }
      out[o+3]=255;
    }
  }
  ctx.putImageData(img,0,0);
  $('dAngle').textContent=Math.round(s.yaw)+'° · '+(verso?'Verso da malha · sem foto':Math.round(s.zoom*100)+'%');
  notas(s);
}
function ponto(s,e){
  const x=Math.round(e.x),y=Math.round(e.y);
  if(x<0||y<0||x>=s.w||y>=s.h)return;
  const t=s.face[y*s.w+x];if(t<0)return;
  const [i,j,k]=s.tri[t],a=s.proj[i],b=s.proj[j],c=s.proj[k],d=cross(a,b,c);
  return [i,j,k,cross({x,y},b,c)/d,cross({x,y},c,a)/d];
}
function notas(s){
  const {ctx,w,h,proj,depth,face}=s;
  ctx.save();ctx.lineCap='round';ctx.lineWidth=3*s.dpr;ctx.font='bold '+12*s.dpr+'px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
  const marcas=s.drag?.pontos?[...s.marcas,{pontos:s.drag.pontos}]:s.marcas;
  marcas.forEach(({pontos},idx)=>{
    let inicio=null,ligar=false;
    ctx.strokeStyle=idx===s.sel?'#ffda79':'#67f7e1';ctx.beginPath();
    for(const [i,j,k,u,m] of pontos){
      const a=proj[i],b=proj[j],c=proj[k],val=l=>a[l]*u+b[l]*m+c[l]*(1-u-m);
      const x=Math.round(val('x')),y=Math.round(val('y')),pos=y*w+x;
      if(x<0||y<0||x>=w||y>=h||face[pos]<0||Math.abs(depth[pos]-val('z'))>3*s.dpr){ligar=false;continue}
      if(!inicio)inicio={x,y};
      if(ligar)ctx.lineTo(x,y);else ctx.moveTo(x,y);
      ligar=true;
    }
    ctx.stroke();
    if(!inicio)return;
    const {x,y}=inicio;
    ctx.fillStyle='#063b41';ctx.beginPath();ctx.arc(x,y,10*s.dpr,0,2*Math.PI);ctx.fill();ctx.stroke();
    ctx.fillStyle='white';ctx.fillText(String(idx+1),x,y);
  });
  ctx.restore();
}
export async function abrir3D({vertices,imagem,edges,marcas=[],salvar,salva}){
  const dlg=$('d3'),cv=$('dView'),ctx=cv.getContext('2d'),W=imagem.width,H=imagem.height;
  if(vertices.length<468||!vertices.every(p=>[p.x,p.y,p.z].every(Number.isFinite)))throw Error('Geometria indisponível');
  const base=document.createElement('canvas');base.width=W;base.height=H;
  const bx=base.getContext('2d');bx.drawImage(imagem,0,0);
  const tex=bx.getImageData(0,0,W,H).data;
  const lista=Array.isArray(marcas)?marcas.filter(m=>Array.isArray(m?.pontos)&&m.pontos.length&&m.pontos.every(p=>Array.isArray(p)&&p.length===5&&p.every(Number.isFinite)&&p.slice(0,3).every(i=>Number.isInteger(i)&&i>=0&&i<468))):[];
  const s={ctx,W,H,tex,vertices,tri:triangulos(edges),centre:(vertices[234].z+vertices[454].z+2*vertices[1].z)/4,
    yaw:0,pitch:0,zoom:1,panX:0,panY:0,sel:lista.length-1,marcas:structuredClone(lista),hist:[],modo:'girar'};
  let frame=0,busy=false;
  const atualizar=()=>{if(!frame)frame=requestAnimationFrame(()=>{frame=0;if(s.img)renderizar(s)})};
  const selecionar=()=>{
    const m=s.marcas[s.sel];
    $('dCount').textContent=s.marcas.length+(s.marcas.length===1?' marcação':' marcações');
    $('dList').replaceChildren(...s.marcas.map((a,i)=>new Option((i+1)+' · '+(a.nome||(a.pontos.length>1?'Traçado':'Ponto')),i)));
    $('dList').value=String(s.sel);$('dLabel').value=m?.nome||'';
    for(const id of ['dListBox','dLabelBox','dRemove'])$(id).hidden=!m;
    $('dUndo').disabled=!s.hist.length;atualizar();
  };
  function guardar(){s.hist.push(s.marcas.slice());if(s.hist.length>30)s.hist.shift()}
  function ferramenta(modo){
    s.modo=modo;for(const b of dlg.querySelectorAll('[data-dtool]'))b.setAttribute('aria-pressed',String(b.dataset.dtool===modo));
    cv.style.cursor=modo==='girar'?'grab':'crosshair';
    $('dTip').textContent=modo==='girar'?'Arraste para girar. Amplie e use Mover para ajustar a posição.':modo==='mover'?'Arraste para reposicionar a face.':modo==='linha'?'Deslize sobre a superfície visível para traçar.':'Toque na superfície visível e nomeie o ponto.';
  }
  const ctrl=new AbortController(),on=(el,t,fn)=>el.addEventListener(t,fn,{signal:ctrl.signal});
  for(const b of dlg.querySelectorAll('[data-dtool]'))on(b,'click',()=>ferramenta(b.dataset.dtool));
  on($('dStyle'),'change',atualizar);$('dStyle').value='foto';
  $('dScale').value=100;
  on($('dScale'),'input',e=>{s.zoom=+e.target.value/100;atualizar()});
  on($('dFront'),'click',()=>{s.pitch=s.yaw=s.panX=s.panY=0;s.zoom=1;$('dScale').value=100;atualizar()});
  for(const [id,delta] of [['dLeft',-30],['dRight',30]])on($(id),'click',()=>{s.yaw=norm(s.yaw+delta);atualizar()});
  on($('dList'),'change',e=>{s.sel=+e.target.value;selecionar()});
  on($('dLabel'),'input',e=>{
    const m=s.marcas[s.sel];if(!m)return;
    s.marcas[s.sel]={...m,nome:e.target.value};
    $('dList').selectedOptions[0].textContent=(s.sel+1)+' · '+(e.target.value||'Marcação');
  });
  on($('dRemove'),'click',()=>{guardar();s.marcas.splice(s.sel,1);s.sel=s.marcas.length-1;selecionar()});
  on($('dUndo'),'click',()=>{if(s.hist.length){s.marcas=s.hist.pop();s.sel=s.marcas.length-1;selecionar()}});
  const pos=e=>{const r=cv.getBoundingClientRect();return{x:(e.clientX-r.left)*s.w/r.width,y:(e.clientY-r.top)*s.h/r.height}};
  on(cv,'pointerdown',e=>{
    if(!s.w||s.drag||busy||e.button!==0)return;
    if(frame){cancelAnimationFrame(frame);frame=0;if(s.img)renderizar(s)}
    const p=pos(e);cv.setPointerCapture(e.pointerId);
    s.drag={id:e.pointerId,p,modo:s.modo};
    if(['linha','ponto'].includes(s.modo)){
      const a=ponto(s,p);s.drag.pontos=a?[a]:[];
      if(!a)$('dTip').textContent='Escolha uma região com superfície visível. Use Frente para retornar.';
    }
  });
  on(cv,'pointermove',e=>{
    const d=s.drag;if(d?.id!==e.pointerId)return;
    const p=pos(e),dx=p.x-d.p.x,dy=p.y-d.p.y;
    if(d.modo==='girar'){s.yaw=norm(s.yaw+dx*220/s.w);s.pitch=limitar(s.pitch-dy*140/s.h,-55,55)}
    else if(d.modo==='mover'){s.panX=limitar(s.panX+dx/s.w,-.7,.7);s.panY=limitar(s.panY+dy/s.h,-.7,.7)}
    else if(d.modo==='linha'&&d.pontos.length){
      if(Math.hypot(dx,dy)<2*s.dpr)return;
      const a=ponto(s,p);if(!a||d.fim){d.fim=true;return}
      d.pontos.push(a);
    }else return;
    d.p=p;atualizar();
  });
  on(cv,'pointerup',e=>{
    const d=s.drag;if(d?.id!==e.pointerId)return;s.drag=null;
    if(d.pontos?.length>=(d.modo==='linha'?2:1)){
      guardar();s.marcas.push({nome:'',pontos:d.pontos});s.sel=s.marcas.length-1;
      $('dTip').textContent='Marcação ancorada. Edite a descrição na lista abaixo.';selecionar();
    }else atualizar();
  });
  on(cv,'lostpointercapture',e=>{if(s.drag?.id===e.pointerId){s.drag=null;atualizar()}});
  on($('dClose'),'click',()=>{if(!busy)dlg.close()});
  on(dlg,'cancel',e=>{if(busy)e.preventDefault()});
  $('dOK').textContent=salva?'Salvar na sessão':'Aplicar';
  $('dScope').textContent=salva?'A edição será salva apenas nesta sessão local.':'Após aplicar, salve a avaliação no acompanhamento para guardar as marcações.';
  on($('dOK'),'click',async()=>{
    if(busy||s.drag)return;busy=true;dlg.inert=true;
    try{await salvar(s.marcas);dlg.close()}
    catch(e){$('dTip').textContent='Falha ao salvar. Confira a sessão e o armazenamento local.'}
    finally{busy=false;dlg.inert=false}
  });
  const resize=new ResizeObserver(()=>{
    if(!dlg.open)return;
    s.dpr=Math.min(devicePixelRatio,1.6,1000/Math.max(cv.clientWidth,cv.clientHeight));
    s.w=cv.width=Math.max(1,Math.round(cv.clientWidth*s.dpr));s.h=cv.height=Math.max(1,Math.round(cv.clientHeight*s.dpr));
    s.depth=new Float32Array(s.w*s.h);s.face=new Int32Array(s.w*s.h);s.img=ctx.createImageData(s.w,s.h);atualizar();
  });
  on(dlg,'close',()=>{ctrl.abort();resize.disconnect();cancelAnimationFrame(frame);cv.width=cv.height=1;$('dLabel').value='';$('dList').replaceChildren()});
  dlg.showModal();resize.observe(cv);ferramenta('girar');selecionar();
}
