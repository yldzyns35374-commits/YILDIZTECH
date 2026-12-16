"""Sohbet arayüzü (sahip: /, eşleştirilmiş cihaz: /c). Gece mavisi tema.

Kullanıcıdan ve BÖRÜ'den gelen metinler her zaman textContent ile yazılır, HTML olarak asla;
BÖRÜ'nün cevabındaki https adresleri ayrı <a> düğümü olarak eklenir (metniYaz).
"""

SOHBET_HTML = """
<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#060c1f">
  <title>BÖRÜ AI</title>
  <link rel="manifest" href="/static/manifest.json">
  <link rel="icon" href="/static/boru-192.png">
  <style>
    :root {
      --gece: #050b1f;
      --lacivert: #081329;
      --kart: rgba(7, 15, 36, 0.86);
      --mavi: #2f8cff;
      --mavi-acik: #6db8ff;
      --yazi: #eaf2ff;
      --soluk: #9db2d8;
      --yesil: #2fd16b;
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    html, body { height: 100%; margin: 0; }
    body {
      background: var(--gece); color: var(--yazi);
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    }
    .uygulama {
      position: relative; height: 100%; max-width: 760px; margin: 0 auto;
      display: flex; flex-direction: column; overflow: hidden;
      box-shadow: 0 0 60px rgba(0, 0, 0, 0.6);
    }
    /* Ay ve kurt: üstte görünür, aşağı doğru geceye karışır */
    .sahne {
      position: absolute; inset: 0; z-index: 0; pointer-events: none;
      background-image:
        radial-gradient(ellipse at 50% 100%, rgba(30, 90, 200, 0.22), transparent 60%),
        linear-gradient(to bottom, rgba(5,11,31,0.10) 0%, rgba(5,11,31,0.05) 30%,
                        rgba(5,11,31,0.80) 48%, var(--gece) 56%),
        url('/static/boru-arka-plan.jpg');
      background-repeat: no-repeat;
      background-size: 100% 100%, 100% 100%, auto 56%;
      background-position: 0 0, 0 0, 66% 0;
    }
    /* Geniş ekran (tablet/masaüstü): görsel genişliği doldurur */
    @media (min-aspect-ratio: 4/5) {
      .sahne {
        background-size: 100% 100%, 100% 100%, cover;
        background-position: 0 0, 0 0, 60% 0;
      }
    }
    header, #log, .alt { position: relative; z-index: 1; }

    header {
      display: flex; align-items: center; gap: 0.75rem;
      padding: calc(0.6rem + env(safe-area-inset-top)) 0.6rem 0.6rem 0.9rem;
      background: rgba(5, 10, 26, 0.92);
      border-bottom: 1px solid rgba(73, 150, 255, 0.35);
      backdrop-filter: blur(8px);
    }
    .avatar {
      width: 46px; height: 46px; border-radius: 50%; flex: none;
      background: #0b1836 url('/static/boru-avatar.jpg') center / cover;
      border: 2px solid var(--mavi); box-shadow: 0 0 12px rgba(47, 140, 255, 0.7);
    }
    .kimlik { flex: 1; min-width: 0; line-height: 1.2; }
    .ad { display: flex; align-items: center; gap: 0.35rem; font-size: 1.25rem; font-weight: 700; }
    .ad svg { width: 20px; height: 20px; flex: none; }
    .alt-baslik { color: #c9d8f5; font-size: 0.88rem; }
    #durum { display: flex; align-items: center; gap: 0.35rem; font-size: 0.82rem; color: #c9d8f5; }
    #durum::before {
      content: ''; width: 8px; height: 8px; border-radius: 50%; background: var(--yesil);
      box-shadow: 0 0 6px var(--yesil);
    }
    #durum.yok::before { background: #ff5d6c; box-shadow: 0 0 6px #ff5d6c; }
    #durum.yaziyor { color: var(--mavi-acik); }
    .ikon-dugme {
      background: none; border: none; color: var(--yazi); width: 42px; height: 42px;
      border-radius: 50%; display: grid; place-items: center; cursor: pointer; flex: none;
    }
    .ikon-dugme:active, .ikon-dugme:hover { background: rgba(73, 150, 255, 0.15); }
    .ikon-dugme svg { width: 24px; height: 24px; }

    #menu {
      position: absolute; right: 0.6rem; top: calc(4.2rem + env(safe-area-inset-top)); z-index: 5;
      background: #0a1631; border: 1px solid rgba(73, 150, 255, 0.4); border-radius: 14px;
      padding: 0.35rem; min-width: 230px; display: none;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.55);
    }
    #menu.acik { display: block; }
    #menu button, #menu a {
      display: block; width: 100%; text-align: left; background: none; border: none;
      color: var(--yazi); font: inherit; padding: 0.7rem 0.8rem; border-radius: 10px;
      text-decoration: none; cursor: pointer;
    }
    #menu button:hover, #menu a:hover { background: rgba(73, 150, 255, 0.15); }

    #log {
      flex: 1; overflow-y: auto; padding: 1rem 0.75rem 0.5rem;
      overscroll-behavior: contain; scroll-behavior: smooth;
    }
    .msg { display: flex; align-items: flex-end; gap: 0.5rem; margin: 0.65rem 0; }
    .msg.user { justify-content: flex-end; }
    .msg .avatar { width: 34px; height: 34px; border-width: 1.5px; box-shadow: 0 0 8px rgba(47,140,255,.6); }
    .balon {
      max-width: 80%; padding: 0.6rem 0.85rem 0.4rem; border-radius: 18px;
      background: var(--kart); border: 1px solid rgba(120, 170, 255, 0.28);
      line-height: 1.42; font-size: 1rem; white-space: pre-wrap; overflow-wrap: anywhere;
      backdrop-filter: blur(6px); box-shadow: 0 4px 18px rgba(0, 0, 0, 0.35);
    }
    .ai .balon { border-bottom-left-radius: 6px; }
    .user .balon {
      background: rgba(9, 30, 78, 0.86); border: 1.5px solid var(--mavi);
      border-bottom-right-radius: 6px;
      box-shadow: 0 0 12px rgba(47, 140, 255, 0.45), inset 0 0 10px rgba(47, 140, 255, 0.12);
    }
    .metin a { color: var(--mavi-acik); text-decoration: underline; word-break: break-all; }
    .ipucu { display: block; color: var(--soluk); font-size: 0.85rem; margin-top: 0.35rem; }
    .alt-bilgi {
      display: flex; justify-content: flex-end; align-items: center; gap: 0.25rem;
      margin-top: 0.15rem; color: var(--soluk); font-size: 0.72rem; white-space: nowrap;
    }
    .alt-bilgi svg { width: 17px; height: 12px; }
    .tik { color: var(--soluk); }
    .tik.okundu { color: var(--mavi-acik); }
    .yaziyor-noktalar { display: inline-flex; gap: 4px; padding: 0.35rem 0.1rem 0.45rem; }
    .yaziyor-noktalar i {
      width: 7px; height: 7px; border-radius: 50%; background: var(--mavi-acik);
      animation: zipla 1.2s infinite ease-in-out;
    }
    .yaziyor-noktalar i:nth-child(2) { animation-delay: 0.15s; }
    .yaziyor-noktalar i:nth-child(3) { animation-delay: 0.3s; }
    @keyframes zipla { 0%, 60%, 100% { opacity: .35; transform: none; } 30% { opacity: 1; transform: translateY(-4px); } }

    .alt {
      display: flex; align-items: flex-end; gap: 0.5rem;
      padding: 0.5rem 0.6rem calc(0.6rem + env(safe-area-inset-bottom));
      background: linear-gradient(to bottom, rgba(5, 11, 31, 0), rgba(5, 11, 31, 0.92) 35%);
    }
    .kutu {
      flex: 1; display: flex; align-items: center; gap: 0.2rem; min-width: 0;
      background: rgba(7, 15, 36, 0.94); border: 1.5px solid rgba(47, 140, 255, 0.65);
      border-radius: 28px; padding: 0.2rem 0.4rem;
      box-shadow: 0 0 14px rgba(47, 140, 255, 0.3);
    }
    #q {
      flex: 1; min-width: 0; background: none; border: none; outline: none;
      color: var(--yazi); font-size: 1.05rem; padding: 0.7rem 0.3rem;
    }
    #q::placeholder { color: #8ea3cc; }
    #q:disabled { opacity: 0.6; }
    .yuvarlak {
      width: 54px; height: 54px; flex: none; border-radius: 50%; border: none; cursor: pointer;
      background: radial-gradient(circle at 35% 30%, #4aa6ff, #1668e3 70%);
      color: white; display: grid; place-items: center;
      box-shadow: 0 0 16px rgba(47, 140, 255, 0.75);
    }
    .yuvarlak svg { width: 26px; height: 26px; }
    .yuvarlak:disabled { opacity: 0.6; }
    .yuvarlak .gonder-ikon { display: none; }
    .yuvarlak.gonder .gonder-ikon { display: block; }
    .yuvarlak.gonder .mikrofon-ikon { display: none; }
    #emojiler {
      position: absolute; left: 0.6rem; right: 0.6rem; bottom: calc(100% - 0.2rem);
      display: none; grid-template-columns: repeat(8, 1fr); gap: 0.2rem; padding: 0.5rem;
      background: #0a1631; border: 1px solid rgba(73, 150, 255, 0.4); border-radius: 16px;
      box-shadow: 0 -8px 24px rgba(0, 0, 0, 0.5);
    }
    #emojiler.acik { display: grid; }
    #emojiler button {
      background: none; border: none; font-size: 1.5rem; padding: 0.25rem; cursor: pointer;
      border-radius: 8px;
    }
    #emojiler button:hover { background: rgba(73, 150, 255, 0.15); }

    #ekle-menu {
      position: absolute; left: 0.6rem; bottom: calc(100% - 0.2rem); display: none;
      flex-direction: column; gap: 0.2rem; padding: 0.4rem; min-width: 11rem;
      background: #0a1631; border: 1px solid rgba(73, 150, 255, 0.4); border-radius: 16px;
      box-shadow: 0 -8px 24px rgba(0, 0, 0, 0.5);
    }
    #ekle-menu.acik { display: flex; }
    #ekle-menu button {
      background: none; border: none; color: var(--yazi); font-size: 1rem; text-align: left;
      padding: 0.6rem 0.7rem; border-radius: 10px; cursor: pointer;
    }
    #ekle-menu button:hover { background: rgba(73, 150, 255, 0.15); }
    .balon img.onizleme {
      display: block; max-width: 220px; max-height: 220px; border-radius: 12px;
      margin-bottom: 0.35rem; object-fit: cover;
    }
    .bildir {
      background: none; border: none; color: var(--soluk); cursor: pointer;
      font-size: 0.8rem; padding: 0 0.35rem 0 0; margin-right: auto; opacity: 0.75;
    }
    .bildir:hover, .bildir:focus { opacity: 1; color: #ff9aa5; }
    .bildir.gonderildi { color: #ff9aa5; opacity: 1; cursor: default; }
    #bildir-pencere {
      position: fixed; inset: 0; z-index: 11; background: rgba(3, 8, 22, 0.8);
      display: none; align-items: flex-end; justify-content: center; padding: 1rem;
    }
    #bildir-pencere.open { display: flex; }
    #bildir-pencere .kart {
      background: #0a1631; border: 1px solid rgba(73, 150, 255, 0.45); border-radius: 20px;
      padding: 1.2rem; width: 100%; max-width: 420px; display: flex; flex-direction: column;
      gap: 0.55rem;
    }
    #bildir-pencere h2 { margin: 0; font-size: 1.1rem; }
    #bildir-pencere p { margin: 0; color: var(--soluk); font-size: 0.85rem; }
    #bildir-pencere button {
      background: rgba(73, 150, 255, 0.12); color: var(--yazi); border: 1px solid rgba(73, 150, 255, 0.4);
      border-radius: 12px; padding: 0.7rem; font-size: 0.95rem; cursor: pointer; text-align: left;
    }
    #bildir-pencere #bildir-vazgec { background: none; border: none; color: var(--soluk); text-align: center; }
    #bildir-aciklama {
      padding: 0.6rem 0.8rem; border: 1px solid rgba(73, 150, 255, 0.45); border-radius: 12px;
      font-size: 0.95rem; background: #060e22; color: var(--yazi);
    }

    #pair {
      position: fixed; inset: 0; z-index: 10; background: rgba(3, 8, 22, 0.88);
      display: none; align-items: center; justify-content: center; padding: 1rem;
      backdrop-filter: blur(4px);
    }
    #pair.open { display: flex; }
    #pair form {
      background: #0a1631; border: 1px solid rgba(73, 150, 255, 0.45); border-radius: 20px;
      padding: 1.5rem; width: 100%; max-width: 360px; display: flex; flex-direction: column;
      gap: 0.75rem; box-shadow: 0 0 30px rgba(47, 140, 255, 0.25);
    }
    #pair h2 { margin: 0; font-size: 1.2rem; }
    #pair p { margin: 0; color: var(--soluk); font-size: 0.9rem; }
    #pair input {
      padding: 0.75rem 1rem; border: 1px solid rgba(73, 150, 255, 0.45); border-radius: 12px;
      font-size: 1rem; background: #060e22; color: var(--yazi);
    }
    #pair-code { letter-spacing: 0.4em; text-align: center; font-size: 1.4rem !important; }
    #pair-err { color: #ff7b88; min-height: 1.2em; }
    #pair button {
      background: var(--mavi); color: white; border: none; border-radius: 12px;
      padding: 0.8rem; font-size: 1rem; cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="uygulama">
    <div class="sahne"></div>
    <header>
      <div class="avatar" role="img" aria-label="BÖRÜ"></div>
      <div class="kimlik">
        <div class="ad">BÖRÜ
          <svg viewBox="0 0 24 24" aria-label="BÖRÜ"><path fill="#2f8cff" d="M12 1l2.6 2.1 3.3-.4 1 3.2 3 1.5-.9 3.2 1.6 2.9-2.6 2.1.2 3.4-3.3.7-1.4 3-3.1-1.2L9.3 23l-1.6-3-3.3-.6.1-3.4L2 13.9l1.5-3-1-3.2 3-1.6.9-3.2 3.3.3z"/><path fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M7.5 12.3l3 3 6-6.3"/></svg>
        </div>
        <div class="alt-baslik">Yapay Zekâ Asistanın</div>
        <div id="durum">Çevrimiçi</div>
      </div>
      <button class="ikon-dugme" id="menu-dugme" title="Menü" aria-label="Menü">
        <svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="2.2"/><circle cx="12" cy="12" r="2.2"/><circle cx="12" cy="19" r="2.2"/></svg>
      </button>
    </header>
    <div id="menu" role="menu">
      {% if not token_modu and not play %}<a id="yonetim-link" href="/cihazlar">🔐 Cihazlar ve eşleştirme</a>{% endif %}
      <button data-komut="neden">🧭 Son cevap neden?</button>
      <button data-komut="karar özeti">📊 Öğrendiklerim</button>
      <button data-komut="hafıza özeti">🧠 Hafıza özeti</button>
      <button data-komut="yardım">❓ Komutlar</button>
      <button id="android-ayarlar" style="display:none">⚙️ Uygulama ayarları</button>
      <a href="/gizlilik">🔒 Gizlilik politikası</a>
      {% if token_modu %}<button id="cikis">🚪 Bu cihazın eşleşmesini unut</button>{% endif %}
    </div>

    <div id="log" aria-live="polite"></div>

    <div class="alt">
      <div id="emojiler"></div>
      <div id="ekle-menu" role="menu">
        <button id="foto-ekle">🖼️ Fotoğraf ekle</button>
        <button id="video-ekle">🎬 Video ekle</button>
      </div>
      <input type="file" id="foto-dosya" accept="image/*" hidden>
      <input type="file" id="video-dosya" accept="video/*" hidden>
      <div class="kutu">
        <button class="ikon-dugme" id="emoji-dugme" title="Emoji" aria-label="Emoji">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9.2"/><path d="M8 14.2c1 1.5 2.4 2.3 4 2.3s3-.8 4-2.3"/><circle cx="9" cy="9.8" r=".9" fill="currentColor"/><circle cx="15" cy="9.8" r=".9" fill="currentColor"/></svg>
        </button>
        <input id="q" placeholder="Mesaj yaz..." autocomplete="off" enterkeyhint="send">
        <button class="ikon-dugme" id="ekle-dugme" title="Fotoğraf ya da video ekle" aria-label="Fotoğraf ya da video ekle">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5l-8.6 8.6a5.5 5.5 0 0 1-7.8-7.8l8.9-8.9a3.7 3.7 0 0 1 5.2 5.2l-8.9 8.9a1.8 1.8 0 0 1-2.6-2.6l8.2-8.2"/></svg>
        </button>
      </div>
      <button class="yuvarlak" id="send" title="Sesli konuş" aria-label="Sesli konuş">
        <svg class="mikrofon-ikon" viewBox="0 0 24 24" fill="currentColor"><path d="M12 14.5a3.5 3.5 0 0 0 3.5-3.5V5a3.5 3.5 0 0 0-7 0v6a3.5 3.5 0 0 0 3.5 3.5z"/><path d="M18.5 11a1 1 0 1 0-2 0 4.5 4.5 0 0 1-9 0 1 1 0 1 0-2 0 6.5 6.5 0 0 0 5.5 6.4V20H8.5a1 1 0 1 0 0 2h7a1 1 0 1 0 0-2H13v-2.6a6.5 6.5 0 0 0 5.5-6.4z"/></svg>
        <svg class="gonder-ikon" viewBox="0 0 24 24" fill="currentColor"><path d="M3.4 20.4l17.5-7.5a1 1 0 0 0 0-1.8L3.4 3.6a.9.9 0 0 0-1.3 1L4 11l9 1-9 1-1.9 6.4a.9.9 0 0 0 1.3 1z"/></svg>
      </button>
    </div>
  </div>

  <div id="bildir-pencere" role="dialog" aria-modal="true" aria-labelledby="bildir-baslik">
    <div class="kart">
      <h2 id="bildir-baslik">⚑ Bu cevabı bildir</h2>
      <p>Cevap ve sorduğun mesaj (IBAN, kart ve kod gibi bilgiler gizlenerek) geliştiriciye iletilir, telefonunda da kaydedilir.</p>
      <input id="bildir-aciklama" maxlength="300" placeholder="İstersen kısaca açıkla">
      <button data-neden="yanlis">❌ Yanlış bilgi</button>
      <button data-neden="uygunsuz">🚫 Uygunsuz ya da rahatsız edici</button>
      <button data-neden="tehlikeli">⚠️ Tehlikeli ya da zararlı</button>
      <button data-neden="diger">💬 Diğer</button>
      <button id="bildir-vazgec">Vazgeç</button>
    </div>
  </div>

  <div id="pair">
    <form id="pair-form" autocomplete="off">
      <h2>🔐 Cihazı eşleştir</h2>
      <p>BÖRÜ'nün çalıştığı cihazda <b>Menü → Cihazlar ve eşleştirme</b> ile üretilen 6 haneli kodu gir.</p>
      <input id="pair-code" inputmode="numeric" maxlength="6" placeholder="••••••" required>
      <input id="pair-name" maxlength="40" placeholder="Cihaz adı (ör. Tablet)">
      <div id="pair-err"></div>
      <button type="submit">Eşleştir</button>
    </form>
  </div>

  <script>
    const TOKEN_MODU = {{ 'true' if token_modu else 'false' }};
    const TOKEN_KEY = 'boru_token';
    const $ = (id) => document.getElementById(id);
    const log = $('log');
    const input = $('q');
    const btn = $('send');
    const durum = $('durum');
    const TIK = '<svg viewBox="0 0 18 12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M1 6.5l3 3L10.5 2.5"/><path d="M7 9.5l.5.5L16.5 2.5"/></svg>';

    function token() { return localStorage.getItem(TOKEN_KEY); }
    function saat() {
      return new Date().toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
    }
    function scrollBottom() { log.scrollTop = log.scrollHeight; }
    function durumYaz(metin, sinif) { durum.textContent = metin; durum.className = sinif || ''; }

    // Metindeki https bağlantılarını tıklanabilir yapar. innerHTML kullanılmaz: metin
    // düğüm düğüm eklenir, yalnızca https adresleri bağlantı olur (javascript: vb. olamaz).
    const URL_DESENI = /https:\\/\\/[^\\s<>"'()]+/g;
    function metniYaz(el, text) {
      el.textContent = '';
      let son = 0;
      for (const m of text.matchAll(URL_DESENI)) {
        let url = m[0].replace(/[.,;:!?…]+$/, '');
        el.appendChild(document.createTextNode(text.slice(son, m.index)));
        const a = document.createElement('a');
        a.href = url;
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        let etiket = url.replace(/^https:\\/\\//, '');
        try { etiket = decodeURI(etiket); } catch (e) { /* bozuk kodlama: olduğu gibi göster */ }
        a.textContent = etiket;
        el.appendChild(a);
        son = m.index + url.length;
      }
      el.appendChild(document.createTextNode(text.slice(son)));
    }

    function addBubble(text, who, hint) {
      const msg = document.createElement('div');
      msg.className = 'msg ' + who;
      if (who === 'ai') {
        const av = document.createElement('div');
        av.className = 'avatar';
        msg.appendChild(av);
      }
      const balon = document.createElement('div');
      balon.className = 'balon';
      const metin = document.createElement('span');
      metin.className = 'metin';
      if (who === 'ai') metniYaz(metin, text); else metin.textContent = text;
      balon.appendChild(metin);
      const ipucu = document.createElement('span');
      ipucu.className = 'ipucu';
      if (hint) ipucu.textContent = hint; else ipucu.style.display = 'none';
      balon.appendChild(ipucu);
      const bilgi = document.createElement('div');
      bilgi.className = 'alt-bilgi';
      bilgi.appendChild(document.createTextNode(saat()));
      if (who === 'user') {
        const tik = document.createElement('span');
        tik.className = 'tik';
        tik.innerHTML = TIK;  // sabit SVG; kullanıcı metni değil
        bilgi.appendChild(tik);
      }
      balon.appendChild(bilgi);
      msg.appendChild(balon);
      log.appendChild(msg);
      scrollBottom();
      return balon;
    }
    function yaziyorBalonu() {
      const balon = addBubble('', 'ai');
      balon.querySelector('.metin').innerHTML = '<span class="yaziyor-noktalar"><i></i><i></i><i></i></span>';
      balon.querySelector('.alt-bilgi').style.display = 'none';
      return balon;
    }
    function bildirDugmesi(balon, soru) {
      const b = document.createElement('button');
      b.className = 'bildir';
      b.type = 'button';
      b.textContent = '⚑ Bildir';
      b.title = 'Bu cevabı bildir';
      b.setAttribute('aria-label', 'Bu cevabı bildir');
      b.addEventListener('click', () => {
        if (b.classList.contains('gonderildi')) return;
        bildirilecek = { balon, dugme: b, soru };
        $('bildir-aciklama').value = '';
        $('bildir-pencere').classList.add('open');
      });
      const bilgi = balon.querySelector('.alt-bilgi');
      bilgi.insertBefore(b, bilgi.firstChild);
    }
    let bildirilecek = null;

    function balonuDoldur(balon, metin, soru) {
      const tam = metin || 'Cevap alınamadı.';
      const ayir = tam.indexOf('\\n\\n(');  // "(Hafızama almamı istersen: kaydet)" gibi ipuçları
      const m = balon.querySelector('.metin');
      const ip = balon.querySelector('.ipucu');
      metniYaz(m, ayir > 0 ? tam.slice(0, ayir) : tam);
      if (ayir > 0) { ip.textContent = tam.slice(ayir + 2); ip.style.display = 'block'; }
      const bilgi = balon.querySelector('.alt-bilgi');
      bilgi.firstChild.textContent = saat();
      bilgi.style.display = 'flex';
      if (soru !== undefined) bildirDugmesi(balon, soru);
      scrollBottom();
    }

    addBubble('Merhaba\\nBen BÖRÜ', 'ai');

    // Yazı varken gönder, yokken mikrofon
    function dugmeyiGuncelle() {
      const yazi = input.value.trim().length > 0;
      btn.classList.toggle('gonder', yazi);
      btn.title = yazi ? 'Gönder' : 'Sesli konuş';
      btn.setAttribute('aria-label', btn.title);
    }
    input.addEventListener('input', dugmeyiGuncelle);
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
    btn.addEventListener('click', () => { input.value.trim() ? send() : startVoice(); });

    async function send(metinIstegi) {
      const text = (metinIstegi || input.value).trim();
      if (!text) return;
      $('emojiler').classList.remove('acik');
      const benim = addBubble(text, 'user');
      if (!metinIstegi) input.value = '';
      dugmeyiGuncelle();
      btn.disabled = true;
      input.disabled = true;
      durumYaz('yazıyor…', 'yaziyor');
      const balon = yaziyorBalonu();
      try {
        const headers = { 'Content-Type': 'application/json' };
        if (TOKEN_MODU) headers['Authorization'] = 'Bearer ' + (token() || '');
        const res = await fetch('/ask', { method: 'POST', headers, body: JSON.stringify({ text }) });
        if (TOKEN_MODU && res.status === 401) {
          localStorage.removeItem(TOKEN_KEY);
          balonuDoldur(balon, 'Bu cihazın erişimi yok ya da iptal edildi.');
          openPair('Yeniden eşleştirmen gerekiyor.');
        } else {
          const data = await res.json();
          balonuDoldur(balon, data.reply || data.hata, text);
          benim.querySelector('.tik').classList.add('okundu');
        }
        durumYaz('Çevrimiçi');
      } catch (e) {
        balonuDoldur(balon, 'Bağlantı hatası: ' + e.message);
        durumYaz('Bağlantı yok', 'yok');
      }
      btn.disabled = false;
      input.disabled = false;
      input.focus();
    }

    function startVoice() {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        alert('Bu tarayıcı ses tanımayı desteklemiyor. Chrome kullan ya da yazarak sor.');
        return;
      }
      const recognition = new SpeechRecognition();
      recognition.lang = 'tr-TR';
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;
      recognition.onresult = (event) => {
        input.value = event.results[0][0].transcript;
        send();
      };
      recognition.onerror = (event) => { alert('Ses hatası: ' + event.error); };
      recognition.start();
    }

    // Emoji seçici
    const EMOJI = ['👍', '👎', '🐺', '😊', '😂', '🙏', '❤️', '🔥', '🤔', '😮', '😢', '👏',
                   '🎉', '✅', '❌', '⭐', '🌙', '☀️', '☕', '📚', '💡', '🚀', '🏔️', '🌲'];
    for (const e of EMOJI) {
      const b = document.createElement('button');
      b.textContent = e;
      b.addEventListener('click', () => {
        input.value += e;
        dugmeyiGuncelle();
        input.focus();
      });
      $('emojiler').appendChild(b);
    }
    $('emoji-dugme').addEventListener('click', (e) => {
      e.stopPropagation();
      $('emojiler').classList.toggle('acik');
    });

    // Menü
    const menu = $('menu');
    $('menu-dugme').addEventListener('click', (e) => { e.stopPropagation(); menu.classList.toggle('acik'); });
    document.addEventListener('click', (e) => {
      if (!menu.contains(e.target)) menu.classList.remove('acik');
      if (!$('emojiler').contains(e.target)) $('emojiler').classList.remove('acik');
    });
    for (const b of menu.querySelectorAll('[data-komut]')) {
      b.addEventListener('click', () => { menu.classList.remove('acik'); send(b.dataset.komut); });
    }
    if (window.BoruAndroid && window.BoruAndroid.menu) {
      const ayar = $('android-ayarlar');
      ayar.style.display = 'block';
      ayar.addEventListener('click', () => { menu.classList.remove('acik'); window.BoruAndroid.menu(); });
    }
    if ($('cikis')) {
      $('cikis').addEventListener('click', () => {
        if (!confirm('Bu cihazın eşleşmesi unutulsun mu? Tekrar girmek için yeni kod gerekir.')) return;
        localStorage.removeItem(TOKEN_KEY);
        menu.classList.remove('acik');
        openPair();
      });
    }

    // Eşleştirme (yalnızca /c)
    const pair = $('pair');
    function openPair(msg) {
      $('pair-err').textContent = msg || '';
      pair.classList.add('open');
      $('pair-code').focus();
    }
    $('pair-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const kod = $('pair-code').value.trim();
      const ad = $('pair-name').value.trim();
      try {
        const res = await fetch('/v1/eslestir', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ kod, ad })
        });
        const data = await res.json();
        if (!res.ok) { openPair(data.hata || 'Eşleştirilemedi.'); return; }
        localStorage.setItem(TOKEN_KEY, data.token);
        pair.classList.remove('open');
        addBubble('Bu cihaz eşleştirildi. Yetkiler: ' + data.kapsamlar.join(', '), 'ai');
      } catch (err) {
        openPair('Hata: ' + err.message);
      }
    });
    if (TOKEN_MODU && !token()) openPair();

    // Fotoğraf ve video ekleme: görsel telefonda küçültülür, videodan 3 kare alınır.
    // Dosyanın kendisi gönderilmez; yalnızca bu küçük JPEG kareler.
    const ekleMenu = $('ekle-menu');
    $('ekle-dugme').addEventListener('click', (e) => {
      e.stopPropagation();
      $('emojiler').classList.remove('acik');
      ekleMenu.classList.toggle('acik');
    });
    document.addEventListener('click', (e) => {
      if (!ekleMenu.contains(e.target)) ekleMenu.classList.remove('acik');
    });
    $('foto-ekle').addEventListener('click', () => { ekleMenu.classList.remove('acik'); $('foto-dosya').click(); });
    $('video-ekle').addEventListener('click', () => { ekleMenu.classList.remove('acik'); $('video-dosya').click(); });

    function kareAl(kaynak, genislik, yukseklik, enFazla) {
      const oran = Math.min(1, enFazla / Math.max(genislik, yukseklik));
      const c = document.createElement('canvas');
      c.width = Math.max(1, Math.round(genislik * oran));
      c.height = Math.max(1, Math.round(yukseklik * oran));
      c.getContext('2d').drawImage(kaynak, 0, 0, c.width, c.height);
      return c.toDataURL('image/jpeg', 0.82);
    }
    function fotoKucult(dosya) {
      return new Promise((tamam, hata) => {
        const url = URL.createObjectURL(dosya);
        const img = new Image();
        img.onload = () => { URL.revokeObjectURL(url); tamam([kareAl(img, img.naturalWidth, img.naturalHeight, 1280)]); };
        img.onerror = () => { URL.revokeObjectURL(url); hata(new Error('Fotoğraf açılamadı')); };
        img.src = url;
      });
    }
    function videoKareleri(dosya) {
      return new Promise((tamam, hata) => {
        const url = URL.createObjectURL(dosya);
        const v = document.createElement('video');
        v.muted = true; v.playsInline = true; v.preload = 'auto';
        const kareler = [];
        let anlar = [];
        const bitir = (e) => { URL.revokeObjectURL(url); e ? hata(e) : tamam(kareler); };
        v.onerror = () => bitir(new Error('Video açılamadı (biçim desteklenmiyor olabilir)'));
        v.onloadedmetadata = () => {
          const s = isFinite(v.duration) && v.duration > 0 ? v.duration : 0;
          anlar = s ? [s * 0.1, s * 0.5, s * 0.9] : [0];
          v.currentTime = anlar.shift();
        };
        v.onseeked = () => {
          if (!v.videoWidth) { bitir(new Error('Videodan kare alınamadı')); return; }
          kareler.push(kareAl(v, v.videoWidth, v.videoHeight, 768));
          if (anlar.length) v.currentTime = anlar.shift(); else bitir();
        };
        v.src = url;
      });
    }
    function gorselBalonu(onizleme, etiket) {
      const balon = addBubble(etiket, 'user');
      const img = document.createElement('img');
      img.className = 'onizleme';
      img.alt = etiket;
      img.src = onizleme;  // telefondaki küçük kopya (data: adresi)
      balon.insertBefore(img, balon.firstChild);
      return balon;
    }
    async function gorselGonder(dosya, tur) {
      if (!dosya) return;
      const soru = input.value.trim();
      input.value = '';
      dugmeyiGuncelle();
      btn.disabled = true; input.disabled = true;
      let resimler;
      try {
        durumYaz(tur === 'foto' ? 'fotoğraf hazırlanıyor…' : 'videodan kareler alınıyor…', 'yaziyor');
        resimler = tur === 'foto' ? await fotoKucult(dosya) : await videoKareleri(dosya);
      } catch (err) {
        addBubble(err.message, 'ai');
        btn.disabled = false; input.disabled = false; durumYaz('Çevrimiçi');
        return;
      }
      const etiket = (tur === 'foto' ? '📷 Fotoğraf' : '🎬 Video (' + resimler.length + ' kare)') + (soru ? '\\n' + soru : '');
      const benim = gorselBalonu(resimler[0], etiket);
      durumYaz('yazıyor…', 'yaziyor');
      const balon = yaziyorBalonu();
      try {
        const headers = { 'Content-Type': 'application/json' };
        if (TOKEN_MODU) headers['Authorization'] = 'Bearer ' + (token() || '');
        const res = await fetch('/v1/gorsel', { method: 'POST', headers, body: JSON.stringify({ tur, resimler, soru }) });
        const data = await res.json().catch(() => ({ reply: 'Görsel gönderilemedi (HTTP ' + res.status + ').' }));
        balonuDoldur(balon, data.reply || data.hata, etiket);
        benim.querySelector('.tik').classList.add('okundu');
        durumYaz('Çevrimiçi');
      } catch (err) {
        balonuDoldur(balon, 'Bağlantı hatası: ' + err.message);
        durumYaz('Bağlantı yok', 'yok');
      }
      btn.disabled = false; input.disabled = false;
    }
    $('foto-dosya').addEventListener('change', (e) => { gorselGonder(e.target.files[0], 'foto'); e.target.value = ''; });
    $('video-dosya').addEventListener('change', (e) => { gorselGonder(e.target.files[0], 'video'); e.target.value = ''; });

    // Yapay zekâ cevabını bildirme
    const bildirPencere = $('bildir-pencere');
    function bildirKapat() { bildirPencere.classList.remove('open'); bildirilecek = null; }
    $('bildir-vazgec').addEventListener('click', bildirKapat);
    bildirPencere.addEventListener('click', (e) => { if (e.target === bildirPencere) bildirKapat(); });
    for (const b of bildirPencere.querySelectorAll('[data-neden]')) {
      b.addEventListener('click', async () => {
        const hedef = bildirilecek;
        if (!hedef) return;
        const cevap = hedef.balon.querySelector('.metin').textContent;
        const aciklama = $('bildir-aciklama').value.trim();
        bildirKapat();
        try {
          const headers = { 'Content-Type': 'application/json' };
          if (TOKEN_MODU) headers['Authorization'] = 'Bearer ' + (token() || '');
          const res = await fetch('/v1/bildir', {
            method: 'POST', headers,
            body: JSON.stringify({ neden: b.dataset.neden, cevap, soru: hedef.soru, aciklama })
          });
          const data = await res.json();
          if (res.ok) {
            hedef.dugme.textContent = '⚑ Bildirildi';
            hedef.dugme.classList.add('gonderildi');
          }
          addBubble(data.mesaj || data.hata || 'Bildirim gönderilemedi.', 'ai');
        } catch (err) {
          addBubble('Bildirim gönderilemedi: ' + err.message, 'ai');
        }
      });
    }
  </script>
</body>
</html>
"""
