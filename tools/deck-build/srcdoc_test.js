const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type()==='error') errs.push(m.text()); });
  await p.setContent('<iframe id=f sandbox="allow-scripts" style="width:1280px;height:720px"></iframe>');
  await p.$eval('#f', (f, h) => { f.srcdoc = h; }, fs.readFileSync(process.argv[2], 'utf8'));
  await p.waitForTimeout(1500);
  const fr = p.frames()[1]; await fr.focus('body').catch(()=>{});
  await p.click('#f'); for (let i=0;i<3;i++){ await p.keyboard.press('ArrowRight'); await p.waitForTimeout(300); }
  const cur = await fr.evaluate(() => deck.current);
  console.log(process.argv[2], 'current', cur, 'errors', errs.filter(e=>!/fonts|net::/.test(e)));
  await b.close();
})();
