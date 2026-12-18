"""Android başlatıcı: BÖRÜ web sunucusunu telefonda 127.0.0.1 üzerinde açar.

MainActivity, BÖRÜ kodunu yazılabilir bir klasöre (base_dir) kopyalar ve
start() çağırır. Proje dosyalarındaki BASE_DIR / "database" yolları böylece
o klasörü gösterir; hafıza uygulama güncellense de korunur.

Sunucu modu (sunucu_ac): aynı uygulama ikinci bir adreste, yalnızca Tailscale
arayüzünün IP'sinde dinlenir. Uzaktan yalnızca eşleştirilmiş cihazlar (token)
girebilir; sahip parolası yalnızca telefonun kendisinden geçer.
"""

import os
import sys
import threading

_server = None
_uzak = None
_uzak_istek = None  # istenen (host, port); port 0 olabilir
_uzak_lock = threading.Lock()

# Uzaktan erişime izin verilen ağlar: telefonun kendisi ve Tailscale (100.64.0.0/10,
# fd7a:115c:a1e0::/48). Sunucu zaten yalnızca Tailscale IP'sine bağlanır; bu ikinci kat.
IZINLI_AGLAR = "127.0.0.0/8,::1/128,100.64.0.0/10,fd7a:115c:a1e0::/48"


def start(
    base_dir: str,
    user: str,
    password: str,
    groq_key: str = "",
    dagitim: str = "tam",
    bildirim_formu: str = "",
) -> int:
    """Sunucuyu arka planda başlatır ve portu döndürür (tekrar çağrılırsa aynı port)."""
    global _server
    if _server is not None:
        return _server.server_port

    if base_dir not in sys.path:
        sys.path.insert(0, base_dir)
    os.chdir(base_dir)

    # web.py bunları içe aktarılırken okur: önce ayarla
    os.environ["BORU_USER"] = user
    os.environ["BORU_PASS"] = password
    os.environ["BORU_SAHIP_YALNIZ_YEREL"] = "1"  # sahip parolası uzaktan geçmez
    os.environ["BORU_IZINLI_AGLAR"] = IZINLI_AGLAR
    os.environ["BORU_DAGITIM"] = dagitim
    if dagitim == "play":
        # Google Play kuralı: uygulama kendi kodunu Play dışında değiştiremez
        os.environ["BORU_GELISIM_MODU"] = "kapali"
    if bildirim_formu:
        os.environ["BORU_BILDIRIM_FORMU"] = bildirim_formu
    set_groq_key(groq_key)

    from werkzeug.serving import make_server

    from server.ai.core import config
    from server.ai.interfaces import web

    config.setup_logging()
    _install_mobile_layout(web.app)
    # Port 0: işletim sistemi boş bir port seçer (başka uygulamayla çakışmaz)
    _server = make_server("127.0.0.1", 0, web.app, threaded=True)
    threading.Thread(target=_server.serve_forever, name="boru-web", daemon=True).start()
    return _server.server_port


def sunucu_ac(host: str, port: int) -> str:
    """Uzak erişimi host:port üzerinde açar ve adresi döndürür. Zaten aynı adreste
    açıksa dokunmaz; farklı adresteyse (Tailscale IP'si değiştiyse) yeniden açar."""
    global _uzak, _uzak_istek
    from werkzeug.serving import make_server

    from server.ai.interfaces import web

    with _uzak_lock:
        if _uzak is not None:
            if _uzak_istek == (host, port):
                return web.uzak_adres
            _kapat()
        _uzak = make_server(host, port, web.app, threaded=True)
        _uzak_istek = (host, port)
        threading.Thread(target=_uzak.serve_forever, name="boru-uzak", daemon=True).start()
        adres_host = f"[{host}]" if ":" in host else host
        web.uzak_adres = f"http://{adres_host}:{_uzak.server_port}"
        return web.uzak_adres


def _kapat() -> None:
    global _uzak, _uzak_istek
    from server.ai.interfaces import web

    _uzak_istek = None
    if _uzak is not None:
        _uzak.shutdown()
        _uzak.server_close()
        _uzak = None
    web.uzak_adres = None


def sunucu_kapat() -> None:
    """Uzak erişimi kapatır (telefondaki arayüz çalışmaya devam eder)."""
    with _uzak_lock:
        _kapat()


def sunucu_adresi() -> str:
    """Açıksa uzak adres, değilse boş metin."""
    from server.ai.interfaces import web

    return web.uzak_adres or ""


# Telefon düzeni: sayfa ekranı tam doldurur; yükseklik görünen alana (visualViewport)
# sabitlenir, böylece klavye açılınca yazma kutusu klavyenin hemen üstünde kalır.
MOBILE_HEAD = """
<style id="boru-mobile">
  /* Uygulamada pencere zaten tam ekran: masaüstü gölgesi ve kenar boşlukları gereksiz */
  html, body { overflow: hidden; }
  .uygulama { max-width: none !important; box-shadow: none !important; }
  #log { padding-left: 0.6rem !important; padding-right: 0.6rem !important; }
</style>
<script>
  // Sayfayı görünen alanın gerçek yüksekliğine sabitle: klavye nasıl bildirilirse
  // bildirilsin yazma alanı görünen alanın en altında kalır. Son mesaj görünür kalır.
  (function () {
    function fit() {
      var vv = window.visualViewport;
      var h = Math.round(vv ? vv.height : window.innerHeight);
      document.documentElement.style.height = h + 'px';
      if (document.body) document.body.style.height = h + 'px';
      window.scrollTo(0, 0);
      var log = document.getElementById('log');
      if (log) log.scrollTop = log.scrollHeight;
    }
    if (window.visualViewport) window.visualViewport.addEventListener('resize', fit);
    window.addEventListener('resize', fit);
    document.addEventListener('DOMContentLoaded', fit);
    document.addEventListener('focusin', function () { setTimeout(fit, 300); });
  })();
</script>
"""


def _install_mobile_layout(app) -> None:
    from flask import request

    @app.after_request
    def _mobile(resp):
        if request.path == "/" and resp.mimetype == "text/html":
            html = resp.get_data(as_text=True)
            resp.set_data(html.replace("</head>", MOBILE_HEAD + "</head>", 1))
            resp.headers["Cache-Control"] = "no-store"  # eski sayfa önbellekten gelmesin
        return resp


def set_resim_anahtari(key: str) -> None:
    """Pollinations resim anahtarı (isteğe bağlı); boşsa anahtarsız servisler denenir."""
    key = (key or "").strip()
    if key:
        os.environ["BORU_RESIM_ANAHTARI"] = key
    else:
        os.environ.pop("BORU_RESIM_ANAHTARI", None)


def set_github_anahtari(key: str) -> None:
    """GitHub anahtarı (isteğe bağlı): zip projelerden APK derlemek için (GitHub Actions)."""
    key = (key or "").strip()
    if key:
        os.environ["BORU_GITHUB_ANAHTARI"] = key
    else:
        os.environ.pop("BORU_GITHUB_ANAHTARI", None)


def set_groq_key(key: str) -> None:
    """Bulut anahtarını ayarlar; boşsa bulut kapanır (cloud.py her istekte okur)."""
    key = (key or "").strip()
    if key:
        os.environ["GROQ_API_KEY"] = key
    else:
        os.environ.pop("GROQ_API_KEY", None)


def altyazi(yol: str, dil: str = "tr") -> str:
    """📝 BÖRÜ Video'dan gelen sesi yazıya döker; JSON metni döndürür."""
    import json

    from server.ai.dil.altyazi import yaziya_dok

    return json.dumps(yaziya_dok(yol, dil), ensure_ascii=False)
