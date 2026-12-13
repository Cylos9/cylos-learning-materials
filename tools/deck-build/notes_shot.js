const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + require('path').resolve(process.argv[2])); await p.waitForTimeout(800);
  for (const k of process.argv.slice(4)) {
    await p.evaluate((i) => deck.go(i - 1), +k);
    await p.evaluate(() => document.getElementById('notesPanel').classList.add('open'));
    await p.waitForTimeout(500);
    await p.screenshot({ path: `${process.argv[3]}/notes${k}.png` });
  }
  console.log('errors', errs); await b.close();
})();
