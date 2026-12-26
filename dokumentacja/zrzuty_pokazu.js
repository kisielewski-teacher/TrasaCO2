// Kroki pokazu ze scenariusza prezentacji jako zrzuty ekranu. Uruchamia go zrzuty_pokazu.py (nie wywołuje się ręcznie).
const { chromium } = require('playwright-core');
const out = process.argv[2];
(async () => {
  const b = await chromium.launch({ executablePath: process.env.EDGE_PATH, headless: true });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: 'light', acceptDownloads: true, reducedMotion: 'reduce' });
  ctx.setDefaultTimeout(60000);
  const p = await ctx.newPage();
  const przycisk = (nazwa) => p.getByRole('button', { name: nazwa, exact: true });
  const pole = (nazwa) => p.locator('[data-testid="stCheckbox"]').filter({ hasText: nazwa });
  const sekcja = (nazwa) => p.locator('[data-testid="stExpander"] summary').filter({ hasText: nazwa });
  const czekaj = () => p.waitForTimeout(2500);
  const zrzut = async (plik, element) => {
    if (element) await element.evaluate((e) => e.scrollIntoView({ block: 'start' }));
    await czekaj();
    await p.screenshot({ path: `${out}/${plik}.png` });
    console.log(plik);
  };

  await p.goto(process.env.APP_URL);
  await p.locator('[data-testid="stSlider"]').nth(2).waitFor();
  await przycisk('Pokaż przykład').click();
  await p.mouse.move(1270, 790);
  await czekaj();
  await zrzut('1_start');
  await zrzut('1b_mapa', p.locator('.mapa-trasy'));
  await zrzut('2_samochod', p.getByRole('heading', { name: 'Transport samochodowy' }));
  const tabela = p.locator('[data-testid="stDataFrame"]').first();
  await zrzut('3_porownanie', p.getByRole('heading', { name: 'Porównanie wariantów' }));
  const czas = p.getByRole('slider').nth(2);
  // Strzałkami, po jednym kroku: End nie zmieniał wartości suwaka. Zrzut bez zmiany rekomendacji byłby bezużyteczny, więc to błąd.
  const przesun = async (klawisz, cel) => {
    for (let i = 0; i < 12 && await czas.getAttribute('aria-valuenow') !== cel; i++) { await czas.press(klawisz); await p.waitForTimeout(300); }
    await czekaj();
  };
  await przesun('ArrowRight', '10');
  const karta = await p.locator('.karty .karta').filter({ hasText: 'Rekomendacja' }).innerText();
  if (!karta.includes('Drogowy')) throw new Error(`Waga „Czas” 10 (suwak: ${await czas.getAttribute('aria-valuenow')}) nie przełącza rekomendacji: ${karta}`);
  await zrzut('4_wazny_czas', tabela);
  await przesun('ArrowLeft', '2');
  await sekcja('Próg opłacalności kolei').click();
  await zrzut('5_prog', sekcja('Próg opłacalności kolei'));
  await sekcja('Co to znaczy w praktyce').click();
  await zrzut('6_w_praktyce', sekcja('Co to znaczy w praktyce'));
  await sekcja('Opcje zaawansowane').click();
  await pole('Lotnisko cargo przy nadawcy i odbiorcy').click();
  await czekaj();
  await zrzut('7_samolot_na_wykresie', p.locator('[data-testid="stVegaLiteChart"]').first());
  await pole('Lotnisko cargo przy nadawcy i odbiorcy').click();
  await czekaj();
  const [plik] = await Promise.all([p.waitForEvent('download'), przycisk('Pobierz raport PDF').click()]);
  await plik.saveAs(`${out}/8_raport.pdf`);
  console.log('8_raport.pdf');
  await b.close();
})();
