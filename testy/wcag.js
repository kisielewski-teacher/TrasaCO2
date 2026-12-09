// Pomocnicze kontrole dostępności dla testy/przegladarka.js: kontrast WCAG AA i obsługa klawiaturą.

// Zwraca { sprawdzono, pominieto, bledy: [{tekst, kontrast, wymagany, kolor, tlo}] } dla widocznych tekstów strony.
async function kontrast(p) {
  return p.evaluate(() => {
    const parse = (c) => {
      const m = c.match(/rgba?\(([^)]+)\)/);
      if (!m) return null;
      const [r, g, b, a = 1] = m[1].split(/[,\s/]+/).filter(Boolean).map(Number);
      return { r, g, b, a };
    };
    const lum = ({ r, g, b }) => {
      const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
      return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
    };
    const mieszaj = (gora, dol) => ({ r: gora.r * gora.a + dol.r * (1 - gora.a), g: gora.g * gora.a + dol.g * (1 - gora.a),
                                      b: gora.b * gora.a + dol.b * (1 - gora.a), a: 1 });
    const tlo = (el, x, y) => {
      const warstwy = [];
      for (let e = el; e; e = e.parentElement) {
        const r = e.getBoundingClientRect();
        if (e !== document.body && e !== document.documentElement && (x < r.left || x > r.right || y < r.top || y > r.bottom)) continue;
        const c = parse(getComputedStyle(e).backgroundColor);
        if (c && c.a > 0) { warstwy.push(c); if (c.a === 1) break; }
      }
      let wynik = { r: 255, g: 255, b: 255, a: 1 };
      for (const w of warstwy.reverse()) wynik = mieszaj(w, wynik);
      return wynik;
    };
    const widoczny = (el) => {
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return false;
      for (let e = el; e; e = e.parentElement) {
        const s = getComputedStyle(e);
        if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
      }
      return true;
    };
    const wylaczony = (el) => !!el.closest('[disabled], [aria-disabled="true"]');
    const bledy = []; let sprawdzono = 0, pominieto = 0;
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const widziane = new Set();
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const tekst = n.nodeValue.trim();
      const el = n.parentElement;
      if (!tekst || !el || widziane.has(el) || ['STYLE', 'SCRIPT', 'NOSCRIPT'].includes(el.tagName)) continue;
      widziane.add(el);
      if (!widoczny(el) || wylaczony(el)) { pominieto++; continue; }
      const s = getComputedStyle(el);
      if (parseFloat(s.fontSize) < 1) { pominieto++; continue; }  // tekst ukryty przez font-size: 0
      const rng = document.createRange(); rng.selectNodeContents(n);
      const rr = rng.getBoundingClientRect();
      const kol = parse(s.color), t = tlo(el, rr.left + rr.width / 2, rr.top + rr.height / 2);
      if (!kol) { pominieto++; continue; }
      const k = mieszaj(kol, t);
      const [a, b] = [lum(k), lum(t)];
      const stosunek = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      const px = parseFloat(s.fontSize), pogrubiony = parseInt(s.fontWeight) >= 700;
      const wymagany = (px >= 24 || (px >= 18.66 && pogrubiony)) ? 3 : 4.5;
      sprawdzono++;
      if (stosunek < wymagany) bledy.push({ tekst: tekst.slice(0, 40), kontrast: +stosunek.toFixed(2), wymagany,
        kolor: s.color, tlo: `rgb(${Math.round(t.r)}, ${Math.round(t.g)}, ${Math.round(t.b)})` });
    }
    return { sprawdzono, pominieto, bledy };
  });
}

