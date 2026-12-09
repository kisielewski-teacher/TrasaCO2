// Test dymny w Firefoksie (Playwright): układ, błędy konsoli, bocznice, import CSV, PDF, XSS.
const { firefox } = require('playwright-core');
const path = require('path');
const fs = require('fs');
const os = require('os');
const { kontrast, przejdzTabem, celeDotykowe, tekstWystaje, ruch } = require('./wcag');
const out = process.argv[2];
const URL = process.env.APP_URL || 'http://localhost:8599/';
const CSV = path.join(__dirname, '..', 'przyklad_zlecen.csv');
const bledy = [];
const sprawdz = (ok, opis) => { if (!ok) bledy.push(opis); console.log((ok ? 'OK   ' : 'BŁĄD ') + opis); };

(async () => {
  const b = await firefox.launch({ headless: true });
  for (const scheme of ['light', 'dark']) for (const w of [320, 768, 1280, 1920]) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 }, colorScheme: scheme, acceptDownloads: true });
    const p = await ctx.newPage();
    const errs = [];
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 30000 });
    await p.waitForTimeout(1500);
    const sw = await p.evaluate(() => { const m = document.querySelector('[data-testid="stMain"]'); return m.scrollWidth - m.clientWidth; });
    const exc = await p.locator('[data-testid="stException"]').count();
    sprawdz(sw <= 0 && exc === 0 && errs.length === 0, `Firefox ${scheme} ${w}px: bez przewijania poziomego, wyjątków i błędów konsoli (${errs.slice(0, 1)})`);
    await p.screenshot({ path: `${out}/ff_${scheme}_${w}.png`, fullPage: true });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });
    await p.waitForTimeout(1500);
    const k = await kontrast(p);
    sprawdz(k.sprawdzono > 10 && k.bledy.length === 0, `Firefox ${scheme} ${w}px kontrast WCAG AA: ${k.sprawdzono} tekstów, usterek ${k.bledy.length} ${JSON.stringify(k.bledy.slice(0, 2))}`);
    if (w === 1280) {
      const tab = await przejdzTabem(p);
      const bez = tab.filter(e => e.wskaznik === false && !e.przewijany).map(e => `${e.tag} "${e.nazwa}"`);
      sprawdz(bez.length === 0, `Firefox ${scheme} klawiatura: widoczny fokus (${tab.length} przystanków${bez.length ? ', bez: ' + bez.join(', ') : ''})`);
      sprawdz(!tab.some(e => e.pulapka) && tab.some(e => /Pobierz raport PDF/.test(e.nazwa)), `Firefox ${scheme} klawiatura: brak pułapki, przycisk PDF osiągalny`);
    }
    if (w === 320) {
      const d = await celeDotykowe(p);
      sprawdz(d.bledy.length === 0, `Firefox ${scheme} 320px dotyk >= 44 px (${d.sprawdzono} elementów${d.bledy.length ? ', za małe: ' + d.bledy.slice(0, 4).map(e => e.element + ' ' + e.rozmiar).join('; ') : ''})`);
    }
    if (scheme === 'light' && w === 1280) {
      const body = async () => p.locator('[data-testid="stMain"]').innerText();
      sprawdz(await p.evaluate(() => document.documentElement.lang) === 'pl', 'Firefox: html lang = pl');
      await p.getByText('Bez bocznicy kolej wymaga').first().waitFor({ timeout: 30000 }).catch(() => {});
      sprawdz((await body()).includes('Bez bocznicy kolej wymaga'), 'Firefox: bez bocznic informacja o wariancie intermodalnym');
      await p.getByText('Nadawca ma bocznicę kolejową').click();
      await p.waitForTimeout(1200);
      sprawdz((await body()).includes('Bocznica tylko po jednej stronie'), 'Firefox: jedna bocznica pokazuje „Kolej z dowozem”');
      const [d] = await Promise.all([p.waitForEvent('download', { timeout: 20000 }).catch(() => null), p.getByRole('button', { name: /Pobierz raport PDF/ }).click()]);
      if (d) await d.saveAs(`${out}/ff_raport.pdf`);
      const bajty = d ? fs.readFileSync(`${out}/ff_raport.pdf`) : Buffer.alloc(0);
      sprawdz(bajty.slice(0, 4).toString() === '%PDF' && bajty.length > 5000, `Firefox: pobranie raportu PDF (${bajty.length} bajtów)`);
      // Przycisk „Pokaż przykład”: formularz wypełnia się przypadkiem pokazowym, a kolej i lot są dostępne
      await p.getByRole('button', { name: 'Pokaż przykład' }).click();
      await p.waitForFunction(() => document.querySelector('input[aria-label="Skąd"]')?.value === 'Gdańsk', null, { timeout: 20000 }).catch(() => {});
      await p.waitForTimeout(1500);
      const pokaz = await p.evaluate(() => ({ skad: document.querySelector('input[aria-label="Skąd"]')?.value, dokad: document.querySelector('input[aria-label="Dokąd"]')?.value,
        wyjatki: document.querySelectorAll('[data-testid="stException"]').length }));
      sprawdz(pokaz.skad === 'Gdańsk' && pokaz.dokad === 'Wrocław' && pokaz.wyjatki === 0, `Firefox: „Pokaż przykład” wypełnia formularz (${JSON.stringify(pokaz)})`);
      sprawdz(!(await body()).includes('Bez bocznicy kolej wymaga') && (await body()).includes('Rekomendacja przy bieżących wagach'), 'Firefox: po przykładzie jest rekomendacja i bocznice po obu stronach');
      await p.screenshot({ path: `${out}/ff_pokaz_przyklad.png` });
      await p.getByRole('tab', { name: /Import CSV/ }).click();
      await p.setInputFiles('input[type=file]', CSV);
      await p.getByText('Scenariusz').first().waitFor({ timeout: 20000 });
      await p.waitForTimeout(1500);
      sprawdz(await p.locator('[data-testid="stException"]').count() === 0, 'Firefox: import CSV bez wyjątku');
      // XSS
      const dialogi = [];
      p.on('dialog', async dl => { dialogi.push(dl.message()); await dl.dismiss(); });
      await p.getByRole('tab', { name: /Pojedyncze/ }).click();
      for (const [et, v] of [['Skąd', '<img src=x onerror="window.__xss=1;alert(1)">'], ['Klient (do raportu)', '<script>window.__xss=1</script>']]) {
        const pole = p.getByLabel(et, { exact: true });
        await pole.fill(v); await pole.press('Enter'); await p.waitForTimeout(1000);
      }
      const x = await p.evaluate(() => ({ xss: window.__xss || 0, img: document.querySelectorAll('[data-testid="stMain"] img[src="x"]').length }));
      sprawdz(dialogi.length === 0 && x.xss === 0 && x.img === 0, `Firefox XSS: nic nie wykonane (${JSON.stringify(x)}, dialogi: ${dialogi.length})`);
    }
    await ctx.close();
  }
  // Duża czcionka: domyślny rozmiar czcionki Firefoksa 32 px (preferencje przeglądarki, nie powiększenie strony)
  for (const w of [320, 1280]) {
    const bd = await firefox.launch({ headless: true, firefoxUserPrefs: { 'font.size.variable.x-western': 32, 'font.minimum-size.x-western': 24 } });
    const ctx = await bd.newContext({ viewport: { width: w, height: 900 } });
    const p = await ctx.newPage();
    const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 30000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });
    await p.locator('input[type="text"]').first().waitFor({ timeout: 30000 });
    await p.waitForTimeout(2000);
    const px = await p.evaluate(() => ({ html: parseFloat(getComputedStyle(document.documentElement).fontSize),
      akapit: parseFloat(getComputedStyle(document.querySelector('[data-testid="stMarkdownContainer"] p')).fontSize) }));
    sprawdz(px.akapit >= 24, `Firefox ${w}px duża czcionka: akapity powiększone (>= 24 px, jest ${px.akapit} px, html ${px.html} px)`);
    const poz = await p.evaluate(() => { const m = document.querySelector('[data-testid="stMain"]'); return { h: m.scrollWidth - m.clientWidth, wyj: document.querySelectorAll('[data-testid="stException"]').length }; });
    sprawdz(poz.h <= 0 && poz.wyj === 0 && errs.length === 0, `Firefox ${w}px duża czcionka: bez przewijania poziomego (${poz.h} px), wyjątków i błędów`);
    const wyst = await tekstWystaje(p, 'button[role="tab"], button[data-testid^="stBaseButton"], label');
    sprawdz(wyst.length === 0, `Firefox ${w}px duża czcionka: napisy mieszczą się w przyciskach, zakładkach i etykietach${wyst.length ? ' (wystają: ' + JSON.stringify(wyst.slice(0, 3)) + ')' : ''}`);
    sprawdz((await p.locator('[data-testid="stMain"]').innerText()).includes('Rekomendacja przy bieżących wagach'), `Firefox ${w}px duża czcionka: wynik i rekomendacja widoczne`);
    await p.screenshot({ path: `${out}/ff_duza_czcionka_${w}.png` });
    await ctx.close(); await bd.close();
  }
  // prefers-reduced-motion
  for (const w of [1280, 320]) {
    const bd = await firefox.launch({ headless: true });
    for (const rm of ['no-preference', 'reduce']) {
      const ctx = await bd.newContext({ viewport: { width: w, height: 800 }, reducedMotion: rm });
      const p = await ctx.newPage();
      await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
      await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 30000 });
      await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });
      await p.waitForTimeout(1500);
      let r = await ruch(p);
      if (rm === 'no-preference') sprawdz(!r.matchMedia && r.duration.length > 0, `Firefox ${w}px kontrola: bez preferencji jest ruch (${r.duration.length} elementów)`);
      else {
        sprawdz(r.matchMedia && r.duration.length === 0 && r.nieskonczone.length === 0, `Firefox ${w}px reduced-motion po załadowaniu: ${r.duration.length} elementów z ruchem, ${r.nieskonczone.length} nieskończonych`);
        await p.getByRole('tab', { name: /Źródła/ }).click();
        r = await ruch(p);
        sprawdz(r.duration.length === 0 && r.nieskonczone.length === 0, `Firefox ${w}px reduced-motion po zmianie zakładki: ${r.duration.length} elementów z ruchem`);
      }
      await ctx.close();
    }
    await bd.close();
  }
  await b.close();
  console.log(bledy.length ? `\n${bledy.length} BŁĘDÓW` : '\nWSZYSTKO OK');
  process.exit(bledy.length ? 1 : 0);
})().catch(e => { console.error('FAIL', e.message); process.exit(2); });
