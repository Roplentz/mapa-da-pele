// banco simulado em memória para testar a interface
(function(){
 const T={mdp_profissionais:[],mdp_participantes:[],mdp_participantes_identificacao:[],mdp_consentimentos:[],mdp_anamneses:[],mdp_procedimentos:[],mdp_sessoes:[],mdp_metricas_zona:[],mdp_convites:[],mdp_auditoria:[],mdp_v_pesquisa_anamnese:[],mdp_v_pesquisa_sessoes:[]};
 const PK={mdp_convites:'email',mdp_participantes_identificacao:'participante_id',mdp_metricas_zona:['sessao_id','zona']};
 let user=null;const uid=()=>crypto.randomUUID();window.__T=T;
 function calc(t,r){if(t=='mdp_profissionais'){r.email=user.email;if(!r.papel||r.papel=='coordenador'&&user.email!='plentz.rodrigo@gmail.com')r.papel=user.email=='plentz.rodrigo@gmail.com'?'coordenador':(r.papel||'profissional');r.criado_em=r.criado_em||new Date().toISOString()}
  if(t=='mdp_convites'){r.criado_em=new Date().toISOString();r.aceito_em=null}
  if(t=='mdp_participantes'){r.id=r.id||uid();r.profissional_id=user.id;r.situacao=r.situacao||'ativo'}
  if(t=='mdp_anamneses'&&r.fitz_respostas){const s=r.fitz_respostas.reduce((a,b)=>a+b,0);r.fitz_pontos=s;r.fitz_tipo_questionario=s<=7?'I':s<=16?'II':s<=24?'III':s<=30?'IV':'V-VI'}
  if(t=='mdp_anamneses')r.macos_ano=r.tabagismo=='nunca'?0:(r.cigarros_dia!=null&&r.anos_fumando!=null?Math.round(r.cigarros_dia/20*r.anos_fumando*10)/10:null);
  if(!r.id&&!PK[t])r.id=uid();return r}
 const key=(t,r)=>{const k=PK[t]||'id';return Array.isArray(k)?k.map(x=>r[x]).join('|'):r[k]};
 function Q(t){this.t=t;this.f=[];this.op='select';this.rows=null;this.ord=null;this.one=0}
 Q.prototype.select=function(){if(this.op=='select')this.op='select';this.ret=true;return this};
 Q.prototype.eq=function(k,v){this.f.push(r=>String(r[k])===String(v));return this};
 Q.prototype.order=function(k,o){this.ord=[k,o&&o.ascending===false?-1:1];return this};
 Q.prototype.not=function(k){this.f.push(r=>r[k]!=null);return this};Q.prototype.limit=function(n){this.lim=n;return this};Q.prototype.maybeSingle=function(){this.one=1;return this};Q.prototype.single=function(){this.one=2;return this};
 Q.prototype.insert=function(r){this.op='insert';this.rows=[].concat(r);return this};
 Q.prototype.upsert=function(r){this.op='upsert';this.rows=[].concat(r);return this};
 Q.prototype.update=function(r){this.op='update';this.rows=r;return this};
 Q.prototype.delete=function(){this.op='delete';return this};
 Q.prototype.then=function(ok,er){return Promise.resolve(this.run()).then(ok,er)};
 Q.prototype.run=function(){const t=T[this.t];let data;
  if(this.op=='insert'){for(const r of this.rows){if(this.t=='mdp_convites'&&t.find(x=>x.email==r.email))return{error:{message:'duplicate key value violates unique constraint "mdp_convites_pkey"'}};if(this.t=='mdp_participantes'&&t.find(x=>x.codigo==r.codigo))return{error:{message:'duplicate key value violates unique constraint "participantes_codigo_key"'}}}
    data=this.rows.map(r=>calc(this.t,{...r}));t.push(...data)}
  else if(this.op=='upsert'){data=this.rows.map(r=>{r=calc(this.t,{...r});const i=t.findIndex(x=>key(this.t,x)==key(this.t,r));if(i>=0)t[i]={...t[i],...r};else t.push(r);return r})}
  else if(this.op=='update'){data=t.filter(r=>this.f.every(f=>f(r)));data.forEach(r=>calc(this.t,Object.assign(r,this.rows)))}
  else if(this.op=='delete'){data=t.filter(r=>this.f.every(f=>f(r)));T[this.t]=t.filter(r=>!data.includes(r))}
  else{data=t.filter(r=>this.f.every(f=>f(r)));if(this.ord){const [k,d]=this.ord;data=[...data].sort((a,b)=>String(a[k]).localeCompare(String(b[k]))*d)}}
  if(this.lim)data=data.slice(0,this.lim);data=JSON.parse(JSON.stringify(data));
  if(this.one)return{data:data[0]||null,error:this.one==2&&!data[0]?{message:'no rows'}:null};return{data,error:null}};
 const L=[];const EXIST=['plentz.rodrigo@gmail.com'];window.__auth=[];
 window.supabase={createClient:()=>{
  if(location.hash.includes('access_token')){user={id:'u1',email:'plentz.rodrigo@gmail.com'};const rec=location.hash.includes('recovery');setTimeout(()=>{if(rec)L.forEach(f=>f('PASSWORD_RECOVERY',{user}))},50)}
  return {auth:{getSession:async()=>({data:{session:user?{user}:null}}),getUser:async()=>({data:{user}}),onAuthStateChange:f=>{L.push(f)},
   updateUser:async(u)=>{window.__auth.push(['updateUser',u]);return{data:{user},error:null}},
   signInWithPassword:async({email,password})=>password=='senha12345'?(user={id:email.startsWith('plentz')?'u1':'u2',email},{data:{user},error:null}):{error:{message:'Invalid login credentials'}},
   signUp:async({email,options})=>{window.__auth.push(['signUp',email,options]);return EXIST.includes(email)?{data:{user:{id:'fake',email,identities:[]},session:null},error:null}:email.endsWith('@bloqueado.com')?{data:{},error:{message:'Database error saving new user'}}:{data:{user:{id:'n',email,identities:[{}]},session:null},error:null}},signOut:async()=>{user=null;L.forEach(f=>f('SIGNED_OUT',null))},resetPasswordForEmail:async(e,o)=>{window.__auth.push(['reset',e,o]);return{}}},
  from:t=>new Q(t),
  rpc:async(n,a)=>{const V=window.__V=window.__V||{aberto:true,limite:500,usadas:37};if(n=='mdp_vagas')return{data:{...V,restantes:Math.max(V.limite-V.usadas,0)},error:null};if(n=='mdp_definir_cadastro'){V.aberto=a.p_aberto;V.limite=a.p_limite;return{data:V,error:null}}return{data:T.mdp_participantes_identificacao.filter(r=>r.participante_id==a.p_participante),error:null}}}}};
})();
