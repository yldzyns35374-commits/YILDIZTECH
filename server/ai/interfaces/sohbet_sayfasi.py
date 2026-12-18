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
    /* Seçim yalnızca konuşmada: başlık, düğmeler, yazı kutusu seçilmez */
    body { -webkit-user-select: none; user-select: none; }
    .msg .metin, .msg .metin *, input, textarea, [contenteditable] { -webkit-user-select: text; user-select: text; }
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
    header, #log, .alt, #mod-seritleri, #duzenleme, #bul-cubugu { position: relative; z-index: 1; }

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
    .metin.md { white-space: normal; }
    .metin.md > :first-child { margin-top: 0; }
    .metin.md > :last-child { margin-bottom: 0; }
    .metin.md p { margin: 0 0 0.55em; }
    .metin.md h3, .metin.md h4 { margin: 0.7em 0 0.35em; font-size: 1.05rem; color: #cfe0ff; }
    .metin.md h4 { font-size: 1rem; }
    .metin.md ul, .metin.md ol { margin: 0.2em 0 0.6em; padding-left: 1.3em; }
    .metin.md li { margin: 0.18em 0; }
    .metin.md .tablo { overflow-x: auto; margin: .3em 0 .7em; max-width: 100%; }
    .metin.md table { border-collapse: collapse; font-size: .9em; min-width: 60%; }
    .metin.md th, .metin.md td { border: 1px solid rgba(120,170,255,.3); padding: .3em .55em; text-align: left; vertical-align: top; }
    .metin.md th { background: rgba(73,150,255,.18); color: #dbe7ff; }
    .metin.md tr:nth-child(even) td { background: rgba(120,170,255,.06); }
    .metin.md blockquote { margin: .3em 0 .6em; padding: .2em .7em; border-left: 3px solid rgba(73,150,255,.7); color: #c8d6f2; background: rgba(73,150,255,.07); border-radius: 0 8px 8px 0; }
    #bul-cubugu { display: none; align-items: center; gap: .3rem; padding: .4rem .6rem; background: rgba(8,16,34,.92); border-bottom: 1px solid rgba(73,150,255,.3); }
    #bul-cubugu.acik { display: flex; }
    #bul-girdi { flex: 1; min-width: 0; background: #050b1c; color: var(--yazi); border: 1px solid rgba(73,150,255,.4); border-radius: 10px; padding: .45rem .65rem; font-size: .95rem; }
    #bul-sayac { font-size: .8rem; color: var(--soluk); min-width: 2.6rem; text-align: center; }
    #bul-cubugu button { background: none; border: none; color: #cfe0ff; font-size: 1.1rem; padding: .3rem .45rem; cursor: pointer; border-radius: 8px; }
    #bul-cubugu button:disabled { opacity: .35; cursor: default; }
    ::highlight(bul) { background-color: rgba(255, 210, 60, .35); }
    ::highlight(bul-aktif) { background-color: #ffb300; color: #111; }
    .msg.bul-isik .balon { outline: 2px solid #ffb300; }
    #alinti-serit { background: rgba(73,150,255,.16); color: #cfe0ff; }
    #alinti-serit span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    #alinti-dugme { position: fixed; z-index: 30; background: var(--mavi, #1f6fe0); color: #fff; border: none; border-radius: 18px; padding: .45rem .85rem; font-size: .88rem; box-shadow: 0 4px 16px rgba(0,0,0,.4); cursor: pointer; }
    #alinti-dugme[hidden] { display: none; }
    .alinti-kutu { display: block; margin-bottom: .35rem; padding: .2rem .55rem; border-left: 3px solid rgba(255,255,255,.7); background: rgba(255,255,255,.12); border-radius: 0 8px 8px 0; font-size: .88em; opacity: .9; white-space: pre-wrap; max-height: 7.5em; overflow: hidden; }
    .surum-gez { display: inline-flex; align-items: center; gap: .1rem; margin-right: .3rem; font-size: .78rem; color: var(--soluk); }
    .surum-gez button { background: none; border: none; color: #cfe0ff; font-size: 1.05rem; padding: 0 .35rem; cursor: pointer; line-height: 1; }
    .surum-gez button:disabled { opacity: .3; cursor: default; }
    .tablo-sar { margin: .3em 0 .7em; }
    .tablo-sar > .tablo { margin-bottom: .25em; }
    .grafik-dugme, .grafik-tur { background: none; border: 1px solid rgba(73,150,255,.45); color: #9cc4ff; border-radius: 10px; padding: .12rem .55rem; font-size: .78rem; cursor: pointer; }
    .grafik { position: relative; margin-top: .4em; padding: .45em .4em .2em; border: 1px solid rgba(120,170,255,.22); border-radius: 12px; background: rgba(10,18,36,.45); --s1: #338ced; --s2: #e76624; --s3: #00a888; --s4: #d28e05; }
    .grafik svg { display: block; width: 100%; height: auto; touch-action: pan-y; }
    .grafik-ust { display: flex; justify-content: space-between; align-items: center; gap: .5rem; font-size: .78rem; color: #c8d6f2; margin: 0 .2em .2em; }
    .grafik .lejant { display: flex; flex-wrap: wrap; gap: .2rem .7rem; }
    .grafik .lejant span { display: inline-flex; align-items: center; gap: .3rem; }
    .seri-renk { display: inline-block; width: 9px; height: 9px; border-radius: 3px; background: var(--s1); }
    .seri-renk.s2 { background: var(--s2); } .seri-renk.s3 { background: var(--s3); } .seri-renk.s4 { background: var(--s4); }
    .grafik .izgara { stroke: rgba(160,190,240,.14); stroke-width: 1; }
    .grafik .eksen { stroke: rgba(160,190,240,.5); stroke-width: 1; }
    .grafik .eksen-yazi { fill: #9fb2d6; font-size: 9px; }
    .grafik .cubuk.s1, .grafik .nokta.s1 { fill: var(--s1); } .grafik .cubuk.s2, .grafik .nokta.s2 { fill: var(--s2); }
    .grafik .cubuk.s3, .grafik .nokta.s3 { fill: var(--s3); } .grafik .cubuk.s4, .grafik .nokta.s4 { fill: var(--s4); }
    .grafik .nokta { stroke: #0d1830; stroke-width: 2; }
    .grafik .cizgi { fill: none; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; stroke: var(--s1); }
    .grafik .cizgi.s2 { stroke: var(--s2); } .grafik .cizgi.s3 { stroke: var(--s3); } .grafik .cizgi.s4 { stroke: var(--s4); }
    .grafik .vurgu { fill: rgba(120,170,255,.1); }
    .grafik .dokun { fill: transparent; cursor: pointer; }
    .grafik-ipucu { position: absolute; top: 2.2em; transform: translateX(-50%); background: #0f1b33; border: 1px solid rgba(120,170,255,.4); color: #e6eeff; border-radius: 8px; padding: .3em .55em; font-size: .75rem; pointer-events: none; white-space: nowrap; box-shadow: 0 4px 14px rgba(0,0,0,.35); }
    .grafik-ipucu div { display: flex; align-items: center; gap: .3rem; }
    .baglanti-notu { margin-top: .45rem; display: flex; flex-wrap: wrap; gap: .3rem; font-size: .78rem; }
    .baglanti-notu a, .baglanti-notu span { border: 1px solid rgba(73,150,255,.45); border-radius: 10px; padding: .08rem .5rem; color: #9cc4ff; text-decoration: none; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .baglanti-notu button { background: none; border: 1px solid rgba(140,110,255,.5); border-radius: 10px; padding: .08rem .5rem; color: #d3c8ff; font-size: .78rem; cursor: pointer; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .gecmis-etiket { color: var(--soluk); align-self: center; }
    html.acik .baglanti-notu button { color: #5a3fd0; border-color: rgba(90,63,208,.4); }
    .baglanti-notu .hata { border-color: rgba(255,170,90,.5); color: #ffc58f; }
    .metin.md hr { border: none; border-top: 1px solid rgba(120,170,255,.25); margin: .7em 0; }
    .metin.md code { background: rgba(120,170,255,.14); border-radius: 6px; padding: .05em .35em; font-size: .92em; }
    .kod { margin: .4em 0 .7em; border: 1px solid rgba(120,170,255,.3); border-radius: 12px; overflow: hidden; background: #050b1c; }
    .kod-ust { display: flex; justify-content: space-between; align-items: center; padding: .3em .6em; background: rgba(73,150,255,.14); font-size: .78rem; color: var(--soluk); }
    .kod-ust button { background: none; border: none; color: var(--mavi-acik); cursor: pointer; font-size: .78rem; }
    .kod-dugmeler { display: inline-flex; gap: .8rem; }
    .onizleme { border-top: 1px solid rgba(120,170,255,.3); }
    .onizleme-ust { display: flex; justify-content: space-between; align-items: center; padding: .25em .6em; font-size: .72rem; color: var(--soluk); background: rgba(60,200,150,.1); }
    .onizleme-ust button { background: none; border: none; color: var(--mavi-acik); cursor: pointer; font-size: .75rem; }
    .onizleme iframe { display: block; width: 100%; height: 120px; border: none; background: #fff; }
    .kod pre { margin: 0; padding: .65em .75em; overflow-x: auto; white-space: pre; }
    .kod code { background: none !important; padding: 0 !important; font-size: .86rem; font-family: ui-monospace, Menlo, Consolas, monospace; }
    .yuvarlak .dur-ikon { display: none; }
    .yuvarlak.dur { background: radial-gradient(circle at 35% 30%, #ff7b88, #d6334a 70%); box-shadow: 0 0 16px rgba(255, 90, 110, 0.7); }
    .yuvarlak.dur .dur-ikon { display: block; }
    .yuvarlak.dur .mikrofon-ikon, .yuvarlak.dur .gonder-ikon { display: none; }
    #sohbet-paneli, #kayit-paneli, #kontrol-paneli {
      position: fixed; inset: 0; z-index: 11; background: rgba(3, 8, 22, 0.82);
      display: none; align-items: stretch; justify-content: flex-start;
    }
    #sohbet-paneli.open, #kayit-paneli.open, #kontrol-paneli.open { display: flex; }
    #sohbet-paneli .kart, #kayit-paneli .kart, #kontrol-paneli .kart {
      background: #0a1631; border-right: 1px solid rgba(73,150,255,.45); width: min(86vw, 360px);
      padding: 1rem; display: flex; flex-direction: column; gap: .6rem;
      padding-top: calc(1rem + env(safe-area-inset-top));
    }
    #sohbet-paneli h2, #kayit-paneli h2, #kontrol-paneli h2 { margin: 0; font-size: 1.15rem; }
    #sohbet-listesi { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: .3rem; color: var(--soluk); }
    .sohbet-satiri { display: flex; align-items: center; gap: .3rem; border-radius: 12px; }
    .sohbet-satiri.secili { background: rgba(73,150,255,.16); }
    .sohbet-ac { flex: 1; min-width: 0; text-align: left; background: none; border: none; color: var(--yazi); padding: .55rem .6rem; cursor: pointer; display: flex; flex-direction: column; }
    .sohbet-baslik { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .sohbet-tarih { font-size: .75rem; color: var(--soluk); }
    .sohbet-sil { background: none; border: none; cursor: pointer; font-size: 1rem; opacity: .7; padding: .4rem; }
    #sohbet-paneli .birincil, #kayit-paneli .birincil, #kontrol-paneli .birincil { background: var(--mavi); color: white; border: none; border-radius: 12px; padding: .75rem; font-size: 1rem; cursor: pointer; }
    #sohbet-paneli .ikincil, #kayit-paneli .ikincil, #kontrol-paneli .ikincil { background: none; border: none; color: var(--soluk); padding: .6rem; cursor: pointer; }
    #kontrol-liste { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: .5rem; }
    .kontrol-satiri { border: 1px solid rgba(73,150,255,.25); border-radius: 12px; padding: .55rem .7rem; }
    .kontrol-satiri[data-durum="hata"] { border-color: rgba(255,90,110,.55); }
    .kontrol-satiri[data-durum="uyari"] { border-color: rgba(255,190,80,.55); }
    .kontrol-ust { display: flex; gap: .45rem; align-items: center; }
    .kontrol-sure { margin-left: auto; font-size: .75rem; color: var(--soluk); }
    .kontrol-ayrinti { font-size: .85rem; color: var(--soluk); margin-top: .25rem; overflow-wrap: anywhere; }
    .kontrol-duzelt { margin-top: .4rem; background: var(--mavi); color: white; border: none; border-radius: 10px; padding: .35rem .8rem; cursor: pointer; }
    #kontrol-ozet { font-weight: 600; min-height: 1.2em; }
    #kontrol-surum { font-size: .78rem; color: var(--soluk); }
    #menu .imza { padding: .55rem .9rem .35rem; margin-top: .25rem; border-top: 1px solid rgba(127,160,220,.18); font-size: .72rem; line-height: 1.35; color: var(--soluk); text-align: center; }
    #menu .imza b { color: inherit; font-weight: 600; letter-spacing: .02em; }
    .kontrol-dugmeler { display: flex; gap: .5rem; }
    .kontrol-dugmeler button { flex: 1; }
    .bildir {
      background: none; border: none; color: var(--soluk); cursor: pointer;
      font-size: 0.8rem; padding: 0 0.35rem 0 0; margin-right: auto; opacity: 0.75;
    }
    .bildir:hover, .bildir:focus { opacity: 1; color: #ff9aa5; }
    .bildir.gonderildi { color: #ff9aa5; opacity: 1; cursor: default; }
    .bildir:has(+ .kopyala) { margin-right: 0; }
    .bildir.kopyala { margin-right: auto; }
    .bildir.kopyala:has(+ .ses), .bildir:has(+ .ses), .bildir.kopyala:has(+ .kaydet), .bildir.kaydet:has(+ .ses) { margin-right: 0; }
    .bildir.ses { margin-right: auto; }
    .bildir.ses:hover, .bildir.kaydet:hover { color: var(--mavi-acik); }
    .rehber { margin-top: .55rem; padding: .6rem .7rem; border: 1px solid rgba(120,170,255,.35); border-radius: 12px; background: rgba(73,150,255,.08); font-size: .9rem; }
    .rehber ol { margin: .35rem 0 .5rem; padding-left: 1.2rem; }
    .rehber li { margin: .2rem 0; }
    .rehber-dugmeler { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; }
    .rehber-dugmeler small { color: var(--soluk); }
    .rehber-dugme { background: var(--mavi); color: white; border: none; border-radius: 10px; padding: .45rem .7rem; font-size: .85rem; cursor: pointer; text-decoration: none; display: inline-block; }
    .rehber-dugme.anahtar-gir { background: #1f6f4a; }
    .vazgec { background: none; border: 1px solid rgba(120,170,255,.4); color: var(--mavi-acik); border-radius: 10px; padding: .15rem .6rem; margin-left: .3rem; cursor: pointer; font-size: .8rem; }
    .uretilen { display: block; width: min(72vw, 320px); border-radius: 12px; margin-bottom: .4rem; }
    #ayar-paneli { position: fixed; inset: 0; z-index: 11; background: rgba(3, 8, 22, 0.82); display: none; align-items: center; justify-content: center; }
    #ayar-paneli.open { display: flex; }
    #ayar-paneli .kart { background: #0a1631; border: 1px solid rgba(73,150,255,.45); border-radius: 18px; width: min(92vw, 420px); max-height: 88vh; overflow-y: auto; padding: 1.1rem; display: flex; flex-direction: column; gap: .45rem; }
    #ayar-paneli h2 { margin: 0 0 .2rem; font-size: 1.15rem; }
    #ayar-paneli h3 { margin: .6rem 0 .1rem; font-size: .95rem; color: #cfe0ff; }
    .model-satiri { display: flex; gap: .6rem; align-items: flex-start; padding: .45rem .5rem; border-radius: 10px; cursor: pointer; }
    .model-satiri:hover { background: rgba(73,150,255,.1); }
    .model-satiri input { margin-top: .25rem; accent-color: var(--mavi); }
    .model-satiri span { display: flex; flex-direction: column; }
    .model-satiri small { color: var(--soluk); font-size: .78rem; }
    #ayar-paneli select { background: #050b1c; color: var(--yazi); border: 1px solid rgba(73,150,255,.4); border-radius: 10px; padding: .55rem; font-size: .95rem; }
    .ayar-not { color: var(--soluk); font-size: .82rem; margin: .2rem 0; }
    #ayar-paneli .ikincil { background: none; border: none; color: var(--soluk); padding: .6rem; cursor: pointer; }
    .bildir.kopyala:hover, .bildir.kopyala:focus { color: var(--mavi-acik); }
    .alt-bilgi .bildir { margin-right: 0; }
    .alt-bilgi .bildir:not(:has(~ .bildir)) { margin-right: auto; }
    .bildir.duzenle:hover, .bildir.yeniden:hover, .bildir.paylas:hover { color: var(--mavi-acik); }
    .oneriler { display: flex; flex-wrap: wrap; gap: .4rem; margin: -.2rem 0 .6rem 2.9rem; }
    .oneriler.baslangic { margin-left: 0; justify-content: center; }
    .oneri { background: rgba(17, 30, 58, .85); border: 1px solid rgba(73, 150, 255, .45); color: #dbe7ff; border-radius: 16px; padding: .35rem .75rem; font-size: .85rem; cursor: pointer; text-align: left; }
    .oneri:hover { background: rgba(73, 150, 255, .25); }
    .sohbet-satiri.sabit .sohbet-baslik::before { content: '📌 '; }
    .hafiza-notu { margin-top: .45rem; font-size: .8rem; color: #b9f0cf; display: flex; flex-wrap: wrap; gap: .25rem .5rem; align-items: center; }
    .hafiza-notu button { background: none; border: 1px solid rgba(185,240,207,.4); color: #b9f0cf; border-radius: 8px; padding: .05rem .45rem; font-size: .75rem; cursor: pointer; }
    #duzenleme { display: none; align-items: center; justify-content: space-between; gap: .5rem; margin: 0 .7rem .35rem; padding: .35rem .7rem; border-radius: 10px; background: rgba(73,150,255,.16); color: #cfe0ff; font-size: .85rem; }
    #duzenleme.acik { display: flex; }
    .mod-serit { display: none; align-items: center; justify-content: space-between; gap: .5rem; margin: 0 .7rem .35rem; padding: .35rem .7rem; border-radius: 10px; background: rgba(140,110,255,.18); color: #ddd3ff; font-size: .82rem; }
    .mod-serit.acik { display: flex; }
    .test-karti { margin: .6rem 0 .2rem; padding: .75rem; border-radius: 14px; background: rgba(47,140,255,.10); border: 1px solid rgba(110,170,255,.35); display: flex; flex-direction: column; gap: .5rem; }
    .test-ust { font-size: .8rem; color: var(--soluk); }
    .test-cubuk { height: 5px; border-radius: 3px; background: rgba(255,255,255,.12); overflow: hidden; }
    .test-cubuk span { display: block; height: 100%; background: var(--mavi); transition: width .3s; }
    .test-soru { font-weight: 600; line-height: 1.4; }
    .test-secenekler { display: flex; flex-direction: column; gap: .4rem; }
    .test-secenek { text-align: left; padding: .6rem .75rem; border-radius: 10px; border: 1px solid rgba(140,170,230,.4); background: rgba(255,255,255,.04); color: inherit; font: inherit; cursor: pointer; }
    .test-secenek:disabled { cursor: default; opacity: .75; }
    .test-secenek.dogru { background: rgba(40,180,90,.25); border-color: #36c06a; opacity: 1; }
    .test-secenek.yanlis { background: rgba(220,60,60,.25); border-color: #e05050; opacity: 1; }
    .test-aciklama { font-size: .88rem; line-height: 1.45; }
    .test-puan { font-size: 1.25rem; font-weight: 700; }
    .test-dugmeler { display: flex; flex-wrap: wrap; gap: .4rem; }
    .test-ileri, .test-ikincil { align-self: flex-start; padding: .5rem .9rem; border-radius: 18px; border: none; background: var(--mavi); color: #fff; font: inherit; font-size: .88rem; cursor: pointer; }
    .test-ikincil { background: rgba(255,255,255,.08); color: inherit; border: 1px solid rgba(140,170,230,.4); }
    #tuval { position: fixed; inset: 0; z-index: 45; display: none; flex-direction: column; gap: .5rem; padding: .5rem .6rem .7rem; background: #06122e; color: #e8f0ff; }
    #tuval.acik { display: flex; }
    .tuval-ust { display: flex; align-items: center; gap: .5rem; }
    .tuval-ust strong { flex: 1; font-size: 1rem; }
    .tuval-ust button { background: none; border: none; color: inherit; font-size: 1.15rem; padding: .35rem .5rem; cursor: pointer; }
    .tuval-ust button:disabled { opacity: .35; }
    .tuval-ust .tuval-kaydet { background: var(--mavi); color: #fff; border-radius: 16px; font-size: .9rem; padding: .45rem .85rem; }
    #tuval-metin { flex: 1; width: 100%; box-sizing: border-box; resize: none; border-radius: 12px; border: 1px solid rgba(110,150,220,.35); background: rgba(255,255,255,.05); color: inherit; padding: .8rem; font: inherit; font-size: .95rem; line-height: 1.55; }
    #tuval-bilgi { font-size: .8rem; color: var(--soluk); min-height: 1.1em; }
    #tuval-bilgi.hata { color: #ff8a8a; }
    #tuval-hizli { display: flex; gap: .4rem; overflow-x: auto; padding-bottom: .1rem; }
    .tuval-cip { white-space: nowrap; padding: .4rem .7rem; border-radius: 16px; border: 1px solid rgba(140,170,230,.45); background: rgba(255,255,255,.05); color: inherit; font: inherit; font-size: .82rem; cursor: pointer; }
    .tuval-istek { display: flex; gap: .4rem; }
    .tuval-istek input { flex: 1; min-width: 0; padding: .65rem .8rem; border-radius: 20px; border: 1px solid rgba(110,150,220,.45); background: rgba(255,255,255,.06); color: inherit; font: inherit; }
    .tuval-istek button { border: none; border-radius: 20px; padding: 0 .95rem; background: var(--mavi); color: #fff; font: inherit; font-size: .88rem; cursor: pointer; }
    .tuval-istek button:disabled { opacity: .5; }
    html.acik #tuval { background: #f4f7fc; color: #13203a; }
    html.acik .test-karti { background: rgba(47,140,255,.08); }
    .gorev-satiri small.gorev-son { opacity: .8; font-style: italic; }
    .gecici-serit { background: rgba(120,130,150,.22); color: #dfe6f2; }
    body.gecici #log { box-shadow: inset 0 0 0 2px rgba(150,160,180,.25); }
    #gorsel-serit { background: rgba(60,200,150,.16); color: #c4f5df; }
    .mod-serit button { background: none; border: none; color: var(--soluk); font-size: 1rem; cursor: pointer; }
    #duzenleme button { background: none; border: none; color: var(--soluk); font-size: 1rem; cursor: pointer; }
    #sohbet-ara { background: #050b1c; color: var(--yazi); border: 1px solid rgba(73,150,255,.4); border-radius: 10px; padding: .55rem .7rem; font-size: .95rem; }
    .sohbet-eslesme { font-size: .75rem; color: #b9cdf2; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .sohbet-islem { background: none; border: none; cursor: pointer; font-size: .95rem; opacity: .7; padding: .35rem .25rem; }
    .hafiza-satiri { display: flex; align-items: flex-start; gap: .4rem; padding: .35rem .45rem; border-radius: 10px; background: rgba(73,150,255,.07); font-size: .88rem; }
    .hafiza-satiri span { flex: 1; }
    .hafiza-satiri small { color: var(--soluk); font-size: .7rem; display: block; }
    .hafiza-satiri button { background: none; border: none; color: var(--soluk); cursor: pointer; font-size: .9rem; }
    .hafiza-ekle { display: flex; gap: .4rem; }
    .hafiza-durum { color: #ff9aa5; }
    .hafiza-durum:empty { display: none; }
    .hafiza-ekle input { flex: 1; min-width: 0; background: #050b1c; color: var(--yazi); border: 1px solid rgba(73,150,255,.4); border-radius: 10px; padding: .5rem; font-size: .9rem; }
    .hafiza-ekle button, .hafiza-sil-hepsi { background: var(--mavi); color: white; border: none; border-radius: 10px; padding: .45rem .7rem; cursor: pointer; }
    .hafiza-sil-hepsi { background: none; border: 1px solid rgba(255,120,135,.5); color: #ff9aa5; align-self: flex-start; font-size: .82rem; }
    #sesli-mod { position: fixed; inset: 0; z-index: 12; background: rgba(3, 8, 22, 0.94); display: none; flex-direction: column; align-items: center; justify-content: center; gap: 1.4rem; padding: 1.5rem; text-align: center; }
    #sesli-mod.open { display: flex; }
    #sesli-halka { width: 140px; height: 140px; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #7cc4ff, #2a6fdc 70%); box-shadow: 0 0 40px rgba(73,150,255,.6); transition: transform .3s; }
    #sesli-mod.dinliyor #sesli-halka { animation: nabiz 1.2s ease-in-out infinite; }
    #sesli-mod.konusuyor #sesli-halka { animation: nabiz .6s ease-in-out infinite; background: radial-gradient(circle at 35% 30%, #9cf0c4, #1f9e66 70%); }
    #sesli-mod.dusunuyor #sesli-halka { animation: nabiz 2s ease-in-out infinite; opacity: .7; }
    @keyframes nabiz { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.12); } }
    #sesli-durum { font-size: 1.15rem; color: #cfe0ff; min-height: 1.5em; }
    #sesli-son { color: var(--soluk); font-size: .9rem; max-width: 30rem; max-height: 30vh; overflow-y: auto; }
    #sesli-mod .sesli-dugmeler { display: flex; gap: .8rem; }
    #sesli-mod button { border: none; border-radius: 999px; padding: .75rem 1.3rem; font-size: 1rem; cursor: pointer; }
    #sesli-bitir { background: #d6334a; color: white; }
    #sesli-atla { background: rgba(73,150,255,.25); color: #cfe0ff; }
    #talimat { background: #050b1c; color: var(--yazi); border: 1px solid rgba(73,150,255,.4); border-radius: 10px; padding: .55rem; font: inherit; font-size: .9rem; resize: vertical; }
    .hatirlatici-liste { display: flex; flex-direction: column; gap: .3rem; color: var(--soluk); font-size: .85rem; }
    #hafiza-liste { display: flex; flex-direction: column; gap: .3rem; color: var(--soluk); font-size: .85rem; }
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
    /* ☀️ Açık tema */
    html.acik { --gece: #eef3fb; --lacivert: #ffffff; --kart: rgba(255, 255, 255, 0.95); --mavi: #1f6fe0; --mavi-acik: #1a5fc4; --yazi: #14213d; --soluk: #5a6a88; }
    html.acik .sahne { background-image: radial-gradient(ellipse at 50% 100%, rgba(80, 140, 255, 0.14), transparent 60%), linear-gradient(to bottom, rgba(238,243,251,0.15) 0%, rgba(238,243,251,0.2) 30%, rgba(238,243,251,0.88) 48%, var(--gece) 56%), url('/static/boru-arka-plan.jpg'); }
    html.acik header { background: rgba(255, 255, 255, 0.94); border-bottom-color: rgba(31, 111, 224, 0.25); }
    html.acik .alt-baslik, html.acik #durum { color: #4a5a78; }
    html.acik #menu, html.acik #emojiler, html.acik #ekle-menu, html.acik #sohbet-paneli .kart, html.acik #kayit-paneli .kart, html.acik #kontrol-paneli .kart, html.acik #ayar-paneli .kart, html.acik #bildir-pencere .kart, html.acik #pair form { background: #ffffff; border-color: rgba(31, 111, 224, 0.3); box-shadow: 0 12px 30px rgba(20, 40, 90, 0.18); color: var(--yazi); }
    html.acik .balon { border-color: rgba(31, 111, 224, 0.18); box-shadow: 0 3px 12px rgba(20, 40, 90, 0.1); }
    html.acik .user .balon { background: #dcebff; border-color: rgba(31, 111, 224, 0.55); box-shadow: 0 2px 10px rgba(31, 111, 224, 0.18); }
    html.acik .alt { background: linear-gradient(to bottom, rgba(238, 243, 251, 0), rgba(238, 243, 251, 0.95) 35%); }
    html.acik .kutu { background: #ffffff; box-shadow: 0 2px 12px rgba(31, 111, 224, 0.18); }
    html.acik #q::placeholder { color: #7d8db0; }
    html.acik .metin.md h3, html.acik .metin.md h4, html.acik #ayar-paneli h3 { color: #1d3767; }
    html.acik .metin.md th { color: #14213d; background: rgba(31, 111, 224, 0.12); }
    html.acik .metin.md blockquote { color: #34476d; }
    html.acik .kod { background: #f3f6fb; }
    html.acik .oneri { background: #ffffff; color: #1d3767; border-color: rgba(31, 111, 224, 0.4); }
    html.acik #ayar-paneli select, html.acik #sohbet-ara, html.acik #talimat, html.acik .hafiza-ekle input { background: #f5f8fd; color: var(--yazi); }
    html.acik #sohbet-paneli, html.acik #kayit-paneli, html.acik #kontrol-paneli, html.acik #ayar-paneli, html.acik #bildir-pencere { background: rgba(30, 45, 80, 0.45); }
    html.acik #duzenleme { color: #1d3767; }
    html.acik .mod-serit { color: #3b2a8c; }
    html.acik #gorsel-serit { color: #0d6b48; }
    html.acik .hafiza-notu, html.acik .hafiza-notu button { color: #137a4c; border-color: rgba(19, 122, 76, 0.4); }
    html.acik .grafik { background: #ffffff; border-color: rgba(31,111,224,.2); --s1: #257de0; --s2: #f47230; --s3: #00b894; --s4: #f2a600; }
    html.acik .grafik-ust { color: #34476d; }
    html.acik .grafik .eksen-yazi { fill: #4a5a78; }
    html.acik .grafik .izgara { stroke: rgba(30,50,90,.1); } html.acik .grafik .eksen { stroke: rgba(30,50,90,.4); }
    html.acik .grafik .nokta { stroke: #ffffff; }
    html.acik .grafik-ipucu { background: #ffffff; color: #14213d; border-color: rgba(31,111,224,.35); }
    html.acik .grafik-dugme, html.acik .grafik-tur, html.acik .baglanti-notu a { color: #1f5fbf; border-color: rgba(31,111,224,.4); }
    html.acik .baglanti-notu .hata { color: #a4520f; border-color: rgba(164,82,15,.4); }
    html.acik #bul-cubugu { background: rgba(248,250,254,.96); border-color: rgba(31,111,224,.25); }
    html.acik #bul-girdi { background: #f5f8fd; }
    html.acik #bul-cubugu button, html.acik .surum-gez button { color: #1d3767; }
    html.acik #alinti-serit { color: #1d3767; }
    html.acik .sohbet-eslesme { color: #4a5a78; }
    html.acik #sesli-mod { background: rgba(238, 243, 251, 0.97); }
    html.acik #sesli-durum { color: #1d3767; }
    .bildir.yildiz.acik { opacity: 1; }
    #proje-seridi { display: flex; flex-wrap: wrap; gap: .35rem; }
    .proje-cip { background: rgba(73,150,255,.1); border: 1px solid rgba(73,150,255,.4); color: var(--yazi); border-radius: 14px; padding: .3rem .65rem; font-size: .82rem; cursor: pointer; }
    .proje-cip.secili { background: var(--mavi); color: #fff; border-color: var(--mavi); }
    .proje-cip.islem { background: none; border-style: dashed; color: var(--soluk); }
    #proje-etiket { margin-left: .3rem; color: var(--mavi-acik); font-weight: 600; }
    #proje-pencere { position: fixed; inset: 0; z-index: 13; background: rgba(3, 8, 22, 0.82); display: none; align-items: center; justify-content: center; }
    #proje-pencere.open { display: flex; }
    #proje-pencere .kart { background: #0a1631; border: 1px solid rgba(73,150,255,.45); border-radius: 18px; width: min(92vw, 420px); padding: 1.1rem; display: flex; flex-direction: column; gap: .55rem; }
    #proje-pencere h2 { margin: 0; font-size: 1.1rem; }
    #proje-pencere[data-mod="tasi"] .proje-duzenle, #proje-pencere[data-mod="duzenle"] #proje-secenekler { display: none; }
    .proje-duzenle { display: flex; flex-direction: column; gap: .5rem; }
    #proje-secenekler { display: flex; flex-direction: column; gap: .35rem; }
    #proje-secenekler .proje-cip { text-align: left; padding: .55rem .75rem; font-size: .95rem; }
    #proje-ad, #proje-talimat { background: #050b1c; color: var(--yazi); border: 1px solid rgba(73,150,255,.4); border-radius: 10px; padding: .55rem; font: inherit; font-size: .92rem; }
    #proje-pencere .ikincil { background: none; border: none; color: var(--soluk); padding: .5rem; cursor: pointer; }
    html.acik #proje-pencere .kart { background: #fff; }
    html.acik #proje-ad, html.acik #proje-talimat { background: #f5f8fd; }
    #asistan-etiket { margin-left: .3rem; color: #b9a8ff; font-weight: 600; }
    .asistan-seridi { display: flex; gap: .4rem; overflow-x: auto; padding: .1rem .1rem .45rem; margin: -.2rem 0 .3rem; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
    .asistan-seridi::-webkit-scrollbar { display: none; }
    .asistan-cip { flex: 0 0 auto; background: rgba(17,30,58,.85); border: 1px solid rgba(140,110,255,.45); color: #e3dcff; border-radius: 16px; padding: .35rem .75rem; font-size: .85rem; cursor: pointer; white-space: nowrap; }
    .asistan-cip.secili { background: #6a4ce2; border-color: #6a4ce2; color: #fff; }
    .asistan-cip.islem { background: none; border-style: dashed; color: var(--soluk); }
    #asistan-pencere { position: fixed; inset: 0; z-index: 13; background: rgba(3, 8, 22, 0.82); display: none; align-items: center; justify-content: center; }
    #asistan-pencere.open { display: flex; }
    #asistan-pencere .kart { background: #0a1631; border: 1px solid rgba(140,110,255,.45); border-radius: 18px; width: min(92vw, 440px); padding: 1.1rem; display: flex; flex-direction: column; gap: .55rem; max-height: 92vh; overflow-y: auto; }
    #asistan-pencere h2 { margin: 0; font-size: 1.1rem; }
    .asistan-satir { display: flex; gap: .5rem; }
    #asistan-emoji { width: 3.4rem; text-align: center; font-size: 1.2rem; }
    #asistan-ad { flex: 1; min-width: 0; }
    #asistan-emoji, #asistan-ad, #asistan-talimat, #asistan-oneriler { background: #050b1c; color: var(--yazi); border: 1px solid rgba(140,110,255,.4); border-radius: 10px; padding: .55rem; font: inherit; font-size: .92rem; }
    #asistan-pencere .ikincil { background: none; border: none; color: var(--soluk); padding: .5rem; cursor: pointer; }
    html.acik #asistan-pencere .kart { background: #fff; }
    html.acik #asistan-emoji, html.acik #asistan-ad, html.acik #asistan-talimat, html.acik #asistan-oneriler { background: #f5f8fd; }
    html.acik .asistan-cip { background: #fff; color: #3b2a8c; }
    html.acik .asistan-cip.secili { background: #6a4ce2; color: #fff; }
    html.acik #asistan-etiket { color: #5a3fd0; }
    .tarih-ayrac { align-self: center; font-size: .75rem; color: var(--soluk); background: rgba(73,150,255,.1); border-radius: 10px; padding: .15rem .6rem; margin: .2rem 0; }
    .kayit { border: 1px solid rgba(120,170,255,.3); border-radius: 12px; padding: .55rem .65rem; display: flex; flex-direction: column; gap: .3rem; background: rgba(73,150,255,.05); }
    .kayit-ust { font-size: .75rem; color: var(--soluk); }
    .kayit-soru { font-size: .85rem; color: var(--soluk); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .kayit-metin { font-size: .92rem; max-height: 9.5em; overflow: hidden; cursor: pointer; position: relative; }
    .kayit-metin.tam { max-height: none; }
    .kayit-dugmeler { display: flex; gap: .3rem; justify-content: flex-end; }
    #kayit-listesi { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: .5rem; color: var(--soluk); }
  </style>
</head>
<body>
  <div class="uygulama">
    <div class="sahne"></div>
    <header>
      <div class="avatar" role="img" aria-label="BÖRÜ"></div>
      <div class="kimlik">
        <div class="ad">BÖRÜ
          {% if not play %}<svg viewBox="0 0 24 24" aria-label="BÖRÜ"><path fill="#2f8cff" d="M12 1l2.6 2.1 3.3-.4 1 3.2 3 1.5-.9 3.2 1.6 2.9-2.6 2.1.2 3.4-3.3.7-1.4 3-3.1-1.2L9.3 23l-1.6-3-3.3-.6.1-3.4L2 13.9l1.5-3-1-3.2 3-1.6.9-3.2 3.3.3z"/><path fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M7.5 12.3l3 3 6-6.3"/></svg>{% endif %}
        </div>
        <div class="alt-baslik">Yapay Zekâ Asistanın <span id="proje-etiket" style="display:none"></span><span id="asistan-etiket" style="display:none"></span></div>
        <div id="durum">Çevrimiçi</div>
      </div>
      <button class="ikon-dugme" id="yeni-sohbet" title="Yeni sohbet" aria-label="Yeni sohbet">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>
      </button>
      <button class="ikon-dugme" id="menu-dugme" title="Menü" aria-label="Menü">
        <svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="2.2"/><circle cx="12" cy="12" r="2.2"/><circle cx="12" cy="19" r="2.2"/></svg>
      </button>
    </header>
    <div id="menu" role="menu">
      {% if not token_modu and not play %}<a id="yonetim-link" href="/cihazlar">🔐 Cihazlar ve eşleştirme</a>{% endif %}
      <button id="sohbetler-ac">💬 Sohbetler</button>
      <button id="gecici-ac">🕶️ Geçici sohbet</button>
      <button id="kaydedilenler-ac">⭐ Kaydedilenler</button>
      <button id="bul-ac">🔍 Sohbette bul</button>
      <button id="asistanlar-ac">🤖 Asistanlar</button>
      <button id="yazdir-ac">🖨️ Sohbeti PDF yap</button>
      <button id="ayarlar-ac">⚙️ Yapay zekâ ayarları</button>
      <button data-komut="neden">🧭 Son cevap neden?</button>
      <button data-komut="karar özeti">📊 Öğrendiklerim</button>
      <button data-komut="hafıza özeti">🧠 Hafıza özeti</button>
      <button data-komut="yardım">❓ Komutlar</button>
      <button id="kontrol-ac">🩺 Sistem kontrolü</button>
      <button id="android-ayarlar" style="display:none">⚙️ Uygulama ayarları</button>
      <a href="/gizlilik">🔒 Gizlilik politikası</a>
      {% if token_modu %}<button id="cikis">🚪 Bu cihazın eşleşmesini unut</button>{% endif %}
      <div class="imza">BÖRÜ AI · Geliştirici: <b>Yunex Teknoloji</b><br><i>Geleceği geliştiriyoruz</i></div>
    </div>

    <div id="tuval" role="dialog" aria-label="Düzenleme alanı">
      <div class="tuval-ust">
        <button type="button" id="tuval-kapat" title="Kapat" aria-label="Kapat">✕</button>
        <strong>📝 Düzenleme alanı</strong>
        <button type="button" id="tuval-geri" title="Geri al" aria-label="Geri al" disabled>↶</button>
        <button type="button" id="tuval-kaydet" class="tuval-kaydet">💾 Kaydet</button>
      </div>
      <textarea id="tuval-metin" spellcheck="true" aria-label="Düzenlenen metin"></textarea>
      <div id="tuval-bilgi" aria-live="polite"></div>
      <div id="tuval-hizli"></div>
      <div class="tuval-istek"><input id="tuval-istek" placeholder="Ne yapayım? ör. ikinci paragrafı kısalt" autocomplete="off" enterkeyhint="send" aria-label="Düzenleme isteği"><button type="button" id="tuval-uygula">✨ Uygula</button></div>
    </div>

    <div id="bul-cubugu" role="search">
      <input id="bul-girdi" type="search" placeholder="Sohbette bul…" aria-label="Sohbette bul" autocomplete="off" enterkeyhint="search">
      <span id="bul-sayac" aria-live="polite"></span>
      <button type="button" id="bul-onceki" title="Önceki (daha eski)" aria-label="Önceki eşleşme">↑</button>
      <button type="button" id="bul-sonraki" title="Sonraki (daha yeni)" aria-label="Sonraki eşleşme">↓</button>
      <button type="button" id="bul-kapat" title="Kapat" aria-label="Aramayı kapat">✕</button>
    </div>
    <div id="log" aria-live="polite"></div>

    <div id="mod-seritleri">
      <div id="gecici-serit" class="mod-serit gecici-serit"><span>🕶️ Geçici sohbet: kaydedilmez, hafızaya alınmaz</span><button type="button" id="gecici-kapat" title="Geçici sohbetten çık" aria-label="Geçici sohbetten çık">✕</button></div>
      <div id="derin-serit" class="mod-serit"><span>🧠 Derin düşünme açık: zor sorularda daha uzun ve dikkatli düşünür</span><button type="button" id="derin-kapat" title="Kapat" aria-label="Derin düşünmeyi kapat">✕</button></div>
      <div id="alinti-serit" class="mod-serit"><span></span><button type="button" id="alinti-kapat" title="Alıntıyı kaldır" aria-label="Alıntıyı kaldır">✕</button></div>
      <div id="gorsel-serit" class="mod-serit"><span>📷 Fotoğraf hakkında soruyorsun</span><button type="button" id="gorsel-kapat" title="Kapat" aria-label="Fotoğraf sorularını bitir">✕</button></div>
    </div>
    <div id="duzenleme"><span>✏️ Mesajı düzenliyorsun</span><button id="duzenleme-iptal" type="button" title="Düzenlemeyi bırak" aria-label="Düzenlemeyi bırak">✕</button></div>
    <div class="alt">
      <div id="emojiler"></div>
      <div id="ekle-menu" role="menu">
        <button id="kamera-ekle">📸 Fotoğraf çek</button>
        <button id="foto-ekle">🖼️ Fotoğraf ekle</button>
        <button id="video-ekle">🎬 Video ekle</button>
        <button id="video-duzenle">✂️ Video düzenle (BÖRÜ Video)</button>
        <button id="belge-ekle">📄 Belge ya da 📦 proje (PDF, Word, zip)</button>
        <button id="resim-ciz">🎨 Resim çiz</button>
        <button id="sesli-sohbet">🎙️ Sesli sohbet</button>
        <button id="derin-dugme">🧠 Derin düşün</button>
        <button id="arastirma-dugme">🔬 Derin araştırma</button>
        <button id="test-dugme">🎓 Test hazırla</button>
      </div>
      <input type="file" id="belge-dosya" multiple accept=".zip,application/zip,.pdf,.docx,.xlsx,.txt,.md,.csv,.tsv,application/pdf,text/plain,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" hidden>
      <input type="file" id="foto-dosya" accept="image/*" multiple hidden>
      <input type="file" id="kamera-dosya" accept="image/*" capture="environment" hidden>
      <input type="file" id="video-dosya" accept="video/*" hidden>
      <div class="kutu">
        <button class="ikon-dugme" id="emoji-dugme" title="Emoji" aria-label="Emoji">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9.2"/><path d="M8 14.2c1 1.5 2.4 2.3 4 2.3s3-.8 4-2.3"/><circle cx="9" cy="9.8" r=".9" fill="currentColor"/><circle cx="15" cy="9.8" r=".9" fill="currentColor"/></svg>
        </button>
        <input id="q" placeholder="Mesaj yaz..." autocomplete="off" enterkeyhint="send">
        <button class="ikon-dugme" id="ekle-dugme" title="Ekle: fotoğraf, video, belge, resim çiz" aria-label="Ekle">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5l-8.6 8.6a5.5 5.5 0 0 1-7.8-7.8l8.9-8.9a3.7 3.7 0 0 1 5.2 5.2l-8.9 8.9a1.8 1.8 0 0 1-2.6-2.6l8.2-8.2"/></svg>
        </button>
      </div>
      <button class="yuvarlak" id="send" title="Sesli konuş" aria-label="Sesli konuş">
        <svg class="mikrofon-ikon" viewBox="0 0 24 24" fill="currentColor"><path d="M12 14.5a3.5 3.5 0 0 0 3.5-3.5V5a3.5 3.5 0 0 0-7 0v6a3.5 3.5 0 0 0 3.5 3.5z"/><path d="M18.5 11a1 1 0 1 0-2 0 4.5 4.5 0 0 1-9 0 1 1 0 1 0-2 0 6.5 6.5 0 0 0 5.5 6.4V20H8.5a1 1 0 1 0 0 2h7a1 1 0 1 0 0-2H13v-2.6a6.5 6.5 0 0 0 5.5-6.4z"/></svg>
        <svg class="dur-ikon" viewBox="0 0 24 24" fill="currentColor"><rect x="6.5" y="6.5" width="11" height="11" rx="2"/></svg>
        <svg class="gonder-ikon" viewBox="0 0 24 24" fill="currentColor"><path d="M3.4 20.4l17.5-7.5a1 1 0 0 0 0-1.8L3.4 3.6a.9.9 0 0 0-1.3 1L4 11l9 1-9 1-1.9 6.4a.9.9 0 0 0 1.3 1z"/></svg>
      </button>
    </div>
  </div>

  <div id="ayar-paneli" role="dialog" aria-modal="true" aria-label="Yapay zekâ ayarları">
    <div class="kart">
      <h2>⚙️ Yapay zekâ ayarları</h2>
      <div id="ayar-govde"></div>
      <h3>🔊 Sesli cevap</h3>
      <label class="model-satiri"><span><b>🎨 Tema</b><small>Yalnızca bu cihazda</small></span><select id="tema"><option value="koyu">🌙 Koyu</option><option value="acik">☀️ Açık</option><option value="sistem">📱 Telefona göre</option></select></label>
      <label class="model-satiri"><span><b>🔊 Okuma hızı</b><small>Sesli okuma ve sesli sohbet</small></span><select id="ses-hizi"><option value="0.75">Yavaş</option><option value="1">Normal</option><option value="1.25">Hızlı</option><option value="1.5">Çok hızlı</option></select></label>
      <label class="model-satiri" id="kilit-satiri" style="display:none"><input type="checkbox" id="kilit-ayar"><span><b>🔒 Uygulama kilidi</b><small>Açılışta ve 30 sn arka planda kaldıktan sonra parmak izi / PIN sorar. Doğrulamayı telefon yapar; BÖRÜ biyometrik veri görmez.</small></span></label>
      <label class="model-satiri"><span><b>🔤 Yazı boyutu</b><small>Yalnızca bu cihazda</small></span><select id="yazi-boyutu"><option value="kucuk">Küçük</option><option value="normal">Normal</option><option value="buyuk">Büyük</option><option value="cokbuyuk">Çok büyük</option></select></label>
      <label class="model-satiri"><input type="checkbox" id="sesli-oku"><span><b>Cevapları sesli oku</b><small>Mikrofonla sorduğunda zaten sesli okunur</small></span></label>
      <h3>✍️ Cevap tarzı</h3>
      <p class="ayar-not">BÖRÜ nasıl cevap versin? Örn: "Kısa ve maddeler halinde yaz", "Bana öğretmen gibi adım adım anlat", "Kod örneklerini Python ile ver".</p>
      <textarea id="talimat" maxlength="1000" rows="3" placeholder="Cevap tarzı isteğin (boş bırakılabilir)"></textarea>
      <div class="hafiza-ekle"><span class="ayar-not" id="talimat-durum" style="flex:1"></span><button id="talimat-kaydet" type="button">Kaydet</button></div>
      <h3>⏰ Hatırlatıcılar</h3>
      <div id="hatirlatici-liste" class="hatirlatici-liste"></div>
      <h3>🔁 Zamanlanmış görevler</h3>
      <div id="gorev-liste" class="hatirlatici-liste"></div>
      <h3>🧠 Kişisel hafıza</h3>
      <div id="hafiza-govde"></div>
      <h3>💾 Yedek</h3>
      <p class="ayar-not">Sohbetlerin, kaydettiğin cevaplar, kişisel hafıza, cevap tarzı ve hatırlatıcılar tek bir dosyaya kaydedilir. Telefon değiştirirken yeni telefonda “Yedekten yükle” ile geri getirirsin. Dosyayı kimseyle paylaşma: içinde sohbetlerin var.</p>
      <div class="rehber-dugmeler"><button id="yedek-al" type="button" class="rehber-dugme">⬇️ Yedek al</button><button id="yedek-yukle" type="button" class="rehber-dugme anahtar-gir">⬆️ Yedekten yükle</button></div>
      <input type="file" id="yedek-dosya" accept=".json,application/json,application/octet-stream,text/plain" hidden>
      <p id="yedek-durum" class="ayar-not"></p>
      <h3>🎨 Resim çizme</h3>
      <p id="resim-anahtar-durum" class="ayar-not"></p>
      <div id="resim-anahtar-dugmeler" class="rehber-dugmeler"></div>
      <p id="ayar-durum" class="ayar-not"></p>
      <button id="ayar-kapat" class="ikincil">Kapat</button>
    </div>
  </div>

  <div id="sohbet-paneli" role="dialog" aria-modal="true" aria-label="Sohbetler">
    <div class="kart">
      <h2>💬 Sohbetler</h2>
      <button id="panel-yeni" class="birincil">＋ Yeni sohbet</button>
      <div id="proje-seridi"></div>
      <input id="sohbet-ara" type="search" placeholder="🔎 Sohbetlerde ara" autocomplete="off">
      <div id="sohbet-listesi"></div>
      <button id="panel-kapat" class="ikincil">Kapat</button>
    </div>
  </div>

  <div id="proje-pencere" role="dialog" aria-modal="true" aria-label="Proje">
    <div class="kart">
      <h2 id="proje-baslik">📁 Proje</h2>
      <div class="proje-duzenle">
        <input id="proje-ad" maxlength="40" placeholder="Proje adı (ör. Ödevler, İş, Tarifler)" autocomplete="off">
        <textarea id="proje-talimat" maxlength="2000" rows="4" placeholder="Bu projedeki sohbetlerde BÖRÜ neyi bilsin, nasıl cevap versin? (isteğe bağlı) Örn: “Lise 11. sınıf fizik ödevlerim; adım adım çöz.”"></textarea>
        <p id="proje-durum" class="ayar-not"></p>
        <div class="rehber-dugmeler"><button id="proje-kaydet" type="button" class="rehber-dugme">Kaydet</button><button id="proje-sil" type="button" class="hafiza-sil-hepsi">Projeyi sil</button></div>
      </div>
      <div id="proje-secenekler"></div>
      <button id="proje-vazgec" class="ikincil">Vazgeç</button>
    </div>
  </div>

  <div id="asistan-pencere" role="dialog" aria-modal="true" aria-label="Asistan">
    <div class="kart">
      <h2 id="asistan-baslik">🤖 Asistan</h2>
      <div class="asistan-satir"><input id="asistan-emoji" maxlength="8" placeholder="🤖" aria-label="Emoji" autocomplete="off"><input id="asistan-ad" maxlength="40" placeholder="Adı (ör. Fizik hocam)" aria-label="Asistanın adı" autocomplete="off"></div>
      <textarea id="asistan-talimat" maxlength="2000" rows="5" placeholder="Bu asistan ne yapsın, nasıl konuşsun? Örn: “Lise fizik öğretmenisin. Konuyu günlük hayattan örneklerle anlat, sonunda bir soru sor.”" aria-label="Talimat"></textarea>
      <textarea id="asistan-oneriler" rows="3" placeholder="Başlangıç önerileri (her satıra bir tane, en çok 4) — isteğe bağlı" aria-label="Başlangıç önerileri"></textarea>
      <p id="asistan-durum" class="ayar-not"></p>
      <div class="rehber-dugmeler"><button id="asistan-kaydet" type="button" class="rehber-dugme">Kaydet</button><button id="asistan-sil" type="button" class="hafiza-sil-hepsi">Asistanı sil</button></div>
      <button id="asistan-vazgec" class="ikincil">Vazgeç</button>
    </div>
  </div>

  <div id="kayit-paneli" role="dialog" aria-modal="true" aria-label="Kaydedilen cevaplar">
    <div class="kart">
      <h2>⭐ Kaydedilenler</h2>
      <div id="kayit-listesi"></div>
      <button id="kayit-kapat" class="ikincil">Kapat</button>
    </div>
  </div>

  <div id="kontrol-paneli" role="dialog" aria-modal="true" aria-label="Sistem kontrolü">
    <div class="kart">
      <h2>🩺 Sistem kontrolü</h2>
      <div id="kontrol-surum"></div>
      <div id="kontrol-ozet" aria-live="polite"></div>
      <div id="kontrol-liste"></div>
      <div class="kontrol-dugmeler"><button id="kontrol-yeniden" class="birincil" type="button">🔄 Yeniden dene</button><button id="kontrol-kopyala" class="birincil" type="button">📋 Sonucu kopyala</button></div>
      <button id="kontrol-kapat" class="ikincil" type="button">Kapat</button>
    </div>
  </div>

  <div id="sesli-mod" role="dialog" aria-modal="true" aria-label="Sesli sohbet">
    <div id="sesli-halka" role="button" aria-label="Konuş / sözünü kes"></div>
    <div id="sesli-durum"></div>
    <div id="sesli-son"></div>
    <div class="sesli-dugmeler"><button id="sesli-bitir" type="button">Bitir</button></div>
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

    // Markdown görünümü (ChatGPT benzeri). innerHTML yok: her öğe DOM düğümü olarak kurulur,
    // metin her zaman textContent/metniYaz ile yazılır; model cevabı HTML/JS çalıştıramaz.
    function satirIci(el, metin) {
      const desen = /(`[^`\\n]+`|\\*\\*[^*\\n]+\\*\\*)/g;
      let son = 0;
      for (const m of metin.matchAll(desen)) {
        if (m.index > son) { const s = document.createElement('span'); metniYaz(s, metin.slice(son, m.index)); el.appendChild(s); }
        const t = m[0];
        const d = document.createElement(t[0] === '`' ? 'code' : 'strong');
        if (t[0] === '`') d.textContent = t.slice(1, -1); else metniYaz(d, t.slice(2, -2));
        el.appendChild(d);
        son = m.index + t.length;
      }
      if (son < metin.length) { const s = document.createElement('span'); metniYaz(s, metin.slice(son)); el.appendChild(s); }
    }
    function kopyalaMetin(metin, dugme) {
      const tamam = () => { if (dugme) { const eski = dugme.textContent; dugme.textContent = '✓ Kopyalandı'; setTimeout(() => { dugme.textContent = eski; }, 1500); } };
      if (window.BoruAndroid && window.BoruAndroid.kopyala) { window.BoruAndroid.kopyala(metin); tamam(); return; }
      if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(metin).then(tamam, () => {}); return; }
      const t = document.createElement('textarea');
      t.value = metin; document.body.appendChild(t); t.select();
      try { document.execCommand('copy'); tamam(); } catch (e) { /* kopyalanamadı */ }
      t.remove();
    }
    function kodBlogu(dil, kod) {
      const kutu = document.createElement('div');
      kutu.className = 'kod';
      const ust = document.createElement('div');
      ust.className = 'kod-ust';
      const ad = document.createElement('span');
      ad.textContent = dil || 'kod';
      const kb = document.createElement('button');
      kb.type = 'button'; kb.textContent = '📋 Kopyala';
      kb.addEventListener('click', () => kopyalaMetin(kod, kb));
      const tur = ONIZLE_DILLERI[(dil || '').toLowerCase()] || (!dil && /^\\s*<(!doctype|html|svg)\\b/i.test(kod) ? (/^\\s*<svg/i.test(kod) ? 'svg' : 'html') : '');
      if (tur && kod.trim()) {
        const ob = document.createElement('button');
        ob.type = 'button'; ob.className = 'onizle-dugme'; ob.textContent = tur === 'js' ? '▶ Çalıştır' : '▶ Önizle';
        ob.addEventListener('click', () => kodOnizle(kutu, tur, kod, ob));
        const sag = document.createElement('span'); sag.className = 'kod-dugmeler';
        sag.append(ob, kb);
        ust.append(ad, sag);
      } else ust.append(ad, kb);
      const pre = document.createElement('pre');
      const code = document.createElement('code');
      code.textContent = kod;
      pre.appendChild(code);
      kutu.append(ust, pre);
      return kutu;
    }
    // Matematik: modelin LaTeX'ini okunur düz yazıya çevirir (\\( \\), \\[ \\], $$ $$, $..$ içinde)
    const LATEX_SEMBOL = { times: '×', cdot: '·', div: '÷', pm: '±', mp: '∓', leq: '≤', le: '≤', geq: '≥', ge: '≥', neq: '≠', ne: '≠', approx: '≈', equiv: '≡', infty: '∞', pi: 'π', alpha: 'α', beta: 'β', gamma: 'γ', delta: 'δ', Delta: 'Δ', theta: 'θ', lambda: 'λ', mu: 'μ', sigma: 'σ', Sigma: 'Σ', omega: 'ω', Omega: 'Ω', phi: 'φ', epsilon: 'ε', sum: 'Σ', prod: '∏', int: '∫', partial: '∂', nabla: '∇', to: '→', rightarrow: '→', leftarrow: '←', Rightarrow: '⇒', Leftrightarrow: '⇔', iff: '⇔', implies: '⇒', in: '∈', notin: '∉', subset: '⊂', cup: '∪', cap: '∩', forall: '∀', exists: '∃', angle: '∠', circ: '∘', degree: '°', cdots: '⋯', ldots: '…', dots: '…', quad: '  ', qquad: '    ', log: 'log', ln: 'ln', sin: 'sin', cos: 'cos', tan: 'tan', lim: 'lim', max: 'max', min: 'min' };
    const UST = { '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹', '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾', 'n': 'ⁿ', 'i': 'ⁱ', 'x': 'ˣ' };
    const ALT = { '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉', '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎' };
    function usAlt(ic, tablo, isaret) {
      const tum = [...ic].every((c) => tablo[c]);
      return tum ? [...ic].map((c) => tablo[c]).join('') : isaret + (ic.length > 1 ? '(' + ic + ')' : ic);
    }
    function latexDuz(s) {
      const sade = (x) => /^[\\w.²³]+$/.test(x) ? x : '(' + x + ')';
      for (let i = 0; i < 6; i++) {
        const once = s;
        s = s.replace(/\\\\[dt]?frac\\{([^{}]*)\\}\\{([^{}]*)\\}/g, (_, a, b) => sade(a) + '/' + sade(b));
        s = s.replace(/\\\\sqrt\\[([^\\]]*)\\]\\{([^{}]*)\\}/g, (_, n, x) => usAlt(n, UST, '') + '√' + sade(x));
        s = s.replace(/\\\\sqrt\\{([^{}]*)\\}/g, (_, x) => '√' + sade(x));
        s = s.replace(/\\\\(?:text|mathrm|mathbf|mathit|operatorname|boxed)\\{([^{}]*)\\}/g, '$1');
        if (s === once) break;
      }
      s = s.replace(/\\^\\\\circ|\\^\\{\\\\circ\\}/g, '°');
      s = s.replace(/\\\\([A-Za-z]+)/g, (m, ad) => LATEX_SEMBOL[ad] !== undefined ? LATEX_SEMBOL[ad] : (/^(left|right|big|Big|displaystyle)$/.test(ad) ? '' : m));
      s = s.replace(/\\\\[,;:! ]/g, ' ').replace(/\\\\%/g, '%').replace(/\\\\\\{/g, '{').replace(/\\\\\\}/g, '}');
      s = s.replace(/\\^\\{([^{}]*)\\}|\\^([\\w+-])/g, (_, a, b) => usAlt(a !== undefined ? a : b, UST, '^'));
      s = s.replace(/_\\{([^{}]*)\\}|_(\\d)/g, (_, a, b) => usAlt(a !== undefined ? a : b, ALT, '_'));
      return s.replace(/[{}]/g, '').replace(/ {2,}/g, ' ').trim();
    }
    function matematik(metin) {
      return metin
        .replace(/\\$\\$([\\s\\S]+?)\\$\\$/g, (_, x) => '\\n' + latexDuz(x) + '\\n')
        .replace(/\\\\\\[([\\s\\S]+?)\\\\\\]/g, (_, x) => '\\n' + latexDuz(x) + '\\n')
        .replace(/\\\\\\(([\\s\\S]+?)\\\\\\)/g, (_, x) => latexDuz(x))
        .replace(/\\$([^$\\n]{1,200}?)\\$/g, (m, x) => /[\\\\^_{}=]/.test(x) ? latexDuz(x) : m);
    }
    const TABLO_AYRAC = /^\\s*\\|?\\s*:?-{2,}:?\\s*(\\|\\s*:?-{2,}:?\\s*)*\\|?\\s*$/;
    function tabloHucreleri(s) {
      return s.trim().replace(/^\\|/, '').replace(/\\|$/, '').split('|').map((h) => h.trim());
    }
    function tabloYap(satirlar) {
      const kap = document.createElement('div'); kap.className = 'tablo';
      const t = document.createElement('table');
      const bas = document.createElement('thead'); const tr0 = document.createElement('tr');
      const basliklar = tabloHucreleri(satirlar[0]);
      for (const h of basliklar) { const th = document.createElement('th'); satirIci(th, h); tr0.appendChild(th); }
      bas.appendChild(tr0); t.appendChild(bas);
      const govde = document.createElement('tbody');
      for (const s of satirlar.slice(2)) {
        const tr = document.createElement('tr');
        const hucreler = tabloHucreleri(s);
        for (let i = 0; i < basliklar.length; i++) { const td = document.createElement('td'); satirIci(td, hucreler[i] || ''); tr.appendChild(td); }
        govde.appendChild(tr);
      }
      t.appendChild(govde); kap.appendChild(t);
      const sar = document.createElement('div'); sar.className = 'tablo-sar';
      sar.appendChild(kap); grafikDugmesi(kap, sar);
      return sar;
    }
    function mdYaz(el, metin) {
      el.textContent = '';
      el.classList.add('md');
      const parcalar = metin.split(/```/);
      parcalar.forEach((parca, i) => {
        if (i % 2 === 1) {  // kod bloğu (akış sırasında kapanmamış olabilir)
          const nl = parca.indexOf('\\n');
          const ilk = nl < 0 ? parca : parca.slice(0, nl);
          const dilVar = /^[\\w+#.-]{1,20}$/.test(ilk.trim());
          const kod = dilVar ? (nl < 0 ? '' : parca.slice(nl + 1)) : parca;
          if (dilVar && ilk.trim() === 'boru-test') {
            try { el.appendChild(testKarti(JSON.parse(kod))); return; } catch (e) { /* bozuksa kod olarak göster */ }
          }
          el.appendChild(kodBlogu(dilVar ? ilk.trim() : '', kod.replace(/\\n$/, '')));
          return;
        }
        let liste = null, paragraf = null, alinti = null;
        const satirlar = matematik(parca).split('\\n');
        for (let j = 0; j < satirlar.length; j++) {
          const s = satirlar[j].trimEnd();
          let m;
          if (!s.trim()) { liste = null; paragraf = null; alinti = null; continue; }
          if (s.trim().startsWith('|') && j + 1 < satirlar.length && TABLO_AYRAC.test(satirlar[j + 1])) {
            liste = null; paragraf = null; alinti = null;
            const tablo = [s, satirlar[j + 1]];
            j += 2;
            while (j < satirlar.length && satirlar[j].trim().startsWith('|')) tablo.push(satirlar[j++]);
            j--;
            el.appendChild(tabloYap(tablo));
          } else if ((m = s.match(/^\\s*>\\s?(.*)$/))) {
            liste = null; paragraf = null;
            if (!alinti) { alinti = document.createElement('blockquote'); el.appendChild(alinti); }
            else alinti.appendChild(document.createElement('br'));
            satirIci(alinti, m[1]);
          } else if ((m = s.match(/^(#{1,4})\\s+(.*)$/))) {
            liste = null; paragraf = null; alinti = null;
            const h = document.createElement(m[1].length <= 2 ? 'h3' : 'h4');
            satirIci(h, m[2]); el.appendChild(h);
          } else if ((m = s.match(/^\\s*(?:[-*•])\\s+(.*)$/)) || (m = s.match(/^\\s*(\\d+)[.)]\\s+(.*)$/))) {
            alinti = null;
            const sirali = m.length === 3;
            const tur = sirali ? 'OL' : 'UL';
            if (!liste || liste.tagName !== tur) {
              liste = document.createElement(tur.toLowerCase());
              if (sirali) liste.start = parseInt(m[1], 10) || 1;
              el.appendChild(liste);
            }
            paragraf = null;
            const li = document.createElement('li');
            satirIci(li, sirali ? m[2] : m[1]); liste.appendChild(li);
          } else if (/^\\s*(?:-{3,}|\\*{3,})\\s*$/.test(s)) {
            liste = null; paragraf = null; alinti = null; el.appendChild(document.createElement('hr'));
          } else {
            liste = null; alinti = null;
            if (!paragraf) { paragraf = document.createElement('p'); el.appendChild(paragraf); }
            else paragraf.appendChild(document.createElement('br'));
            satirIci(paragraf, s);
          }
        }
      });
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
      if (who === 'ai') mdYaz(metin, text); else kullaniciMetni(metin, text);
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
      mdYaz(m, ayir > 0 ? tam.slice(0, ayir) : tam);
      balon._metin = ayir > 0 ? tam.slice(0, ayir) : tam;
      if (ayir > 0) { ip.textContent = tam.slice(ayir + 2); ip.style.display = 'block'; }
      const bilgi = balon.querySelector('.alt-bilgi');
      bilgi.firstChild.textContent = saat();
      bilgi.style.display = 'flex';
      if (soru !== undefined && !balon.querySelector('.bildir')) {
        bildirDugmesi(balon, soru);
        const kb = document.createElement('button');
        kb.className = 'bildir kopyala';
        kb.type = 'button';
        kb.textContent = '📋';
        kb.title = 'Cevabı kopyala';
        kb.setAttribute('aria-label', 'Cevabı kopyala');
        kb.addEventListener('click', () => kopyalaMetin(duzYazi(m), null));
        bilgi.insertBefore(kb, bilgi.querySelector('.bildir').nextSibling);
        const pb = document.createElement('button');
        pb.className = 'bildir paylas'; pb.type = 'button'; pb.textContent = '📤';
        pb.title = 'Cevabı paylaş'; pb.setAttribute('aria-label', 'Cevabı paylaş');
        pb.addEventListener('click', () => metniPaylas('BÖRÜ’nün cevabı', (soru ? 'Soru: ' + soru + '\\n\\n' : '') + balon._metin));
        bilgi.insertBefore(pb, kb.nextSibling);
        sesDugmesi(balon, ayir > 0 ? tam.slice(0, ayir) : tam);
      }
      scrollBottom();
    }

    // Düzenle / yeniden üret: mesaj kimlikleri sunucudan gelir
    let duzenlenen = null;  // { id, msg }
    function msgOf(balon) { return balon.closest('.msg'); }
    function islemDugmesi(balon, sinif, yazi, baslik, isle) {
      const bilgi = balon.querySelector('.alt-bilgi');
      if (!bilgi || bilgi.querySelector('.' + sinif)) return null;
      const b = document.createElement('button');
      b.className = 'bildir ' + sinif; b.type = 'button'; b.textContent = yazi; b.title = baslik;
      b.setAttribute('aria-label', baslik);
      b.addEventListener('click', isle);
      const onceki = [...bilgi.querySelectorAll('.bildir')].pop();
      bilgi.insertBefore(b, onceki ? onceki.nextSibling : bilgi.firstChild);
      return b;
    }
    function sonrakileriSil(msg) {
      while (msg && msg.nextSibling) msg.nextSibling.remove();
      if (msg) msg.remove();
    }
    function duzenlenebilir(metin) {
      const m = metin || '';
      return !m.startsWith('[') && !/^(📄|🎨|📷|🎬)/.test(m);
    }
    function mesajIslemleri(benim, balon, soruId, soru) {
      if (!soruId || !duzenlenebilir(soru)) return;
      const msg = msgOf(benim);
      msg.dataset.id = soruId;
      islemDugmesi(benim, 'duzenle', '✏️', 'Mesajı düzenle', () => duzenlemeyeBasla(soruId, soru, msg));
      if (balon) {
        for (const eski of log.querySelectorAll('.bildir.yeniden')) eski.remove();
        islemDugmesi(balon, 'yeniden', '🔁', 'Yeniden üret', () => yenidenUret(soruId, soru, msg));
      }
    }
    async function sohbetiKes(soruId) {
      if (!sohbetId) return false;
      try {
        const res = await fetch('/v1/sohbetler/' + sohbetId + '/kes', { method: 'POST', headers: basliklar(), body: JSON.stringify({ mesaj: soruId }) });
        return res.ok;
      } catch (e) { return false; }
    }
    function duzenlemeyeBasla(soruId, soru, msg) {
      if (aktifAkis) return;
      duzenlenen = { id: soruId, msg };
      input.value = soru;
      $('duzenleme').classList.add('acik');
      dugmeyiGuncelle();
      input.focus();
    }
    function duzenlemeyiBirak() { duzenlenen = null; $('duzenleme').classList.remove('acik'); }
    function sonrasiVar(msg) {
      const cevap = msg.nextElementSibling;
      return !!(cevap && cevap.nextElementSibling);
    }
    async function yenidenUret(soruId, soru, msg) {
      if (aktifAkis) return;
      if (sonrasiVar(msg) && !confirm('Bu cevaptan sonraki mesajlar silinecek. Devam edilsin mi?')) return;
      sesDurdur();
      const cevap = msg.nextElementSibling;
      const cevapId = cevap && parseInt(cevap.dataset.cevap, 10);
      if (cevapId) {  // eski cevap silinmez, yeni sürüm olarak eklenir (‹ 1/2 ›)
        sonrakileriSil(msg);
        send(soru, { yeniden: cevapId });
        return;
      }
      if (!(await sohbetiKes(soruId))) { addBubble('Bu cevap yeniden üretilemedi.', 'ai'); return; }
      sonrakileriSil(msg);
      send(soru);
    }

    // Kişisel hafıza: bu cevapta öğrenilenler (tek dokunuşla unutulur)
    function hafizaNotu(balon, bilgiler) {
      if (!bilgiler || !bilgiler.length) return;
      const kutu = document.createElement('div');
      kutu.className = 'hafiza-notu';
      for (const b of bilgiler) {
        const s = document.createElement('span');
        s.textContent = '🧠 Hatırladım: ' + b.metin;
        const u = document.createElement('button');
        u.type = 'button'; u.textContent = 'Unut'; u.title = 'Bunu unut';
        u.addEventListener('click', async () => {
          const res = await fetch('/v1/hafiza/' + b.id, { method: 'DELETE', headers: basliklar() }).catch(() => null);
          if (res && (res.ok || res.status === 404)) { s.textContent = '🧠 Unuttum: ' + b.metin; u.remove(); }
        });
        kutu.append(s, u);
      }
      balon.insertBefore(kutu, balon.querySelector('.alt-bilgi'));
      scrollBottom();
    }

    // Sohbet: geçerli sohbet numarası (yenilenince kaldığı yerden devam eder)
    const SOHBET_KEY = TOKEN_MODU ? 'boru_sohbet_c' : 'boru_sohbet';
    let sohbetId = parseInt(localStorage.getItem(SOHBET_KEY) || '', 10) || null;
    let gorselTakip = false;  // son fotoğrafa takip soruları (sunucu görseli kısa süre tutar)
    function sohbetiAyarla(id) {
      if (id && !sohbetId && yeniProje) {  // fotoğraf/belge/resimle açılan yeni sohbet de projeye girer
        fetch('/v1/sohbetler/' + id, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ proje: yeniProje }) }).catch(() => {});
      }
      if (id && !sohbetId && yeniAsistan) {  // fotoğraf/belge ile açılan yeni sohbet de asistanla
        fetch('/v1/sohbetler/' + id, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ asistan: yeniAsistan }) }).catch(() => {});
      }
      if (!id || id !== sohbetId) yeniProje = id ? null : yeniProje;
      if (!id || id !== sohbetId) yeniAsistan = id ? null : yeniAsistan;
      sohbetId = id || null;
      if (sohbetId) localStorage.setItem(SOHBET_KEY, String(sohbetId)); else localStorage.removeItem(SOHBET_KEY);
    }
    function basliklar() {
      const h = { 'Content-Type': 'application/json' };
      if (TOKEN_MODU) h['Authorization'] = 'Bearer ' + (token() || '');
      return h;
    }
    function karsilama() { addBubble('Merhaba\\nBen BÖRÜ', 'ai'); asistanSeridi(); baslangicOnerileri(); }
    // 💡 Devam önerileri ve boş sohbette başlangıç önerileri
    function onerileriKaldir() { log.querySelectorAll('.oneriler').forEach((e) => e.remove()); }
    function oneriKutusu(oneriler, sinif, tikla) {
      const kutu = document.createElement('div');
      kutu.className = 'oneriler ' + sinif;
      for (const o of oneriler) {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'oneri'; b.textContent = o.yazi || o;
        b.addEventListener('click', () => tikla(o));
        kutu.appendChild(b);
      }
      log.appendChild(kutu);
      scrollBottom();
      return kutu;
    }
    const BASLANGIC = [
      { yazi: '✍️ Bana bir dilekçe yaz', metin: 'Bana bir dilekçe yaz: ', doldur: true },
      { yazi: '🧮 Bir matematik problemi çöz', metin: 'Şu problemi adım adım çöz: ', doldur: true },
      { yazi: '🎨 Resim çiz', metin: 'çiz: ', doldur: true },
      { yazi: '⏰ 10 dakika sonra hatırlat', metin: '10 dakika sonra çayı hatırlat' },
      { yazi: '🌐 Bugün gündemde ne var?', metin: 'ara: bugün Türkiye gündemi' },
      { yazi: '🔬 Derin araştırma yap', metin: 'derin araştır: ', doldur: true },
      { yazi: '🎓 Beni test et', metin: 'test hazırla: ', doldur: true },
      { yazi: '💡 Bana ilginç bir bilgi ver', metin: 'Bana bugün öğrenebileceğim ilginç bir bilgi ver' },
    ];
    function baslangicOnerileri() {
      const a = asistanBul(yeniAsistan);
      if (a && a.oneriler && a.oneriler.length) {
        oneriKutusu(a.oneriler, 'baslangic', (o) => { onerileriKaldir(); send(o); });
        return;
      }
      oneriKutusu(BASLANGIC, 'baslangic', (o) => {
        if (o.doldur) { input.value = o.metin; dugmeyiGuncelle(); input.focus(); return; }
        onerileriKaldir();
        send(o.metin);
      });
    }
    async function devamOnerileri(balon, soru) {
      try {
        const cevap = duzYazi(balon.querySelector('.metin'));
        const res = await fetch('/v1/oneriler', { method: 'POST', headers: basliklar(), body: JSON.stringify({ soru, cevap }) });
        if (!res.ok) return;
        const data = await res.json();
        const msg = msgOf(balon);
        // Bu arada yeni mesaj yazıldıysa ya da sohbet değiştiyse gösterme
        if (!data.oneriler || !data.oneriler.length || aktifAkis || !msg.isConnected || log.lastElementChild !== msg) return;
        oneriKutusu(data.oneriler, 'devam', (o) => { onerileriKaldir(); send(o); });
      } catch (e) { /* öneri yoksa sorun değil */ }
    }

    function yeniSohbet() {
      if (aktifAkis) aktifAkis.abort();
      geciciModu(false);
      sohbetiAyarla(null);
      yeniProje = null; projeEtiketi(null);
      yeniAsistan = null; asistanEtiketi(null); input.placeholder = 'Mesaj yaz...';
      sesDurdur();
      duzenlemeyiBirak();
      gorselTakip = false; $('gorsel-serit').classList.remove('acik');
      belgeModu(false);
      log.textContent = '';
      karsilama();
      input.focus();
    }
    async function sohbetiYukle(id) {
      try {
        const res = await fetch('/v1/sohbetler/' + id, { headers: basliklar() });
        if (!res.ok) { sohbetiAyarla(null); return false; }
        const data = await res.json();
        log.textContent = '';
        geciciModu(false);
        sohbetiAyarla(id);
        duzenlemeyiBirak();
        gorselTakip = false; $('gorsel-serit').classList.remove('acik');
        let sonSoru = '', sonBenim = null, sonId = null, sonGun = '';
        projeEtiketi(data.proje);
        asistanEtiketi(data.asistan);
        for (const m of data.mesajlar) {
          const gun = gunYaz(m.ts);
          if (gun && gun !== sonGun) {
            const a = document.createElement('div'); a.className = 'tarih-ayrac'; a.textContent = gun;
            log.appendChild(a); sonGun = gun;
          }
          if (m.rol === 'Sen') {
            sonSoru = m.metin; sonId = m.id;
            sonBenim = addBubble(m.metin, 'user');
            sonBenim.querySelector('.tik').classList.add('okundu');
          } else {
            const b = addBubble('', 'ai');
            balonuDoldur(b, m.metin, sonSoru);
            if (sonBenim) mesajIslemleri(sonBenim, b, sonId, sonSoru);
            cevapIslemleri(b, m.id, m.yildiz);
            if (m.surumler) surumGezgini(b, m.id, m.surumler, m.surum);
            sonBenim = null;
          }
        }
        if (!data.mesajlar.length) karsilama();
        sesDurdur();
        belgeModu(!!(data.belgeler && data.belgeler.length));
        return true;
      } catch (e) { return false; }
    }

    // Yazı varken gönder, yokken mikrofon; cevap akarken ⏹ durdur
    let aktifAkis = null;
    function dugmeyiGuncelle() {
      const yazi = input.value.trim().length > 0;
      btn.classList.toggle('gonder', yazi && !aktifAkis);
      btn.classList.toggle('dur', !!aktifAkis);
      btn.title = aktifAkis ? 'Durdur' : (yazi ? 'Gönder' : 'Sesli konuş');
      btn.setAttribute('aria-label', btn.title);
    }
    input.addEventListener('input', dugmeyiGuncelle);
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !aktifAkis) send(); });
    btn.addEventListener('click', () => {
      if (aktifAkis) { aktifAkis.abort(); return; }
      input.value.trim() ? send() : startVoice();
    });

    async function send(metinIstegi, secenek) {
      let text = (metinIstegi || input.value).trim();
      if (!text || aktifAkis) return;
      if (!metinIstegi && !duzenlenen) text = alintiliMetin(text);
      if (duzenlenen && !metinIstegi) {
        const d = duzenlenen;
        if (sonrasiVar(d.msg) && !confirm('Bu mesajdan sonraki mesajlar silinecek. Devam edilsin mi?')) return;
        duzenlemeyiBirak();
        if (!(await sohbetiKes(d.id))) { addBubble('Bu mesaj düzenlenemedi.', 'ai'); return; }
        sesDurdur();
        sonrakileriSil(d.msg);
      }
      const cizIstegi = text.match(/^(?:resim\\s+)?[çc]iz\\s*:\\s*([\\s\\S]+)$/i);
      const cizDogal = !cizIstegi && text.match(/^(?:bana\\s+)?(.{2,300}?)\\s+(?:resmini\\s+|resmi\\s+)?(?:çiz|ciz|çizer misin|çizebilir misin|çizsene|çiz bakalım)[.!?]*$/i);
      if (fotoDuzenlemeMi(text) && !cizIstegi && !duzenlenen) {
        if (!metinIstegi) { input.value = ''; dugmeyiGuncelle(); }
        resimCiz(text, true);
        return;
      }
      if (cizDogal && !/^(nasıl|neden|niye)\\b/i.test(cizDogal[1])) {
        if (!metinIstegi) { input.value = ''; dugmeyiGuncelle(); }
        belgeModu(belgeVar);
        resimCiz(cizDogal[1]);
        return;
      }
      if (cizIstegi) {
        if (!metinIstegi) { input.value = ''; dugmeyiGuncelle(); }
        belgeModu(belgeVar);
        resimCiz(cizIstegi[1]);
        return;
      }
      belgeModu(belgeVar);  // "Ne çizeyim?" ipucunu geri al
      $('emojiler').classList.remove('acik');
      onerileriKaldir();
      log.querySelectorAll('.asistan-seridi').forEach((e) => e.remove());
      const benim = addBubble(text, 'user');
      if (!metinIstegi) input.value = '';
      aktifAkis = new AbortController();
      dugmeyiGuncelle();
      durumYaz('yazıyor…', 'yaziyor');
      const balon = yaziyorBalonu();
      const metinEl = balon.querySelector('.metin');
      let akan = '', son = null, cizimBekliyor = false;
      const ciz = () => { cizimBekliyor = false; mdYaz(metinEl, akan); scrollBottom(); };
      try {
        const res = await fetch('/ask/akis', {
          method: 'POST', headers: basliklar(), signal: aktifAkis.signal,
          body: JSON.stringify(geciciMod ? { text, derin: derinAcik, gecici: geciciGecmis.slice(-24) } : { text, sohbet: sohbetId, derin: derinAcik, gorsel: gorselTakip && !!sohbetId, proje: sohbetId ? undefined : yeniProje, asistan: sohbetId ? undefined : (yeniAsistan || undefined), yeniden: secenek && secenek.yeniden })
        });
        if (TOKEN_MODU && res.status === 401) {
          localStorage.removeItem(TOKEN_KEY);
          son = { reply: 'Bu cihazın erişimi yok ya da iptal edildi.' };
          openPair('Yeniden eşleştirmen gerekiyor.');
        } else if (!res.ok || !res.body) {
          const data = await res.json().catch(() => ({}));
          if (res.status === 404) sohbetiAyarla(null);
          son = { reply: data.reply || data.hata || ('Hata: HTTP ' + res.status) };
        } else {
          benim.querySelector('.tik').classList.add('okundu');
          const okuyucu = res.body.getReader();
          const cozucu = new TextDecoder();
          let tampon = '';
          for (;;) {
            const { value, done } = await okuyucu.read();
            if (done) break;
            tampon += cozucu.decode(value, { stream: true });
            let nl;
            while ((nl = tampon.indexOf('\\n')) >= 0) {
              const satir = tampon.slice(0, nl).trim();
              tampon = tampon.slice(nl + 1);
              if (!satir) continue;
              let olay;
              try { olay = JSON.parse(satir); } catch (e) { continue; }
              if (olay.tur === 'durum') durumYaz(olay.metin, 'yaziyor');
              else if (olay.tur === 'parca') {
                akan += olay.metin;
                if (!cizimBekliyor) { cizimBekliyor = true; requestAnimationFrame(ciz); }
              } else if (olay.tur === 'son') son = olay;
            }
          }
        }
        if (son && son.sohbet) sohbetiAyarla(son.sohbet);
        if (geciciMod && son && son.gecici && son.reply) geciciGecmis.push(['Sen', text], ['BÖRÜ', son.reply]);
        balonuDoldur(balon, (son && son.reply) || akan || 'Cevap alınamadı.', text);
        if (son && son.soru_id) mesajIslemleri(benim, balon, son.soru_id, text);
        if (son && son.cevap_id) cevapIslemleri(balon, son.cevap_id, false);
        if (son && son.surumler) surumGezgini(balon, son.cevap_id, son.surumler, son.surum);
        if (son && son.hafiza) hafizaNotu(balon, son.hafiza);
        baglantiCipi(balon, son);
        gecmisCipi(balon, son);
        hatirlaticiOlaylari(son);
        gorevOlaylari(son);
        videoOlaylari(son);
        kodProjesiOlaylari(balon, son);
        if (son && son.gorsel_yok) gorselModu(false);
        otomatikSeslendir(balon);
        durumYaz('Çevrimiçi');
        if (son && son.oneri) setTimeout(() => devamOnerileri(balon, text), 0);
      } catch (e) {
        sesliSoru = false;
        if (e.name === 'AbortError') {
          balonuDoldur(balon, (akan || '…') + '\\n\\n(⏹ Durduruldu)', text);
          durumYaz('Çevrimiçi');
        } else {
          balonuDoldur(balon, akan ? akan + '\\n\\n(Bağlantı koptu)' : 'Bağlantı hatası: ' + e.message, text);
          durumYaz('Bağlantı yok', 'yok');
        }
      }
      aktifAkis = null;
      input.disabled = false;
      dugmeyiGuncelle();
      input.focus();
    }
    karsilama();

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
        sesliSoru = true;
        send();
      };
      recognition.onerror = (event) => {
        if (!['iptal', 'aborted', 'no-speech'].includes(event.error)) alert('Ses hatası: ' + event.error);
      };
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
    $('kamera-ekle').addEventListener('click', () => { ekleMenu.classList.remove('acik'); $('kamera-dosya').click(); });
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
      onerileriKaldir();
      let dosyalar = (Array.isArray(dosya) ? dosya : [dosya]).filter(Boolean);
      if (!dosyalar.length) return;
      if (dosyalar.length > 3) {
        addBubble('Bir seferde en fazla 3 fotoğraf gönderebilirsin; ilk 3’ünü gönderiyorum.', 'ai');
        dosyalar = dosyalar.slice(0, 3);
      }
      const soru = input.value.trim();
      input.value = '';
      dugmeyiGuncelle();
      let resimler;
      try {
        durumYaz(tur === 'foto' ? 'fotoğraf hazırlanıyor…' : 'videodan kareler alınıyor…', 'yaziyor');
        resimler = tur === 'foto'
          ? (await Promise.all(dosyalar.map(fotoKucult))).flat()
          : await videoKareleri(dosyalar[0]);
      } catch (err) {
        addBubble(err.message, 'ai');
        durumYaz('Çevrimiçi');
        return;
      }
      const etiket = (tur === 'foto' ? (resimler.length > 1 ? '📷 ' + resimler.length + ' fotoğraf' : '📷 Fotoğraf') : '🎬 Video (' + resimler.length + ' kare)') + (soru ? '\\n' + soru : '');
      const benim = gorselBalonu(resimler[0], etiket);
      durumYaz('yazıyor…', 'yaziyor');
      const balon = yaziyorBalonu();
      try {
        const headers = { 'Content-Type': 'application/json' };
        if (TOKEN_MODU) headers['Authorization'] = 'Bearer ' + (token() || '');
        const res = await fetch('/v1/gorsel', { method: 'POST', headers, body: JSON.stringify(geciciMod ? { tur, resimler, soru, gecici: geciciGecmis.slice(-24) } : { tur, resimler, soru, sohbet: sohbetId }) });
        const data = await res.json().catch(() => ({ reply: 'Görsel gönderilemedi (HTTP ' + res.status + ').' }));
        if (data.sohbet) sohbetiAyarla(data.sohbet);
        balonuDoldur(balon, data.reply || data.hata, etiket);
        if (geciciMod && res.ok && data.reply) geciciGecmis.push(['Sen', '[' + etiket + ']'], ['BÖRÜ', data.reply]);
        benim.querySelector('.tik').classList.add('okundu');
        if (res.ok && data.takip) gorselModu(true);
        durumYaz('Çevrimiçi');
      } catch (err) {
        balonuDoldur(balon, 'Bağlantı hatası: ' + err.message);
        durumYaz('Bağlantı yok', 'yok');
      }
    }
    $('foto-dosya').addEventListener('change', (e) => { gorselGonder(Array.from(e.target.files), 'foto'); e.target.value = ''; });
    $('kamera-dosya').addEventListener('change', (e) => { gorselGonder(Array.from(e.target.files), 'foto'); e.target.value = ''; });
    $('video-dosya').addEventListener('change', (e) => { gorselGonder(e.target.files[0], 'video'); e.target.value = ''; });

    // Sohbetler paneli: eski sohbetler, yeni sohbet, silme
    const panel = $('sohbet-paneli');
    function gunYaz(ts) {
      const d = new Date(String(ts || '').replace(' ', 'T') + 'Z');
      if (isNaN(d)) return '';
      const bugun = new Date(), dun = new Date(Date.now() - 864e5);
      const ayni = (a, b) => a.toDateString() === b.toDateString();
      if (ayni(d, bugun)) return 'Bugün';
      if (ayni(d, dun)) return 'Dün';
      return d.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: d.getFullYear() === bugun.getFullYear() ? undefined : 'numeric', weekday: 'long' });
    }
    function tarihYaz(ts) {
      const d = new Date(String(ts || '').replace(' ', 'T') + 'Z');
      return isNaN(d) ? '' : d.toLocaleString('tr-TR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
    }
    async function paneliAc() {
      menu.classList.remove('acik');
      panel.classList.add('open');
      $('sohbet-ara').value = '';
      projeSeridiniDoldur();
      listeyiDoldur('');
    }
    let araZamanlayici = null;
    $('sohbet-ara').addEventListener('input', () => {
      clearTimeout(araZamanlayici);
      araZamanlayici = setTimeout(() => listeyiDoldur($('sohbet-ara').value.trim()), 250);
    });
    function sohbetIslemi(yazi, baslik, isle) {
      const b = document.createElement('button');
      b.className = 'sohbet-islem'; b.type = 'button'; b.textContent = yazi; b.title = baslik;
      b.setAttribute('aria-label', baslik);
      b.addEventListener('click', isle);
      return b;
    }
    async function listeyiDoldur(aranan) {
      const liste = $('sohbet-listesi');
      liste.textContent = 'Yükleniyor…';
      try {
        const res = await fetch('/v1/sohbetler' + (aranan ? '?ara=' + encodeURIComponent(aranan) : (arsivModu ? '?arsiv=1' : (aktifProje ? '?proje=' + aktifProje : ''))), { headers: basliklar() });
        const data = await res.json();
        if (($('sohbet-ara').value.trim()) !== aranan) return;  // bu arada yeni arama yazıldı
        liste.textContent = '';
        if (!aranan) arsivCipiniGuncelle(data.arsiv_adedi);
        if (!data.sohbetler || !data.sohbetler.length) {
          liste.textContent = aranan ? '"' + aranan + '" geçen sohbet yok.' : (arsivModu ? 'Arşivde sohbet yok.' : (aktifProje ? 'Bu projede henüz sohbet yok. ＋ ile başlat.' : 'Henüz kayıtlı sohbet yok.'));
          return;
        }
        for (const s of data.sohbetler) {
          const satir = document.createElement('div');
          satir.className = 'sohbet-satiri' + (s.id === sohbetId ? ' secili' : '') + (s.sabit ? ' sabit' : '');
          const ac = document.createElement('button');
          ac.className = 'sohbet-ac';
          const b = document.createElement('span'); b.className = 'sohbet-baslik'; b.textContent = (asistanBul(s.asistan) ? asistanBul(s.asistan).emoji + ' ' : '') + s.baslik;
          ac.appendChild(b);
          if (s.eslesme) { const e = document.createElement('span'); e.className = 'sohbet-eslesme'; e.textContent = s.eslesme; ac.appendChild(e); }
          const t = document.createElement('span'); t.className = 'sohbet-tarih'; t.textContent = tarihYaz(s.guncelleme);
          ac.appendChild(t);
          ac.addEventListener('click', async () => { panel.classList.remove('open'); await sohbetiYukle(s.id); });
          const adlandir = sohbetIslemi('✏️', 'Adını değiştir', async () => {
            const yeni = prompt('Sohbetin yeni adı:', s.baslik);
            if (!yeni || !yeni.trim()) return;
            const r = await fetch('/v1/sohbetler/' + s.id, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ baslik: yeni.trim() }) }).catch(() => null);
            if (r && r.ok) listeyiDoldur($('sohbet-ara').value.trim());
          });
          const sabitle = sohbetIslemi(s.sabit ? '📍' : '📌', s.sabit ? 'Sabitlemeyi kaldır' : 'Başa sabitle', async () => {
            const r = await fetch('/v1/sohbetler/' + s.id, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ sabit: !s.sabit }) }).catch(() => null);
            if (r && r.status === 409) { const d = await r.json().catch(() => ({})); alert(d.hata || 'Sabitlenemedi.'); }
            listeyiDoldur($('sohbet-ara').value.trim());
          });
          const paylas = sohbetIslemi('📤', 'Paylaş / dışa aktar', () => sohbetiPaylas(s));
          const sil = sohbetIslemi('🗑', 'Sohbeti sil', async () => {
            if (!confirm('"' + s.baslik + '" silinsin mi?')) return;
            await fetch('/v1/sohbetler/' + s.id, { method: 'DELETE', headers: basliklar() });
            if (s.id === sohbetId) yeniSohbet();
            listeyiDoldur($('sohbet-ara').value.trim());
          });
          const tasi = sohbetIslemi('📁', 'Projeye taşı', () => projeyeTasi(s));
          const arsivle = sohbetIslemi(s.arsiv ? '↩️' : '🗄️', s.arsiv ? 'Arşivden çıkar' : 'Arşivle', async () => {
            const r = await fetch('/v1/sohbetler/' + s.id, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ arsiv: !s.arsiv }) }).catch(() => null);
            if (r && r.ok) listeyiDoldur($('sohbet-ara').value.trim());
          });
          arsivle.classList.add(s.arsiv ? 'arsivden-cikar' : 'arsivle');
          satir.append(ac, sabitle, tasi, adlandir, paylas, arsivle, sil);
          liste.appendChild(satir);
        }
      } catch (e) { liste.textContent = 'Sohbetler yüklenemedi: ' + e.message; }
    }
    async function sohbetiPaylas(s) {
      try {
        const res = await fetch('/v1/sohbetler/' + s.id, { headers: basliklar() });
        if (!res.ok) return;
        const data = await res.json();
        const satirlar = ['# ' + s.baslik, ''];
        for (const m of data.mesajlar) satirlar.push((m.rol === 'Sen' ? '**Sen:** ' : '**BÖRÜ:** ') + m.metin, '');
        satirlar.push('— BÖRÜ ile yapılan sohbet');
        metniPaylas(s.baslik, satirlar.join('\\n'));
      } catch (e) { alert('Sohbet paylaşılamadı: ' + e.message); }
    }
    function metniPaylas(baslik, metin) {
      if (window.BoruAndroid && window.BoruAndroid.paylas) { window.BoruAndroid.paylas(baslik, metin); return; }
      if (navigator.share) { navigator.share({ title: baslik, text: metin }).catch(() => {}); return; }
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([metin], { type: 'text/markdown' }));
      a.download = (baslik.replace(/[^\\wçğıöşüÇĞİÖŞÜ -]+/g, '').trim() || 'sohbet') + '.md';
      document.body.appendChild(a); a.click(); a.remove();
    }
    $('sohbetler-ac').addEventListener('click', paneliAc);
    $('panel-kapat').addEventListener('click', () => panel.classList.remove('open'));
    $('panel-yeni').addEventListener('click', () => { panel.classList.remove('open'); yeniSohbet(); });
    $('yeni-sohbet').addEventListener('click', yeniSohbet);
    panel.addEventListener('click', (e) => { if (e.target === panel) panel.classList.remove('open'); });

    // Açılışta: kaldığın sohbet
    const acilisYuklemesi = (sohbetId && !(TOKEN_MODU && !token()))
      ? sohbetiYukle(sohbetId).then((ok) => { if (!ok) { log.textContent = ''; karsilama(); } })
      : Promise.resolve();

    // Yapay zekâ cevabını bildirme
    const bildirPencere = $('bildir-pencere');
    function bildirKapat() { bildirPencere.classList.remove('open'); bildirilecek = null; }
    $('bildir-vazgec').addEventListener('click', bildirKapat);
    bildirPencere.addEventListener('click', (e) => { if (e.target === bildirPencere) bildirKapat(); });
    for (const b of bildirPencere.querySelectorAll('[data-neden]')) {
      b.addEventListener('click', async () => {
        const hedef = bildirilecek;
        if (!hedef) return;
        const cevap = duzYazi(hedef.balon.querySelector('.metin'));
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

    // Sesli cevap: Android'de telefonun kendi sesi (TextToSpeech), tarayıcıda speechSynthesis
    const SESLI_KEY = 'boru_sesli_oku';
    let sesliOku = localStorage.getItem(SESLI_KEY) === '1';
    let sesliSoru = false;  // soru mikrofonla sorulduysa cevap sesli okunur
    let konusanDugme = null;
    function konusmaMetni(md) {
      return md.split('**Kaynaklar:**')[0]
        .replace(/```[\\s\\S]*?```/g, ' (kod bloğu) ')
        .replace(/https?:\\/\\/\\S+/g, '')
        .replace(/[*_`#>|]/g, '')
        .replace(/^\\s*[-•]\\s+/gm, '')
        .replace(/\\n{2,}/g, '. ')
        .replace(/\\s+/g, ' ')
        .replace(/([.!?:])\\.(\\s|$)/g, '$1$2').trim();
    }
    function sesDugmesiniSifirla() {
      if (konusanDugme) { konusanDugme.textContent = '🔊'; konusanDugme.title = 'Sesli oku'; konusanDugme = null; }
    }
    function sesDurdur() {
      if (window.BoruAndroid && window.BoruAndroid.sus) window.BoruAndroid.sus();
      else if (window.speechSynthesis) speechSynthesis.cancel();
      sesDugmesiniSifirla();
    }
    function seslendir(metin, dugme) {
      sesDurdur();
      const t = konusmaMetni(metin || '');
      if (!t) return;
      if (dugme) { dugme.textContent = '⏹'; dugme.title = 'Okumayı durdur'; konusanDugme = dugme; }
      if (window.BoruAndroid && window.BoruAndroid.konus) { window.BoruAndroid.konus(t); return; }
      if (!window.speechSynthesis) { sesDugmesiniSifirla(); alert('Bu tarayıcı sesli okumayı desteklemiyor.'); return; }
      const u = new SpeechSynthesisUtterance(t);
      u.lang = 'tr-TR';
      u.rate = sesHizi();
      const tr = speechSynthesis.getVoices().find((v) => (v.lang || '').toLowerCase().startsWith('tr'));
      if (tr) u.voice = tr;
      u.onend = () => { if (konusanDugme === dugme) konusmaBitti(); };
      speechSynthesis.speak(u);
    }
    function sesDugmesi(balon, metin) {
      const bilgi = balon.querySelector('.alt-bilgi');
      if (!bilgi || bilgi.querySelector('.ses')) return;
      const sb = document.createElement('button');
      sb.className = 'bildir ses';
      sb.type = 'button';
      sb.textContent = '🔊';
      sb.title = 'Sesli oku';
      sb.setAttribute('aria-label', 'Sesli oku');
      sb.addEventListener('click', () => { if (konusanDugme === sb) sesDurdur(); else seslendir(balon._metin || metin, sb); });
      const once = bilgi.querySelector('.kopyala') || bilgi.querySelector('.bildir');
      bilgi.insertBefore(sb, once ? once.nextSibling : bilgi.firstChild);
    }
    function otomatikSeslendir(balon) {
      const sb = balon.querySelector('.ses');
      if (sb && (sesliOku || sesliSoru)) sb.click();
      sesliSoru = false;
    }

    // Yapay zekâ ayarları: model, web araması, sesli okuma
    const ayarPaneli = $('ayar-paneli');
    async function ayarlariAc() {
      menu.classList.remove('acik');
      ayarPaneli.classList.add('open');
      const govde = $('ayar-govde');
      govde.textContent = 'Yükleniyor…';
      $('sesli-oku').checked = sesliOku;
      const rd = $('resim-anahtar-dugmeler');
      if (!rd.childElementCount) anahtarDugmeleri(rd, null);
      try {
        const res = await fetch('/v1/ayarlar', { headers: basliklar() });
        const a = await res.json();
        govde.textContent = '';
        const anahtarli = a.resim_anahtarli || (window.BoruAndroid && window.BoruAndroid.resimAnahtariVar && window.BoruAndroid.resimAnahtariVar());
        $('resim-anahtar-durum').textContent = anahtarli ? '✓ Resim anahtarı girildi' : 'Anahtar yok: resim çizmek için ücretsiz anahtar gerekiyor (enter.pollinations.ai).';
        if (!a.bulut_hazir) {
          const n = document.createElement('p'); n.className = 'ayar-not';
          n.textContent = 'Bulut anahtarı (Groq) girilmemiş: model ve web araması anahtarla çalışır.';
          govde.appendChild(n);
        }
        const baslik = document.createElement('h3'); baslik.textContent = '🧠 Model'; govde.appendChild(baslik);
        for (const m of a.modeller) {
          const etiket = document.createElement('label'); etiket.className = 'model-satiri';
          const r = document.createElement('input'); r.type = 'radio'; r.name = 'model'; r.value = m.id;
          r.checked = m.id === a.model;
          r.disabled = !a.yonetici || m.mevcut === false;
          r.addEventListener('change', () => ayarKaydet({ model: m.id }));
          const yazi = document.createElement('span');
          const ad = document.createElement('b'); ad.textContent = m.ad;
          const ac = document.createElement('small');
          ac.textContent = m.aciklama + (m.mevcut === false ? ' (bu anahtarla kullanılamıyor)' : '');
          yazi.append(ad, ac);
          etiket.append(r, yazi);
          govde.appendChild(etiket);
        }
        const b2 = document.createElement('h3'); b2.textContent = '🌐 Web araması'; govde.appendChild(b2);
        const sec = document.createElement('select'); sec.id = 'web-arama';
        const adlar = { otomatik: 'Otomatik (güncel sorularda)', komutla: 'Yalnızca "ara:" yazınca', kapali: 'Kapalı' };
        for (const k of a.web_arama_modlari) {
          const o = document.createElement('option'); o.value = k; o.textContent = adlar[k] || k;
          o.selected = k === a.web_arama; sec.appendChild(o);
        }
        sec.disabled = !a.yonetici;
        sec.addEventListener('change', () => ayarKaydet({ web_arama: sec.value }));
        govde.appendChild(sec);
        const b3 = document.createElement('h3'); b3.textContent = '💡 Devam önerileri'; govde.appendChild(b3);
        const oe = document.createElement('label'); oe.className = 'model-satiri';
        const ok = document.createElement('input'); ok.type = 'checkbox'; ok.id = 'oneri-ayar';
        ok.checked = a.oneriler !== 'kapali'; ok.disabled = !a.yonetici;
        ok.addEventListener('change', () => ayarKaydet({ oneriler: ok.checked ? 'acik' : 'kapali' }));
        const oy = document.createElement('span'); oy.textContent = 'Cevabın altında sorabileceğin 3 kısa soru öner';
        oe.append(ok, oy); govde.appendChild(oe);
        const b4 = document.createElement('h3'); b4.textContent = '🧠 Önceki sohbetler'; govde.appendChild(b4);
        const ge = document.createElement('label'); ge.className = 'model-satiri';
        const gk = document.createElement('input'); gk.type = 'checkbox'; gk.id = 'gecmis-ayar';
        gk.checked = a.gecmis_sohbet !== 'kapali'; gk.disabled = !a.yonetici;
        gk.addEventListener('change', () => ayarKaydet({ gecmis_sohbet: gk.checked ? 'acik' : 'kapali' }));
        const gy = document.createElement('span'); gy.textContent = '“Geçen sefer…”, “daha önce sormuştum” dediğimde önceki sohbetlerime bakıp hatırlasın';
        ge.append(gk, gy); govde.appendChild(ge);
        hafizaBolumu(a);
        talimatBolumu();
        hatirlaticiBolumu();
        gorevBolumu();
        if (!a.yonetici) {
          const n = document.createElement('p'); n.className = 'ayar-not';
          n.textContent = 'Model, web araması ve hafıza ayarını yalnızca BÖRÜ’nün sahibi değiştirebilir.';
          govde.appendChild(n);
        }
      } catch (e) { govde.textContent = 'Ayarlar yüklenemedi: ' + e.message; }
    }
    // Kişisel hafıza bölümü (ayarlar paneli)
    function hafizaBolumu(a) {
      const kutu = $('hafiza-govde');
      kutu.textContent = '';
      const sec = document.createElement('select');
      const adlar = { otomatik: 'Otomatik: sohbetten öğrensin', elle: 'Yalnızca "hatırla:" deyince', kapali: 'Kapalı (hatırladıklarını kullanmaz)' };
      for (const k of (a.kisisel_hafiza_modlari || ['otomatik', 'elle', 'kapali'])) {
        const o = document.createElement('option'); o.value = k; o.textContent = adlar[k] || k;
        o.selected = k === a.kisisel_hafiza; sec.appendChild(o);
      }
      sec.disabled = !a.yonetici;
      sec.addEventListener('change', () => ayarKaydet({ kisisel_hafiza: sec.value }));
      const not = document.createElement('p'); not.className = 'ayar-not';
      not.textContent = 'Kendinden bahsettiğinde (işin, şehrin, ilgi alanların, tercihlerin…) BÖRÜ bunları hatırlar ve sonraki sohbetlerde kullanır. Bilgiler yalnızca bu cihazda durur; şifre, kart ve kimlik numarası asla saklanmaz.';
      const liste = document.createElement('div'); liste.id = 'hafiza-liste';
      const ekle = document.createElement('div'); ekle.className = 'hafiza-ekle';
      const yeni = document.createElement('input'); yeni.maxLength = 200; yeni.placeholder = 'Ör. Kahveyi şekersiz içerim';
      const ekleDugme = document.createElement('button'); ekleDugme.type = 'button'; ekleDugme.textContent = 'Ekle';
      ekle.append(yeni, ekleDugme);
      const hepsi = document.createElement('button'); hepsi.type = 'button'; hepsi.className = 'hafiza-sil-hepsi'; hepsi.textContent = '🗑 Hepsini sil';
      const durum = document.createElement('p'); durum.className = 'ayar-not hafiza-durum';
      kutu.append(sec, not, liste, ekle, durum, hepsi);
      async function istek(yol, yontem, govde) {
        const res = await fetch(yol, { method: yontem, headers: basliklar(), body: govde ? JSON.stringify(govde) : undefined });
        const d = await res.json().catch(() => ({}));
        if (!res.ok) durum.textContent = d.hata || ('İşlem yapılamadı (HTTP ' + res.status + ')');
        else durum.textContent = '';
        return res.ok;
      }
      async function doldur() {
        liste.textContent = 'Yükleniyor…';
        try {
          const res = await fetch('/v1/hafiza', { headers: basliklar() });
          const d = await res.json();
          liste.textContent = '';
          hepsi.style.display = d.bilgiler.length ? '' : 'none';
          if (!d.bilgiler.length) { liste.textContent = 'Henüz senin hakkında bir şey hatırlamıyorum.'; return; }
          for (const b of d.bilgiler.slice().reverse()) {
            const satir = document.createElement('div'); satir.className = 'hafiza-satiri';
            const yazi = document.createElement('span'); yazi.textContent = b.metin;
            const kaynak = document.createElement('small');
            kaynak.textContent = b.kaynak === 'otomatik' ? 'sohbetten öğrendi' : 'sen ekledin';
            yazi.appendChild(kaynak);
            const duzelt = document.createElement('button'); duzelt.type = 'button'; duzelt.textContent = '✏️'; duzelt.title = 'Düzelt';
            duzelt.addEventListener('click', async () => {
              const m = prompt('Bilgiyi düzelt:', b.metin);
              if (m && m.trim() && m.trim() !== b.metin && await istek('/v1/hafiza/' + b.id, 'PATCH', { metin: m.trim() })) doldur();
            });
            const sil = document.createElement('button'); sil.type = 'button'; sil.textContent = '✕'; sil.title = 'Unut';
            sil.addEventListener('click', async () => { if (await istek('/v1/hafiza/' + b.id, 'DELETE')) doldur(); });
            satir.append(yazi, duzelt, sil);
            liste.appendChild(satir);
          }
        } catch (e) { liste.textContent = 'Hafıza yüklenemedi: ' + e.message; }
      }
      const ekleIslem = async () => {
        const m = yeni.value.trim();
        if (!m) return;
        if (await istek('/v1/hafiza', 'POST', { metin: m })) { yeni.value = ''; doldur(); }
      };
      ekleDugme.addEventListener('click', ekleIslem);
      yeni.addEventListener('keydown', (e) => { if (e.key === 'Enter') ekleIslem(); });
      hepsi.addEventListener('click', async () => {
        if (confirm('BÖRÜ’nün senin hakkında hatırladığı her şey silinsin mi?') && await istek('/v1/hafiza', 'DELETE')) doldur();
      });
      doldur();
    }
    async function ayarKaydet(degisen) {
      const durum = $('ayar-durum');
      durum.textContent = 'Kaydediliyor…';
      try {
        const res = await fetch('/v1/ayarlar', { method: 'POST', headers: basliklar(), body: JSON.stringify(degisen) });
        const data = await res.json().catch(() => ({}));
        durum.textContent = res.ok ? 'Kaydedildi ✓' : (data.hata || ('Kaydedilemedi (HTTP ' + res.status + ')'));
      } catch (e) { durum.textContent = 'Bağlantı hatası: ' + e.message; }
    }
    $('ayarlar-ac').addEventListener('click', ayarlariAc);
    $('ayar-kapat').addEventListener('click', () => ayarPaneli.classList.remove('open'));
    ayarPaneli.addEventListener('click', (e) => { if (e.target === ayarPaneli) ayarPaneli.classList.remove('open'); });
    $('sesli-oku').addEventListener('change', (e) => {
      sesliOku = e.target.checked;
      localStorage.setItem(SESLI_KEY, sesliOku ? '1' : '0');
      if (!sesliOku) sesDurdur();
    });

    // Belge (PDF, Word, metin): sohbete eklenir, sonraki sorular da belgeye göre cevaplanır
    const BELGE_AZAMI = 10 * 1024 * 1024;
    let belgeVar = false;
    function belgeModu(var_) { belgeVar = var_; yerTutucu(); }
    function yerTutucu() {
      input.placeholder = gorselTakip ? 'Fotoğrafa soru sor...' : (belgeVar ? 'Belgeye soru sor...' : 'Mesaj yaz...');
    }
    function dosyaOku(dosya) {
      return new Promise((tamam, hata) => {
        const r = new FileReader();
        r.onload = () => tamam(String(r.result).split(',', 2)[1] || '');
        r.onerror = () => hata(new Error('Dosya okunamadı'));
        r.readAsDataURL(dosya);
      });
    }
    async function tekBelge(dosya, soru, sessiz) {
      const veri = await dosyaOku(dosya);
      const govde = (ek) => JSON.stringify(Object.assign({ ad: dosya.name, soru, sohbet: sohbetId, sessiz }, ek));
      let res = await fetch('/v1/belge', { method: 'POST', headers: basliklar(), body: govde({ veri }) });
      let data = await res.json().catch(() => ({ reply: 'Belge gönderilemedi (HTTP ' + res.status + ').' }));
      if (res.status === 422 && data.taranmis) {
        // Sayfalar resim: telefonda resme çevir, görsel modelle okut (OCR)
        let sayfalar = [];
        if (window.BoruAndroid && window.BoruAndroid.pdfSayfalari) {
          durumYaz('sayfalar resimden okunuyor…', 'yaziyor');
          await new Promise((r) => setTimeout(r, 30));  // durum yazısı görünsün
          try { sayfalar = JSON.parse(window.BoruAndroid.pdfSayfalari(veri) || '[]'); } catch (e) { sayfalar = []; }
        }
        if (sayfalar.length) {
          res = await fetch('/v1/belge', { method: 'POST', headers: basliklar(), body: govde({ sayfalar }) });
          data = await res.json().catch(() => ({ reply: 'Sayfalar gönderilemedi (HTTP ' + res.status + ').' }));
        } else {
          data = { reply: data.hata + ' Bu PDF’i okuyabilmem için sayfaların ekran görüntüsünü 📎 → Fotoğraf ile gönderebilirsin.' };
        }
      }
      if (data.sohbet) sohbetiAyarla(data.sohbet);
      if (res.ok) belgeModu(true);
      return { ok: res.ok, data };
    }
    const AZAMI_DOSYA = 5;
    async function belgeGonder(dosyalar) {
      onerileriKaldir();
      dosyalar = Array.from(dosyalar || []).filter(Boolean);
      if (!dosyalar.length) return;
      const zipler = dosyalar.filter((d) => /\\.zip$/i.test(d.name));
      if (zipler.length) {
        await kodProjesiGonder(zipler[0]);
        dosyalar = dosyalar.filter((d) => !/\\.zip$/i.test(d.name));
        if (!dosyalar.length) return;
      }
      if (geciciMod) {
        addBubble('🕶️ Geçici sohbette belge eklenemez, çünkü belgeler sohbete kaydedilir. Belge için geçici sohbetten çık (✕).', 'ai');
        return;
      }
      if (dosyalar.length > AZAMI_DOSYA) {
        addBubble('Bir seferde en fazla ' + AZAMI_DOSYA + ' belge ekleyebilirsin; ilk ' + AZAMI_DOSYA + ' tanesini ekliyorum.', 'ai');
        dosyalar = dosyalar.slice(0, AZAMI_DOSYA);
      }
      const buyuk = dosyalar.find((d) => d.size > BELGE_AZAMI);
      if (buyuk) { addBubble(buyuk.name + ' çok büyük (en fazla 10 MB).', 'ai'); return; }
      const soru = input.value.trim();
      input.value = '';
      dugmeyiGuncelle();
      gorselModu(false);
      const etiket = dosyalar.map((d) => '📄 ' + d.name).join('\\n') + (soru ? '\\n' + soru : '');
      const benim = addBubble(etiket, 'user');
      const balon = yaziyorBalonu();
      const hatalar = [];
      let son = null;
      try {
        for (let i = 0; i < dosyalar.length; i++) {
          const sonuncu = i === dosyalar.length - 1;
          durumYaz(dosyalar.length > 1 ? 'belge okunuyor (' + (i + 1) + '/' + dosyalar.length + ')…' : 'belge okunuyor…', 'yaziyor');
          const r = await tekBelge(dosyalar[i], sonuncu ? soru : '', !sonuncu);
          if (sonuncu) son = r;
          else if (!r.ok) hatalar.push(dosyalar[i].name + ': ' + (r.data.hata || r.data.reply || 'eklenemedi'));
        }
        let metin = (son.data.reply || son.data.hata) || 'Cevap alınamadı.';
        if (hatalar.length) metin = 'Eklenemeyen belgeler:\\n' + hatalar.map((h) => '- ' + h).join('\\n') + '\\n\\n' + metin;
        balonuDoldur(balon, metin, etiket);
        if (son.ok) benim.querySelector('.tik').classList.add('okundu');
        durumYaz('Çevrimiçi');
      } catch (err) {
        balonuDoldur(balon, 'Bağlantı hatası: ' + err.message);
        durumYaz('Bağlantı yok', 'yok');
      }
    }
    // 📦 Kod projesi: zip yükle → yapılacaklar listesi → uygula → zip / APK teslim
    const PROJE_AZAMI = 12 * 1024 * 1024;
    let projeIzleyici = null;
    function projeDugmesi(kutu, yazi, is) {
      const b = document.createElement('button');
      b.className = 'oneri'; b.type = 'button'; b.textContent = yazi;
      b.addEventListener('click', is);
      kutu.appendChild(b);
      return b;
    }
    async function kodProjesiGonder(dosya) {
      if (geciciMod) { addBubble('🕶️ Geçici sohbette proje yüklenemez; geçici sohbetten çık (✕).', 'ai'); return; }
      if (dosya.size > PROJE_AZAMI) {
        addBubble(dosya.name + ' çok büyük (en fazla 12 MB). build, .gradle ve node_modules klasörlerini çıkarıp yeniden sıkıştır.', 'ai');
        return;
      }
      const soru = input.value.trim();
      input.value = '';
      dugmeyiGuncelle();
      gorselModu(false);
      const etiket = '📦 ' + dosya.name + (soru ? '\\n' + soru : '');
      const benim = addBubble(etiket, 'user');
      const balon = yaziyorBalonu();
      durumYaz('proje inceleniyor…', 'yaziyor');
      try {
        const veri = await dosyaOku(dosya);
        const res = await fetch('/v1/kod-proje', { method: 'POST', headers: basliklar(), body: JSON.stringify({ ad: dosya.name, veri, soru, sohbet: sohbetId }) });
        const d = await res.json().catch(() => ({ reply: 'Proje gönderilemedi (HTTP ' + res.status + ').' }));
        if (d.sohbet) sohbetiAyarla(d.sohbet);
        balonuDoldur(balon, d.reply || d.hata || 'Cevap alınamadı.', etiket);
        if (res.ok) { benim.querySelector('.tik').classList.add('okundu'); belgeModu(true); }
        kodProjesiOlaylari(balon, d);
        durumYaz('Çevrimiçi');
      } catch (e) {
        balonuDoldur(balon, 'Bağlantı hatası: ' + e.message);
        durumYaz('Bağlantı yok', 'yok');
      }
    }
    async function projeKomut(komut, arg) {
      if (!sohbetId) return;
      const balon = yaziyorBalonu();
      try {
        const res = await fetch('/v1/kod-proje/' + sohbetId + '/komut', { method: 'POST', headers: basliklar(), body: JSON.stringify({ komut, arg }) });
        const d = await res.json().catch(() => ({ reply: 'İstek başarısız (HTTP ' + res.status + ').' }));
        balonuDoldur(balon, d.reply || d.hata || 'Cevap alınamadı.');
        kodProjesiOlaylari(balon, d);
      } catch (e) { balonuDoldur(balon, 'Bağlantı hatası: ' + e.message); }
    }
    async function projeIndir(tur) {
      if (!sohbetId) return;
      durumYaz(tur === 'apk' ? 'APK hazırlanıyor…' : (tur === 'imza' ? 'İmza anahtarı hazırlanıyor…' : 'zip hazırlanıyor…'), 'yaziyor');
      try {
        const res = await fetch('/v1/kod-proje/' + sohbetId + '/indir?tur=' + tur, { headers: basliklar() });
        const d = await res.json().catch(() => ({ hata: 'HTTP ' + res.status }));
        if (!res.ok) { addBubble(d.hata || 'İndirilemedi.', 'ai'); return; }
        let sonuc = 'indirildi';
        if (window.BoruAndroid && window.BoruAndroid.dosyaKaydetB64) {
          sonuc = window.BoruAndroid.dosyaKaydetB64(d.ad, d.mime, d.veri);
        } else {
          const bayt = Uint8Array.from(atob(d.veri), (c) => c.charCodeAt(0));
          const a = document.createElement('a');
          a.href = URL.createObjectURL(new Blob([bayt], { type: d.mime }));
          a.download = d.ad;
          document.body.appendChild(a); a.click(); a.remove();
        }
        if (String(sonuc).startsWith('hata')) { addBubble('Kaydedilemedi: ' + String(sonuc).slice(5), 'ai'); return; }
        const kurulur = tur === 'apk' && window.BoruAndroid && window.BoruAndroid.apkKurulabilir && window.BoruAndroid.apkKurulabilir();
        const balon = addBubble('✅ **' + d.ad + '** İndirilenler (Download) klasörüne kaydedildi.' + (kurulur
          ? ' Kurulum ekranını açıyorum; açılmazsa aşağıdaki düğmeye bas.'
          : (tur === 'apk' ? ' Dosyalar uygulamasından açıp kurabilirsin (bilinmeyen kaynaklardan yüklemeye izin vermen gerekebilir).' : '')), 'ai');
        if (kurulur) {
          const kutu = document.createElement('div');
          kutu.className = 'oneriler';
          projeDugmesi(kutu, '📲 Şimdi kur', () => window.BoruAndroid.apkKur());
          if (balon && balon.appendChild) { balon.appendChild(kutu); scrollBottom(); }
          window.BoruAndroid.apkKur();
        }
      } catch (e) {
        addBubble('İndirme hatası: ' + e.message, 'ai');
      } finally { durumYaz('Çevrimiçi'); }
    }
    function kodProjesiOlaylari(balon, son) {
      if (!son || !balon) return;
      if (son.kod_projesi_indir) projeIndir(son.kod_projesi_indir);
      const kutu = document.createElement('div');
      kutu.className = 'oneriler';
      if (son.zip_sec) projeDugmesi(kutu, '📦 Zip dosyasını seç', () => $('belge-dosya').click());
      if (son.kod_projesi && !son.kod_projesi_is) {
        projeDugmesi(kutu, '🚀 Hepsini uygula', () => { kutu.remove(); projeKomut('hepsi'); });
        projeDugmesi(kutu, '📦 Zip olarak ver', () => projeKomut('zip'));
        if (son.kod_projesi.tur === 'android') projeDugmesi(kutu, '📲 APK yap', () => projeKomut('apk'));
        if (son.kod_projesi.tur === 'android') projeDugmesi(kutu, '🔏 İmzalı APK', () => projeKomut('imzali'));
        if (['python', 'node', 'android'].includes(son.kod_projesi.tur)) projeDugmesi(kutu, '🧪 Testleri çalıştır', () => projeKomut('test'));
        if (son.kod_projesi.depo) projeDugmesi(kutu, '🔀 PR aç', () => projeKomut('pr'));
      }
      if (son.kod_projesi_onay === 'pr') {
        projeDugmesi(kutu, '✅ Onaylıyorum, PR aç', () => { kutu.remove(); projeKomut('pr_onay'); });
        projeDugmesi(kutu, 'Vazgeç', () => kutu.remove());
      }
      if (son.kod_projesi_onay === 'imzali') {
        projeDugmesi(kutu, '✅ Onaylıyorum, imzalı derle', () => { kutu.remove(); projeKomut('imzali_onay'); });
        projeDugmesi(kutu, 'Vazgeç', () => kutu.remove());
      }
      if (son.kod_projesi_onay === 'test') {
        projeDugmesi(kutu, '✅ Onaylıyorum, test et', () => { kutu.remove(); projeKomut('test_onay'); });
        projeDugmesi(kutu, 'Vazgeç', () => kutu.remove());
      }
      if (son.kod_projesi_onay === 'apk') {
        projeDugmesi(kutu, '✅ Onaylıyorum, derle', () => { kutu.remove(); projeKomut('apk_onay'); });
        projeDugmesi(kutu, 'Vazgeç', () => kutu.remove());
      }
      if (son.github_anahtar && window.BoruAndroid && window.BoruAndroid.githubAnahtari) {
        projeDugmesi(kutu, '🔑 GitHub anahtarını ekle', () => window.BoruAndroid.githubAnahtari());
      }
      if (kutu.children.length) { balon.appendChild(kutu); scrollBottom(); }
      if (son.kod_projesi_is) projeIsiniIzle();
    }
    function projeIsiniIzle() {
      if (projeIzleyici || !sohbetId) return;
      const sid = sohbetId;
      projeIzleyici = setInterval(async () => {
        try {
          const res = await fetch('/v1/kod-proje/' + sid + '/is', { headers: basliklar() });
          const d = await res.json();
          if (d.durum === 'calisiyor') { if (sid === sohbetId) durumYaz(d.adim || 'çalışıyor…', 'yaziyor'); return; }
          clearInterval(projeIzleyici); projeIzleyici = null;
          durumYaz('Çevrimiçi');
          if ((d.durum === 'bitti' || d.durum === 'hata') && d.sonuc && sid === sohbetId) {
            const balon = yaziyorBalonu();
            balonuDoldur(balon, d.sonuc);
            const kutu = document.createElement('div');
            kutu.className = 'oneriler';
            if (d.tur === 'apk' && d.apk) projeDugmesi(kutu, '📲 APK’yı indir', () => projeIndir('apk'));
            if (d.tur === 'apk' && d.apk && String(d.sonuc).includes('İmzalı APK hazır')) projeDugmesi(kutu, '🔑 İmza anahtarını yedekle', () => projeIndir('imza'));
            if (d.tur === 'uygula' || d.tur === 'test') {
              projeDugmesi(kutu, '📦 Zip olarak ver', () => projeIndir('zip'));
              projeDugmesi(kutu, '↩️ Geri al', () => projeKomut('geri'));
            }
            if (kutu.children.length) { balon.appendChild(kutu); scrollBottom(); }
          }
        } catch (e) { /* bağlantı koptu: bir sonraki turda yeniden sor */ }
      }, 2500);
    }
    $('belge-ekle').addEventListener('click', () => { ekleMenu.classList.remove('acik'); $('belge-dosya').click(); });
    $('belge-dosya').addEventListener('change', (e) => { belgeGonder(e.target.files); e.target.value = ''; });

    // Resim çizme: "çiz: tarif" ya da 📎 → 🎨 Resim çiz
    function resmiKaydet(veriUrl) {
      if (window.BoruAndroid && window.BoruAndroid.resimKaydet) { window.BoruAndroid.resimKaydet(veriUrl); return; }
      const a = document.createElement('a');
      a.href = veriUrl; a.download = 'boru-resim.' + (veriUrl.split(';')[0].split('/')[1] || 'jpg');
      document.body.appendChild(a); a.click(); a.remove();
    }
    // Resim arka planda çizilir: bu sırada yazmaya ve sormaya devam edebilirsin
    const RESIM_SINIRI = 130000;  // ms; sunucu en fazla ~100 sn bekler
    async function resimCiz(tarif, kaynak) {
      onerileriKaldir();
      tarif = tarif.trim();
      if (!tarif) return;
      const benim = addBubble((kaynak ? '🖼️ ' : '🎨 ') + tarif, 'user');
      const balon = addBubble('', 'ai');
      const metin = balon.querySelector('.metin');
      balon.querySelector('.alt-bilgi').style.display = 'none';
      const durum = document.createElement('span');
      const vazgec = document.createElement('button');
      vazgec.type = 'button'; vazgec.className = 'vazgec'; vazgec.textContent = 'Vazgeç';
      metin.append(durum, document.createTextNode(' '), vazgec);
      const baslangic = Date.now();
      const sayac = () => { durum.textContent = '🎨 Çiziyorum… ' + Math.round((Date.now() - baslangic) / 1000) + ' sn'; };
      sayac();
      const zamanlayici = setInterval(sayac, 1000);
      const iptal = new AbortController();
      let vazgecildi = false;
      vazgec.addEventListener('click', () => { vazgecildi = true; iptal.abort(); });
      const sinir = setTimeout(() => iptal.abort(), RESIM_SINIRI);
      const bitir = () => { clearInterval(zamanlayici); clearTimeout(sinir); metin.textContent = ''; };
      try {
        const res = await fetch('/v1/resim', { method: 'POST', headers: basliklar(), signal: iptal.signal, body: JSON.stringify({ tarif, sohbet: geciciMod ? undefined : sohbetId, kaynak: kaynak ? true : undefined }) });
        const data = await res.json().catch(() => ({ hata: 'Resim alınamadı (HTTP ' + res.status + ').' }));
        bitir();
        if (data.sohbet && balon.isConnected && !sohbetId) sohbetiAyarla(data.sohbet);
        if (data.resim && data.resim.startsWith('data:image/')) {
          balonuDoldur(balon, kaynak ? 'Fotoğrafına bakarak çizdim 🖼️\\n\\n(Fotoğrafın kendisi düzenlenmedi; ona benzeyen yeni bir resim çizildi)' : 'İşte çizdiğim resim 🎨', 'çiz: ' + tarif);
          const img = document.createElement('img');
          img.className = 'uretilen';
          img.alt = tarif;
          img.src = data.resim;
          balon.insertBefore(img, balon.firstChild);
          const kaydet = document.createElement('button');
          kaydet.className = 'bildir kaydet'; kaydet.type = 'button'; kaydet.textContent = '⬇ Kaydet';
          kaydet.title = 'Resmi kaydet';
          kaydet.addEventListener('click', () => resmiKaydet(data.resim));
          const bilgi = balon.querySelector('.alt-bilgi');
          bilgi.insertBefore(kaydet, bilgi.querySelector('.ses') || null);
          benim.querySelector('.tik').classList.add('okundu');
          img.addEventListener('load', scrollBottom);
        } else {
          balonuDoldur(balon, data.hata || 'Resim çizilemedi.');
          if (data.anahtar_gerekli) anahtarRehberi(balon, tarif);
        }
      } catch (err) {
        bitir();
        if (err.name === 'AbortError') {
          balonuDoldur(balon, vazgecildi ? '(Resim çizmekten vazgeçildi)' : 'Resim servisleri çok yavaş yanıt veriyor; biraz sonra tekrar dene. Uygulama menüsünden ücretsiz bir resim anahtarı (Pollinations) girersen daha hızlı olur.');
        } else {
          balonuDoldur(balon, 'Bağlantı hatası: ' + err.message);
        }
      }
    }
    // Resim anahtarı rehberi: anahtarsız servisler kapandığında adım adım yol gösterir
    const ANAHTAR_SAYFASI = 'https://enter.pollinations.ai';
    function anahtarDugmeleri(kutu, tarif) {
      const al = document.createElement('a');
      al.className = 'rehber-dugme'; al.href = ANAHTAR_SAYFASI; al.target = '_blank'; al.rel = 'noopener';
      al.textContent = '🔑 Anahtar al';
      kutu.appendChild(al);
      if (window.BoruAndroid && window.BoruAndroid.resimAnahtari) {
        const gir = document.createElement('button');
        gir.type = 'button'; gir.className = 'rehber-dugme anahtar-gir'; gir.textContent = '📋 Anahtarı gir';
        gir.addEventListener('click', () => window.BoruAndroid.resimAnahtari());
        kutu.appendChild(gir);
      } else {
        const not = document.createElement('small');
        not.textContent = 'Sunucuda: .env dosyasına BORU_RESIM_ANAHTARI=sk_... ekleyip yeniden başlat.';
        kutu.appendChild(not);
      }
      if (tarif) {
        const yine = document.createElement('button');
        yine.type = 'button'; yine.className = 'rehber-dugme'; yine.textContent = '🔄 Tekrar dene';
        yine.addEventListener('click', () => resimCiz(tarif));
        kutu.appendChild(yine);
      }
    }
    function anahtarRehberi(balon, tarif) {
      const r = document.createElement('div');
      r.className = 'rehber';
      const b = document.createElement('b');
      b.textContent = 'Resim çizmek için ücretsiz bir anahtar gerekiyor (1-2 dakika):';
      const ol = document.createElement('ol');
      for (const adim of [
        '"🔑 Anahtar al"a bas, açılan sayfada giriş yap (GitHub ya da Google ile).',
        '"Oluştur"a bas; açılan pencerede sk_ ile başlayan anahtarın TAMAMINI hemen kopyala (yalnızca bir kez gösterilir).',
        'Buraya dön, "📋 Anahtarı gir"e bas, yapıştır ve Kaydet’e dokun.',
        '"🔄 Tekrar dene"ye bas.',
      ]) { const li = document.createElement('li'); li.textContent = adim; ol.appendChild(li); }
      const dugmeler = document.createElement('div');
      dugmeler.className = 'rehber-dugmeler';
      anahtarDugmeleri(dugmeler, tarif);
      r.append(b, ol, dugmeler);
      balon.insertBefore(r, balon.querySelector('.ipucu'));
      scrollBottom();
    }
    window.__boruAnahtarKaydedildi = (tercih, var_) => {
      if (tercih !== 'resim_key') return;
      for (const g of document.querySelectorAll('.anahtar-gir')) g.textContent = var_ ? '✓ Anahtar kaydedildi' : '📋 Anahtarı gir';
      const d = $('resim-anahtar-durum');
      if (d) d.textContent = var_ ? '✓ Resim anahtarı girildi' : 'Anahtar yok: resim çizmek için ücretsiz anahtar gerekiyor.';
    };

    // Sesli sohbet: dinle → cevapla → sesli oku → yeniden dinle ("Bitir"e kadar)
    const sesliMod = $('sesli-mod');
    let sesliAcik = false, sesliBekliyor = false;
    function sesliDurum(sinif, yazi) { sesliMod.className = 'open' + (sinif ? ' ' + sinif : ''); $('sesli-durum').textContent = yazi; }
    function sesTanimaVar() { return !!(window.SpeechRecognition || window.webkitSpeechRecognition); }
    function sesliBaslat() {
      ekleMenu.classList.remove('acik');
      menu.classList.remove('acik');
      if (!sesTanimaVar()) { alert('Bu tarayıcı ses tanımayı desteklemiyor. Chrome ya da BÖRÜ uygulamasını kullan.'); return; }
      sesliAcik = true;
      $('sesli-son').textContent = '';
      sesDurdur();
      sesliDinle();
    }
    function sesliBitir() {
      sesliAcik = false;
      sesliBekliyor = false;
      sesliMod.className = '';
      sesDurdur();
    }
    function sesliDinle() {
      if (!sesliAcik) return;
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      const r = new SR();
      r.lang = 'tr-TR'; r.interimResults = false; r.maxAlternatives = 1;
      let duydu = false;
      r.onresult = async (event) => {
        duydu = true;
        const t = String(event.results[0][0].transcript || '').trim();
        if (!sesliAcik) return;
        if (!t) { sesliDurum('', 'Seni duyamadım. Konuşmak için halkaya dokun.'); return; }
        if (/^(bitir|kapat|bitti|sesli sohbeti kapat)[.!]?$/i.test(t)) { sesliBitir(); return; }
        $('sesli-son').textContent = '“' + t + '”';
        sesliDurum('dusunuyor', 'Düşünüyorum…');
        if (aktifAkis) aktifAkis.abort();
        sesliSoru = true;
        await send(t);
        if (!sesliAcik) return;
        if (konusanDugme) { sesliBekliyor = true; sesliDurum('konusuyor', 'Konuşuyorum… (sözümü kesmek için dokun)'); }
        else setTimeout(sesliDinle, 400);
      };
      r.onerror = (event) => {
        if (duydu || !sesliAcik) return;
        if (event.error === 'no-speech') sesliDurum('', 'Seni duyamadım. Konuşmak için halkaya dokun.');
        else sesliBitir();
      };
      sesliDurum('dinliyor', 'Dinliyorum… konuş');
      try { r.start(); } catch (e) { sesliBitir(); }
    }
    function konusmaBitti() {
      sesDugmesiniSifirla();
      if (sesliAcik && sesliBekliyor) { sesliBekliyor = false; setTimeout(sesliDinle, 350); }
    }
    window.__boruSesBitti = konusmaBitti;  // Android okuma bitince çağırır
    $('sesli-halka').addEventListener('click', () => {
      if (!sesliAcik) return;
      if (sesliMod.classList.contains('konusuyor')) {
        sesliBekliyor = false;
        sesDurdur();
        setTimeout(sesliDinle, 350);
      } else if (!sesliMod.classList.contains('dinliyor') && !sesliMod.classList.contains('dusunuyor')) {
        sesliDinle();
      }
    });
    $('sesli-bitir').addEventListener('click', sesliBitir);
    $('sesli-sohbet').addEventListener('click', sesliBaslat);

    // Hatırlatıcılar: telefonda AlarmManager bildirimi, tarayıcıda sayfa açıkken bildirim
    const tarayiciAlarmlari = {};
    function tarayiciBildirimi(h) {
      const kalan = h.zaman_ms - Date.now();
      if (kalan <= 0 || kalan > 2147483000) return;
      clearTimeout(tarayiciAlarmlari[h.id]);
      tarayiciAlarmlari[h.id] = setTimeout(() => {
        delete tarayiciAlarmlari[h.id];
        const yazi = h.metin || 'Hatırlatma zamanı geldi.';
        if (window.Notification && Notification.permission === 'granted') new Notification('⏰ BÖRÜ hatırlatıyor', { body: yazi });
        addBubble('⏰ Hatırlatma: ' + yazi, 'ai');
      }, kalan);
    }
    function hatirlaticiKur(h) {
      if (window.BoruAndroid && window.BoruAndroid.hatirlat) { window.BoruAndroid.hatirlat(h.id, h.zaman_ms, h.metin || ''); return; }
      if (window.Notification && Notification.permission === 'default') Notification.requestPermission().catch(() => {});
      tarayiciBildirimi(h);
    }
    function hatirlaticiIptal(id) {
      if (window.BoruAndroid && window.BoruAndroid.hatirlaticiIptal) window.BoruAndroid.hatirlaticiIptal(id);
      clearTimeout(tarayiciAlarmlari[id]); delete tarayiciAlarmlari[id];
    }
    function hatirlaticiOlaylari(son) {
      if (!son) return;
      if (son.hatirlatici) hatirlaticiKur(son.hatirlatici);
      if (son.hatirlatici_iptal) hatirlaticiIptal(son.hatirlatici_iptal);
    }
    async function hatirlaticilariGetir() {
      const res = await fetch('/v1/hatirlaticilar', { headers: basliklar() });
      if (!res.ok) return null;
      return (await res.json()).hatirlaticilar || [];
    }
    async function hatirlaticilariEsitle() {
      try {
        const liste = await hatirlaticilariGetir();
        if (!liste) return;
        if (window.BoruAndroid && window.BoruAndroid.hatirlaticilariEsitle) window.BoruAndroid.hatirlaticilariEsitle(JSON.stringify(liste));
        else liste.forEach(tarayiciBildirimi);
      } catch (e) { /* çevrimdışı: telefon kendi kayıtlı alarmlarını tutar */ }
    }
    if (!(TOKEN_MODU && !token())) hatirlaticilariEsitle();

    // Ayarlar: cevap tarzı (özel talimat) ve bekleyen hatırlatıcılar
    async function talimatBolumu() {
      const alan = $('talimat'), durum = $('talimat-durum');
      durum.textContent = '';
      try {
        const res = await fetch('/v1/talimat', { headers: basliklar() });
        const d = await res.json();
        alan.value = d.metin || '';
      } catch (e) { durum.textContent = 'Yüklenemedi: ' + e.message; }
    }
    $('talimat-kaydet').addEventListener('click', async () => {
      const durum = $('talimat-durum');
      durum.textContent = 'Kaydediliyor…';
      try {
        const res = await fetch('/v1/talimat', { method: 'PUT', headers: basliklar(), body: JSON.stringify({ metin: $('talimat').value }) });
        const d = await res.json().catch(() => ({}));
        durum.textContent = res.ok ? (d.metin ? 'Kaydedildi ✓ Sonraki cevaplardan itibaren geçerli.' : 'Temizlendi ✓') : (d.hata || 'Kaydedilemedi');
      } catch (e) { durum.textContent = 'Bağlantı hatası: ' + e.message; }
    });
    function zamanYaz(ms) {
      const d = new Date(ms), bugun = new Date();
      const yarin = new Date(); yarin.setDate(bugun.getDate() + 1);
      const saat = d.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
      if (d.toDateString() === bugun.toDateString()) return 'Bugün ' + saat;
      if (d.toDateString() === yarin.toDateString()) return 'Yarın ' + saat;
      return d.toLocaleDateString('tr-TR', { weekday: 'short', day: '2-digit', month: 'short' }) + ' ' + saat;
    }
    async function hatirlaticiBolumu() {
      const kutu = $('hatirlatici-liste');
      kutu.textContent = 'Yükleniyor…';
      try {
        const liste = await hatirlaticilariGetir();
        kutu.textContent = '';
        if (!liste || !liste.length) { kutu.textContent = 'Bekleyen hatırlatıcı yok. Örnek: "yarın 9’da toplantıyı hatırlat"'; return; }
        for (const h of liste) {
          const satir = document.createElement('div'); satir.className = 'hafiza-satiri';
          const yazi = document.createElement('span'); yazi.textContent = h.metin || 'Hatırlatma';
          const z = document.createElement('small'); z.textContent = '⏰ ' + zamanYaz(h.zaman_ms); yazi.appendChild(z);
          const sil = document.createElement('button'); sil.type = 'button'; sil.textContent = '✕'; sil.title = 'Sil';
          sil.addEventListener('click', async () => {
            const r = await fetch('/v1/hatirlaticilar/' + h.id, { method: 'DELETE', headers: basliklar() }).catch(() => null);
            if (r && (r.ok || r.status === 404)) { hatirlaticiIptal(h.id); hatirlaticiBolumu(); }
          });
          satir.append(yazi, sil);
          kutu.appendChild(satir);
        }
      } catch (e) { kutu.textContent = 'Yüklenemedi: ' + e.message; }
    }

    // 🧠 Derin düşün ve 📷 fotoğrafa takip soruları
    let derinAcik = false;
    function derinModu(acik) {
      derinAcik = acik;
      $('derin-serit').classList.toggle('acik', acik);
      $('derin-dugme').textContent = acik ? '🧠 Derin düşün ✓' : '🧠 Derin düşün';
    }
    $('derin-dugme').addEventListener('click', () => { ekleMenu.classList.remove('acik'); derinModu(!derinAcik); input.focus(); });
    $('derin-kapat').addEventListener('click', () => derinModu(false));
    function gorselModu(acik) {
      gorselTakip = acik;
      $('gorsel-serit').classList.toggle('acik', acik);
      yerTutucu();
    }
    $('gorsel-kapat').addEventListener('click', () => gorselModu(false));

    $('duzenleme-iptal').addEventListener('click', () => { duzenlemeyiBirak(); input.value = ''; dugmeyiGuncelle(); });

    $('resim-ciz').addEventListener('click', () => {
      ekleMenu.classList.remove('acik');
      const t = input.value.trim();
      if (t && !/^(resim\\s+)?[çc]iz\\s*:/i.test(t)) { input.value = ''; dugmeyiGuncelle(); resimCiz(t); return; }
      input.value = 'çiz: ';
      input.placeholder = 'Ne çizeyim? (ör. karlı dağda bir kurt)';
      dugmeyiGuncelle();
      input.focus();
    });
    // 🔤 Yazı boyutu (yalnızca bu cihazda)
    const YAZI_KEY = 'boru_yazi_boyutu';
    const YAZI_BOYUTLARI = { kucuk: '14px', normal: '16px', buyuk: '18px', cokbuyuk: '20px' };
    function yaziBoyutu(k) {
      if (!YAZI_BOYUTLARI[k]) k = 'normal';
      document.documentElement.style.fontSize = YAZI_BOYUTLARI[k];
      localStorage.setItem(YAZI_KEY, k);
      $('yazi-boyutu').value = k;
    }
    yaziBoyutu(localStorage.getItem(YAZI_KEY) || 'normal');
    $('yazi-boyutu').addEventListener('change', (e) => yaziBoyutu(e.target.value));

    // 📥 Başka uygulamadan BÖRÜ'ye paylaşılanlar ve uygulama kısayolları (Android)
    function base64Dosya(d) {
      const ikili = atob(d.veri);
      const bayt = new Uint8Array(ikili.length);
      for (let i = 0; i < ikili.length; i++) bayt[i] = ikili.charCodeAt(i);
      return new File([bayt], d.ad || 'dosya', { type: d.mime || '' });
    }
    function paylasilaniAl() {
      if (!window.BoruAndroid || !window.BoruAndroid.paylasilanAl) return;
      let p;
      try { p = JSON.parse(window.BoruAndroid.paylasilanAl() || 'null'); } catch (e) { return; }
      if (!p) return;
      if (p.tur === 'eylem') {
        if (p.eylem === 'yeni') yeniSohbet();
        else if (p.eylem === 'sesli') { yeniSohbet(); sesliBaslat(); }
        else if (p.eylem === 'sohbet' && Number.isInteger(p.sohbet)) sohbetiYukle(p.sohbet);
        return;
      }
      yeniSohbet();
      if (p.tur === 'metin') {
        input.value = String(p.metin || '').slice(0, 4000);
        dugmeyiGuncelle(); input.focus();
        return;
      }
      if (p.tur === 'dosyalar') {
        const dosyalar = (p.dosyalar || []).map(base64Dosya);
        const resimler = dosyalar.filter((f) => f.type.startsWith('image/'));
        const belgeler = dosyalar.filter((f) => !f.type.startsWith('image/'));
        if (p.metin) { input.value = String(p.metin).slice(0, 4000); dugmeyiGuncelle(); }
        if (resimler.length) gorselGonder(resimler, 'foto');
        else if (belgeler.length) belgeGonder(belgeler);
        if (p.atlanan) addBubble(p.atlanan + ' dosya çok büyük ya da desteklenmiyor, atlandı.', 'ai');
      }
    }
    // Açılışta kaldığın sohbet yüklenirken gelen paylaşım, yüklemeden sonra işlenir
    window.__boruPaylasilanVar = () => acilisYuklemesi.finally(paylasilaniAl);
    window.__boruPaylasilanVar();
    // ⭐ Cevabı kaydet ve ✂️ son cevabı değiştir
    const DEGISTIR = [
      { yazi: '📏 Kısalt', metin: 'Son cevabını daha kısa ve öz yaz.' },
      { yazi: '📖 Uzat', metin: 'Son cevabını daha ayrıntılı anlat, örnek ekle.' },
      { yazi: '🧒 Basitleştir', metin: 'Son cevabını çok basit, herkesin anlayacağı bir dille yeniden yaz.' },
      { yazi: '📋 Maddele', metin: 'Son cevabını maddeler halinde yeniden yaz.' },
      { yazi: '🎩 Resmî yap', metin: 'Son cevabını daha resmî bir dille yeniden yaz.' },
      { yazi: '🇬🇧 İngilizce', metin: 'Son cevabını İngilizceye çevir.' },
    ];
    function yildizYaz(b, yildiz) {
      b.textContent = yildiz ? '⭐' : '☆';
      b.title = yildiz ? 'Kaydedilenlerden çıkar' : 'Cevabı kaydet';
      b.setAttribute('aria-label', b.title);
      b.classList.toggle('acik', !!yildiz);
    }
    async function yildizla(cevapId, yildiz) {
      try {
        const r = await fetch('/v1/mesajlar/' + cevapId, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ yildiz }) });
        return r.ok;
      } catch (e) { return false; }
    }
    function cevapIslemleri(balon, cevapId, yildiz) {
      if (!cevapId || !balon) return;
      msgOf(balon).dataset.cevap = cevapId;
      let durum = !!yildiz;
      const b = islemDugmesi(balon, 'yildiz', '☆', 'Cevabı kaydet', async () => {
        if (await yildizla(cevapId, !durum)) { durum = !durum; yildizYaz(b, durum); }
      });
      if (b) yildizYaz(b, durum);
      for (const eski of log.querySelectorAll('.bildir.degistir')) eski.remove();
      if (!(balon._metin || '').includes('```boru-test')) islemDugmesi(balon, 'tuval', '📝', 'Düzenleme alanında aç', () => tuvalAc(balon, cevapId));
      islemDugmesi(balon, 'degistir', '✂️', 'Cevabı değiştir', () => {
        const acik = log.querySelector('.oneriler.degistir');
        onerileriKaldir();
        if (acik || aktifAkis) return;
        oneriKutusu(DEGISTIR, 'degistir', (o) => { onerileriKaldir(); send(o.metin); });
      });
    }
    async function kaydedilenleriAc() {
      menu.classList.remove('acik');
      const panel = $('kayit-paneli');
      panel.classList.add('open');
      const liste = $('kayit-listesi');
      liste.textContent = 'Yükleniyor…';
      try {
        const res = await fetch('/v1/kaydedilenler', { headers: basliklar() });
        const data = await res.json();
        liste.textContent = '';
        if (!data.kaydedilenler || !data.kaydedilenler.length) {
          liste.textContent = 'Henüz kaydettiğin cevap yok. Bir cevabın altındaki ☆ ile kaydedebilirsin.';
          return;
        }
        for (const k of data.kaydedilenler) {
          const kutu = document.createElement('div'); kutu.className = 'kayit';
          const ust = document.createElement('div'); ust.className = 'kayit-ust';
          ust.textContent = k.baslik + ' · ' + tarihYaz(k.ts);
          const soru = document.createElement('div'); soru.className = 'kayit-soru';
          soru.textContent = k.soru ? '❓ ' + k.soru : '';
          const metin = document.createElement('div'); metin.className = 'metin kayit-metin';
          mdYaz(metin, k.metin);
          metin.addEventListener('click', () => metin.classList.toggle('tam'));
          const dugmeler = document.createElement('div'); dugmeler.className = 'kayit-dugmeler';
          const kopya = sohbetIslemi('📋', 'Kopyala', () => kopyalaMetin(k.metin, null));
          const paylas = sohbetIslemi('📤', 'Paylaş', () => metniPaylas('BÖRÜ’nün cevabı', (k.soru ? 'Soru: ' + k.soru + '\\n\\n' : '') + k.metin));
          const git = sohbetIslemi('💬', 'Sohbete git', async () => { panel.classList.remove('open'); await sohbetiYukle(k.sohbet_id); });
          const kaldir = sohbetIslemi('⭐', 'Kaydedilenlerden çıkar', async () => {
            if (await yildizla(k.id, false)) {
              kutu.remove();
              const balon = log.querySelector('.msg[data-cevap="' + k.id + '"] .bildir.yildiz');
              if (balon) balon.click();  // açık sohbetteki yıldızı da söndür (tekrar istek: zaten kapalı)
              if (!liste.childElementCount) liste.textContent = 'Henüz kaydettiğin cevap yok.';
            }
          });
          dugmeler.append(kopya, paylas, git, kaldir);
          kutu.append(ust, soru, metin, dugmeler);
          liste.appendChild(kutu);
        }
      } catch (e) { liste.textContent = 'Kaydedilenler yüklenemedi: ' + e.message; }
    }
    $('kaydedilenler-ac').addEventListener('click', kaydedilenleriAc);
    $('kayit-kapat').addEventListener('click', () => $('kayit-paneli').classList.remove('open'));
    $('kayit-paneli').addEventListener('click', (e) => { if (e.target.id === 'kayit-paneli') e.target.classList.remove('open'); });

    // 🎨 Tema ve 🔊 okuma hızı (yalnızca bu cihazda)
    const TEMA_KEY = 'boru_tema', HIZ_KEY = 'boru_ses_hizi';
    const sistemAcik = window.matchMedia ? window.matchMedia('(prefers-color-scheme: light)') : null;
    function temaUygula() {
      const t = localStorage.getItem(TEMA_KEY) || 'koyu';
      const acik = t === 'acik' || (t === 'sistem' && sistemAcik && sistemAcik.matches);
      document.documentElement.classList.toggle('acik', acik);
      const meta = document.querySelector('meta[name="theme-color"]');
      if (meta) meta.content = acik ? '#f4f7fc' : '#060c1f';
      if (window.BoruAndroid && window.BoruAndroid.tema) window.BoruAndroid.tema(acik);
      $('tema').value = t;
    }
    if (sistemAcik && sistemAcik.addEventListener) sistemAcik.addEventListener('change', temaUygula);
    $('tema').addEventListener('change', (e) => { localStorage.setItem(TEMA_KEY, e.target.value); temaUygula(); });
    temaUygula();
    function sesHizi() { const h = parseFloat(localStorage.getItem(HIZ_KEY) || '1'); return h >= 0.5 && h <= 2 ? h : 1; }
    function hiziUygula() {
      if (window.BoruAndroid && window.BoruAndroid.konusmaHizi) window.BoruAndroid.konusmaHizi(sesHizi());
      $('ses-hizi').value = String(sesHizi());
    }
    $('ses-hizi').addEventListener('change', (e) => { localStorage.setItem(HIZ_KEY, e.target.value); hiziUygula(); });
    hiziUygula();
    // 💾 Yedekle / geri yükle
    function dosyaIndir(ad, mime, icerik) {
      if (window.BoruAndroid && window.BoruAndroid.dosyaKaydet) return window.BoruAndroid.dosyaKaydet(ad, mime, icerik);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([icerik], { type: mime }));
      a.download = ad;
      document.body.appendChild(a); a.click(); a.remove();
      return 'indirildi';
    }
    function yedekDurum(m) { $('yedek-durum').textContent = m; }
    $('yedek-al').addEventListener('click', async () => {
      yedekDurum('Yedek hazırlanıyor…');
      try {
        const res = await fetch('/v1/yedek', { headers: basliklar() });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const veri = await res.json();
        const ad = 'boru-yedek-' + veri.tarih.slice(0, 10) + '.json';
        const sonuc = dosyaIndir(ad, 'application/json', JSON.stringify(veri));
        const ozet = veri.sohbetler.length + ' sohbet, ' + veri.hafiza.length + ' hafıza bilgisi' + (veri.gorevler && veri.gorevler.length ? ', ' + veri.gorevler.length + ' zamanlanmış görev' : '');
        if (String(sonuc).startsWith('hata')) { yedekDurum('Yedek kaydedilemedi: ' + sonuc.slice(5)); return; }
        const yer = (sonuc === 'kaydedildi' || sonuc === 'indirildi') ? 'İndirilenler (Download) klasörüne' : sonuc + ' konumuna';
        yedekDurum('✓ ' + ad + ' ' + yer + ' kaydedildi (' + ozet + '). Yeni telefona taşıyıp “Yedekten yükle” ile açabilirsin.');
      } catch (e) { yedekDurum('Yedek alınamadı: ' + e.message); }
    });
    $('yedek-yukle').addEventListener('click', () => $('yedek-dosya').click());
    $('yedek-dosya').addEventListener('change', async (e) => {
      const dosya = e.target.files[0];
      e.target.value = '';
      if (!dosya) return;
      yedekDurum('Yedek yükleniyor…');
      try {
        const metin = await dosya.text();
        let veri;
        try { veri = JSON.parse(metin); } catch (_) { yedekDurum('Bu dosya bir BÖRÜ yedeği değil.'); return; }
        const res = await fetch('/v1/yedek', { method: 'POST', headers: basliklar(), body: JSON.stringify(veri) });
        const s = await res.json().catch(() => ({}));
        if (!res.ok) { yedekDurum(s.hata || ('Yüklenemedi: HTTP ' + res.status)); return; }
        let m = '✓ ' + s.sohbet + ' sohbet, ' + s.hafiza + ' hafıza bilgisi, ' + s.hatirlatici + ' hatırlatıcı' + (s.gorev != null ? ', ' + s.gorev + ' zamanlanmış görev' : '') + ' eklendi';
        if (s.talimat) m += ', cevap tarzı geri geldi';
        if (s.atlanan_sohbet) m += ' (' + s.atlanan_sohbet + ' sohbet zaten vardı)';
        yedekDurum(m + '.');
        hatirlaticilariEsitle();
        gorevleriEsitle();
        if (s.gorev) gorevBolumu();
      } catch (err) { yedekDurum('Yüklenemedi: ' + err.message); }
    });

    // 🖨️ Sohbeti PDF olarak kaydet (yazdırma ekranından "PDF olarak kaydet")
    function htmlKacis(s) { return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
    async function sohbetiYazdir() {
      menu.classList.remove('acik');
      if (!sohbetId) { alert('Önce bir sohbet başlat ya da aç.'); return; }
      try {
        const [res, liste] = await Promise.all([
          fetch('/v1/sohbetler/' + sohbetId, { headers: basliklar() }),
          fetch('/v1/sohbetler', { headers: basliklar() }).then((r) => r.json()).catch(() => ({})),
        ]);
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        const bilgi = (liste.sohbetler || []).find((s) => s.id === sohbetId);
        const baslik = bilgi ? bilgi.baslik : 'BÖRÜ sohbeti';
        const parcalar = [];
        for (const m of data.mesajlar) {
          const k = document.createElement('div');
          if (m.rol === 'BÖRÜ') mdYaz(k, m.metin); else k.textContent = m.metin;
          parcalar.push('<section class="' + (m.rol === 'BÖRÜ' ? 'boru' : 'sen') + '"><h5>' + (m.rol === 'BÖRÜ' ? '🐺 BÖRÜ' : '👤 Sen') + ' · ' + htmlKacis(tarihYaz(m.ts)) + '</h5><div class="metin">' + k.innerHTML + '</div></section>');
        }
        const html = '<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>' + htmlKacis(baslik) + '</title><style>'
          + 'body{font-family:system-ui,Roboto,sans-serif;color:#14213d;margin:24px;line-height:1.45;font-size:13px}'
          + 'h1{font-size:20px;margin:0 0 4px}.alt{color:#5a6a88;font-size:11px;margin-bottom:16px}'
          + 'section{border:1px solid #d5deee;border-radius:10px;padding:8px 12px;margin:0 0 10px;break-inside:avoid}'
          + 'section.sen{background:#eef4ff}h5{margin:0 0 4px;font-size:11px;color:#5a6a88}'
          + '.metin{white-space:pre-wrap}.metin.md{white-space:normal}.metin p{margin:0 0 6px}'
          + 'table{border-collapse:collapse}th,td{border:1px solid #c9d4ea;padding:3px 6px}'
          + 'pre,code{font-family:monospace;background:#f3f6fb;border-radius:4px}pre{padding:8px;white-space:pre-wrap}'
          + 'blockquote{border-left:3px solid #1f6fe0;margin:4px 0;padding:2px 8px;color:#34476d}.kod-ust{display:none}'
          + '</style></head><body><h1>' + htmlKacis(baslik) + '</h1><div class="alt">BÖRÜ ile yapılan sohbet · '
          + data.mesajlar.length + ' mesaj · ' + new Date().toLocaleDateString('tr-TR') + '</div>' + parcalar.join('') + '</body></html>';
        if (window.BoruAndroid && window.BoruAndroid.yazdir) { window.BoruAndroid.yazdir(baslik, html); return; }
        const cerceve = document.createElement('iframe');
        cerceve.style.cssText = 'position:fixed;width:0;height:0;border:0;right:0;bottom:0';
        document.body.appendChild(cerceve);
        cerceve.srcdoc = html;
        cerceve.onload = () => { cerceve.contentWindow.print(); setTimeout(() => cerceve.remove(), 60000); };
      } catch (e) { alert('Sohbet hazırlanamadı: ' + e.message); }
    }
    $('yazdir-ac').addEventListener('click', sohbetiYazdir);
    // 📁 Projeler: sohbet grupları, her birinin kendi talimatı
    let aktifProje = null;   // sohbet panelinde seçili proje (filtre)
    let yeniProje = null;    // yeni açılacak sohbetin projesi
    let projeListesi = [];
    function projeEtiketi(p) {
      const e = $('proje-etiket');
      e.textContent = p ? '📁 ' + p.ad : '';
      e.style.display = p ? 'inline' : 'none';
    }
    async function projeleriGetir() {
      try {
        const r = await fetch('/v1/projeler', { headers: basliklar() });
        projeListesi = r.ok ? (await r.json()).projeler : [];
      } catch (e) { projeListesi = []; }
      return projeListesi;
    }
    async function projeSeridiniDoldur() {
      await projeleriGetir();
      if (aktifProje && !projeListesi.some((p) => p.id === aktifProje)) aktifProje = null;
      const serit = $('proje-seridi');
      serit.textContent = '';
      const cip = (yazi, secili, isle, sinif) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'proje-cip' + (secili ? ' secili' : '') + (sinif ? ' ' + sinif : '');
        b.textContent = yazi; b.addEventListener('click', isle);
        serit.appendChild(b);
      };
      cip('Tümü', aktifProje === null && !arsivModu, () => { aktifProje = null; arsivModu = false; projeSeridiniDoldur(); listeyiDoldur(''); });
      for (const p of projeListesi) {
        cip('📁 ' + p.ad + ' (' + p.adet + ')', aktifProje === p.id, () => { aktifProje = p.id; arsivModu = false; projeSeridiniDoldur(); listeyiDoldur(''); });
      }
      if (aktifProje) cip('✏️ Düzenle', false, () => projeDuzenle(projeListesi.find((p) => p.id === aktifProje)), 'islem');
      cip('＋ Proje', false, () => projeDuzenle(null), 'islem');
      $('panel-yeni').textContent = aktifProje ? '＋ Bu projede yeni sohbet' : '＋ Yeni sohbet';
    }
    function projePenceresi() { return $('proje-pencere'); }
    function projeDuzenle(p) {
      const w = projePenceresi();
      w.dataset.mod = 'duzenle';
      $('proje-baslik').textContent = p ? '📁 Projeyi düzenle' : '📁 Yeni proje';
      $('proje-ad').value = p ? p.ad : '';
      $('proje-talimat').value = p ? p.talimat : '';
      $('proje-sil').style.display = p ? 'inline-block' : 'none';
      $('proje-durum').textContent = '';
      w.dataset.id = p ? p.id : '';
      w.classList.add('open');
      $('proje-ad').focus();
    }
    $('proje-kaydet').addEventListener('click', async () => {
      const w = projePenceresi();
      const id = w.dataset.id;
      const govde = JSON.stringify({ ad: $('proje-ad').value, talimat: $('proje-talimat').value });
      try {
        const r = await fetch('/v1/projeler' + (id ? '/' + id : ''), { method: id ? 'PATCH' : 'POST', headers: basliklar(), body: govde });
        const d = await r.json().catch(() => ({}));
        if (!r.ok) { $('proje-durum').textContent = d.hata || 'Kaydedilemedi.'; return; }
        w.classList.remove('open');
        if (!id) aktifProje = d.id;
        await projeSeridiniDoldur();
        listeyiDoldur('');
        if (sohbetId) sohbetProjesiniGoster();
      } catch (e) { $('proje-durum').textContent = 'Kaydedilemedi: ' + e.message; }
    });
    $('proje-sil').addEventListener('click', async () => {
      const w = projePenceresi();
      if (!confirm('Proje silinsin mi? İçindeki sohbetler silinmez, projesiz kalır.')) return;
      await fetch('/v1/projeler/' + w.dataset.id, { method: 'DELETE', headers: basliklar() }).catch(() => null);
      w.classList.remove('open');
      aktifProje = null;
      await projeSeridiniDoldur();
      listeyiDoldur('');
      sohbetProjesiniGoster();
    });
    $('proje-vazgec').addEventListener('click', () => projePenceresi().classList.remove('open'));
    async function projeyeTasi(s) {
      await projeleriGetir();
      if (!projeListesi.length) { alert('Önce bir proje oluştur (＋ Proje).'); return; }
      const w = projePenceresi();
      w.dataset.mod = 'tasi';
      $('proje-baslik').textContent = '📁 "' + s.baslik + '" nereye?';
      const liste = $('proje-secenekler');
      liste.textContent = '';
      const secenek = (yazi, proje) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'proje-cip' + ((s.proje_id || null) === proje ? ' secili' : ''); b.textContent = yazi;
        b.addEventListener('click', async () => {
          const r = await fetch('/v1/sohbetler/' + s.id, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ proje }) }).catch(() => null);
          w.classList.remove('open');
          if (r && r.ok) { await projeSeridiniDoldur(); listeyiDoldur($('sohbet-ara').value.trim()); if (s.id === sohbetId) sohbetProjesiniGoster(); }
        });
        liste.appendChild(b);
      };
      for (const p of projeListesi) secenek('📁 ' + p.ad, p.id);
      secenek('🚫 Projeden çıkar', null);
      w.classList.add('open');
    }
    async function sohbetProjesiniGoster() {
      if (!sohbetId) { projeEtiketi(yeniProje ? projeListesi.find((p) => p.id === yeniProje) : null); return; }
      try {
        const r = await fetch('/v1/sohbetler/' + sohbetId, { headers: basliklar() });
        projeEtiketi(r.ok ? (await r.json()).proje : null);
      } catch (e) { /* etiket olmadan da çalışır */ }
    }
    // Panelde ＋ Yeni sohbet: seçili projede açılır
    $('panel-yeni').addEventListener('click', () => {
      yeniProje = aktifProje;
      projeEtiketi(yeniProje ? projeListesi.find((p) => p.id === yeniProje) : null);
    });

    // 🔒 Uygulama kilidi (yalnızca Android uygulamasında)
    function kilitAyariniGoster() {
      const k = window.BoruAndroid;
      if (!k || !k.kilitDurumu) return;
      const d = k.kilitDurumu();
      $('kilit-satiri').style.display = 'flex';
      $('kilit-ayar').checked = d === 'acik';
    }
    $('kilit-ayar').addEventListener('change', (e) => {
      const sonuc = window.BoruAndroid.kilitAyarla(e.target.checked);
      if (sonuc === 'guvenli_degil') {
        e.target.checked = false;
        alert('Telefonunda ekran kilidi (PIN, desen ya da parmak izi) yok. Önce telefonun Ayarlar → Güvenlik bölümünden kilit kur.');
      }
    });
    kilitAyariniGoster();
    // 📊 Cevaptaki tablodan grafik: ilk sütun etiket, sayısal sütunlar seri (en çok 4).
    function sayiCoz(h) {
      let s = String(h || '').replace(/[^0-9,.\\-−]/g, '').replace('−', '-');
      if (!/\\d/.test(s)) return null;
      const v = s.lastIndexOf(','), n = s.lastIndexOf('.');
      if (v >= 0 && n >= 0) s = v > n ? s.replace(/\\./g, '').replace(',', '.') : s.replace(/,/g, '');
      else if (v >= 0) s = /^-?\\d{1,3}(,\\d{3})+$/.test(s) ? s.replace(/,/g, '') : s.replace(',', '.');
      else if (/^-?\\d{1,3}(\\.\\d{3})+$/.test(s)) s = s.replace(/\\./g, '');
      const x = parseFloat(s);
      return isFinite(x) ? x : null;
    }
    function tabloVerisi(tablo) {
      const basliklar = [...tablo.querySelectorAll('thead th')].map((th) => th.textContent.trim());
      const satirlar = [...tablo.querySelectorAll('tbody tr')].map((tr) => [...tr.children].map((td) => td.textContent.trim()));
      if (basliklar.length < 2 || satirlar.length < 2 || satirlar.length > 40) return null;
      const seriler = [];
      for (let i = 1; i < basliklar.length && seriler.length < 4; i++) {
        const degerler = satirlar.map((r) => sayiCoz(r[i]));
        if (degerler.filter((d) => d !== null).length >= Math.max(2, Math.ceil(satirlar.length * 0.7))) {
          seriler.push({ ad: basliklar[i], degerler });
        }
      }
      if (!seriler.length) return null;
      return { etiketler: satirlar.map((r) => r[0] || ''), seriler };
    }
    function sayiYaz(x) {
      const m = Math.abs(x);
      if (m >= 1e9) return (x / 1e9).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) + ' mr';
      if (m >= 1e6) return (x / 1e6).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) + ' mn';
      if (m >= 1e4) return (x / 1e3).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) + ' bin';
      return x.toLocaleString('tr-TR', { maximumFractionDigits: 2 });
    }
    function guzelAdim(aralik) {
      const kaba = aralik / 4, us = Math.pow(10, Math.floor(Math.log10(kaba || 1)));
      for (const k of [1, 2, 2.5, 5, 10]) if (k * us >= kaba) return k * us;
      return 10 * us;
    }
    const SVG_NS = 'http://www.w3.org/2000/svg';
    function svgEl(ad, ozellikler, ebeveyn) {
      const e = document.createElementNS(SVG_NS, ad);
      for (const k in ozellikler) e.setAttribute(k, ozellikler[k]);
      if (ebeveyn) ebeveyn.appendChild(e);
      return e;
    }
    function grafikCiz(kutu, veri, tur) {
      kutu.querySelectorAll('svg, .grafik-ipucu').forEach((e) => e.remove());
      const G = 320, Y = 190, sol = 46, sag = 10, ust = 10, alt = 34;
      const tum = veri.seriler.flatMap((s) => s.degerler.filter((d) => d !== null));
      let enAz = Math.min(0, ...tum), enCok = Math.max(0, ...tum);
      if (enAz === enCok) enCok = enAz + 1;
      const adim = guzelAdim(enCok - enAz);
      enAz = Math.floor(enAz / adim) * adim; enCok = Math.ceil(enCok / adim) * adim;
      const yx = (v) => ust + (Y - ust - alt) * (1 - (v - enAz) / (enCok - enAz));
      const svg = svgEl('svg', { viewBox: `0 0 ${G} ${Y}`, role: 'img', 'aria-label': 'Grafik: ' + veri.seriler.map((s) => s.ad).join(', ') });
      for (let v = enAz; v <= enCok + adim / 2; v += adim) {
        svgEl('line', { x1: sol, x2: G - sag, y1: yx(v), y2: yx(v), class: v === 0 ? 'eksen' : 'izgara' }, svg);
        const t = svgEl('text', { x: sol - 5, y: yx(v) + 3.5, 'text-anchor': 'end', class: 'eksen-yazi' }, svg);
        t.textContent = sayiYaz(v);
      }
      const n = veri.etiketler.length, bant = (G - sol - sag) / n;
      const ipucu = document.createElement('div'); ipucu.className = 'grafik-ipucu'; ipucu.hidden = true;
      const goster = (i, x) => {
        ipucu.textContent = '';
        const b = document.createElement('b'); b.textContent = veri.etiketler[i]; ipucu.appendChild(b);
        veri.seriler.forEach((s, j) => {
          const d = document.createElement('div');
          const nokta = document.createElement('i'); nokta.className = 'seri-renk s' + (j + 1);
          d.append(nokta, `${s.ad}: ${s.degerler[i] === null ? '—' : sayiYaz(s.degerler[i])}`);
          ipucu.appendChild(d);
        });
        ipucu.hidden = false;
        ipucu.style.left = Math.min(Math.max(x / G * 100, 15), 85) + '%';
        vurgu.setAttribute('x', sol + i * bant); vurgu.setAttribute('width', bant);
        vurgu.style.display = '';
      };
      const vurgu = svgEl('rect', { y: ust, height: Y - ust - alt, class: 'vurgu', style: 'display:none' }, svg);
      const etiketAdim = Math.ceil(n / 8);
      veri.etiketler.forEach((e, i) => {
        if (i % etiketAdim) return;
        const t = svgEl('text', { x: sol + bant * (i + .5), y: Y - alt + 14, 'text-anchor': 'middle', class: 'eksen-yazi' }, svg);
        t.textContent = e.length > 10 ? e.slice(0, 9) + '…' : e;
      });
      const k = veri.seriler.length;
      if (tur === 'cizgi') {
        veri.seriler.forEach((s, j) => {
          let yol = '', acik = false;
          s.degerler.forEach((d, i) => {
            if (d === null) { acik = false; return; }
            yol += (acik ? 'L' : 'M') + (sol + bant * (i + .5)).toFixed(1) + ' ' + yx(d).toFixed(1);
            acik = true;
          });
          svgEl('path', { d: yol, class: 'cizgi s' + (j + 1) }, svg);
          s.degerler.forEach((d, i) => {
            if (d !== null && n <= 20) svgEl('circle', { cx: sol + bant * (i + .5), cy: yx(d), r: 3.5, class: 'nokta s' + (j + 1) }, svg);
          });
        });
      } else {
        const ic = bant * 0.72, cub = ic / k;
        veri.seriler.forEach((s, j) => s.degerler.forEach((d, i) => {
          if (d === null) return;
          const x = sol + bant * i + (bant - ic) / 2 + j * cub + 1;
          const y0 = yx(0), y1 = yx(d);
          svgEl('rect', { x, y: Math.min(y0, y1), width: Math.max(cub - 2, 1), height: Math.max(Math.abs(y1 - y0), 1), rx: Math.min(4, cub / 3), class: 'cubuk s' + (j + 1) }, svg);
        }));
      }
      for (let i = 0; i < n; i++) {  // dokunma alanı: işaretten geniş
        const r = svgEl('rect', { x: sol + i * bant, y: ust, width: bant, height: Y - ust - alt + 20, class: 'dokun' }, svg);
        r.addEventListener('pointerenter', () => goster(i, sol + bant * (i + .5)));
        r.addEventListener('click', () => goster(i, sol + bant * (i + .5)));
      }
      svg.addEventListener('pointerleave', () => { ipucu.hidden = true; vurgu.style.display = 'none'; });
      kutu.append(svg, ipucu);
    }
    function grafikDugmesi(kap, sar) {
      const tablo = kap.querySelector('table');
      const veri = tablo && tabloVerisi(tablo);
      if (!veri) return;
      const d = document.createElement('button');
      d.type = 'button'; d.className = 'grafik-dugme'; d.textContent = '📊 Grafik';
      let kutu = null, tur = veri.etiketler.length > 8 ? 'cizgi' : 'cubuk';
      d.addEventListener('click', () => {
        if (kutu) { kutu.remove(); kutu = null; d.textContent = '📊 Grafik'; return; }
        kutu = document.createElement('div'); kutu.className = 'grafik';
        const ust = document.createElement('div'); ust.className = 'grafik-ust';
        if (veri.seriler.length > 1) {
          const lejant = document.createElement('div'); lejant.className = 'lejant';
          veri.seriler.forEach((s, j) => {
            const e = document.createElement('span');
            const nokta = document.createElement('i'); nokta.className = 'seri-renk s' + (j + 1);
            e.append(nokta, s.ad); lejant.appendChild(e);
          });
          ust.appendChild(lejant);
        } else {
          const ad = document.createElement('span'); ad.className = 'lejant'; ad.textContent = veri.seriler[0].ad; ust.appendChild(ad);
        }
        const degis = document.createElement('button'); degis.type = 'button'; degis.className = 'grafik-tur';
        const yaz = () => { degis.textContent = tur === 'cizgi' ? '📊 Çubuk' : '📈 Çizgi'; };
        degis.addEventListener('click', () => { tur = tur === 'cizgi' ? 'cubuk' : 'cizgi'; yaz(); grafikCiz(kutu, veri, tur); });
        yaz(); ust.appendChild(degis);
        kutu.appendChild(ust);
        grafikCiz(kutu, veri, tur);
        sar.appendChild(kutu);
        d.textContent = '✕ Grafiği kapat';
      });
      sar.appendChild(d);
    }
    // 🔗 Okunan bağlantılar cevabın altında çip olarak gösterilir.
    function baglantiCipi(balon, son) {
      if (!son || (!son.baglanti && !son.baglanti_hata)) return;
      const kutu = document.createElement('div'); kutu.className = 'baglanti-notu';
      for (const b of son.baglanti || []) {
        const a = document.createElement('a');
        a.href = b.url; a.target = '_blank'; a.rel = 'noopener noreferrer';
        a.textContent = '🔗 ' + (b.baslik || b.url); a.title = b.url;
        kutu.appendChild(a);
      }
      for (const h of son.baglanti_hata || []) {
        const s = document.createElement('span'); s.className = 'hata';
        s.textContent = '⚠️ Açılamadı: ' + h.url.replace(/^https?:\\/\\//, '').slice(0, 40); s.title = h.hata;
        kutu.appendChild(s);
      }
      balon.appendChild(kutu);
      if ((son.baglanti || []).length) belgeModu(true);
    }
    function duzYazi(el) {  // grafik düğmesi/çizimi kopyalanan yazıya karışmasın
      const k = el.cloneNode(true);
      k.querySelectorAll('.grafik, .grafik-dugme').forEach((e) => e.remove());
      return k.textContent;
    }
    // ‹ 1/2 › Cevap sürümleri: 🔁 ile üretilen cevaplar aynı mesajda sürüm olarak durur.
    function metniGuncelle(balon, tam) {
      const ayir = tam.indexOf('\\n\\n(');
      mdYaz(balon.querySelector('.metin'), ayir > 0 ? tam.slice(0, ayir) : tam);
      const ip = balon.querySelector('.ipucu');
      if (ayir > 0) { ip.textContent = tam.slice(ayir + 2); ip.style.display = 'block'; }
      else { ip.textContent = ''; ip.style.display = 'none'; }
      balon._metin = ayir > 0 ? tam.slice(0, ayir) : tam;
    }
    function surumGezgini(balon, cevapId, surumler, surum) {
      const bilgi = balon.querySelector('.alt-bilgi');
      if (!bilgi || !cevapId || !surumler || surumler.length < 2) return;
      let g = bilgi.querySelector('.surum-gez');
      if (!g) {
        g = document.createElement('span'); g.className = 'surum-gez';
        bilgi.insertBefore(g, bilgi.querySelector('.bildir') || bilgi.firstChild);
      }
      g.textContent = '';
      const n = surumler.length;
      const git = async (yeni) => {
        if (aktifAkis || yeni < 0 || yeni >= n || yeni === surum) return;
        try {
          const res = await fetch('/v1/mesajlar/' + cevapId, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ surum: yeni }) });
          if (!res.ok) return;
          const d = await res.json();
          sesDurdur();
          metniGuncelle(balon, d.metin);
          surumGezgini(balon, cevapId, surumler, yeni);
        } catch (e) { /* bağlantı yoksa sürüm değişmez */ }
      };
      const geri = document.createElement('button'); geri.type = 'button'; geri.textContent = '‹';
      geri.title = 'Önceki sürüm'; geri.setAttribute('aria-label', 'Önceki sürüm'); geri.disabled = surum <= 0;
      geri.addEventListener('click', () => git(surum - 1));
      const sayi = document.createElement('span'); sayi.textContent = (surum + 1) + '/' + n;
      const ileri = document.createElement('button'); ileri.type = 'button'; ileri.textContent = '›';
      ileri.title = 'Sonraki sürüm'; ileri.setAttribute('aria-label', 'Sonraki sürüm'); ileri.disabled = surum >= n - 1;
      ileri.addEventListener('click', () => git(surum + 1));
      g.append(geri, sayi, ileri);
    }

    // ✍️ Alıntıla ve sor: cevaptan seçilen parça bir sonraki soruya alıntı olarak eklenir.
    let alinti = '';
    const ALINTI_SINIRI = 1000;
    const alintiDugme = document.createElement('button');
    alintiDugme.type = 'button'; alintiDugme.id = 'alinti-dugme'; alintiDugme.textContent = '💬 Bunu sor';
    alintiDugme.hidden = true;
    document.body.appendChild(alintiDugme);
    let secilen = '';
    function alintiDugmesiniGizle() { alintiDugme.hidden = true; secilen = ''; }
    // “Tümünü seç” bütün sayfayı seçmesin: seçim, uzun basılan mesajla sınırlanır
    let secimMesaji = null;
    const mesajMetni = (d) => { const e = d && (d.nodeType === 1 ? d : d.parentElement); return e && e.closest ? e.closest('.msg .metin') : null; };
    document.addEventListener('pointerdown', (e) => { const m = mesajMetni(e.target); if (m) secimMesaji = m; }, true);
    document.addEventListener('contextmenu', (e) => { const m = mesajMetni(e.target); if (m) secimMesaji = m; }, true);
    function secimiSinirla() {
      const sec = window.getSelection();
      if (!sec || !sec.rangeCount || sec.isCollapsed) return;
      const ae = document.activeElement;
      if (ae && (ae.tagName === 'TEXTAREA' || ae.tagName === 'INPUT')) return;
      const r = sec.getRangeAt(0);
      const ortak = mesajMetni(r.commonAncestorContainer);
      if (ortak) { secimMesaji = ortak; return; }
      const hedef = (secimMesaji && document.contains(secimMesaji) && secimMesaji)
        || mesajMetni(sec.focusNode) || mesajMetni(sec.anchorNode);
      if (hedef) sec.selectAllChildren(hedef); else sec.removeAllRanges();
    }
    document.addEventListener('selectionchange', secimiSinirla);
    function secimiDenetle() {
      const sec = window.getSelection();
      if (!sec || !sec.rangeCount || sec.isCollapsed) { alintiDugmesiniGizle(); return; }
      const r = sec.getRangeAt(0);
      const dugum = r.commonAncestorContainer;
      const el = (dugum.nodeType === 1 ? dugum : dugum.parentElement);
      const metin = el && el.closest('.msg.ai .metin');
      const yazi = sec.toString().replace(/\\s+\\n/g, '\\n').trim();
      if (!metin || yazi.length < 2 || (el.closest && el.closest('.grafik'))) { alintiDugmesiniGizle(); return; }
      secilen = yazi.slice(0, ALINTI_SINIRI);
      const k = r.getBoundingClientRect();
      alintiDugme.hidden = false;
      const g = alintiDugme.offsetWidth || 110, y = alintiDugme.offsetHeight || 34;
      let ust = k.bottom + 10;
      if (ust + y > window.innerHeight - 90) ust = Math.max(8, k.top - y - 56);
      alintiDugme.style.top = ust + 'px';
      alintiDugme.style.left = Math.min(Math.max(8, k.left + k.width / 2 - g / 2), window.innerWidth - g - 8) + 'px';
    }
    let secimZamani = null;
    document.addEventListener('selectionchange', () => { clearTimeout(secimZamani); secimZamani = setTimeout(secimiDenetle, 180); });
    alintiDugme.addEventListener('pointerdown', (e) => e.preventDefault());  // seçim kaybolmasın
    alintiDugme.addEventListener('click', () => {
      if (!secilen) return;
      alintiAyarla(secilen);
      const sec = window.getSelection(); if (sec) sec.removeAllRanges();
      alintiDugmesiniGizle();
      input.focus();
    });
    log.addEventListener('scroll', alintiDugmesiniGizle, { passive: true });
    function alintiAyarla(yazi) {
      alinti = yazi || '';
      const serit = $('alinti-serit');
      serit.querySelector('span').textContent = '💬 “' + (alinti.length > 90 ? alinti.slice(0, 89) + '…' : alinti) + '”';
      serit.classList.toggle('acik', !!alinti);
      dugmeyiGuncelle();
    }
    $('alinti-kapat').addEventListener('click', () => alintiAyarla(''));
    function alintiliMetin(text) {
      if (!alinti) return text;
      const sonuc = alinti.split('\\n').map((s) => '> ' + s).join('\\n') + '\\n\\n' + text;
      alintiAyarla('');
      return sonuc;
    }
    function kullaniciMetni(el, text) {
      const m = text.match(/^((?:> ?.*(?:\\n|$))+)\\n*([\\s\\S]*)$/);
      if (!m) { el.textContent = text; return; }
      const q = document.createElement('span'); q.className = 'alinti-kutu';
      q.textContent = m[1].replace(/^> ?/gm, '').trim();
      el.textContent = '';
      el.append(q, document.createTextNode(m[2]));
    }

    // 🔍 Sohbette bul: eşleşmeler vurgulanır, ↑ ↓ ile aralarında gezilir.
    const bulCubugu = $('bul-cubugu'), bulGirdi = $('bul-girdi'), bulSayac = $('bul-sayac');
    let bulunan = [], bulSira = -1;
    const VURGU = !!(window.CSS && CSS.highlights && window.Highlight);
    function bulTemizle() { if (VURGU) { CSS.highlights.delete('bul'); CSS.highlights.delete('bul-aktif'); } }
    function bulAra() {
      const q = bulGirdi.value.trim().toLocaleLowerCase('tr-TR');
      bulunan = [];
      if (q.length >= 2) {
        const yuruyucu = document.createTreeWalker(log, NodeFilter.SHOW_TEXT, {
          acceptNode: (d) => (d.parentElement && d.parentElement.closest('.metin') && !d.parentElement.closest('.grafik'))
            ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT,
        });
        let d;
        while ((d = yuruyucu.nextNode())) {
          const kucuk = d.data.toLocaleLowerCase('tr-TR');
          if (kucuk.length !== d.data.length) continue;
          let i = 0;
          while ((i = kucuk.indexOf(q, i)) >= 0) {
            const r = document.createRange(); r.setStart(d, i); r.setEnd(d, i + q.length);
            bulunan.push(r); i += q.length;
          }
        }
      }
      bulSira = bulunan.length ? bulunan.length - 1 : -1;  // en yeniden başla
      bulGoster(q);
    }
    function bulGoster(q) {
      bulTemizle();
      if (VURGU && bulunan.length) {
        CSS.highlights.set('bul', new Highlight(...bulunan));
        CSS.highlights.set('bul-aktif', new Highlight(bulunan[bulSira]));
      }
      bulSayac.textContent = bulunan.length ? (bulSira + 1) + '/' + bulunan.length : ((q || bulGirdi.value.trim()).length >= 2 ? 'Yok' : '');
      $('bul-onceki').disabled = $('bul-sonraki').disabled = bulunan.length < 2;
      if (bulSira >= 0) {
        const el = bulunan[bulSira].startContainer.parentElement;
        el.scrollIntoView({ block: 'center' });
        if (!VURGU) { const m = el.closest('.msg'); m.classList.add('bul-isik'); setTimeout(() => m.classList.remove('bul-isik'), 900); }
      }
    }
    function bulGit(adim) {
      if (!bulunan.length) return;
      bulSira = (bulSira + adim + bulunan.length) % bulunan.length;
      bulGoster();
    }
    function bulAc() {
      menu.classList.remove('acik');
      bulCubugu.classList.add('acik');
      bulGirdi.focus(); bulGirdi.select();
      if (bulGirdi.value.trim()) bulAra();
    }
    function bulKapat() { bulCubugu.classList.remove('acik'); bulTemizle(); bulunan = []; bulSira = -1; }
    let bulZamani = null;
    bulGirdi.addEventListener('input', () => { clearTimeout(bulZamani); bulZamani = setTimeout(bulAra, 150); });
    bulGirdi.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); bulGit(e.shiftKey ? 1 : -1); }
      else if (e.key === 'Escape') bulKapat();
    });
    $('bul-onceki').addEventListener('click', () => bulGit(-1));
    $('bul-sonraki').addEventListener('click', () => bulGit(1));
    $('bul-kapat').addEventListener('click', bulKapat);
    $('bul-ac').addEventListener('click', bulAc);
    // ▶️ Kod önizleme: HTML/SVG/JavaScript kod blokları yalıtılmış bir çerçevede çalışır.
    // sandbox="allow-scripts" (aynı köken izni YOK): BÖRÜ'nün verilerine, çerezlerine erişemez.
    // CSP default-src 'none': internete istek atamaz, form gönderemez.
    const ONIZLE_DILLERI = { html: 'html', htm: 'html', xml: 'html', svg: 'svg', js: 'js', javascript: 'js' };
    const ONIZLE_CSP = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:; form-action 'none'; base-uri 'none'";
    function onizlemeBelgesi(tur, kod) {
      const kanca = '<script>(function(){var c=document.createElement("pre");c.id="__cikti";'
        + 'c.style.cssText="margin:8px 0 0;padding:6px 8px;background:#0b1430;color:#cfe0ff;border-radius:8px;font:12px ui-monospace,monospace;white-space:pre-wrap;display:none";'
        + 'function y(t,r){c.style.display="block";var s=document.createElement("div");if(r)s.style.color=r;s.textContent=t;c.appendChild(s);boy();}'
        + 'function f(a){return Array.prototype.map.call(a,function(x){try{return typeof x==="object"?JSON.stringify(x):String(x)}catch(e){return String(x)}}).join(" ")}'
        + 'console.log=console.info=function(){y(f(arguments))};console.warn=function(){y(f(arguments),"#ffc58f")};console.error=function(){y(f(arguments),"#ff8f8f")};'
        + 'window.onerror=function(m,u,l){y("Hata: "+m+(l?" (satır "+l+")":""),"#ff8f8f")};'
        + 'function boy(){parent.postMessage({boruOnizleme:1,boy:document.documentElement.scrollHeight},"*")}'
        + 'addEventListener("load",function(){(document.body||document.documentElement).appendChild(c);boy();setTimeout(boy,300)});'
        + 'new ResizeObserver(boy).observe(document.documentElement);})();<\\/script>';
      const bas = '<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="' + ONIZLE_CSP + '">'
        + '<meta name="viewport" content="width=device-width,initial-scale=1"><style>body{font-family:system-ui,sans-serif;margin:8px;color:#14213d;background:#fff}</style>' + kanca;
      if (tur === 'js') return bas + '</head><body><script>' + kod.replace(/<\\/script/gi, '<\\\\/script') + '<\\/script></body></html>';
      if (tur === 'svg') return bas + '</head><body>' + kod + '</body></html>';
      // HTML: tam belge ise kancayı <head> başına ekle
      if (/<head[^>]*>/i.test(kod)) return kod.replace(/<head[^>]*>/i, (m) => m + bas.replace('<!doctype html><html><head>', ''));
      return bas + '</head><body>' + kod + '</body></html>';
    }
    function kodOnizle(kutu, tur, kod, dugme) {
      const acik = kutu.querySelector('.onizleme');
      if (acik) { acik.remove(); dugme.textContent = tur === 'js' ? '▶ Çalıştır' : '▶ Önizle'; return; }
      const alan = document.createElement('div'); alan.className = 'onizleme';
      const ust = document.createElement('div'); ust.className = 'onizleme-ust';
      const etiket = document.createElement('span'); etiket.textContent = '🔒 Yalıtılmış önizleme (internet yok)';
      const yenile = document.createElement('button'); yenile.type = 'button'; yenile.textContent = '↻ Yeniden';
      ust.append(etiket, yenile);
      const cerceve = document.createElement('iframe');
      cerceve.setAttribute('sandbox', 'allow-scripts');
      cerceve.setAttribute('referrerpolicy', 'no-referrer');
      cerceve.title = 'Kod önizlemesi';
      const yukle = () => { cerceve.style.height = '120px'; cerceve.srcdoc = onizlemeBelgesi(tur, kod); };
      yenile.addEventListener('click', yukle);
      alan.append(ust, cerceve);
      kutu.appendChild(alan);
      yukle();
      dugme.textContent = '✕ Kapat';
    }
    window.addEventListener('message', (e) => {
      const d = e.data;
      if (!d || d.boruOnizleme !== 1 || typeof d.boy !== 'number') return;
      for (const f of document.querySelectorAll('.onizleme iframe')) {
        if (f.contentWindow === e.source) f.style.height = Math.min(Math.max(Math.ceil(d.boy) + 4, 60), 560) + 'px';
      }
    });
    // 🤖 Asistanlar: boş sohbette bir asistan seçilir; sohbet onun talimatıyla sürer.
    // (karsilama() betik yüklenirken çağrıldığı için durum değişkenleri var ile tanımlı)
    var yeniAsistan = yeniAsistan || null;  // yeni açılacak sohbetin asistanı ("h:kod", "o:3")
    var asistanVerisi = asistanVerisi || { hazir: [], ozel: [] };
    var asistanIstegi = asistanIstegi || null;
    function asistanlariGetir(zorla) {
      if (!asistanIstegi || zorla) {
        asistanIstegi = fetch('/v1/asistanlar', { headers: basliklar() })
          .then((r) => (r.ok ? r.json() : null))
          .then((d) => { if (d) asistanVerisi = d; return asistanVerisi; })
          .catch(() => asistanVerisi);
      }
      return asistanIstegi;
    }
    function asistanBul(k) {
      if (!k) return null;
      return asistanVerisi.hazir.concat(asistanVerisi.ozel).find((a) => a.kimlik === k) || null;
    }
    function asistanEtiketi(a) {
      const e = $('asistan-etiket');
      e.textContent = a ? a.emoji + ' ' + a.ad : '';
      e.style.display = a ? 'inline' : 'none';
    }
    function asistanSeridi() {
      log.querySelectorAll('.asistan-seridi').forEach((e) => e.remove());
      const serit = document.createElement('div');
      serit.className = 'asistan-seridi';
      serit.setAttribute('role', 'listbox'); serit.setAttribute('aria-label', 'Asistan seç');
      log.appendChild(serit);
      asistanlariGetir().then(() => asistanSeridiniDoldur(serit));
    }
    function asistanSeridiniDoldur(serit) {
      if (!serit.isConnected) return;
      serit.textContent = '';
      const cip = (yazi, secili, isle, sinif, baslik) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'asistan-cip' + (secili ? ' secili' : '') + (sinif ? ' ' + sinif : '');
        b.textContent = yazi; if (baslik) b.title = baslik;
        if (sinif !== 'islem') b.setAttribute('aria-selected', secili ? 'true' : 'false');
        b.addEventListener('click', isle);
        serit.appendChild(b);
      };
      cip('🐺 BÖRÜ', !yeniAsistan, () => asistanSec(null), '', 'Genel BÖRÜ');
      for (const a of asistanVerisi.hazir.concat(asistanVerisi.ozel)) {
        cip(a.emoji + ' ' + a.ad, yeniAsistan === a.kimlik, () => asistanSec(a.kimlik), '', a.aciklama || '');
      }
      const secili = asistanBul(yeniAsistan);
      if (secili && secili.id) cip('✏️ Düzenle', false, () => asistanDuzenle(secili), 'islem');
      cip('＋ Asistan oluştur', false, () => asistanDuzenle(null), 'islem');
    }
    function asistanSec(k) {
      if (sohbetId) return;
      yeniAsistan = k;
      asistanEtiketi(asistanBul(k));
      log.querySelectorAll('.asistan-seridi').forEach(asistanSeridiniDoldur);
      log.querySelectorAll('.oneriler.baslangic').forEach((e) => e.remove());
      baslangicOnerileri();
      input.placeholder = k && asistanBul(k) ? asistanBul(k).ad + ' ile yaz…' : 'Mesaj yaz...';
    }
    function asistanDuzenle(a) {
      const w = $('asistan-pencere');
      w.dataset.id = a && a.id ? a.id : '';
      $('asistan-baslik').textContent = a ? '🤖 Asistanı düzenle' : '🤖 Yeni asistan';
      $('asistan-emoji').value = a ? a.emoji : '';
      $('asistan-ad').value = a ? a.ad : '';
      $('asistan-talimat').value = a ? (a.talimat || '') : '';
      $('asistan-oneriler').value = a ? (a.oneriler || []).join('\\n') : '';
      $('asistan-sil').style.display = a ? 'inline-block' : 'none';
      $('asistan-durum').textContent = '';
      w.classList.add('open');
      setTimeout(() => $(a ? 'asistan-talimat' : 'asistan-ad').focus(), 50);
    }
    function asistanPenceresiniKapat() { $('asistan-pencere').classList.remove('open'); }
    $('asistan-vazgec').addEventListener('click', asistanPenceresiniKapat);
    $('asistan-pencere').addEventListener('click', (e) => { if (e.target.id === 'asistan-pencere') asistanPenceresiniKapat(); });
    $('asistan-kaydet').addEventListener('click', async () => {
      const id = $('asistan-pencere').dataset.id;
      const govde = {
        ad: $('asistan-ad').value, emoji: $('asistan-emoji').value, talimat: $('asistan-talimat').value,
        oneriler: $('asistan-oneriler').value.split('\\n').map((s) => s.trim()).filter(Boolean),
      };
      const durum = $('asistan-durum');
      durum.textContent = 'Kaydediliyor…';
      try {
        const r = await fetch('/v1/asistanlar' + (id ? '/' + id : ''), { method: id ? 'PATCH' : 'POST', headers: basliklar(), body: JSON.stringify(govde) });
        const d = await r.json().catch(() => ({}));
        if (!r.ok) { durum.textContent = d.hata || ('Kaydedilemedi (HTTP ' + r.status + ')'); return; }
        await asistanlariGetir(true);
        asistanPenceresiniKapat();
        if (!sohbetId) asistanSec(d.kimlik); else log.querySelectorAll('.asistan-seridi').forEach(asistanSeridiniDoldur);
      } catch (e) { durum.textContent = 'Bağlantı hatası: ' + e.message; }
    });
    $('asistan-sil').addEventListener('click', async () => {
      const id = $('asistan-pencere').dataset.id;
      if (!id || !confirm('Bu asistan silinsin mi? Onunla yaptığın sohbetler silinmez.')) return;
      const r = await fetch('/v1/asistanlar/' + id, { method: 'DELETE', headers: basliklar() }).catch(() => null);
      if (!r || !r.ok) { $('asistan-durum').textContent = 'Silinemedi.'; return; }
      await asistanlariGetir(true);
      asistanPenceresiniKapat();
      if (yeniAsistan === 'o:' + id) asistanSec(null); else log.querySelectorAll('.asistan-seridi').forEach(asistanSeridiniDoldur);
    });
    $('asistanlar-ac').addEventListener('click', () => {
      menu.classList.remove('acik');
      if (sohbetId || log.querySelector('.msg.user')) yeniSohbet();
      const s = log.querySelector('.asistan-seridi');
      if (s) s.scrollIntoView({ block: 'center' });
    });
    asistanlariGetir();  // sohbet listesindeki emojiler ve açık sohbetin etiketi için
    // 🧠 Cevap önceki sohbetlerden yararlandıysa hangi sohbetler olduğu çip olarak gösterilir.
    function gecmisCipi(balon, son) {
      if (!son || !son.gecmis || !son.gecmis.length) return;
      const kutu = document.createElement('div'); kutu.className = 'baglanti-notu gecmis-notu';
      const e = document.createElement('span'); e.className = 'gecmis-etiket'; e.textContent = '🧠 Hatırladığım sohbet:';
      kutu.appendChild(e);
      for (const g of son.gecmis) {
        const b = document.createElement('button'); b.type = 'button';
        b.textContent = '🗂️ ' + g.baslik; b.title = 'Bu sohbeti aç';
        b.addEventListener('click', () => { if (!aktifAkis) sohbetiYukle(g.sohbet); });
        kutu.appendChild(b);
      }
      balon.appendChild(kutu);
    }
    // 🗄️ Arşiv: sohbet panelinde ayrı bir filtre
    var arsivModu = arsivModu || false;
    function arsivCipiniGuncelle(adet) {
      const serit = $('proje-seridi');
      serit.querySelectorAll('.arsiv-cip').forEach((e) => e.remove());
      if (!adet && !arsivModu) return;
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'proje-cip arsiv-cip' + (arsivModu ? ' secili' : '');
      b.textContent = '🗄️ Arşiv (' + (adet || 0) + ')';
      b.addEventListener('click', () => {
        arsivModu = !arsivModu; aktifProje = null;
        projeSeridiniDoldur(); listeyiDoldur('');
      });
      const once = serit.querySelector('.proje-cip.islem');
      serit.insertBefore(b, once);
    }
    // 🕶️ Geçici sohbet: hiçbir yere kaydedilmez; geçmiş yalnızca bu ekranda tutulur
    var geciciMod = false;
    var geciciGecmis = [];
    function geciciModu(acik) {
      geciciMod = !!acik;
      geciciGecmis = [];
      $('gecici-serit').classList.toggle('acik', geciciMod);
      document.body.classList.toggle('gecici', geciciMod);
      $('gecici-ac').textContent = geciciMod ? '💬 Geçici sohbetten çık' : '🕶️ Geçici sohbet';
    }
    function geciciBaslat() {
      yeniSohbet();
      geciciModu(true);
      log.textContent = '';
      addBubble('🕶️ Geçici sohbet\\nBu sohbet kaydedilmez: sohbet listesinde ve yedekte görünmez, kişisel hafızan kullanılmaz ve güncellenmez. Yeni sohbete geçince ya da uygulamayı kapatınca silinir.', 'ai');
      baslangicOnerileri();
      input.placeholder = 'Geçici mesaj yaz...';
      input.focus();
    }
    $('gecici-ac').addEventListener('click', () => {
      menu.classList.remove('acik');
      if (geciciMod) yeniSohbet(); else geciciBaslat();
    });
    $('gecici-kapat').addEventListener('click', () => yeniSohbet());
    // 🔬 Derin araştırma: konuyu alt sorulara bölüp internette arar, kaynaklı rapor yazar
    $('arastirma-dugme').addEventListener('click', () => {
      ekleMenu.classList.remove('acik');
      input.value = 'derin araştır: ';
      dugmeyiGuncelle();
      input.focus();
    });
    // 🎓 Test kartı: ```boru-test bloğu etkileşimli teste dönüşür
    function testKarti(veri, sorular) {
      sorular = sorular || veri.sorular || [];
      const kart = document.createElement('div');
      kart.className = 'test-karti';
      let i = 0, dogruSayi = 0;
      const yanlislar = [];
      const el = (etiket, sinif, yazi) => {
        const e = document.createElement(etiket);
        if (sinif) e.className = sinif;
        if (yazi !== undefined) e.textContent = yazi;
        return e;
      };
      const dugme = (sinif, yazi, isle) => {
        const b = el('button', sinif, yazi); b.type = 'button'; b.addEventListener('click', isle); return b;
      };
      const ilerleme = (oran) => {
        const c = el('div', 'test-cubuk'); const d = el('span'); d.style.width = Math.round(oran * 100) + '%'; c.appendChild(d); return c;
      };
      const sonuc = () => {
        const yuzde = Math.round(dogruSayi * 100 / sorular.length);
        kart.append(el('div', 'test-ust', '🎓 Sonuç'), ilerleme(1));
        kart.appendChild(el('div', 'test-puan', (yuzde >= 80 ? '🏆 ' : yuzde >= 50 ? '👍 ' : '💪 ') + dogruSayi + '/' + sorular.length + ' doğru (%' + yuzde + ')'));
        kart.appendChild(el('div', 'test-aciklama', yuzde === 100 ? 'Hepsi doğru, harika!' : yuzde >= 50 ? 'İyi gidiyorsun; yanlışlarını bir kez daha çöz.' : 'Sorun değil, tekrar ederek öğreneceksin.'));
        const alt = el('div', 'test-dugmeler');
        if (yanlislar.length) alt.appendChild(dugme('test-ileri', '🔁 Yanlışları tekrar sor (' + yanlislar.length + ')', () => kart.replaceWith(testKarti(veri, yanlislar.slice()))));
        alt.appendChild(dugme('test-ikincil', '🔄 Baştan çöz', () => kart.replaceWith(testKarti(veri, sorular))));
        alt.appendChild(dugme('test-ikincil', '➕ Yeni test', () => { if (!aktifAkis) send('test hazırla: ' + (veri.baslik || 'aynı konu') + ' (farklı sorular)'); }));
        kart.appendChild(alt);
      };
      const ciz = () => {
        kart.textContent = '';
        if (i >= sorular.length) { sonuc(); return; }
        const s = sorular[i];
        kart.append(el('div', 'test-ust', '🎓 ' + (veri.baslik || 'Test') + ' · Soru ' + (i + 1) + '/' + sorular.length), ilerleme(i / sorular.length));
        kart.appendChild(el('div', 'test-soru', s.soru));
        const secenekler = el('div', 'test-secenekler');
        s.secenekler.forEach((sec, j) => {
          secenekler.appendChild(dugme('test-secenek', 'ABCDE'[j] + ') ' + sec, (e) => {
            if (secenekler.dataset.cevaplandi) return;
            secenekler.dataset.cevaplandi = '1';
            const dogru = j === s.dogru;
            if (dogru) dogruSayi++; else yanlislar.push(s);
            [...secenekler.children].forEach((x, k) => { x.disabled = true; if (k === s.dogru) x.classList.add('dogru'); });
            if (!dogru) e.currentTarget.classList.add('yanlis');
            kart.appendChild(el('div', 'test-aciklama', (dogru ? '✅ Doğru! ' : '❌ Yanlış. Doğrusu: ' + 'ABCDE'[s.dogru] + '. ') + (s.aciklama || '')));
            kart.appendChild(dugme('test-ileri', i + 1 < sorular.length ? 'Sonraki soru ›' : 'Sonucu gör ›', () => { i++; ciz(); }));
          }));
        });
        kart.appendChild(secenekler);
      };
      ciz();
      return kart;
    }
    $('test-dugme').addEventListener('click', () => {
      ekleMenu.classList.remove('acik');
      input.value = 'test hazırla: ';
      dugmeyiGuncelle();
      input.focus();
    });

    // 📝 Düzenleme alanı (tuval): cevabı tam ekranda düzenle; seçili kısım ya da tamamı
    const TUVAL_HIZLI = ['Daha kısa yap', 'Daha ayrıntılı yap', 'Daha resmi yap', 'Daha sade anlat', 'Yazım hatalarını düzelt', 'Madde madde yaz', 'İngilizceye çevir'];
    let tuvalDurum = null;  // { balon, cevapId, ilk, gecmis, secim, mesgul }
    const tuvalMetni = $('tuval-metin');
    function tuvalBilgi(m, hata) { const b = $('tuval-bilgi'); b.textContent = m; b.classList.toggle('hata', !!hata); }
    function tuvalAc(balon, cevapId) {
      if (aktifAkis || !cevapId) return;
      const metin = balon._metin || '';
      tuvalDurum = { balon, cevapId, ilk: metin, gecmis: [], secim: null, mesgul: false };
      tuvalMetni.value = metin;
      $('tuval-geri').disabled = true;
      $('tuval-istek').value = '';
      tuvalBilgi('Bir kısmı seçersen yalnızca o değişir; seçmezsen metnin tamamı.');
      $('tuval').classList.add('acik');
      tuvalMetni.scrollTop = 0;
    }
    function tuvalSecimi() {
      if (!tuvalDurum || document.activeElement !== tuvalMetni) return;
      const bas = tuvalMetni.selectionStart, son = tuvalMetni.selectionEnd;
      tuvalDurum.secim = son > bas && tuvalMetni.value.slice(bas, son).trim() ? [bas, son] : null;
      const u = tuvalDurum.uygulanan;  // yeni metin seçili duruyorsa ✅ mesajı kalsın
      if (u && u[0] === bas && u[1] === son) return;
      tuvalDurum.uygulanan = null;
      if (!tuvalDurum.mesgul) tuvalBilgi(tuvalDurum.secim ? '✂️ Seçili kısım (' + (son - bas) + ' karakter) değişecek.' : 'Bir kısmı seçersen yalnızca o değişir; seçmezsen metnin tamamı.');
    }
    document.addEventListener('selectionchange', tuvalSecimi);
    tuvalMetni.addEventListener('input', () => { if (tuvalDurum) tuvalDurum.secim = null; });
    async function tuvalUygula(talimat) {
      talimat = (talimat || '').trim();
      if (!talimat || !tuvalDurum || tuvalDurum.mesgul) return;
      const secim = tuvalDurum.secim;
      const govde = { metin: tuvalMetni.value, talimat };
      if (secim) { govde.bas = secim[0]; govde.son = secim[1]; }
      tuvalDurum.mesgul = true;
      $('tuval-uygula').disabled = true;
      tuvalBilgi(secim ? '✨ Seçili kısmı düzenliyorum…' : '✨ Metnin tamamını düzenliyorum…');
      try {
        const res = await fetch('/v1/tuval', { method: 'POST', headers: basliklar(), body: JSON.stringify(govde) });
        const d = await res.json().catch(() => ({}));
        if (!tuvalDurum) return;
        if (!res.ok || typeof d.metin !== 'string') { tuvalBilgi(d.hata || ('Düzenlenemedi (HTTP ' + res.status + ').'), true); return; }
        tuvalDurum.gecmis.push(tuvalMetni.value);
        $('tuval-geri').disabled = false;
        tuvalMetni.value = d.metin;
        tuvalDurum.uygulanan = [d.bas, d.son];
        tuvalMetni.focus();
        tuvalMetni.setSelectionRange(d.bas, d.son);
        tuvalDurum.secim = d.son > d.bas ? [d.bas, d.son] : null;
        $('tuval-istek').value = '';
        tuvalBilgi('✅ Değişti (seçili). Beğenmezsen ↶ ile geri al; bitince 💾 Kaydet.');
      } catch (e) {
        tuvalBilgi('Bağlantı hatası: ' + e.message, true);
      } finally {
        if (tuvalDurum) tuvalDurum.mesgul = false;
        $('tuval-uygula').disabled = false;
      }
    }
    function tuvalKapat(sor) {
      if (sor && tuvalDurum && tuvalMetni.value !== tuvalDurum.ilk && !confirm('Değişiklikler kaydedilmedi. Kapatılsın mı?')) return;
      tuvalDurum = null;
      $('tuval').classList.remove('acik');
    }
    async function tuvalKaydet() {
      if (!tuvalDurum || tuvalDurum.mesgul) return;
      const metin = tuvalMetni.value;
      const { balon, cevapId, ilk } = tuvalDurum;
      if (metin === ilk || !metin.trim()) { tuvalKapat(false); return; }
      try {
        const res = await fetch('/v1/mesajlar/' + cevapId + '/surum', { method: 'POST', headers: basliklar(), body: JSON.stringify({ metin }) });
        const d = await res.json().catch(() => ({}));
        if (!res.ok) { tuvalBilgi(d.hata || 'Kaydedilemedi.', true); return; }
        sesDurdur();
        metniGuncelle(balon, d.metin);
        surumGezgini(balon, cevapId, d.surumler, d.surum);
        tuvalKapat(false);
      } catch (e) { tuvalBilgi('Bağlantı hatası: ' + e.message, true); }
    }
    for (const h of TUVAL_HIZLI) {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'tuval-cip'; b.textContent = h;
      b.addEventListener('mousedown', (e) => e.preventDefault());  // seçim kaybolmasın
      b.addEventListener('click', () => tuvalUygula(h));
      $('tuval-hizli').appendChild(b);
    }
    $('tuval-uygula').addEventListener('click', () => tuvalUygula($('tuval-istek').value));
    $('tuval-istek').addEventListener('keydown', (e) => { if (e.key === 'Enter') tuvalUygula($('tuval-istek').value); });
    $('tuval-geri').addEventListener('click', () => {
      if (!tuvalDurum || !tuvalDurum.gecmis.length) return;
      tuvalMetni.value = tuvalDurum.gecmis.pop();
      tuvalDurum.secim = null;
      $('tuval-geri').disabled = !tuvalDurum.gecmis.length;
      tuvalBilgi('↶ Geri alındı.');
    });
    $('tuval-kaydet').addEventListener('click', tuvalKaydet);
    $('tuval-kapat').addEventListener('click', () => tuvalKapat(true));
    // 🔁 Zamanlanmış görevler: telefonda alarm kurulur; zamanı gelince BÖRÜ isteği çalıştırır
    function gorevOlaylari(son) {
      if (!son || !window.BoruAndroid) return;
      if (son.gorev && son.gorev.aktif && window.BoruAndroid.gorevKur) window.BoruAndroid.gorevKur(son.gorev.id, son.gorev.zaman_ms);
      if (son.gorev_iptal && window.BoruAndroid.gorevIptal) window.BoruAndroid.gorevIptal(son.gorev_iptal);
    }
    async function gorevleriGetir() {
      const res = await fetch('/v1/gorevler', { headers: basliklar() });
      if (!res.ok) return null;
      return (await res.json()).gorevler || [];
    }
    async function gorevleriEsitle() {
      if (!window.BoruAndroid || !window.BoruAndroid.gorevleriEsitle) return;
      try {
        const liste = await gorevleriGetir();
        if (liste) window.BoruAndroid.gorevleriEsitle(JSON.stringify(liste.filter((g) => g.aktif).map((g) => ({ id: g.id, zaman_ms: g.zaman_ms }))));
      } catch (e) { /* çevrimdışı: telefon kayıtlı alarmlarını tutar */ }
    }
    if (!(TOKEN_MODU && !token())) gorevleriEsitle();
    async function gorevBolumu() {
      const kutu = $('gorev-liste');
      kutu.textContent = 'Yükleniyor…';
      try {
        const liste = await gorevleriGetir();
        kutu.textContent = '';
        if (!liste || !liste.length) {
          kutu.textContent = 'Zamanlanmış görev yok. Sohbete yaz: "her sabah 8’de bana günün İngilizce kelimesini gönder"';
          return;
        }
        if (!window.BoruAndroid) {
          const n = document.createElement('div'); n.className = 'ayar-not';
          n.textContent = 'Görevler zamanında yalnızca telefondaki uygulamada çalışır; burada ▶️ ile elle çalıştırabilirsin.';
          kutu.appendChild(n);
        }
        for (const g of liste) {
          const satir = document.createElement('div'); satir.className = 'hafiza-satiri gorev-satiri';
          const yazi = document.createElement('span'); yazi.textContent = (g.tur === 'hatirlat' ? '⏰ ' : '') + g.istem;
          const z = document.createElement('small');
          z.textContent = '🔁 ' + g.tekrar + (g.aktif ? ' · sonraki: ' + zamanYaz(g.zaman_ms) : ' · duraklatıldı');
          yazi.appendChild(z);
          if (g.son_sonuc) {
            const s = document.createElement('small'); s.className = 'gorev-son';
            s.textContent = 'Son sonuç: ' + g.son_sonuc.slice(0, 120) + (g.son_sonuc.length > 120 ? '…' : '');
            yazi.appendChild(s);
          }
          const calistir = document.createElement('button'); calistir.type = 'button'; calistir.textContent = '▶️'; calistir.title = 'Şimdi çalıştır';
          calistir.addEventListener('click', async () => {
            calistir.disabled = true; calistir.textContent = '⏳';
            try {
              const r = await fetch('/v1/gorevler/' + g.id + '/calistir', { method: 'POST', headers: basliklar(), body: '{}' });
              const d = await r.json().catch(() => ({}));
              if (r.ok && d.sohbet) { ayarPaneli.classList.remove('open'); await sohbetiYukle(d.sohbet); return; }
              alert(r.ok ? (d.metin || 'Tamam') : (d.hata || 'Çalıştırılamadı.'));
            } catch (e) { alert('Bağlantı hatası: ' + e.message); }
            gorevBolumu();
          });
          const dur = document.createElement('button'); dur.type = 'button';
          dur.textContent = g.aktif ? '⏸' : '▶'; dur.title = g.aktif ? 'Duraklat' : 'Sürdür';
          dur.addEventListener('click', async () => {
            const r = await fetch('/v1/gorevler/' + g.id, { method: 'PATCH', headers: basliklar(), body: JSON.stringify({ aktif: !g.aktif }) }).catch(() => null);
            if (r && r.ok) {
              const yeni = await r.json();
              if (window.BoruAndroid) {
                if (yeni.aktif && window.BoruAndroid.gorevKur) window.BoruAndroid.gorevKur(yeni.id, yeni.zaman_ms);
                else if (window.BoruAndroid.gorevIptal) window.BoruAndroid.gorevIptal(yeni.id);
              }
              gorevBolumu();
            }
          });
          const sil = document.createElement('button'); sil.type = 'button'; sil.textContent = '✕'; sil.title = 'Sil';
          sil.addEventListener('click', async () => {
            if (!confirm('Bu görev silinsin mi?')) return;
            const r = await fetch('/v1/gorevler/' + g.id, { method: 'DELETE', headers: basliklar() }).catch(() => null);
            if (r && (r.ok || r.status === 404)) {
              if (window.BoruAndroid && window.BoruAndroid.gorevIptal) window.BoruAndroid.gorevIptal(g.id);
              gorevBolumu();
            }
          });
          satir.append(yazi, calistir, dur, sil);
          kutu.appendChild(satir);
        }
      } catch (e) { kutu.textContent = 'Yüklenemedi: ' + e.message; }
    }

    // 🖼️ Fotoğraftan resim: fotoğraf sorularındayken "çizgi film gibi yap" gibi istekler
    const FOTO_DUZENLE = /(?:(?<!\\p{L})(?:gibi|tarzında|tarzinda|stilinde|şeklinde|seklinde)\\s+(?:yap|çiz|ciz|göster|olsun|dönüştür|çevir)|(?<!\\p{L})(?:arka\\s*plan|arkaplan|gökyüzü)\\p{L}*.*(?<!\\p{L})(?:yap|değiştir|olsun|kaldır|koy)|(?<!\\p{L})(?:çizgi\\s*film|anime|karakalem|yağlı\\s*boya|sulu\\s*boya|suluboya|piksel|pixel\\s*art|kış|gece|gün\\s*batımı)\\p{L}*.*(?<!\\p{L})(?:yap|çevir|dönüştür|olsun|çiz)|(?<!\\p{L})(?:ekle|kaldır))\\p{L}*(?:\\s+m[ıi]s[ıi]n)?\\s*[.!?]*$/iu;
    function fotoDuzenlemeMi(metin) {
      return gorselTakip && !!sohbetId && !geciciMod && FOTO_DUZENLE.test(metin) && !/(?<!\\p{L})(?:yazı|metin|türkçe|ingilizce|dil)/iu.test(metin);
    }
    // 🩺 Sistem kontrolü: bulut özelliklerini gerçek servislerle kısa isteklerle dener
    const KONTROLLER = [
      { ad: 'sohbet', baslik: '💬 Sohbet (Groq)' },
      { ad: 'web', baslik: '🌐 Web araması' },
      { ad: 'gorsel', baslik: '👁️ Fotoğraf anlama' },
      { ad: 'resim', baslik: '🎨 Resim çizme' },
    ];
    const kontrolDurum = { calisiyor: false, sonuclar: {}, telefon: null };
    function kontrolSatiri(id, baslik) {
      let satir = document.getElementById('kontrol-' + id);
      if (!satir) {
        satir = document.createElement('div');
        satir.className = 'kontrol-satiri';
        satir.id = 'kontrol-' + id;
        const ust = document.createElement('div'); ust.className = 'kontrol-ust';
        const ikon = document.createElement('span'); ikon.className = 'kontrol-ikon';
        const ad = document.createElement('strong'); ad.textContent = baslik;
        const sure = document.createElement('span'); sure.className = 'kontrol-sure';
        ust.append(ikon, ad, sure);
        const ayrinti = document.createElement('div'); ayrinti.className = 'kontrol-ayrinti';
        satir.append(ust, ayrinti);
        $('kontrol-liste').appendChild(satir);
      }
      return satir;
    }
    function kontrolYaz(id, baslik, durum, ayrinti, sureMs, dugme) {
      const satir = kontrolSatiri(id, baslik);
      satir.dataset.durum = durum;
      satir.querySelector('.kontrol-ikon').textContent = { bekliyor: '⏳', ok: '✅', uyari: '⚠️', hata: '❌', sira: '•' }[durum] || '•';
      satir.querySelector('.kontrol-sure').textContent = sureMs != null ? (sureMs / 1000).toFixed(1) + ' sn' : '';
      const a = satir.querySelector('.kontrol-ayrinti');
      a.textContent = ayrinti || '';
      if (dugme) {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'kontrol-duzelt'; b.textContent = dugme.yazi;
        b.addEventListener('click', dugme.tik);
        a.appendChild(document.createElement('br')); a.appendChild(b);
      }
      kontrolDurum.sonuclar[id] = { baslik, durum, ayrinti: ayrinti || '', sureMs };
    }
    function telefonKontrol() {
      const A = window.BoruAndroid;
      if (!A || !A.sistemDurumu) return;
      let d = {};
      try { d = JSON.parse(A.sistemDurumu() || '{}'); } catch (_) { return; }
      kontrolDurum.telefon = d;
      if (d.bildirim) kontrolYaz('bildirim', '🔔 Bildirim izni', 'ok', 'Hatırlatıcı ve zamanlanmış görev bildirimleri gelebilir.');
      else kontrolYaz('bildirim', '🔔 Bildirim izni', 'hata', 'Kapalı: hatırlatıcı ve görev sonuçları gösterilemez.', null, A.bildirimIzni ? { yazi: 'İzin ver', tik: () => A.bildirimIzni() } : null);
      if (d.pil) kontrolYaz('pil', '🔋 Pil tasarrufu', 'ok', 'BÖRÜ pil kısıtlamasından muaf; zamanlanmış görevler zamanında çalışır.');
      else kontrolYaz('pil', '🔋 Pil tasarrufu', 'uyari', 'Kısıtlı: telefon uzun süre kilitliyken görevler gecikebilir. "Kısıtlama yok" seçmen önerilir.', null, A.pilAyari ? { yazi: 'Ayarla', tik: () => A.pilAyari() } : null);
      $('kontrol-surum').textContent = 'BÖRÜ ' + (d.surum || '?') + ' · Android ' + (d.android || '?');
    }
    async function kontrolleriCalistir() {
      if (kontrolDurum.calisiyor) return;
      kontrolDurum.calisiyor = true;
      $('kontrol-yeniden').disabled = true;
      telefonKontrol();
      for (const k of KONTROLLER) kontrolYaz(k.ad, k.baslik, 'sira', 'Sırada…');
      for (const k of KONTROLLER) {
        kontrolYaz(k.ad, k.baslik, 'bekliyor', 'Deneniyor…');
        try {
          const res = await fetch('/v1/kontrol', { method: 'POST', headers: basliklar(), body: JSON.stringify({ ad: k.ad }) });
          const s = await res.json().catch(() => ({}));
          if (!res.ok) kontrolYaz(k.ad, k.baslik, 'hata', s.hata || ('HTTP ' + res.status));
          else kontrolYaz(k.ad, k.baslik, s.ok ? 'ok' : 'hata', s.ayrinti, s.sure_ms);
        } catch (e) {
          kontrolYaz(k.ad, k.baslik, 'hata', 'BÖRÜ sunucusuna ulaşılamadı: ' + e.message);
        }
      }
      const s = Object.values(kontrolDurum.sonuclar);
      const hata = s.filter((x) => x.durum === 'hata').length;
      $('kontrol-ozet').textContent = hata ? ('❌ ' + hata + ' sorun bulundu. Ayrıntılar aşağıda.') : '✅ Her şey çalışıyor.';
      kontrolDurum.calisiyor = false;
      $('kontrol-yeniden').disabled = false;
    }
    function kontrolMetni() {
      const t = kontrolDurum.telefon;
      const satirlar = ['🩺 BÖRÜ sistem kontrolü · ' + new Date().toLocaleString('tr-TR')];
      if (t) satirlar.push('Sürüm ' + t.surum + ' (' + t.dagitim + ') · Android ' + t.android + ' (API ' + t.api + ')');
      const ikon = { ok: '✅', uyari: '⚠️', hata: '❌', bekliyor: '⏳', sira: '•' };
      for (const x of Object.values(kontrolDurum.sonuclar)) {
        satirlar.push(ikon[x.durum] + ' ' + x.baslik + ': ' + x.ayrinti + (x.sureMs != null ? ' (' + (x.sureMs / 1000).toFixed(1) + ' sn)' : ''));
      }
      return satirlar.join('\\n');
    }
    function kontrolPaneliniAc() {
      $('menu').classList.remove('acik');
      $('kontrol-liste').textContent = '';
      $('kontrol-ozet').textContent = '';
      $('kontrol-surum').textContent = '';
      kontrolDurum.sonuclar = {};
      $('kontrol-paneli').classList.add('open');
      kontrolleriCalistir();
    }
    $('kontrol-ac').addEventListener('click', kontrolPaneliniAc);
    $('kontrol-yeniden').addEventListener('click', () => { $('kontrol-ozet').textContent = ''; kontrolleriCalistir(); });
    $('kontrol-kopyala').addEventListener('click', (e) => kopyalaMetin(kontrolMetni(), e.currentTarget));
    $('kontrol-kapat').addEventListener('click', () => $('kontrol-paneli').classList.remove('open'));
    $('kontrol-paneli').addEventListener('click', (e) => { if (e.target.id === 'kontrol-paneli') e.target.classList.remove('open'); });
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden && $('kontrol-paneli').classList.contains('open')) telefonKontrol();
    });
    // 🎬 BÖRÜ Video: ayrı uygulama; BÖRÜ sözle verilen ayarları ona aktarır
    function videoUygulamasiniAc(ayar) {
      if (window.BoruAndroid && window.BoruAndroid.videoDuzenle) {
        window.BoruAndroid.videoDuzenle(JSON.stringify(ayar || {}));
        return true;
      }
      addBubble('🎬 BÖRÜ Video yalnızca Android telefonda çalışır: BÖRÜ Video uygulamasını kurup BÖRÜ uygulamasından tekrar dene.', 'ai');
      return false;
    }
    function videoOlaylari(son) {
      if (son && son.video_duzen) videoUygulamasiniAc(son.video_duzen);
    }
    $('video-duzenle').addEventListener('click', () => {
      ekleMenu.classList.remove('acik');
      videoUygulamasiniAc({});
    });
  </script>
</body>
</html>
"""
