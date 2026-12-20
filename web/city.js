import * as T from 'three'
const $=s=>document.getElementById(s)
function init(){
const canvas=$('city'),renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})
const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,1,.4,500)
scene.background=new T.Color(0x24496a);scene.fog=new T.FogExp2(0x234762,.009)
const V=(...v)=>new T.Vector3(...v)
let seed=716
const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
const sky=new T.Mesh(new T.SphereGeometry(400,48,24),new T.ShaderMaterial({side:T.BackSide,vertexShader:`varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,fragmentShader:`varying vec3 p;void main(){float y=normalize(p).y;gl_FragColor=vec4(mix(vec3(.35,.57,.69),vec3(.015,.048,.115),smoothstep(-.08,.22,y)),1.);}`}))
scene.add(sky)
const uniforms={time:{value:0},hit:{value:V(0,0,-20)}}
const sea=new T.Mesh(new T.PlaneGeometry(600,600),new T.ShaderMaterial({uniforms,vertexShader:`varying vec3 q;void main(){q=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);}`,fragmentShader:`varying vec3 q;uniform float time;uniform vec3 hit;
float hash(vec2 p){return fract(sin(dot(p,vec2(11.73,73.7)))*4385.54);}
void main(){
vec2 p=q.xz;float d=distance(cameraPosition,q);float t=time-hit.z;
float ring=sin(4.*(distance(p,hit.xy)-t*8.))*exp(-abs(distance(p,hit.xy)-t*8.)*.55-t*1.5);
float wave=sin(p.y*5.+time*2.+sin(p.x*2.5+p.y))+sin(p.x*3.-time+p.y*7.)+ring;
float shine=pow(.5+.5*sin(p.x*.64+sin(p.y*.35)+wave*.6),9.);
vec3 c=vec3(.022,.097,.147)+vec3(.05,.22,.27)*shine+vec3(.08,.22,.26)*max(0.,ring);
c+=vec3(.6,.33,.13)*pow(hash(floor(p*vec2(.25,6.)+wave*.6)),19.);
gl_FragColor=vec4(mix(c,vec3(.14,.28,.42),smoothstep(60.,220.,d)),1.);}`}))
sea.rotation.x=-Math.PI/2;scene.add(sea)
scene.add(new T.HemisphereLight(0xbbeeff,0x163766,1.6))
const sun=new T.DirectionalLight(0x8ce7ff,2.2);sun.position.set(32,52,-40);scene.add(sun)
let atlas=document.createElement('canvas');atlas.width=128;atlas.height=256
let ctx=atlas.getContext('2d');ctx.fillStyle='#0b1b2c';ctx.fillRect(0,0,128,256)
for(let x=0;x<16;x++)for(let y=0;y<32;y++){ctx.fillStyle=rand()<.29?(rand()<.38?'#ffd39a':'#92d7f6'):'#1a3349';ctx.fillRect(x*8,y*8,5,4)}
let tex=new T.CanvasTexture(atlas);tex.colorSpace=T.SRGBColorSpace
const buildings=[],plain=[],lit=[],obj=new T.Object3D()
function box(arr,x,y,z,w,h,l,c){arr.push([x,y,z,w,h,l,c])}
function batch(arr,mat){
let m=new T.InstancedMesh(new T.BoxGeometry(),mat,arr.length)
arr.forEach(([x,y,z,w,h,l,c],i)=>{obj.position.set(x,y,z);obj.scale.set(w,h,l);obj.updateMatrix();m.setMatrixAt(i,obj.matrix);m.setColorAt(i,new T.Color(c))})
scene.add(m)}
const sites=[]
for(let j=0;j<6;j++)for(let i=0;i<8;i++){
let x=(i-3.5)*10+(i<4?-3:3),z=(2.5-j)*10+(j<3?1:-1)
sites.push([x,z])
box(plain,x,.18,z,9.8,.45,9.8,0x284055)
for(let edge of [-1,1]){
box(lit,x+4.63*edge,.44,z,.045,.045,8.8,0x85cde1)
box(lit,x,.44,z+edge*4.6,8.9,.04,.04,0xe6ad72)}
for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++){
if(!a&&!b)continue
let X=x+a*2.94,Z=z+b*2.94,h=1+rand()**2*(4+11*Math.exp(-((x+10)**2+(z+13)**2)/300)),w=1.6+rand()*.83
box(buildings,X,h/2+.42,Z,w,h,2.12,rand()<.55?0xaad0ed:0xffffff)
box(plain,X,h+.45,Z,w+.04,.14,2.16,0x37556a)
box(plain,X,h+.69,Z,.8,.4,.76,0x233f54)
if(h>7)box(lit,X,h+1,Z,.12,.17,.12,0xff7754)
}}
for(let i=0;i<380;i++){let a=rand()*6.283,d=69+rand()*55,h=2+rand()**3*26
box(buildings,Math.cos(a)*d,h/2,Math.sin(a)*d,2+rand()*5,h,4,0x91a6c5)}
for(let z of [-21,-1,21]){box(plain,0,.65,z,9,.45,1.5,0x55707e);for(let e of [-1,1])box(lit,0,.98,z+e*.72,9,.04,.04,0xffcf80)}
batch(plain,new T.MeshLambertMaterial());batch(buildings,new T.MeshBasicMaterial({map:tex}));batch(lit,new T.MeshBasicMaterial())
let glow=document.createElement('canvas');glow.width=glow.height=64
let g=glow.getContext('2d'),grad=g.createRadialGradient(32,32,0,32,32,32);grad.addColorStop(0,'#fff');grad.addColorStop(.2,'#ffffff80');grad.addColorStop(1,'#ffffff00');g.fillStyle=grad;g.fillRect(0,0,64,64)
const halo=new T.CanvasTexture(glow),markers=sites.map(([x,z],i)=>{
let group=new T.Group();group.position.set(x,0,z);scene.add(group)
let mat=new T.MeshBasicMaterial({color:0x54ffe0,fog:false}),pole=new T.Mesh(new T.CylinderGeometry(.055,.055,1,6),mat),dot=new T.Mesh(new T.SphereGeometry(.31,12,8),mat),ring=new T.Mesh(new T.RingGeometry(.77,.89,32),mat),haze=new T.Sprite(new T.SpriteMaterial({map:halo,blending:T.AdditiveBlending,depthWrite:false}))
ring.rotation.x=-Math.PI/2;ring.position.y=.61;group.add(pole,dot,ring,haze)
return {group,pole,dot,ring,haze,mat,id:'L'+String(i).padStart(2,'0'),y:1,target:1}})
const streaks=new Float32Array(6*2200),rainGeo=new T.BufferGeometry()
for(let i=0;i<streaks.length;i+=6){let x=rand()*160-80,y=rand()*65,z=rand()*160-80;streaks.set([x,y,z,x-.11,y+.88,z],i)}
rainGeo.setAttribute('position',new T.BufferAttribute(streaks,3))
const rain=new T.LineSegments(rainGeo,new T.LineBasicMaterial({color:0xbfeaff,transparent:true,opacity:.24,depthWrite:false}));rain.frustumCulled=false;scene.add(rain)
let yaw=.46,az=1.12,pitch=.53,el=.26,zoom=86,dist=126,drag=null,velocity=0,state,active,clock=0,last=0,raf,px=0,py=0
function reset(){yaw=.46;pitch=.53;zoom=86;velocity=0}
function resize(){let w=innerWidth,h=innerHeight;renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}
resize();window.addEventListener('resize',resize)
const clamp=T.MathUtils.clamp
canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,d:0};canvas.setPointerCapture(e.pointerId);velocity=0}
canvas.onpointermove=e=>{if(!drag)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.d+=Math.abs(dx)+Math.abs(dy);yaw-=dx*.007;velocity=-dx*.002;pitch=clamp(pitch+dy*.006,.17,1.33);drag.x=e.clientX;drag.y=e.clientY}
canvas.onwheel=e=>{e.preventDefault();zoom=clamp(zoom*Math.exp(e.deltaY*.0007),46,140)}
canvas.onpointerup=e=>{
if(drag&&drag.d<6&&state){
let best=32,id
for(let m of markers)if(m.group.visible){let v=m.dot.getWorldPosition(new T.Vector3()).project(camera),d=Math.hypot((1+v.x)*innerWidth/2-e.clientX,(1-v.y)*innerHeight/2-e.clientY);if(d<best){best=d;id=m.id}}
if(id)state.select(id)
let ray=new T.Raycaster();ray.setFromCamera({x:e.clientX*2/innerWidth-1,y:1-e.clientY*2/innerHeight},camera)
let h=ray.intersectObject(sea)[0];if(h)uniforms.hit.value.set(h.point.x,h.point.z,clock)
}drag=null}
canvas.onpointercancel=()=>drag=null
function loop(now){
if(!document.body.classList.contains('cinematic'))return
raf=requestAnimationFrame(loop)
if(!state||now-last<25)return
let dt=Math.min(.08,(now-last)/1000);last=now
let moving=state.motion,alpha=moving?1-Math.exp(-dt*6):1
if(moving){clock+=dt;uniforms.time.value=clock;if(!drag){yaw+=velocity;velocity*=.88}
for(let i=1;i<streaks.length;i+=6){let y=streaks[i]-dt*26;if(y<0)y+=65;streaks[i]=y;streaks[i+3]=y+.88}
rainGeo.attributes.position.needsUpdate=true}
rain.visible=moving
az+=(yaw-az)*alpha;el+=(pitch-el)*alpha;dist+=(zoom-dist)*alpha
let mobile=innerWidth<760,d=dist*(mobile?1.18:1),offset=mobile?0:Math.min(23,innerWidth/innerHeight*11)
px+=((active?active.group.position.x*(mobile?.78:.37):0)-px)*alpha
py+=((active?active.group.position.z*(mobile?.78:.37):0)-py)*alpha
let target=V(px-offset*Math.cos(az),mobile?20:5,py+offset*Math.sin(az))
camera.position.copy(target).add(V(Math.sin(az)*Math.cos(el)*d,d*Math.sin(el),Math.cos(az)*Math.cos(el)*d))
camera.lookAt(target);sky.position.copy(camera.position)
for(let m of markers)if(m.group.visible){
m.y+=(m.target-m.y)*alpha;m.pole.scale.y=m.y;m.pole.position.y=m.y/2+.55;m.dot.position.y=m.y+.55;m.haze.position.copy(m.dot.position)
m.haze.scale.setScalar(m===active?5+Math.sin(clock*3):2.8);m.ring.scale.setScalar(m===active?1.1+.3*Math.sin(clock*4):.8)}
renderer.render(scene,camera)
if(active){let v=active.dot.getWorldPosition(new T.Vector3()).project(camera),x=(v.x+1)*innerWidth/2,y=(1-v.y)*innerHeight/2
$('pin').style.left=x+'px';$('pin').style.top=y-10+'px';$('pin').hidden=v.z>1||x<55||x>innerWidth-55||y<135||y>innerHeight-120||(mobile&&y<305)||(!mobile&&x<340&&y<490)}
}

function update(s){
state=s
const shortlist=s.order.slice(0,10),chosen=shortlist.find(r=>r.site===s.id)||shortlist[0]||s.rows[0]
active=markers.find(m=>m.id===chosen.site)
for(let m of markers){
let r=s.rows.find(x=>x.site===m.id)
m.group.visible=!!r&&r.reports===0
if(!m.group.visible)continue
let picked=shortlist.includes(r),color=s.open?(r.depth>=100?(picked?0x63ffe3:0xff7045):0x8095af):(picked?0x67ffdb:0x6692d2)
m.target=s.open?2+r.depth*.065:3+r[s.model]*23
m.mat.color.setHex(color);m.haze.material.color.copy(m.mat.color);m.dot.scale.setScalar(m===active?2:picked?1.3:.8)
}
rainGeo.setDrawRange(0,Math.min(4400,Math.round(s.mean*40)*2))
$('labelCity').textContent='SYNTHETIC   /   '+s.storm+'   /   '+s.mean.toFixed(1)+' MM RAIN'
const result=chosen.site+'  ·  '+(s.open?chosen.depth.toFixed(1)+' mm':(chosen[s.model]*100).toFixed(1)+'%')
$('pin').textContent=result
$('evidence').textContent=result+(s.open?' depth':' flood probability')
let total=s.order.filter(x=>x.depth>=100).length,hits=shortlist.filter(x=>x.depth>=100).length
$('story').textContent=s.open?hits+' of '+total+' unreported floods found in ten checks. Orange marks missed floods.':s.order.length+' sites had no flood reports. The ten mint beacons are the model’s first picks.'
$('legendCity').textContent=s.open?'Mint: found   /   Orange: missed   /   Threshold 100 mm':'Beacon height = probability   /   Fictional city'
$('modelCity').setAttribute('aria-pressed',s.model==='proxy')
$('envCity').setAttribute('aria-pressed',s.model==='environment')
$('clockCity').textContent=s.storm
$('revealCity').textContent=s.open?'Hide depths':'Reveal depths'
$('stillCity').textContent=s.motion?'Motion on':'Motion off'
$('playCity').textContent=s.playing?'Ⅱ Pause':'▶ Play'
$('audioCity').textContent=$('sound').textContent
if(!$('cityBars').children.length)for(let b of $('history').children){let copy=b.cloneNode(true);copy.onclick=()=>b.click();$('cityBars').append(copy)}
for(let [i,b] of [...$('cityBars').children].entries()){
let original=$('history').children[i];b.title=original.title;b.setAttribute('aria-label',original.title);b.firstChild.style.height=original.firstChild.style.height;b.setAttribute('aria-current',i===s.index)}
}
$('homeCity').onclick=reset
$('nextSite').onclick=()=>state.select(state.order[(state.order.findIndex(x=>x.site===active.id)+1)%Math.min(10,state.order.length)]?.site)
for(let [id,to] of [['revealCity','show'],['playCity','play'],['stillCity','motion'],['audioCity','sound']])$(id).onclick=()=>{$(to).click();setTimeout(()=>window.refreshCity(),100)}
for(let [id,k] of [['modelCity','proxy'],['envCity','environment']])$(id).onclick=()=>{$('sort').value=k;$('sort').onchange()}
$('researchCity').onclick=()=>{document.body.classList.remove('cinematic');cancelAnimationFrame(raf);window.refreshResearch()}
$('backCity').onclick=()=>{document.body.classList.add('cinematic');window.refreshResearch();loop(performance.now())}
window.cityUpdate=update
document.body.classList.add('cinematic');loop(performance.now())
}
try{init()}catch(err){console.error(err);document.body.classList.remove('cinematic');$('backCity').hidden=true}
