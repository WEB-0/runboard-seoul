// Run against a local server with Chrome and playwright-core.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

async function test() {
  const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-swiftshader'] });
  try {
    const page = await browser.newPage({ hasTouch: true, isMobile: true, viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    const ready = () => page.waitForFunction(() => window.G?.ready, null, { timeout: 90000 });
    await page.goto(process.argv[2] || 'http://localhost:5178/', { waitUntil: 'domcontentloaded' });
    await ready();
    assert.equal(await page.innerText('#go'), '경주 시작');
    const stops=page.locator('#stops li');
    await stops.first().focus();
    for(const [key,index] of [['ArrowLeft',0],['ArrowRight',1],['End',await stops.count()-1],['Home',0]]){
      await page.keyboard.press(key);
      assert.ok(await stops.nth(index).evaluate(el=>el===document.activeElement));
      assert.ok(await page.isVisible('#go'));
    }
    const github = page.locator('#github');
    assert.equal(await github.getAttribute('href'), 'https://github.com/WEB-0/runboard-seoul');
    assert.equal(await github.getAttribute('target'), '_blank');
    await page.keyboard.press('m');
    assert.equal(await page.evaluate(() => G.snd.on), false);
    await page.tap('#lang');
    assert.equal(await github.getAttribute('aria-label'), 'Open GitHub repository in a new tab');
    assert.equal(await page.innerText('#go'), 'Start race');
    await page.tap('#garage');
    assert.match(await page.innerText('#boards'), /Pine/);
    await page.tap('#close');
    const bag = await page.evaluate(() => G.bag);
    await page.tap('#preview');
    await page.waitForSelector('#back');
    assert.equal(await github.isVisible(), false);
    await page.waitForSelector('#go', { timeout: 18000 });
    assert.deepEqual(await page.evaluate(() => G.bag), bag);
    await page.reload({ waitUntil: 'domcontentloaded' });
    await ready();
    assert.equal(await page.evaluate(() => G.snd.on), false);
    assert.equal(await page.locator('#snd').textContent(), 'Unmute');
    assert.equal(await page.title(), 'Runboard Seoul');
    for (const [width, height] of [[320,568],[844,390],[390,844]]) {
      await page.setViewportSize({ width, height });
      for (const selector of ['#go','#preview','#github','#lang','#garage','#stops li']) {
        assert.ok(await page.locator(selector).evaluateAll(els => els.length && els.every(el => {
          const {x,y,width,height} = el.getBoundingClientRect();
          return el.contains(document.elementFromPoint(x + width/2, y + height/2)) && el.scrollWidth <= el.clientWidth + 1;
        })), selector + ' at ' + width);
      }
    }
    await page.tap('#preview');
    await page.tap('#back');
    await page.tap('#stops li:last-child');
    await page.waitForSelector('#pad');
    assert.equal(await github.isVisible(), false);
    assert.equal(await page.innerText('#rushb'), 'Boost');
    assert.equal(await page.evaluate(() => G.S.from), 6);
    await page.waitForSelector('#stops li:last-child.on');
    await page.tap('#pz');
    assert.equal(await page.innerText('#resume'), 'Resume');
    assert.match(await page.innerText('#cameraView'), /^Camera [123] \/ 3$/);
    await page.tap('#snd');
    assert.equal(await page.evaluate(() => G.snd.on), true);
    await page.tap('#home');
    await page.tap('#lang');
    assert.equal(await page.innerText('#go'), '경주 시작');
    // A removed board ID must not prevent the lobby from opening.
    await page.evaluate(() => {
      localStorage.setItem('dokkaebi.board', '"retired"');
      localStorage.setItem('dokkaebi.has', '["pine","dan","dan","retired"]');
      localStorage.setItem('dokkaebi.hae', '[1,1,-1,99,"3"]');
      localStorage.setItem('dokkaebi.nyang', '125');
    });
    await page.reload({waitUntil:'domcontentloaded'});
    await page.waitForFunction(() => window.G?.bag);
    assert.deepEqual(await page.evaluate(() => G.bag), {
      board: 'pine', has: ['pine', 'dan'], hae: [1], nyang: 125
    });
    await ready();
    await page.evaluate(() => {
      localStorage.setItem('dokkaebi.board', '"dan"');
      localStorage.setItem('dokkaebi.hae', '{}');
      localStorage.setItem('dokkaebi.nyang', '"bad"');
    });
    await page.reload({waitUntil:'domcontentloaded'});
    await ready();
    assert.deepEqual(await page.evaluate(() => G.bag), {
      board: 'dan', has: ['pine', 'dan'], hae: [], nyang: 0
    });
    assert.equal(await page.evaluate(() => G.snd.on), true);
    assert.deepEqual(errors, []);
    console.log('Lobby, demo, language persistence and touch controls passed');
  } finally {
    await browser.close();
  }
}
test().catch(error => { console.error(error); process.exitCode = 1; });
