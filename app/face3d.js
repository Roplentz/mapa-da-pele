import {fundir,lateral} from './multivista.js';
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
  const metal=modo==='titanio',porcelana=modo==='porcelana';
  const ang=+$('dLight').value*rad,lx=.89*Math.sin(ang),ly=-.456,lz=.89*Math.cos(ang);
  const forca=+$('dPower').value/100,alpha=+$('dWire').value/100;
  const tons=(modo==='relevo'||metal||porcelana)?v.map(()=>[0,0,0]):null;
  if(tons){
    for(const [i,j,k] of tri){
      const a=v[i],b=v[j],c=v[k],sign=Math.sign(cross(vertices[i],vertices[j],vertices[k]));
      const nx=(b.y-a.y)*(c.z-a.z)-(c.y-a.y)*(b.z-a.z),ny=(b.z-a.z)*(c.x-a.x)-(c.z-a.z)*(b.x-a.x);
      for(const id of [i,j,k]){tons[id][0]+=sign*nx;tons[id][1]+=sign*ny;tons[id][2]+=sign*cross(a,b,c)}
    }
    for(let i=0;i<tons.length;i++){
      const [x,y,z]=tons[i];
      const k=1/(Math.hypot(x,y,z)||1);tons[i]=[x*k,y*k,z*k];
    }
  }
  // Duas passagens: primeiro a superfície voltada para a câmera; depois as faces dobradas (bochecha e
  // mandíbula girando para trás) só onde nada foi desenhado, com a mesma cor, para não abrir buracos.
  for(let passo=0;passo<(verso?1:2);passo++)for(let t=0;t<tri.length;t++){
    const [i,j,l]=tri[t],a=v[i],b=v[j],c=v[l],p=vertices[i],q=vertices[j],r=vertices[l];
    const area=cross(a,b,c),ori=cross(p,q,r);
    if(Math.abs(area)<.01||Math.abs(ori)<.01)continue;
    const dobrada=area*ori<0;
    if(!verso&&(passo===0)===dobrada)continue;
    const atras=verso&&dobrada;
    const x0=Math.max(0,Math.floor(Math.min(a.x,b.x,c.x))),x1=Math.min(w-1,Math.ceil(Math.max(a.x,b.x,c.x)));
    const y0=Math.max(0,Math.floor(Math.min(a.y,b.y,c.y))),y1=Math.min(h-1,Math.ceil(Math.max(a.y,b.y,c.y)));
    for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
      const u=((b.x-x)*(c.y-y)-(b.y-y)*(c.x-x))/area;
      const m=((c.x-x)*(a.y-y)-(c.y-y)*(a.x-x))/area,n=1-u-m;
      if(u<-.00001||m<-.00001||n<-.00001)continue;
      const z=u*a.z+m*b.z+n*c.z,ix=y*w+x;
      if(passo===1?depth[ix]!==-Infinity:z<=depth[ix])continue;
      depth[ix]=z;face[ix]=atras||verso||dobrada?-1:t;
      const o=4*ix,borda=Math.min(u,m,n)<.035;
      if(atras||verso){out[o]=65;out[o+1]=169;out[o+2]=166;out[o+3]=borda?195:35;continue}
      if(tons){
        // Interpolação das normais por pixel. Somente a superfície simulada recebe luz.
        const f=tons[i],g=tons[j],h0=tons[l];
        const nx=u*f[0]+m*g[0]+n*h0[0],ny=u*f[1]+m*g[1]+n*h0[1],nz=u*f[2]+m*g[2]+n*h0[2];
        const k=1/Math.sqrt(nx*nx+ny*ny+nz*nz+.000001),frente=Math.max(0,nz*k);
        const luz=Math.max(0,(lx*nx+ly*ny+lz*nz)*k);
        const brilho=Math.pow(Math.max(0,2*frente*luz-lz),metal?16:32);
        const aro=(1-frente)*(1-frente);
        const v=limitar(.24+frente*.12+forca*(luz*(metal ? .47:.68)+brilho*(metal ? .78:.16))+aro*(metal ? .5:.18),0,1.1);
        out[o]=v*(metal?197:porcelana?252:153);
        out[o+1]=v*(metal?213:porcelana?244:232);
        out[o+2]=v*(metal?232:porcelana?228:220);
      }else{
        const X=limitar(u*p.x+m*q.x+n*r.x-.5,0,W-1.001),Y=limitar(u*p.y+m*q.y+n*r.y-.5,0,H-1.001);
        const ix0=X|0,iy0=Y|0,dx=X-ix0,dy=Y-iy0,jx=4*(iy0*W+ix0),jy=jx+4*W;
        for(let ch=0;ch<3;ch++){
          const cima=tex[jx+ch]*(1-dx)+tex[jx+4+ch]*dx,baixo=tex[jy+ch]*(1-dx)+tex[jy+4+ch]*dx;
          out[o+ch]=cima*(1-dy)+baixo*dy;
        }
        if(modo==='rede'&&borda){out[o]*=1-alpha;out[o+1]=out[o+1]*(1-alpha)+alpha*255;out[o+2]=out[o+2]*(1-alpha)+alpha*226}
      }
      out[o+3]=255;
    }
  }
  ctx.putImageData(img,0,0);
  if(!s.exportando)$('dAngle').textContent=Math.round(s.yaw)+'° · '+(verso?'Verso da malha · sem foto':Math.round(s.zoom*100)+'%');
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
export async function abrir3D({detectar,vertices,imagem,edges,marcas=[],salvar,salva}){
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
    if(modo!=='girar')parar();
    s.modo=modo;for(const b of dlg.querySelectorAll('[data-dtool]'))b.setAttribute('aria-pressed',String(b.dataset.dtool===modo));
    cv.style.cursor=modo==='girar'?'grab':'crosshair';
    $('dTip').textContent=modo==='girar'?'Arraste para girar. Use dois dedos para ampliar ou reduzir.':modo==='mover'?'Arraste para reposicionar a face.':modo==='linha'?'Deslize sobre a superfície visível para traçar.':'Toque na superfície visível e nomeie o ponto.';
  }
  const ctrl=new AbortController(),on=(el,t,fn)=>el.addEventListener(t,fn,{signal:ctrl.signal});
  for(const b of dlg.querySelectorAll('[data-dtool]'))on(b,'click',()=>ferramenta(b.dataset.dtool));
  const fundos={jade:['#286361','#061e26'],noite:['#485166','#101522'],areia:['#fff7e7','#b8a68d']};
  function fundo(){
    const [a,b]=fundos[$('dBg').value];
    cv.parentElement.style.setProperty('--luz',a);cv.parentElement.style.setProperty('--sombra',b);
  }
  function estilo(){
    const modo=$('dStyle').value;
    $('dWireBox').hidden=modo!=='rede';
    $('dLightBox').hidden=['foto','rede'].includes(modo);
    atualizar();
  }
  $('dStyle').value='foto';$('dBg').value='jade';fundo();estilo();
  const vistas=[],entrada=$('dFile'),aviso=$('dStatus');
  let combinar=true;
  $('dMulti').open=false;
  function rever(){
    s.vertices=fundir(vertices,combinar?vistas:[]);
    s.nFotos=1+(combinar?vistas.length:0);
    $('dTotal').textContent=s.nFotos+' de 3 fotos';
    $('dCompare').disabled=$('dClear').disabled=!vistas.length;
    $('dCompare').textContent=combinar?'Só frontal':'Combinar';
    $('dAdd').disabled=vistas.length===2;
    aviso.textContent=vistas.length?'Ângulos estimados · '+vistas.map(v=>Math.round(v.giro)+'°').join(' e '):'Frontal pronta';
    atualizar();
  }
  rever();
  on($('dCompare'),'click',()=>{combinar=!combinar;rever()});
  on($('dClear'),'click',()=>{vistas.length=0;combinar=true;rever()});
  on($('dAdd'),'click',()=>entrada.click());
  on(entrada,'change',async()=>{
    const arquivo=entrada.files[0];entrada.value='';
    if(!arquivo||vistas.length>=2)return;
    parar();aviso.textContent='Alinhando…';
    $('dAdd').disabled=$('dClear').disabled=$('dCompare').disabled=true;
    let img,erro;
    try{
      img=await createImageBitmap(arquivo);
      if(ctrl.signal.aborted)return;
      const c=document.createElement('canvas'),k=Math.min(1,1440/Math.max(img.width,img.height));
      c.width=Math.round(img.width*k);c.height=Math.round(img.height*k);
      c.getContext('2d').drawImage(img,0,0,c.width,c.height);
      const pontos=await detectar(c);
      if(ctrl.signal.aborted)return;
      const vista=lateral(vertices,pontos);
      if(vistas.some(v=>v.giro*vista.giro>0))throw Error('Este lado já foi usado. Vire para o outro lado.');
      vistas.push(vista);combinar=true;
      $('dStyle').value='porcelana';estilo();
    }catch(e){erro=e.name==='Error'?e.message:'Não foi possível ler a foto. Tente JPEG ou PNG.'}
    finally{
      img?.close();
      if(!ctrl.signal.aborted){rever();if(erro)aviso.textContent=erro}
    }
  });
  on($('dStyle'),'change',estilo);on($('dBg'),'change',fundo);
  for(const id of ['dLight','dPower','dWire']){
    $(id).value=$(id).defaultValue;on($(id),'input',atualizar);
  }
  let anim=0,tempo=0;
  function parar(){
    cancelAnimationFrame(anim);anim=0;
    $('dAuto').textContent='▶ Girar';$('dAuto').setAttribute('aria-pressed','false');
  }
  function giro(t){
    if(!dlg.open||document.hidden){parar();return}
    s.yaw=norm(s.yaw+Math.min(90,t-tempo)*.024);tempo=t;atualizar();
    anim=requestAnimationFrame(giro);
  }
  parar();
  on($('dAuto'),'click',()=>{
    if(anim){parar();return}
    ferramenta('girar');tempo=performance.now();anim=requestAnimationFrame(giro);
    $('dAuto').textContent='Ⅱ Pausar';$('dAuto').setAttribute('aria-pressed','true');
  });
  on(document,'visibilitychange',()=>{if(document.hidden)parar()});
  function ampliar(ativa){
    dlg.classList.toggle('expandido',ativa);
    $('dFull').textContent=ativa?'Sair da tela cheia':'⛶ Tela cheia';
    $('dFull').setAttribute('aria-pressed',String(ativa));
    if(ativa)ferramenta('girar');
  }
  ampliar(false);
  on($('dFull'),'click',()=>ampliar(!dlg.classList.contains('expandido')));
  on(dlg,'cancel',e=>{if(dlg.classList.contains('expandido')){e.preventDefault();ampliar(false)}});
  for(const b of dlg.querySelectorAll('[data-pose]'))on(b,'click',()=>{
    parar();s.yaw=+b.dataset.pose;s.pitch=s.panX=s.panY=0;s.zoom=1;$('dScale').value=100;atualizar();
  });
  for(const id of ['dLeft','dFront','dRight'])on($(id),'click',parar);
  on($('dExport'),'click',async()=>{
    if(!s.img||busy||s.drag)return;
    parar();
    if(Math.abs(s.yaw)>90){$('dTip').textContent='Volte à superfície frontal para exportar.';return}
    const botao=$('dExport');botao.disabled=true;
    try{
      const k=2560/Math.max(s.w,s.h),w=Math.round(s.w*k),h=Math.round(s.h*k);
      const criar=()=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
      const camada=criar(),saida=criar(),x=camada.getContext('2d'),y=saida.getContext('2d');
      renderizar({...s,exportando:true,w,h,ctx:x,dpr:s.dpr*k,img:x.createImageData(w,h),depth:new Float32Array(w*h),face:new Int32Array(w*h)});
      const [a,b]=fundos[$('dBg').value];
      y.save();y.scale(w,h);const grad=y.createRadialGradient(.5,.43,0,.5,.43,.53);
      grad.addColorStop(0,a);grad.addColorStop(1,b);y.fillStyle=grad;y.fillRect(0,0,1,1);y.restore();
      y.drawImage(camada,0,0);
      const tam=Math.min(35,Math.floor(w/34));
      y.fillStyle='#06252bd9';y.fillRect(0,h-tam*2.1,w,tam*2.1);
      y.fillStyle='white';y.font='500 '+tam+'px sans-serif';
      y.fillText('Face 3D Studio · '+$('dStyle').selectedOptions[0].text+' · '+Math.round(s.yaw)+'° · '+s.nFotos+' foto(s) · Superfície estimada',tam*.6,h-tam*.7,w-tam*1.2);
      const blob=await new Promise(resolve=>saida.toBlob(resolve,'image/png'));
      if(ctrl.signal.aborted||!dlg.open)return;
      if(!blob)throw Error('PNG indisponível');
      const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='face-3d-studio.png';
      link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
      $('dTip').textContent='PNG preparado · '+w+' × '+h+' px. Guarde a imagem em local privado.';
    }catch(e){$('dTip').textContent='Não foi possível gerar o PNG neste aparelho.'}
    finally{botao.disabled=false}
  });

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
  const toques=new Map();let pinca=null;
  const distancia=()=>{const [a,b]=[...toques.values()];return Math.hypot(a.x-b.x,a.y-b.y)};
  on(cv,'pointerdown',e=>{
    if(e.pointerType!=='touch'||busy)return;
    toques.set(e.pointerId,pos(e));cv.setPointerCapture(e.pointerId);
    if(toques.size===2){
      s.drag=null;parar();pinca={inicio:Math.max(1,distancia()),zoom:s.zoom};atualizar();
    }
  });
  on(cv,'pointermove',e=>{
    if(!toques.has(e.pointerId))return;
    toques.set(e.pointerId,pos(e));
    if(pinca&&toques.size===2){
      s.zoom=limitar(pinca.zoom*distancia()/pinca.inicio,.65,2.2);
      $('dScale').value=Math.round(100*s.zoom);atualizar();
    }
  });
  for(const nome of ['pointerup','pointercancel','lostpointercapture'])on(cv,nome,e=>{
    toques.delete(e.pointerId);if(!toques.size)pinca=null;
  });

  on(cv,'pointerdown',e=>{
    if(toques.size>1||pinca)return;parar();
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
  on(dlg,'close',()=>{parar();dlg.classList.remove('expandido');ctrl.abort();resize.disconnect();cancelAnimationFrame(frame);cv.width=cv.height=1;$('dLabel').value='';$('dList').replaceChildren()});
  dlg.showModal();resize.observe(cv);ferramenta('girar');selecionar();
}
