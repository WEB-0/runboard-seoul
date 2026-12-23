// 로컬 서버를 켠 뒤 Chrome과 playwright-core가 있는 환경에서 node tools/test-pad.cjs [게임 URL]
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

async function test() {
  const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-swiftshader'] });
  try {
    const page = await browser.newPage({ hasTouch: true, isMobile: true, viewport: { width: 390, height: 844 } });
    const url = process.argv[2] || 'http://localhost:5178/';
    await page.goto(url, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => window.G?.ready, null, { timeout: 90000 });
    const pad = page.locator('#pad');
    assert.equal(await pad.isVisible(), false);
    await page.keyboard.press('h');
    assert.equal(await page.locator('#go').isVisible(), true);
    await page.focus('#garage');
    await page.keyboard.press('Enter');
    await page.locator('#shop').waitFor({ state: 'visible' });
    await page.keyboard.press('Escape');
    await page.locator('#shop').waitFor({ state: 'hidden', timeout: 3000 });
    assert.equal(await page.evaluate(() => document.activeElement.id), 'garage');
    await page.tap('#go');
    await pad.waitFor({ state: 'visible' });
    const client = await page.context().newCDPSession(page);
    const touch = (type, ...touchPoints) => client.send('Input.dispatchTouchEvent', { type, touchPoints });
    async function point(key, id) {
      const { x, y, width, height } = await pad.locator(`[data-key="${key}"]`).boundingBox();
      assert.ok(width >= 44 && height >= 44);
      return { x: x + width / 2, y: y + height / 2, id };
    }
    const controls = () => page.evaluate(() => {
      const { steer, slide, brake } = G.inp.read(0);
      return [steer, slide, brake];
    });
    for (const [width, height] of [[390, 844], [844, 390], [320, 568], [568, 320]]) {
      await page.setViewportSize({ width, height });
      const left = await point('l', 1);
      const right = await point('r', 1);
      const slide = await point('s', 2);
      await touch('touchStart', left, slide);
      assert.deepEqual(await controls(), [-1, true, false]);
      await touch('touchMove', right, slide);
      assert.deepEqual(await controls(), [1, true, false]);
      await touch('touchCancel');
      assert.deepEqual(await controls(), [0, false, false]);
      await touch('touchStart', await point('d', 1));
      assert.deepEqual(await controls(), [0, false, true]);
      await touch('touchEnd');
      assert.deepEqual(await controls(), [0, false, false]);
    }

    // 한 프레임보다 짧은 탭도 경주 루프가 읽기 전에 입력으로 잡혀야 한다.
    await pad.evaluate(el => {
      window.taps = [];
      el.addEventListener('pointerdown', () => {
        const { jump, rush } = G.inp.read(0);
        window.taps.push([jump, rush]);
      });
    });
    await pad.locator('[data-key=j]').tap();
    await pad.locator('[data-key=u]').tap();
    assert.equal(await page.evaluate(() => taps[0][0] && taps[1][1]), true);
    await touch('touchStart', await point('l', 1));
    await page.keyboard.down('ArrowLeft');
    await page.keyboard.press('Escape');
    await pad.waitFor({ state: 'hidden' });
    await touch('touchEnd');
    const camera = page.locator('#cameraView');
    assert.equal(await camera.count(), 1);
    const initial = await page.evaluate(() => G.C.view);
    for (let i = 1; i <= 3; i++) {
      await camera.tap();
      assert.equal(await page.evaluate(() => G.C.view), (initial + i) % 3);
      assert.equal(await page.evaluate(() => G.S.mode), 'pause');
    }
    await page.keyboard.press('c');
    assert.equal(await camera.textContent(), '시점 2 / 3');
    await page.keyboard.down('ArrowRight');
    await page.tap('#resume');
    await page.keyboard.up('ArrowRight');
    await page.keyboard.down('ArrowLeft'); // 반복 입력
    assert.deepEqual(await controls(), [0, false, false]);
    await page.keyboard.up('ArrowLeft');
    assert.deepEqual(await controls(), [0, false, false]);
    assert.equal(await pad.locator('.pressed').count(), 0);
    await page.keyboard.press('h');
    assert.equal(await page.locator('#pz').isVisible(), false);
    await page.keyboard.down('ArrowLeft');
    await page.evaluate(() => window.dispatchEvent(new Event('blur')));
    assert.equal(await page.evaluate(() => G.S.mode), 'pause');
    await page.keyboard.up('ArrowLeft');
    await page.evaluate(() => window.dispatchEvent(new Event('focus')));
    assert.equal(await page.evaluate(() => G.S.mode), 'pause');
    await page.tap('#resume');
    assert.equal(await page.evaluate(() => G.S.mode), 'ride');
    assert.deepEqual(await controls(), [0, false, false]);
    assert.equal(await page.locator('#pz').isVisible(), true);
    await page.reload({ waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => window.G?.ready, null, { timeout: 90000 });
    assert.equal(await camera.textContent(), '시점 2 / 3');
    await page.evaluate(() => localStorage.setItem('dokkaebi.view','99'));
    await page.reload({ waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => window.G?.ready, null, { timeout: 90000 });
    assert.equal(await camera.textContent(), '시점 1 / 3');
    console.log('모바일 방향 전환, 동시 입력, 터치 취소, 제동, 점프, 질주, 일시정지 검사 통과');
  } finally {
    await browser.close();
  }
}
test().catch(error => { console.error(error); process.exitCode = 1; });
