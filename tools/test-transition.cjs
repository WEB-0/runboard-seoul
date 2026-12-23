// Exercise quick taps during the fade from the lobby into a race.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

async function test() {
  const browser = await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
  try {
    const page = await browser.newPage({hasTouch:true,isMobile:true,viewport:{width:390,height:844}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(process.argv[2] || 'http://localhost:5178/', {waitUntil:'domcontentloaded'});
    await page.waitForFunction(() => window.G?.ready, null, {timeout:90000});
    // Run in one turn to reliably hit the transition even on slow GPUs.
    await page.evaluate(() => {
      const click = selector => document.querySelector(selector).click();
      click('#stops li:last-child');
      click('#go');
      click('#lang');
      click('#preview');
      click('#garage');
    });
    await page.waitForFunction(() => G.S.mode === 'ride');
    const result = await page.evaluate(() => ({
      language: document.documentElement.lang,
      section: G.S.from,
      preview: document.body.classList.contains('preview'),
      shop: document.querySelector('#shop').open,
      route: document.querySelector('#line').offsetHeight > 0
    }));
    assert.deepEqual(result, {language:'ko',section:6,preview:false,shop:false,route:true});
    await page.keyboard.press('Escape');
    await page.waitForSelector('#resume');
    await page.evaluate(() => {
      document.querySelector('#again').click();
      document.querySelector('#home').click();
    });
    await page.waitForFunction(() => G.S.mode === 'ride', null, {timeout:5000});
    assert.equal(await page.evaluate(() => G.S.from), 6);
    await page.keyboard.press('Escape');
    await page.tap('#home');
    await page.waitForSelector('#go');
    await page.tap('#garage');
    await page.tap('#close');
    await page.tap('#preview');
    await page.tap('#back');
    await page.tap('#go');
    await page.waitForSelector('#pad');
    assert.equal(await page.evaluate(() => G.S.from), 0);
    assert.deepEqual(errors, []);
    console.log('First selection preserved, pause and lobby controls restored');
  } finally { await browser.close() }
}
test().catch(error => { console.error(error); process.exitCode = 1; });
