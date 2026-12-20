const {chromium}=require('playwright-core'),assert=require('assert')
;(async()=>{let b=await chromium.launch({channel:'chrome'});try{
for(let width of [1440,360,390,768,960]){
let p=await b.newPage({viewport:{width,height:950}})
p.on('pageerror',console.error)
await p.goto(require('url').pathToFileURL(process.cwd()+'/Open-Replay.html').href)
if(await p.locator('#researchCity').isVisible())await p.click('#researchCity')
await p.waitForSelector('.tile',{timeout:2000})
await p.screenshot({path:'../work/s'+width+'.png',fullPage:true})
console.log(width,await p.evaluate(()=>[document.body.scrollWidth,...[...document.querySelectorAll('.tile,.line')].filter(e=>e.scrollWidth>e.clientWidth+1).map(x=>x.id).slice(0,3)]))
await p.click('#show');await p.waitForSelector('#result',{timeout:2000})
await p.selectOption('#sort','environment')
for(let k of ['depth','rain','reports','gap','unc','environment','proxy'])await p.selectOption('#layer',k)
await p.click('#next');assert(await p.isHidden('#result'))
await p.close()
}
}finally{await b.close()}})()
