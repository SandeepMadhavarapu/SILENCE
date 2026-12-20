const {chromium}=require('playwright-core'),assert=require('node:assert')
;(async()=>{const b=await chromium.launch({channel:'chrome'});try{
const p=await b.newPage({viewport:{width:1280,height:800}})
p.setDefaultTimeout(4500)
let errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,120))})
await p.goto(require('url').pathToFileURL(process.cwd()+'/Open-Replay.html').href)
console.log(await p.locator('body').getAttribute('class'))
for(let id of ['nextSite','envCity','revealCity','stillCity','researchCity','backCity','homeCity','playCity']){
await p.click('#'+id);console.log(id,await p.locator('#evidence').textContent())}
await p.waitForTimeout(3200);console.log(await p.locator('#clockCity').textContent(),errors)
}finally{await b.close()}})()
