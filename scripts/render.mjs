// Renders the org profile panels from the live English site into profile/.
// Each panel is one section of seaberg-ec.com/en, captured without the
// navigation bar. The fleet lineup becomes an animated SVG that crossfades
// between the four vessels, the way the panels widen on hover on the site.
//
//   pnpm render
import { chromium } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const SITE = 'https://seaberg-ec.com/en';
const OUT = new URL('../profile/', import.meta.url).pathname;
const WIDTH = 1280;
const SCALE = 1.5;
const tmp = mkdtempSync(join(tmpdir(), 'seaberg-profile-'));

const panels = [
  { file: 'hero', selector: 'header#top' },
  { file: 'capabilities', selector: 'section#capabilities' },
  { file: 'partners', selector: 'section#partners' },
  { file: 'projects', selector: '#projects > section:first-child', trimBottom: 64 },
  { file: 'contact', selector: 'footer' },
];

// Shows every section as it looks once scrolled into view, and hides
// whatever is fixed to the viewport (navigation, depth rail).
async function settle(page, { scroll = true } = {}) {
  await page.addStyleTag({
    content: '.reveal,[class*="reveal"]{opacity:1!important;transform:none!important;transition:none!important}',
  });
  const height = scroll ? await page.evaluate(() => document.documentElement.scrollHeight) : 0;
  for (let y = 0; y < height; y += 500) {
    await page.evaluate((y) => window.scrollTo(0, y), y);
    await page.waitForTimeout(120);
  }
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    for (const el of document.querySelectorAll('body *')) {
      const pos = getComputedStyle(el).position;
      if (pos === 'fixed' || pos === 'sticky') el.style.display = 'none';
    }
  });
  await page.waitForTimeout(1200);
}

function webp(png, out, quality = 80) {
  execFileSync('cwebp', ['-quiet', '-q', String(quality), png, '-o', out]);
}

async function shoot(page, selector, name, trimBottom = 0) {
  const png = join(tmp, `${name}.png`);
  const el = page.locator(selector).first();
  if (!trimBottom) {
    await el.screenshot({ path: png });
    return png;
  }
  const box = await page.evaluate((s) => {
    const r = document.querySelector(s).getBoundingClientRect();
    return { x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height };
  }, selector);
  await page.screenshot({ path: png, fullPage: true, clip: { ...box, height: box.height - trimBottom } });
  return png;
}

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: WIDTH, height: 900 }, deviceScaleFactor: SCALE });

await page.goto(SITE, { waitUntil: 'networkidle' });
await settle(page);
for (const p of panels) {
  webp(await shoot(page, p.selector, p.file, p.trimBottom), join(OUT, `${p.file}.webp`));
  console.log(`profile/${p.file}.webp`);
}

// Fleet lineup: one frame per vessel, widened the way the site widens a
// hovered panel (flex-grow 2.1 against 1 for the others).
await page.goto(`${SITE}/fleet`, { waitUntil: 'networkidle' });
await settle(page, { scroll: false });
const header = page.locator('header').filter({ has: page.locator('nav.lineup') }).first();
const box = await header.boundingBox();
const frames = [];
const count = await page.locator('nav.lineup > a').count();
for (let i = 0; i < count; i++) {
  await page.evaluate((i) => {
    document.querySelectorAll('nav.lineup > a').forEach((a, j) => (a.style.flexGrow = j === i ? '2.1' : '1'));
  }, i);
  await page.waitForTimeout(1200);
  const png = join(tmp, `fleet-${i}.png`);
  await header.screenshot({ path: png });
  const out = join(tmp, `fleet-${i}.webp`);
  webp(png, out, 72);
  frames.push(readFileSync(out).toString('base64'));
}
await browser.close();

const w = Math.round(box.width * SCALE);
const h = Math.round(box.height * SCALE);
const hold = 3.2;
const cycle = hold * frames.length;
const fade = (0.7 / cycle) * 100;
const show = (hold / cycle) * 100;
const layers = frames
  .map((b64, i) => `<image class="f" style="animation-delay:${(i * hold).toFixed(1)}s" href="data:image/webp;base64,${b64}" width="${w}" height="${h}"/>`)
  .join('');
writeFileSync(
  join(OUT, 'fleet.svg'),
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">` +
    `<style>.f{opacity:0;animation:x ${cycle}s infinite}` +
    `@keyframes x{0%{opacity:0}${fade.toFixed(2)}%{opacity:1}${show.toFixed(2)}%{opacity:1}${(show + fade).toFixed(2)}%{opacity:0}100%{opacity:0}}` +
    `@media (prefers-reduced-motion:reduce){.f{animation:none}.f:first-of-type{opacity:1}}</style>` +
    `<image href="data:image/webp;base64,${frames[0]}" width="${w}" height="${h}"/>${layers}</svg>`,
);
console.log('profile/fleet.svg');