// Naciska Tab maksymalnie `limit` razy. Dla każdego elementu sprawdza, czy fokus jest WIDOCZNY: porównuje zrzut
// otoczenia elementu z fokusem i bez. Zwraca listę elementów (z flagą `pulapka`, gdy fokus nie ruszył się z miejsca).
async function przejdzTabem(p, limit = 120) {
  await p.addStyleTag({ content: '* { caret-color: transparent !important; transition: none !important; animation: none !important; }' });
  await p.evaluate(() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); });
  const lista = []; let poprzedni = null, powtorzenia = 0;
  for (let i = 0; i < limit; i++) {
    await p.keyboard.press('Tab');
    const info = await p.evaluate(() => {
      const el = document.activeElement;
      if (!el || el === document.body) return { body: true };
      const wszystkie = document.querySelectorAll('*');
      let r = el.getBoundingClientRect();
      for (let e = el.parentElement, k = 0; r.width < 2 && e && k < 3; e = e.parentElement, k++) r = e.getBoundingClientRect();
      const lista = el.closest('[data-baseweb="select"]');  // pole wewnątrz listy wyboru: wskaźnik fokusu jest na całym kontenerze
      if (lista) r = lista.getBoundingClientRect();
      const el2 = el;
      return { tag: el2.tagName, rola: el2.getAttribute('role') || el2.getAttribute('type') || '',
               nazwa: (el2.getAttribute('aria-label') || el2.innerText || el2.getAttribute('placeholder') || '').trim().slice(0, 30),
               pozycja: Array.prototype.indexOf.call(wszystkie, el2),
               przewijany: el2.tagName === 'SECTION' || el2.scrollHeight > el2.clientHeight + 1 && getComputedStyle(el2).overflowY !== 'visible',
               rect: { x: r.left, y: r.top, width: r.width, height: r.height },
               rozmiar: [Math.round(r.width), Math.round(r.height)] };
    });
    if (info.body) break;
    if (info.pozycja === poprzedni) {  // tabela (canvas) przesuwa fokus między komórkami: do 40 powtórzeń to nie pułapka
      if (++powtorzenia > 40) { lista.push({ ...info, pulapka: true }); break; }
      continue;
    }
    powtorzenia = 0; poprzedni = info.pozycja;
    const w = Math.max(1, Math.min(info.rect.width + 12, 1200)), h = Math.max(1, Math.min(info.rect.height + 12, 600));
    const clip = { x: Math.max(0, info.rect.x - 6), y: Math.max(0, info.rect.y - 6), width: w, height: h };
    const widoczny = info.rect.y + info.rect.height > 0 && info.rect.y < 900;
    if (info.tag === 'CANVAS') info.wskaznik = null;  // tabela danych: fokus to zaznaczenie komórki, programowy blur/focus psuje jej nawigację
    else if (widoczny && info.rect.height > 0) {
      await p.waitForTimeout(80);
      const zFokusem = await p.screenshot({ clip });
      const uchwyt = await p.evaluateHandle(() => document.activeElement);
      await uchwyt.evaluate((e) => e.blur());
      await p.waitForTimeout(80);
      const bez = await p.screenshot({ clip });
      await uchwyt.evaluate((e) => e.focus());
      info.wskaznik = !zFokusem.equals(bez);
    } else info.wskaznik = null;  // poza oknem: nie da się ocenić ze zrzutu
    delete info.rect;
    lista.push(info);
  }
  return lista;
}

// Cele dotykowe: każdy widoczny element interaktywny ma mieć co najmniej `min` x `min` px (domyślnie 44).
// Natywne pola ukryte (checkbox, radio o rozmiarze 0) mierzymy po etykiecie lub najbliższym widocznym opakowaniu.
// Linki w ciągłym tekście są wyłączone (WCAG 2.5.8: wyjątek dla linków w zdaniu).
async function celeDotykowe(p, min = 44) {
  return p.evaluate((min) => {
    const sel = 'button, a[href], input, select, textarea, summary, [role="button"], [role="tab"], [role="slider"], [role="checkbox"], [role="radio"], [tabindex]:not([tabindex="-1"])';
    const widoczny = (r) => r.width >= 1 && r.height >= 1;
    const bledy = []; const wszystkie = []; let sprawdzono = 0;
    const opis = (e) => `${e.tagName.toLowerCase()}${e.getAttribute('role') ? '[' + e.getAttribute('role') + ']' : ''} "${(e.getAttribute('aria-label') || e.innerText || e.getAttribute('placeholder') || '').trim().slice(0, 28)}"`;
    for (const el of document.querySelectorAll(sel)) {
      const st = getComputedStyle(el);
      if (st.display === 'none' || st.visibility === 'hidden' || el.disabled || el.closest('[aria-hidden="true"]')) continue;
      if (el.tagName === 'A' && el.closest('p, li, span[data-testid], [data-testid="stMarkdownContainer"]') && !el.closest('[data-testid="stHeaderActionElements"]')) continue;
      if (el.tagName === 'INPUT' && el.type === 'file') continue;  // ukryty: dotyk trafia w widoczny przycisk wyboru pliku
      let cel = el, r = el.getBoundingClientRect();
      if (el.getAttribute('role') === 'combobox') {  // lista wyboru: dotyk w cały element, a nie w wewnętrzne pole wyszukiwania
        const lista = el.closest('[data-baseweb="select"]'); if (lista) { cel = lista; r = lista.getBoundingClientRect(); }
      }
      if (el.getAttribute('role') === 'slider') {  // dotyk w tor suwaka przesuwa uchwyt: celem jest cały obszar suwaka
        const tor = el.closest('[data-baseweb="slider"]'); if (tor) { cel = tor; r = tor.getBoundingClientRect(); }
      }
      if (!widoczny(r)) {  // natywny input ukryty: mierz etykietę
        cel = el.closest('label') || el.parentElement; r = cel ? cel.getBoundingClientRect() : r;
        if (!cel || !widoczny(r)) continue;
      }
      if (st.opacity === '0' && !el.matches(':focus')) { /* ukryty wizualnie, ale osiągalny: i tak mierzymy */ }
      sprawdzono++;
      const w = Math.round(r.width), h = Math.round(r.height);
      wszystkie.push({ el: opis(el), w, h });
      if (w < min || h < min) bledy.push({ element: opis(el), rozmiar: `${w}x${h}` });
    }
    return { sprawdzono, bledy, wszystkie };
  }, min);
}

