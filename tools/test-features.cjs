// Start a local HTTP server at the project root. Requires Chrome and playwright-core.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({ channel:'chrome', args:['--enable-unsafe-swiftshader'] });
  try {
    const page = await browser.newPage({ viewport:{width:960,height:600} });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    page.setDefaultTimeout(60000);
    const ready = () => page.waitForFunction(() => document.querySelector('#play:enabled'));
    const visible = id => page.locator(id).isVisible();
    const press = key => page.keyboard.press(key);
    await page.goto(process.argv[2] || 'http://127.0.0.1:18381/');
    await page.waitForFunction(()=>window.G?.ready);
    await page.click('#garage');
    await page.focus('#boards li:nth-child(2) button');
    await press('Enter');
    assert.equal(await page.locator('#boards button[aria-pressed=true]:focus').count(),1);
    await press('Tab');
    assert.equal(await page.locator('#boards li:nth-child(3) button:focus').count(),1);
    await press('Escape');
    await page.waitForSelector('#shop',{state:'hidden'});
    await page.waitForSelector('#boards li:first-child.on',{state:'attached',timeout:3000});
    await page.click('#garage');
    await page.click('#boards li:nth-child(2) button');
    await page.click('#close');
    await page.waitForSelector('#boards li:first-child.on',{state:'attached',timeout:3000});
    assert.equal(await page.evaluate(()=>G.bag.board),'pine');
    await page.focus('#stops li:nth-child(2)');
    await press('Space');
    await page.waitForFunction(()=>G.S.mode==='ride',null,{timeout:5000});
    assert.equal(await page.evaluate(()=>G.S.from),1);
    assert.equal(await page.locator('#stops [tabindex="0"]').count(),0);
    await press('Escape');
    await page.click('#home');
    await page.waitForSelector('#go');
    assert.ok(await page.locator('#stops [tabindex="0"]').count()>1);
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.click('#preview');
    await page.evaluate(()=>{G.C.shake=1});
    await page.waitForFunction(()=>G.C.shake===0,null,{timeout:4000});
    await page.click('#back');
    await page.emulateMedia({reducedMotion:'no-preference'});
    await page.evaluate(()=>{
      localStorage.setItem('dokkaebi.best0','59.99');
      localStorage.setItem('dokkaebi.best1','-1');
    });
    await page.reload();
    await page.waitForFunction(()=>window.G?.ready);
    assert.equal(await page.getAttribute('#stops li:first-child','title'),'최고 기록 1분 00.0초');
    assert.equal(await page.getAttribute('#stops li:nth-child(2)','title'),null);
    await page.click('#lang');
    assert.match(await page.getAttribute('#stops li:first-child','aria-label'),/Best 1:00.0/);
    await page.setViewportSize({width:320,height:568});
    await page.click('#preview');
    assert.equal(await page.innerText('#demoGo'),'Start race');
    const go=await page.locator('#demoGo').boundingBox();
    assert.ok(go.x+go.width<(await page.locator('#back').boundingBox()).x);
    await page.click('#demoGo');
    await page.waitForFunction(()=>G.S.mode==='ride',null,{timeout:5000});
    assert.equal(await page.evaluate(()=>G.S.from),0);
    assert.ok(!await visible('#demoGo'));
    await press('Escape');
    const focused=()=>page.evaluate(()=>document.activeElement.id);
    assert.equal(await focused(),'resume');
    await press('Enter');
    assert.equal(await page.evaluate(()=>G.S.mode),'ride');
    await press('Escape');
    await page.click('#home');
    await page.waitForSelector('#go');
    assert.equal(await focused(),'go');
    // NEXT
    assert.deepEqual(errors, []);
    console.log('Passed');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
