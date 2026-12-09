// Test w Edge (playwright-core). Użycie: NODE_PATH=<katalog z node_modules> node testy/przegladarka.js <katalog_zrzutow>
// Wymaga uruchomionej aplikacji: python -m streamlit run app.py --server.port 8599 --server.headless true
const { chromium } = require('playwright-core');
const path = require('path');
const fs = require('fs');
const os = require('os');
const { kontrast, przejdzTabem, celeDotykowe, tekstWystaje, ruch } = require('./wcag.js');
const out = process.argv[2];
const URL = process.env.APP_URL || 'http://localhost:8599/';
const EDGE = process.env.EDGE_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const CSV = path.join(__dirname, '..', 'przyklad_zlecen.csv');
// Podział na dwa procesy dla szybkości: CZESC=A (układ, kontrast, klawiatura) albo CZESC=B (duża czcionka, ruch, dotyk, XSS, łącze); bez zmiennej: całość.
const CZESC = process.env.CZESC || '';
const bledy = [];
const sprawdz = (ok, opis) => { if (!ok) bledy.push(opis); console.log((ok ? 'OK   ' : 'BŁĄD ') + opis); };

(async () => {
  const b = await chromium.launch({ executablePath: EDGE, headless: true });
  if (CZESC !== 'B') {
  for (const scheme of ['light', 'dark']) for (const w of [320, 768, 1280, 1920]) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 }, colorScheme: scheme, acceptDownloads: true });
    ctx.setDefaultTimeout(90000);
    const p = await ctx.newPage();
    const errs = [];
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
    await p.waitForTimeout(1500);
    const sw = await p.evaluate(() => { const m = document.querySelector('[data-testid="stMain"]'); return m.scrollWidth - m.clientWidth; });
    const exc = await p.locator('[data-testid="stException"]').count();
    sprawdz(sw <= 0 && exc === 0 && errs.length === 0, `${scheme} ${w}px: bez przewijania poziomego, wyjątków i błędów konsoli (${errs.slice(0, 1)})`);
    await p.screenshot({ path: `${out}/t1_${scheme}_${w}.png`, fullPage: true });
    const k = await kontrast(p);
    sprawdz(k.sprawdzono > 10 && k.bledy.length === 0, `${scheme} ${w}px kontrast WCAG AA: sprawdzono ${k.sprawdzono} tekstów, usterek ${k.bledy.length} ${JSON.stringify(k.bledy.slice(0, 2))}`);

    if (scheme === 'light' && w === 1280) {
      // Bocznica: bez niej kolej niedostępna, z nią dostępna
      const body = async () => p.locator('[data-testid="stMain"]').innerText();
      sprawdz(await p.evaluate(() => document.documentElement.lang) === 'pl', 'język strony (html lang) to pl');
      const angielskie = await p.getByRole('button', { name: /Download as CSV|Fullscreen|Search|Show data|View fullscreen/i }).count();
      sprawdz(angielskie === 0, `brak angielskich przycisków nad tabelami (znaleziono ${angielskie})`);
      sprawdz((await body()).includes('Bez bocznicy kolej wymaga'), 'bez bocznic pokazuje informację o wariancie intermodalnym');
      await p.getByText('Nadawca ma bocznicę kolejową').click();
      await p.waitForTimeout(1500);
      sprawdz((await body()).includes('Bocznica tylko po jednej stronie'), 'jedna bocznica pokazuje informację o wariancie „Kolej z dowozem”');
      await p.screenshot({ path: `${out}/t1_bocznica_jedna.png` });
      await p.getByText('Odbiorca ma bocznicę kolejową').click();
      await p.waitForTimeout(1500);
      const dwie = await body();
      sprawdz(!dwie.includes('Bez bocznicy kolej wymaga') && !dwie.includes('Bocznica tylko po jednej stronie'), 'dwie bocznice: informacja znika');
      await p.screenshot({ path: `${out}/t1_bocznica.png` });
      await p.getByText('Nadawca ma bocznicę kolejową').click();
      await p.getByText('Odbiorca ma bocznicę kolejową').click();

      // Polskie napisy pola CSV
      await p.getByRole('tab', { name: /Import CSV/ }).click();
      await p.waitForTimeout(800);
      const txt = await p.locator('[data-testid="stFileUploaderDropzone"]').innerText();
      const widoczne = await p.evaluate(() => {
        const el = document.querySelector('[data-testid="stFileUploaderDropzone"] button');
        return getComputedStyle(el, '::before').content;
      });
      console.log('uploader tekst DOM:', JSON.stringify(txt), 'przycisk ::before:', widoczne);
      await p.screenshot({ path: `${out}/t2_uploader.png` });
      await p.setInputFiles('input[type=file]', CSV);
      await p.getByText('Scenariusz').first().waitFor({ timeout: 15000 });
      await p.waitForTimeout(1500);
      sprawdz(await p.locator('[data-testid="stException"]').count() === 0, 'import CSV bez wyjątku');
      const placeholder = await p.getByText('Wybierz trasy', { exact: true }).first().waitFor({ timeout: 10000 }).then(() => true, () => false);
      sprawdz(placeholder, 'polski placeholder wielokrotnego wyboru');
      sprawdz(await p.getByText('Pobierz szkic fragmentu raportu ESG', { exact: false }).first().waitFor({ timeout: 15000 }).then(() => true, () => false), 'przycisk szkicu raportu ESG po imporcie CSV');
      sprawdz(await p.getByText('Pobierz szkic raportu ESG jako dokument Word', { exact: false }).first().waitFor({ timeout: 15000 }).then(() => true, () => false), 'przycisk szkicu raportu ESG jako Word po imporcie CSV');
      const [dz] = await Promise.all([p.waitForEvent('download', { timeout: 20000 }).catch(() => null), p.getByRole('button', { name: /Pobierz raport zbiorczy/ }).click()]);
      if (dz) await dz.saveAs(`${out}/raport_zbiorczy.pdf`);
      const bajty = dz ? fs.readFileSync(`${out}/raport_zbiorczy.pdf`) : Buffer.alloc(0);
      sprawdz(dz && dz.suggestedFilename() === 'raport_zbiorczy_co2.pdf' && bajty.slice(0, 4).toString() === '%PDF' && bajty.length > 5000,
        `pobranie raportu zbiorczego PDF (${bajty.length} bajtów)`);
      await p.screenshot({ path: `${out}/t2_csv.png`, fullPage: true });
      await p.getByRole('tab', { name: /Źródła/ }).click();
      await p.waitForTimeout(1000);
      await p.screenshot({ path: `${out}/t3_zrodla.png`, fullPage: true });
      await p.getByRole('tab', { name: /Pojedyncze/ }).click();
      const [d] = await Promise.all([p.waitForEvent('download'), p.getByRole('button', { name: /Pobierz raport PDF/ }).click()]);
      await d.saveAs(`${out}/raport.pdf`);
      sprawdz(d.suggestedFilename() === 'raport_co2.pdf', 'pobranie raportu PDF');
      await p.waitForTimeout(1500);
      // Regresja: nawiasy [] w nazwie kolumny wykresu dawały pusty wykres (jeden element zamiast czterech słupków).
      sprawdz(await p.locator('.vega-embed .mark-rect path, .vega-embed rect').count() >= 2, 'wykres CO2 rysuje słupki dla dostępnych wariantów');
      sprawdz(await p.locator('text=Deploy').count() === 0, 'brak przycisku Deploy');
    }
    await ctx.close();
  }
  // Kontrast na pozostałych zakładkach i pełna obsługa klawiaturą (oba tryby kolorów, 1280 px)
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, colorScheme: scheme, acceptDownloads: true });
    ctx.setDefaultTimeout(90000);
    const p = await ctx.newPage();
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
    await p.waitForTimeout(1500);

    // --- klawiatura ---
    const tab = await przejdzTabem(p);
    const bezFokusu = tab.filter(e => e.wskaznik === false && !e.przewijany).map(e => `${e.tag} "${e.nazwa}"`);
    sprawdz(bezFokusu.length === 0, `${scheme} klawiatura: każdy element ma widoczny fokus (${tab.length} przystanków${bezFokusu.length ? ', bez fokusu: ' + bezFokusu.join(', ') : ''})`);
    sprawdz(!tab.some(e => e.pulapka), `${scheme} klawiatura: brak pułapki fokusu`);
    sprawdz(tab.some(e => /Pobierz raport PDF/.test(e.nazwa)), `${scheme} klawiatura: przycisk raportu PDF osiągalny klawiszem Tab`);
    const mainFokus = tab.filter(e => e.przewijany);
    sprawdz(mainFokus.every(e => e.wskaznik !== false), `${scheme} klawiatura: przewijany kontener ma widoczny fokus`);

    await p.reload({ waitUntil: 'domcontentloaded' });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
    await p.waitForTimeout(1500);
    // strzałka w prawo przełącza zakładki
    await p.getByRole('tab', { name: /Pojedyncze/ }).focus();
    await p.keyboard.press('ArrowRight');
    await p.waitForTimeout(500);
    sprawdz(await p.getByRole('tab', { name: /Import CSV/ }).getAttribute('aria-selected') === 'true', `${scheme} klawiatura: strzałka w prawo przełącza zakładkę`);
    await p.getByRole('tab', { name: /Pojedyncze/ }).click();
    // spacja przełącza pole wyboru
    const cb = p.getByRole('checkbox', { name: /Nadawca ma bocznicę/ });
    await cb.focus();
    await p.keyboard.press('Space');
    await p.waitForTimeout(800);
    sprawdz(await cb.isChecked(), `${scheme} klawiatura: spacja zaznacza pole bocznicy`);
    // strzałka zmienia suwak
    const suwak = p.locator('[role="slider"]').first();
    const przed = await suwak.getAttribute('aria-valuenow');
    await suwak.focus();
    await p.keyboard.press('ArrowRight');
    await p.waitForTimeout(800);
    sprawdz(await suwak.getAttribute('aria-valuenow') !== przed, `${scheme} klawiatura: strzałka zmienia suwak (${przed} -> ${await suwak.getAttribute('aria-valuenow')})`);
    // Enter na przycisku pobiera raport
    const [d] = await Promise.all([p.waitForEvent('download', { timeout: 15000 }).catch(() => null),
      p.getByRole('button', { name: /Pobierz raport PDF/ }).focus().then(() => p.keyboard.press('Enter'))]);
    sprawdz(!!d, `${scheme} klawiatura: Enter na przycisku pobiera raport PDF`);

    // --- kontrast na zakładce CSV (po wgraniu pliku) i źródłach ---
    await p.getByRole('tab', { name: /Import CSV/ }).click();
    await p.setInputFiles('input[type=file]', CSV);
    await p.getByText('Scenariusz').first().waitFor({ timeout: 15000 });
    await p.waitForTimeout(1500);
    let k = await kontrast(p);
    sprawdz(k.sprawdzono > 10 && k.bledy.length === 0, `${scheme} kontrast WCAG AA, zakładka CSV: ${k.sprawdzono} tekstów, usterek ${k.bledy.length} ${JSON.stringify(k.bledy.slice(0, 2))}`);
    await p.getByRole('tab', { name: /Źródła/ }).click();
    await p.waitForTimeout(1200);
    k = await kontrast(p);
    sprawdz(k.sprawdzono > 10 && k.bledy.length === 0, `${scheme} kontrast WCAG AA, zakładka Źródła: ${k.sprawdzono} tekstów, usterek ${k.bledy.length} ${JSON.stringify(k.bledy.slice(0, 2))}`);
    await p.screenshot({ path: `${out}/wcag_${scheme}_zrodla.png` });
    await p.getByRole('tab', { name: /Dla komisji/ }).click();
    await p.getByText('Co wyróżnia projekt').first().waitFor({ timeout: 15000 });
    await p.waitForTimeout(1000);
    k = await kontrast(p);
    sprawdz(k.sprawdzono > 10 && k.bledy.length === 0, `${scheme} kontrast WCAG AA, zakładka Dla komisji: ${k.sprawdzono} tekstów, usterek ${k.bledy.length} ${JSON.stringify(k.bledy.slice(0, 2))}`);
    sprawdz(!(await p.locator('[data-testid="stMain"]').innerText()).includes('{{'), `${scheme} Dla komisji: brak niepodstawionych znaczników`);
    await p.screenshot({ path: `${out}/komisja_${scheme}.png` });
    await ctx.close();
  }
  }
  if (CZESC !== 'A') {
  // Duża czcionka systemowa: domyślny rozmiar czcionki Edge 32 px zamiast 16 px (200%, ustawienie użytkownika, WCAG 1.4.4).
  // Profil z ustawioną preferencją jest tworzony w katalogu tymczasowym i usuwany po teście.
  for (const [w, mobile] of [[1280, false], [320, true]]) {
    const profil = fs.mkdtempSync(path.join(os.tmpdir(), 'trasaco2_profil_'));
    fs.mkdirSync(path.join(profil, 'Default'), { recursive: true });
    fs.writeFileSync(path.join(profil, 'Default', 'Preferences'), JSON.stringify({ webkit: { webprefs: { default_font_size: 32, default_fixed_font_size: 26 } } }));
    const ctx = await chromium.launchPersistentContext(profil, { executablePath: EDGE, headless: true, viewport: { width: w, height: 900 }, hasTouch: mobile, isMobile: mobile });
    try {
      const p = ctx.pages()[0] || await ctx.newPage();
      const errs = [];
      p.on('pageerror', e => errs.push(e.message));
      const sonda = await ctx.newPage();
      await sonda.goto('data:text/html,<html><body><p id=a>x</p></body></html>');
      const bazowy = await sonda.evaluate(() => parseFloat(getComputedStyle(document.getElementById('a')).fontSize));
      await sonda.close();
      sprawdz(bazowy === 32, `${w}px duża czcionka: profil przeglądarki ma domyślną czcionkę 32 px (jest ${bazowy})`);
      await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
      await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
      await p.locator('input[type="text"]').first().waitFor({ timeout: 30000 });
      await p.waitForTimeout(2000);
      const px = await p.evaluate(() => ({ html: parseFloat(getComputedStyle(document.documentElement).fontSize),
        akapit: parseFloat(getComputedStyle(document.querySelector('[data-testid="stMarkdownContainer"] p')).fontSize),
        wejscie: parseFloat(getComputedStyle(document.querySelector('input[type="text"]')).fontSize) }));
      sprawdz(px.html >= 32, `${w}px duża czcionka: aplikacja respektuje ustawienie (html ${px.html} px, akapit ${px.akapit} px, pole tekstowe ${px.wejscie} px)`);
      sprawdz(px.akapit >= 24, `${w}px duża czcionka: akapity powiększone (>= 24 px, jest ${px.akapit} px)`);
      const poz = await p.evaluate(() => { const m = document.querySelector('[data-testid="stMain"]'); return { hscroll: m.scrollWidth - m.clientWidth, wyjatki: document.querySelectorAll('[data-testid="stException"]').length }; });
      sprawdz(poz.hscroll <= 0 && poz.wyjatki === 0 && errs.length === 0, `${w}px duża czcionka: bez przewijania poziomego (${poz.hscroll} px), wyjątków i błędów`);
      let wystaje = await tekstWystaje(p, 'button[role="tab"], button[data-testid^="stBaseButton"], label');
      sprawdz(wystaje.length === 0, `${w}px duża czcionka: napisy mieszczą się w przyciskach, zakładkach i etykietach${wystaje.length ? ' (wystają: ' + JSON.stringify(wystaje.slice(0, 3)) + ')' : ''}`);
      const dot = await celeDotykowe(p);
      sprawdz(dot.bledy.length === 0, `${w}px duża czcionka: cele dotykowe >= 44 px (${dot.sprawdzono} elementów${dot.bledy.length ? ', za małe: ' + dot.bledy.slice(0, 4).map(e => e.element + ' ' + e.rozmiar).join('; ') : ''})`);
      sprawdz((await p.locator('[data-testid="stMain"]').innerText()).includes('Rekomendacja przy bieżących wagach'), `${w}px duża czcionka: wynik i rekomendacja nadal widoczne`);
      await p.screenshot({ path: `${out}/duza_czcionka_${w}.png` });
      await p.locator('[data-testid="stMain"]').evaluate(e => e.scrollTo(0, 700));
      await p.waitForTimeout(500);
      await p.screenshot({ path: `${out}/duza_czcionka_${w}_dol.png` });
      await p.getByRole('tab', { name: /Import CSV/ }).click();
      await p.setInputFiles('input[type=file]', CSV);
      await p.getByText('Scenariusz').first().waitFor({ timeout: 15000 });
      await p.waitForTimeout(1500);
      wystaje = await tekstWystaje(p, 'button[role="tab"], button[data-testid^="stBaseButton"], label');
      sprawdz(wystaje.length === 0, `${w}px duża czcionka, zakładka CSV: napisy mieszczą się${wystaje.length ? ' (wystają: ' + JSON.stringify(wystaje.slice(0, 3)) + ')' : ''}`);
      await p.screenshot({ path: `${out}/duza_czcionka_${w}_csv.png` });
    } finally {
      await ctx.close();
      fs.rmSync(profil, { recursive: true, force: true });
    }
  }

  // prefers-reduced-motion: reduce -> brak animacji i przejść dłuższych niż 50 ms, brak animacji nieskończonych (WCAG 2.3.3)
  for (const [w, mobile] of [[1280, false], [320, true]]) {
    const nowy = (rm) => b.newContext({ viewport: { width: w, height: 800 }, reducedMotion: rm, hasTouch: mobile, isMobile: mobile });
    // kontrola pozytywna: bez preferencji aplikacja (Streamlit) ma ruch, więc test faktycznie coś mierzy
    let ctx = await nowy('no-preference'); let p = await ctx.newPage();
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
    await p.waitForTimeout(1500);
    let r = await ruch(p);
    sprawdz(!r.matchMedia && r.duration.length > 0, `${w}px kontrola: bez preferencji jest ruch (${r.duration.length} elementów z przejściem lub animacją)`);
    await ctx.close();

    ctx = await nowy('reduce'); p = await ctx.newPage();
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
    await p.waitForTimeout(1500);
    const kroki = [['po załadowaniu', async () => {}],
      ['po zmianie zakładki', async () => { await p.getByRole('tab', { name: /Źródła/ }).click(); }],
      ['po zaznaczeniu pola', async () => { await p.getByRole('tab', { name: /Pojedyncze/ }).click(); await p.getByText('Nadawca ma bocznicę kolejową').click(); }],
      ['tuż po zmianie suwaka (ponowne przeliczenie)', async () => { const sw = p.locator('[role="slider"]').first(); await sw.focus(); await p.keyboard.press('ArrowRight'); }]];
    for (const [opis, akcja] of kroki) {
      if (w === 320 && opis.includes('suwaka')) continue;  // na wąskim ekranie suwaki są w zwiniętym panelu
      await akcja();
      r = await ruch(p);
      const zRuchem = r.duration.slice(0, 4).map(e => `${e.el} a${e.animacja}ms t${e.przejscie}ms${e.smooth ? ' smooth' : ''}`).join('; ');
      sprawdz(r.matchMedia && r.duration.length === 0 && r.nieskonczone.length === 0,
        `${w}px reduced-motion ${opis}: ${r.duration.length} elementów z ruchem, ${r.nieskonczone.length} animacji nieskończonych${zRuchem ? ' [' + zRuchem + ']' : ''}`);
    }
    await ctx.close();
  }

  // Cele dotykowe >= 44 px: ekrany dotykowe 320 i 768 px, panel boczny otwarty i zamknięty, wszystkie zakładki
  for (const [w, h] of [[320, 700], [768, 900]]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, hasTouch: true, isMobile: true });
    ctx.setDefaultTimeout(90000);
    const p = await ctx.newPage();
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
    await p.waitForTimeout(1500);
    const raport = (r) => `${r.sprawdzono} elementów${r.bledy.length ? ', za małe: ' + r.bledy.map(e => `${e.element} ${e.rozmiar}`).slice(0, 6).join('; ') : ''}`;
    sprawdz(await p.locator('[data-testid="stSidebar"]').count() === 0, `${w}px: brak panelu bocznego (wagi są w głównym widoku)`);
    let r = await celeDotykowe(p);
    const suwaki = r.wszystkie.filter(e => e.el.includes('[slider]')).length;
    sprawdz(suwaki === 3, `${w}px: trzy suwaki wag zmierzone bez otwierania czegokolwiek (${suwaki})`);
    const radia = await p.getByRole('radio', { name: /elektryczna|spalinowa/ }).count();
    sprawdz(radia === 3, `${w}px: wybór trakcji kolejowej widoczny w głównym widoku (${radia} opcje)`);
    const wX = await p.locator('[role="slider"]').first().evaluate(e => { const r = e.getBoundingClientRect(); return [r.left, r.right]; });
    sprawdz(wX[0] >= 0 && wX[1] <= w, `${w}px: suwak mieści się w szerokości ekranu (${Math.round(wX[0])}..${Math.round(wX[1])})`);
    sprawdz(r.bledy.length === 0, `${w}px dotyk >= 44 px, zakładka zlecenia: ${raport(r)}`);
    await p.screenshot({ path: `${out}/dotyk_${w}_zlecenie.png` });
    const wystaje = await tekstWystaje(p, 'button[role="tab"]');
    sprawdz(wystaje.length === 0, `${w}px zakładki: napisy mieszczą się w przyciskach${wystaje.length ? ' (wystają: ' + JSON.stringify(wystaje) + ')' : ''}`);
    await p.getByRole('tab', { name: /Import CSV/ }).click();
    await p.setInputFiles('input[type=file]', CSV);
    await p.getByText('Scenariusz').first().waitFor({ timeout: 15000 });
    await p.waitForTimeout(1500);
    r = await celeDotykowe(p);
    sprawdz(r.bledy.length === 0, `${w}px dotyk >= 44 px, zakładka CSV: ${raport(r)}`);
    await p.getByRole('tab', { name: /Źródła/ }).click();
    await p.waitForTimeout(1200);
    r = await celeDotykowe(p);
    sprawdz(r.bledy.length === 0, `${w}px dotyk >= 44 px, zakładka Źródła: ${raport(r)}`);
    await p.getByRole('tab', { name: /Dla komisji/ }).click();
    await p.getByText('Co wyróżnia projekt').first().waitFor({ timeout: 15000 });
    await p.waitForTimeout(1000);
    r = await celeDotykowe(p);
    sprawdz(r.bledy.length === 0, `${w}px dotyk >= 44 px, zakładka Dla komisji: ${raport(r)}`);
    await ctx.close();
  }
  // XSS: HTML i skrypty w polach tekstowych oraz w CSV nie mogą się wykonać ani wstrzyknąć elementów
  {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
    ctx.setDefaultTimeout(90000);
    const p = await ctx.newPage();
    const dialogi = [];
    p.on('dialog', async d => { dialogi.push(d.message()); await d.dismiss(); });
    await p.addInitScript(() => { window.__xss = 0; });
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 20000 });
    await p.locator('[data-testid="stSlider"]').nth(2).waitFor({ timeout: 40000 });  // cała strona wyrenderowana (wolny komputer)
    await p.waitForTimeout(1500);
    const zly = ['<img src=x onerror="window.__xss=1;alert(1)">', '<script>window.__xss=1;alert(2)</script>', '"><svg onload="window.__xss=1;alert(3)">', '<b id="wstrzykniety">pogrubione</b>'];
    for (const [etykieta, ladunek] of [['Skąd', zly[0]], ['Dokąd', zly[1]], ['Klient (do raportu)', zly[2] + zly[3]]]) {
      const pole = p.getByLabel(etykieta, { exact: true });
      await pole.fill(ladunek); await pole.press('Enter');
      await p.waitForTimeout(1200);
    }
    const [d] = await Promise.all([p.waitForEvent('download', { timeout: 20000 }).catch(() => null), p.getByRole('button', { name: /Pobierz raport PDF/ }).click()]);
    sprawdz(!!d, 'XSS: raport PDF z HTML w polach da się pobrać');
    await p.getByRole('tab', { name: /Import CSV/ }).click();
    const csvXss = path.join(os.tmpdir(), 'trasaco2_xss.csv');
    fs.writeFileSync(csvXss, ['id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni', '1,"<img src=x onerror=window.__xss=1>","<script>window.__xss=1</script>",500,10,20,5', '2,"=HYPERLINK(""http://zly"")",B,400,5,10,3', ''].join(String.fromCharCode(10)));
    await p.setInputFiles('input[type=file]', csvXss);
    await p.getByText('Scenariusz').first().waitFor({ timeout: 15000 });
    await p.waitForTimeout(1500);
    fs.unlinkSync(csvXss);
    const stan = await p.evaluate(() => ({
      xss: window.__xss,
      obrazy: document.querySelectorAll('[data-testid="stMain"] img[src="x"]').length,
      skrypty: [...document.querySelectorAll('[data-testid="stMain"] script')].filter(s => /__xss/.test(s.textContent)).length,
      svg: document.querySelectorAll('svg[onload]').length,
      wstrzykniete: document.querySelectorAll('#wstrzykniety').length,
      onerror: document.querySelectorAll('[onerror],[onload]').length,
    }));
    sprawdz(dialogi.length === 0, `XSS: brak okien dialogowych (${dialogi})`);
    sprawdz(stan.xss === 0 && stan.obrazy === 0 && stan.skrypty === 0 && stan.svg === 0 && stan.wstrzykniete === 0 && stan.onerror === 0, `XSS: nic nie wykonane ani wstrzyknięte ${JSON.stringify(stan)}`);
    sprawdz(await p.locator('[data-testid="stException"]').count() === 0, 'XSS: brak wyjątku aplikacji');
    await p.screenshot({ path: `${out}/t4_xss.png`, fullPage: true });
    await ctx.close();
  }
  // Wolne łącze (ok. 400 kb/s, opóźnienie 400 ms) i utrata połączenia
  {
    const ctx = await b.newContext({ viewport: { width: 375, height: 800 }, acceptDownloads: true });
    ctx.setDefaultTimeout(90000);
    const p = await ctx.newPage();
    const errs = [];
    p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
    const cdp = await ctx.newCDPSession(p);
    await cdp.send('Network.enable');
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 400, downloadThroughput: 50 * 1024, uploadThroughput: 25 * 1024 });
    const start = Date.now();
    await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 120000 });
    const widac = await p.getByText('Kalkulator śladu węglowego transportu').first().waitFor({ timeout: 120000 }).then(() => true, () => false);
    const czas = ((Date.now() - start) / 1000).toFixed(1);
    sprawdz(widac, `wolne łącze: aplikacja pokazuje się po ${czas} s (limit 120 s)`);
    await p.waitForTimeout(2000);
    sprawdz(await p.locator('[data-testid="stException"]').count() === 0 && errs.length === 0, `wolne łącze: brak wyjątków (${errs.slice(0, 1)})`);
    await p.screenshot({ path: `${out}/t5_wolne_lacze.png` });
    // utrata połączenia po załadowaniu: strona nie może zniknąć ani wywrócić się wyjątkiem
    await cdp.send('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
    await p.getByText('Odbiorca ma bocznicę kolejową').click().catch(() => {});
    await p.waitForTimeout(3000);
    const tekst = await p.locator('body').innerText();
    sprawdz(tekst.includes('Kalkulator śladu węglowego transportu') && errs.length === 0, 'offline: strona nie znika i nie zgłasza wyjątków JavaScript');
    await p.screenshot({ path: `${out}/t5_offline.png` });
    // baner „Brak połączenia” pojawia się sam (skrypt pyta serwer co 3 s) i znika po powrocie sieci
    const baner = p.locator('#brak-polaczenia');
    sprawdz(await baner.waitFor({ state: 'visible', timeout: 10000 }).then(() => true, () => false), 'offline: baner „Brak połączenia” jest widoczny');
    sprawdz((await baner.innerText().catch(() => '')).includes('Brak połączenia z serwerem'), 'offline: baner ma polski komunikat i role=alert: ' + (await baner.getAttribute('role').catch(() => '')));
    await p.screenshot({ path: `${out}/t5_offline_baner.png` });
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
    sprawdz(await baner.waitFor({ state: 'hidden', timeout: 15000 }).then(() => true, () => false), 'po powrocie sieci baner „Brak połączenia” znika');
    await ctx.close();
  }
  }
  await b.close();
  console.log(bledy.length ? `\n${bledy.length} BŁĘDÓW` : '\nWSZYSTKO OK');
  process.exit(bledy.length ? 1 : 0);
})().catch(e => { console.error('FAIL', e.message); process.exit(2); });