// Czy tekst mieści się w swoim przycisku/polu? Zwraca listę elementów, których treść wystaje poza ramkę (zachodzi na sąsiadów).
async function tekstWystaje(p, selektor) {
  return p.locator(selektor).evaluateAll((els) => els
    .filter((e) => e.getBoundingClientRect().width > 0)
    .filter((e) => !/Material/i.test(getComputedStyle(e.querySelector('*') || e).fontFamily) && !/Material/i.test(getComputedStyle(e).fontFamily))  // ikony: nazwa ligatury to nie widoczny tekst
    .map((e) => ({ el: e.tagName.toLowerCase() + (e.getAttribute('role') ? `[${e.getAttribute('role')}]` : '') + (e.getAttribute('data-testid') ? `[${e.getAttribute('data-testid')}]` : ''), tekst: e.innerText.trim().slice(0, 30), szerokosc: Math.round(e.clientWidth), tresc: e.scrollWidth,
                   wewnetrzna: Math.round(Math.max(e.getBoundingClientRect().left, ...[...e.querySelectorAll('*')].map((c) => c.getBoundingClientRect().right)) - e.getBoundingClientRect().left) }))
    .filter((e) => e.tresc > e.szerokosc + 1 || e.wewnetrzna > e.szerokosc + 1));
}

// Ruch na stronie przy włączonym prefers-reduced-motion: reduce (WCAG 2.3.3). Zwraca:
//  - duration: elementy z animacją lub przejściem dłuższym niż `maksMs` (domyślnie 50 ms),
//  - nieskonczone: aktualnie działające animacje bez końca (spinner, pulsowanie), poza dozwolonymi,
//  - uruchomione: liczba działających animacji (document.getAnimations()).
async function ruch(p, maksMs = 50) {
  return p.evaluate((maksMs) => {
    const ms = (v) => Math.max(0, ...String(v).split(',').map((x) => (x.trim().endsWith('ms') ? parseFloat(x) : parseFloat(x) * 1000) || 0));
    const duration = [];
    for (const el of document.querySelectorAll('body *')) {
      const s = getComputedStyle(el);
      const a = s.animationName !== 'none' ? ms(s.animationDuration) : 0;
      const t = ms(s.transitionDuration) + 0;
      const smooth = s.scrollBehavior === 'smooth';
      if (a > maksMs || t > maksMs || smooth) duration.push({ el: el.tagName.toLowerCase() + (el.getAttribute('data-testid') ? `[${el.getAttribute('data-testid')}]` : ''), animacja: a, przejscie: t, smooth });
    }
    const anims = document.getAnimations();
    const nieskonczone = anims.filter((x) => x.playState === 'running' && x.effect && x.effect.getTiming().iterations === Infinity)
      .map((x) => ({ nazwa: x.animationName || x.transitionProperty || 'animacja', cel: x.effect.target && x.effect.target.tagName }));
    return { duration, nieskonczone, uruchomione: anims.filter((x) => x.playState === 'running').length, matchMedia: matchMedia('(prefers-reduced-motion: reduce)').matches };
  }, maksMs);
}

module.exports = { kontrast, przejdzTabem, celeDotykowe, tekstWystaje, ruch };
