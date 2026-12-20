const {chromium}=require('playwright-core'),assert=require('node:assert/strict'),fs=require('fs')
;(async()=>{
let b=await chromium.launch({channel:'chrome'})
try{
let p=await b.newPage({viewport:{width:360,height:800}})
await p.goto(require('url').pathToFileURL(process.cwd()+'/Open-Replay.html').href)
if(await p.locator('#researchCity').isVisible())await p.click('#researchCity')
const data=JSON.parse(fs.readFileSync('reports/generated/threshold-4in/SYNTHETIC/storm/replay.json'))
for(const s of new Set(data.map(x=>x.storm))){
await p.selectOption('#storm',s)
await p.waitForSelector('.tile')
const q=data.filter(x=>x.storm===s&&x.reports===0)
for(let k of ['proxy','environment']){
await p.selectOption('#sort',k)
const top=q.sort((a,b)=>b[k]-a[k]).slice(0,10)
assert.deepEqual(await p.locator('#sites strong').allTextContents(),top.map(x=>x.site))
if(s==='S00'){
const dl=p.waitForEvent('download');await p.click('#csv')
assert(!fs.readFileSync(await (await dl).path(),'utf8').split('\n')[0].includes('depth'))
}
await p.click('#show')
await p.waitForSelector('#result')
assert.equal(await p.locator('#stats b').last().textContent(),top.filter(x=>x.y).length+' / '+q.filter(x=>x.y).length)
assert.equal(await p.evaluate(()=>document.body.scrollWidth),360)
await p.click('#show')
}
}
console.log('Rankings, counts and mobile width passed. Pre-reveal export checked.')
}finally{await b.close()}
})()
