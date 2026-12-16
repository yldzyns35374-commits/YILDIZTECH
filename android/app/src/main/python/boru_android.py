"""Android başlatıcı: BÖRÜ web sunucusunu telefonda 127.0.0.1 üzerinde açar.

MainActivity, BÖRÜ kodunu yazılabilir bir klasöre (base_dir) kopyalar ve
start() çağırır. Proje dosyalarındaki BASE_DIR / "database" yolları böylece
o klasörü gösterir; hafıza uygulama güncellense de korunur.
"""

import os
import sys
import threading

_server = None


def start(base_dir: str, user: str, password: str, groq_key: str = "") -> int:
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
    os.environ.setdefault("BORU_RATE_LIMIT", "0")  # tek kullanıcı, yerel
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


# Telefon düzeni: masaüstü web arayüzü ortada 90vh yüksekliğinde bir kart. Telefonda
# sayfa ekranı tam doldurur; yükseklik vh yerine %100 olduğu için klavye açılınca
# WebView ile birlikte küçülür ve yazma alanı klavyenin hemen üstünde kalır.
MOBILE_HEAD = """
<style id="boru-mobile">
  html, body { height: 100%; overflow: hidden; }
  body { min-height: 0 !important; padding: 0 !important; display: block !important; }
  .container {
    height: 100% !important; max-width: none !important;
    border-radius: 0 !important; box-shadow: none !important;
  }
  header { padding: 0.6rem 1rem !important; }
  header p { display: none; }
  #log { padding: 1rem !important; }
  .input-row { padding: 0.5rem !important; align-items: center; }
  #q { min-width: 0; }
  #send { padding: 0.75rem 1rem !important; }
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


def set_groq_key(key: str) -> None:
    """Bulut anahtarını ayarlar; boşsa bulut kapanır (cloud.py her istekte okur)."""
    key = (key or "").strip()
    if key:
        os.environ["GROQ_API_KEY"] = key
    else:
        os.environ.pop("GROQ_API_KEY", None)
