"""Sahip için cihaz yönetimi sayfası (/cihazlar): kod üret, cihazları listele/iptal et.

Sayfa yalnızca /v1 uç noktalarını çağırır; kullanıcıdan gelen metinler (cihaz adları)
her zaman textContent ile yazılır, HTML olarak asla.
"""

YONETIM_HTML = """
<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#060c1f">
  <title>BÖRÜ · Cihazlar</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: system-ui, -apple-system, sans-serif; margin: 0; color: #eaf2ff;
      background:
        linear-gradient(to bottom, rgba(5,11,31,.45), rgba(5,11,31,.75) 260px, #050b1f 400px),
        url('/static/boru-arka-plan.jpg') 64% 0 / auto 420px no-repeat #050b1f;
      min-height: 100vh;
    }
    header {
      background: rgba(5, 10, 26, 0.92); color: white; backdrop-filter: blur(8px);
      border-bottom: 1px solid rgba(73, 150, 255, 0.35);
      padding: 1rem 1.25rem; display: flex; align-items: center; gap: 1rem;
    }
    header a { color: white; text-decoration: none; font-size: 1.4rem; }
    header h1 { margin: 0; font-size: 1.25rem; }
    main { max-width: 640px; margin: 0 auto; padding: 1rem; }
    section {
      background: rgba(7, 15, 36, 0.88); border: 1px solid rgba(120, 170, 255, 0.28);
      border-radius: 16px; padding: 1rem 1.1rem; margin-bottom: 1rem;
      box-shadow: 0 4px 18px rgba(0, 0, 0, 0.35); backdrop-filter: blur(6px);
    }
    h2 { font-size: 1.05rem; margin: 0 0 0.75rem; }
    label.k { display: flex; gap: 0.6rem; align-items: flex-start; padding: 0.35rem 0; }
    label.k small { display: block; color: #9db2d8; }
    input[type=text], input[inputmode] {
      width: 100%; padding: 0.7rem 0.9rem; border: 1px solid rgba(73, 150, 255, 0.45);
      border-radius: 10px; font-size: 1rem; margin: 0.25rem 0 0.5rem;
      background: #060e22; color: #eaf2ff;
    }
    button {
      background: #2f8cff; color: white; border: none; border-radius: 10px;
      box-shadow: 0 0 12px rgba(47, 140, 255, 0.45);
      padding: 0.7rem 1.1rem; font-size: 1rem; cursor: pointer;
    }
    button.ikincil { background: #14233f; color: #eaf2ff; box-shadow: none; }
    button.tehlike {
      background: rgba(255, 93, 108, 0.12); color: #ff7b88; padding: 0.45rem 0.8rem;
      border: 1px solid rgba(255, 93, 108, 0.5); box-shadow: none;
    }
    button:disabled { opacity: 0.5; }
    #kod-kutu { display: none; text-align: center; padding: 0.75rem 0 0.25rem; }
    #kod {
      font-size: 2.4rem; letter-spacing: 0.3em; font-weight: 700; color: #6db8ff;
      text-shadow: 0 0 14px rgba(47, 140, 255, 0.8);
      font-variant-numeric: tabular-nums;
    }
    #kalan { color: #9db2d8; margin-top: 0.25rem; }
    .not { color: #9db2d8; font-size: 0.9rem; margin: 0.5rem 0 0; }
    .hata { color: #ff7b88; min-height: 1.2em; margin: 0.25rem 0; }
    .cihaz {
      display: flex; justify-content: space-between; align-items: center; gap: 0.75rem;
      padding: 0.65rem 0; border-top: 1px solid rgba(120, 170, 255, 0.18);
    }
    .cihaz:first-child { border-top: none; }
    .cihaz .ad { font-weight: 600; }
    .cihaz .ayrinti { color: #9db2d8; font-size: 0.85rem; }
    .cihaz.iptal .ad { text-decoration: line-through; color: #6f7f9f; }
    .etiket {
      display: inline-block; background: rgba(47, 140, 255, 0.16); color: #9fd0ff; border-radius: 6px;
      padding: 0 0.4rem; margin: 0.15rem 0.2rem 0 0; font-size: 0.78rem;
    }
    .etiket.riskli { background: rgba(255, 93, 108, 0.15); color: #ff8f9a; }
    #olaylar { font-size: 0.85rem; color: #c9d8f5; }
    #olaylar div { padding: 0.3rem 0; border-top: 1px solid rgba(120, 170, 255, 0.12); }
    #olaylar span { color: #8ea3cc; margin-right: 0.4rem; font-variant-numeric: tabular-nums; }
  </style>
</head>
<body>
  <header>
    <a href="/" title="Sohbete dön">←</a>
    <h1>🔐 Cihazlar</h1>
  </header>
  <main>
    <section>
      <h2>Yeni cihaz eşleştir</h2>
      <input type="text" id="ad" maxlength="40" placeholder="Cihaz adı (ör. Tablet)">
      <div id="kapsamlar"></div>
      <div id="totp-alan" style="display:none">
        <input id="totp" inputmode="numeric" maxlength="6"
               placeholder="TOTP kodu (yönetim yetkisi için)">
      </div>
      <div class="hata" id="kod-hata"></div>
      <button id="uret">Kod üret</button>
      <div id="kod-kutu">
        <div id="kod"></div>
        <div id="kalan"></div>
        <p class="not" id="adres-notu"></p>
      </div>
    </section>

    <section>
      <h2>Eşleşmiş cihazlar</h2>
      <div id="liste"></div>
      <label class="k"><input type="checkbox" id="tumu"> İptal edilenleri de göster</label>
    </section>

    <section>
      <h2>Son güvenlik olayları</h2>
      <div id="olaylar"></div>
    </section>
  </main>
  <script>
    const KAPSAMLAR = {{ kapsamlar | tojson }};
    const VARSAYILAN = {{ varsayilan | tojson }};
    const RISKLI = ['arac_riskli', 'yonetim'];
    const TOTP_VAR = {{ 'true' if totp_var else 'false' }};
    const OLAYLAR = {{ olaylar | tojson }};
    const UZAK_ADRES = {{ uzak_adres | tojson }};
    const $ = (id) => document.getElementById(id);
    let sayac = null;

    function el(tag, cls, text) {
      const e = document.createElement(tag);
      if (cls) e.className = cls;
      if (text !== undefined) e.textContent = text;
      return e;
    }

    // Yetki seçimi
    for (const [ad, aciklama] of KAPSAMLAR) {
      const label = el('label', 'k');
      const cb = el('input');
      cb.type = 'checkbox';
      cb.value = ad;
      cb.checked = VARSAYILAN.includes(ad);
      cb.addEventListener('change', totpGoster);
      const metin = el('div', null, ad);
      metin.appendChild(el('small', null, aciklama));
      label.append(cb, metin);
      $('kapsamlar').appendChild(label);
    }
    function secilenler() {
      return [...document.querySelectorAll('#kapsamlar input:checked')].map((c) => c.value);
    }
    function totpGoster() {
      $('totp-alan').style.display =
        TOTP_VAR && secilenler().includes('yonetim') ? 'block' : 'none';
    }

    async function api(yol, secenek) {
      const res = await fetch(yol, secenek);
      let veri = {};
      try { veri = await res.json(); } catch (e) { /* gövdesiz yanıt */ }
      if (!res.ok) throw new Error(veri.hata || ('HTTP ' + res.status));
      return veri;
    }

    $('uret').addEventListener('click', async () => {
      $('kod-hata').textContent = '';
      const kapsamlar = secilenler();
      if (!kapsamlar.length) { $('kod-hata').textContent = 'En az bir yetki seç.'; return; }
      if (kapsamlar.some((k) => RISKLI.includes(k)) &&
          !confirm('Riskli bir yetki veriyorsun (' + kapsamlar.join(', ') + '). Emin misin?')) {
        return;
      }
      $('uret').disabled = true;
      try {
        const v = await api('/v1/eslestirme-kodu', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            ad: $('ad').value.trim(), kapsamlar: kapsamlar.join(','), totp: $('totp').value.trim()
          })
        });
        $('totp').value = '';
        kodGoster(v.kod, v.sure_sn);
      } catch (e) {
        $('kod-hata').textContent = e.message;
      }
      $('uret').disabled = false;
    });

    function kodGoster(kod, sure) {
      $('kod').textContent = kod.slice(0, 3) + ' ' + kod.slice(3);
      $('kod-kutu').style.display = 'block';
      const yerel = ['127.0.0.1', 'localhost'].includes(location.hostname);
      const adres = UZAK_ADRES || (yerel ? null : location.origin);
      $('adres-notu').textContent = adres
        ? 'Yeni cihazda ' + adres + '/c adresini aç ve bu kodu gir.'
        : 'Bu sunucu şu an yalnızca bu cihaza açık. Uzak cihazlar için menüden ' +
          'sunucu modunu (Tailscale) aç.';
      const bitis = Date.now() + sure * 1000;
      clearInterval(sayac);
      const guncelle = () => {
        const kalan = Math.max(0, Math.round((bitis - Date.now()) / 1000));
        $('kalan').textContent = kalan
          ? 'Tek kullanımlık · ' + Math.floor(kalan / 60) + ':' + String(kalan % 60).padStart(2, '0')
          : 'Kodun süresi doldu.';
        if (!kalan) { clearInterval(sayac); $('kod').style.opacity = 0.3; listele(); }
      };
      $('kod').style.opacity = 1;
      guncelle();
      sayac = setInterval(guncelle, 1000);
      // Eşleşme gerçekleşince listede görünsün
      setTimeout(listele, 15000);
    }

    function zaman(s) { return s ? s.replace('T', ' ').slice(0, 16) : '—'; }

    async function listele() {
      const liste = $('liste');
      try {
        const v = await api('/v1/cihazlar' + ($('tumu').checked ? '?tumu=1' : ''));
        liste.replaceChildren();
        if (!v.cihazlar.length) {
          liste.appendChild(el('p', 'not', 'Henüz eşleşmiş cihaz yok.'));
          return;
        }
        for (const c of v.cihazlar) {
          const satir = el('div', 'cihaz' + (c.iptal ? ' iptal' : ''));
          const sol = el('div');
          sol.appendChild(el('div', 'ad', c.ad + '  #' + c.id));
          const ayr = c.iptal
            ? 'İptal: ' + zaman(c.iptal)
            : 'Son görülme: ' + zaman(c.son_gorulme) + ' · Eşleşme: ' + zaman(c.olusturma);
          sol.appendChild(el('div', 'ayrinti', ayr));
          const etiketler = el('div');
          for (const k of c.kapsamlar) {
            etiketler.appendChild(el('span', 'etiket' + (RISKLI.includes(k) ? ' riskli' : ''), k));
          }
          sol.appendChild(etiketler);
          satir.appendChild(sol);
          if (!c.iptal) {
            const b = el('button', 'tehlike', 'İptal et');
            b.addEventListener('click', () => iptal(c));
            satir.appendChild(b);
          }
          liste.appendChild(satir);
        }
      } catch (e) {
        liste.replaceChildren(el('p', 'hata', e.message));
      }
    }

    async function iptal(c) {
      if (!confirm('"' + c.ad + '" cihazının erişimi hemen kesilsin mi?')) return;
      try {
        await api('/v1/cihazlar/' + c.id, { method: 'DELETE' });
      } catch (e) {
        alert(e.message);
      }
      listele();
    }

    function olaylariGoster() {
      const kutu = $('olaylar');
      if (!OLAYLAR.length) { kutu.appendChild(el('p', 'not', 'Kayıt yok.')); return; }
      for (const o of OLAYLAR.slice().reverse()) {
        const d = el('div');
        d.appendChild(el('span', null, zaman(o.ts)));
        const ek = Object.entries(o.ayrinti).map(([k, v]) => k + '=' + v).join(' ');
        d.appendChild(document.createTextNode(
          o.olay + (o.cihaz_id ? ' #' + o.cihaz_id : '') + (ek ? '  ' + ek : '')));
        kutu.appendChild(d);
      }
    }

    $('tumu').addEventListener('change', listele);
    listele();
    olaylariGoster();
  </script>
</body>
</html>
"""
