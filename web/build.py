from pathlib import Path
p=Path('web/index.html')
s=Path('web/research.template').read_text(encoding='utf8')
s=s.replace('<body>','<body>'+Path('web/city.html').read_text(encoding='utf8')+'<script>'+Path('web/city.bundle').read_text(encoding='utf8')+'</script>')
s=s.replace('function draw(){',"""window.refreshResearch=()=>{if(rows.length)draw()}
window.refreshCity=()=>{if(!rows.length||!window.cityUpdate)return
if(source!=='SYNTHETIC'){document.body.classList.remove('cinematic');$('backCity').hidden=true;return}
let model=$('sort').value
window.cityUpdate({order:rank(model),rows,id:selected,open,model,motion,playing:!!timer,storm:$('storm').value,index:$('storm').selectedIndex,mean:rows.reduce((a,x)=>a+x.rain,0)/rows.length,select:id=>{if(id){stop();selected=id;draw()}}})}
function draw(){window.refreshCity();""")
s=s.replace("selected=current.site;field(current)","selected=current.site;if(document.body.classList.contains('cinematic')){cancelAnimationFrame(raf);window.refreshCity();return}field(current)")
s=s.replace('timeline();return load()', 'timeline().then(()=>window.refreshCity());return load()')
s=s.replace("function stop(){clearInterval(timer);timer=null;", "function stop(){clearInterval(timer);timer=null;$('playCity').textContent='▶ Play';")
s=s.replace("const n=++seq;","const n=++seq;").replace("if(n===seq)$('error').textContent=e.message","if(n===seq){document.body.classList.remove('cinematic');$('error').textContent=e.message}")
p.write_text(s,encoding='utf8')
