const {chromium}=require('playwright-core'),assert=require('assert')
;(async()=>{let b=await chromium.launch({channel:'chrome'});try{
for(let width of [360,1440]){
let p=await b.newPage({viewport:{width,height:950}})
await p.goto(require('url').pathToFileURL(process.cwd()+'/Open-Replay.html').href)
if(await p.locator('#researchCity').isVisible())await p.click('#researchCity')
await p.waitForSelector('.tile')
await p.waitForTimeout(1200)
await p.screenshot({path:'../work/s'+width+'.png',fullPage:true})
console.log(width,await p.evaluate(()=>[document.body.scrollWidth,document.querySelector('#transport').scrollWidth,document.querySelector('#transport').clientWidth]))
await p.click('#rotate');await p.click('#sound');await p.click('#focus');await p.click('#motion')
await p.click('#history button:nth-child(5)')
assert.equal(await p.inputValue('#storm'),'S04')
await p.click('#show');assert.equal(await p.inputValue('#pick'),'depth')
await p.click('#next');assert.equal(await p.inputValue('#pick'),'compare')
await p.close()
}
}finally{await b.close()}})()
