// usage: node shot.js deck.html outdir [slideNumbers...]
const { chromium } = require('playwright');
(async () => {
  const [file, outdir, ...nums] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  await p.goto('file://' + require('path').resolve(file)); await p.mouse.move(640, 300); await p.waitForTimeout(800);
  const n = await p.evaluate(() => document.querySelectorAll('.slide').length);
  const list = nums.length ? nums.map(Number) : [...Array(n).keys()].map(i => i + 1);
  const errs = [];
  for (const i of list) {
    await p.evaluate((k) => deck.go(k - 1), i); await p.waitForTimeout(700);
    // overflow check: elements inside frame extending beyond 1920x1080 or past y=1000 (except footer)
    const issues = await p.evaluate(() => {
      const s = document.querySelector('.slide.active'); const fr = s.querySelector('.frame');
      const r0 = fr.getBoundingClientRect(); const f = r0.width / 1920; const out = [];
      fr.querySelectorAll('*').forEach(el => {
        const r = el.getBoundingClientRect(); if (!r.width) return;
        const b = (r.bottom - r0.top) / f, rt = (r.right - r0.left) / f;
        if (el.closest('.footer') || el.closest('svg') && el.tagName !== 'svg') return;
        if (b > 930 || rt > 1800) out.push(el.tagName + '.' + el.className.baseVal + el.className + ' b=' + Math.round(b) + ' r=' + Math.round(rt));
      });
      return out.slice(0, 5);
    });
    if (issues.length) errs.push(i + ': ' + issues.join(' | '));
    await p.screenshot({ path: `${outdir}/s${String(i).padStart(2, '0')}.png` });
  }
  console.log(errs.join('\n') || 'no overflow');
  await b.close();
})();
