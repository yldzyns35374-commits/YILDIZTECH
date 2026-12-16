import ipaddress
import logging
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import wraps

from flask import Flask, jsonify, render_template_string, request, send_from_directory
from flask_httpauth import HTTPBasicAuth, HTTPTokenAuth, MultiAuth
from werkzeug.security import check_password_hash, generate_password_hash

from server.ai.core import config
from server.ai.core.boru_brain import BoruBrain, hafizaya_yazar_mi
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.guvenlik import EslestirmeHatasi, GuvenlikDeposu, kapsam
from server.ai.guvenlik.depo import KOD_SURESI_SN
from server.ai.interfaces.yonetim_sayfasi import YONETIM_HTML

app = Flask(__name__)
# Sahip (parola, tarayıcı/APK) ve eşleştirilmiş cihazlar (Bearer token) birlikte
basic = HTTPBasicAuth()
token_auth = HTTPTokenAuth(scheme="Bearer")
auth = MultiAuth(basic, token_auth)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

log = logging.getLogger(__name__)

# Kullanıcı adı ve parola .env'den okunur. Varsayılan parola YOK: herkesçe bilinen
# bir parola, parolasız olmaktan farksızdır.
BORU_USER = os.environ.get("BORU_USER", "yunus")
MIN_PASSWORD_LENGTH = 8


def build_users(user: str, password: str) -> dict[str, str]:
    """Parola boşsa hiçbir kullanıcı tanımlanmaz: her giriş reddedilir."""
    if not password:
        return {}
    return {user: generate_password_hash(password)}


users = build_users(BORU_USER, os.environ.get("BORU_PASS", ""))
if not users:
    log.error("BORU_PASS tanımlı değil: web girişi kapalı. .env dosyasına BORU_PASS=... ekle.")

memory = SqliteMemory()
brain = BoruBrain(memory)
brain_lock = threading.Lock()

_hits: dict[str, deque] = defaultdict(deque)
_pair_hits: dict[str, deque] = defaultdict(deque)
# Eşleştirme kodu tahminine karşı: IP başına 10 dakikada en fazla 5 deneme
ESLESTIRME_LIMITI = 5
ESLESTIRME_PENCERESI_SN = 600

_depo: GuvenlikDeposu | None = None
_depo_lock = threading.Lock()


def depo() -> GuvenlikDeposu:
    """Güvenlik deposu ilk kullanımda açılır (veri klasörü çalışma anında belirlenir)."""
    global _depo
    with _depo_lock:
        if _depo is None:
            _depo = GuvenlikDeposu()
        return _depo


@dataclass(frozen=True)
class Kimlik:
    ad: str
    kapsamlar: frozenset[str]
    cihaz_id: int | None = None  # None: sahip (parola ile giriş)

    @property
    def sahip(self) -> bool:
        return self.cihaz_id is None


# Telefon sunucu modunda uzaktan erişilen adres (ör. http://100.x.y.z:8000); yoksa None
uzak_adres: str | None = None


def _ip(adres: str | None):
    try:
        return ipaddress.ip_address(adres or "")
    except ValueError:
        return None


def yerel_mi(adres: str | None) -> bool:
    ip = _ip(adres)
    return ip is not None and ip.is_loopback


@app.before_request
def ag_denetimi():
    """BORU_IZINLI_AGLAR tanımlıysa yalnızca o ağlardan gelen istekler kabul edilir."""
    aglar = config.izinli_aglar()
    if not aglar:
        return None
    ip = _ip(request.remote_addr)
    if ip is not None and any(ip.version == ag.version and ip in ag for ag in aglar):
        return None
    return jsonify({"hata": "Bu ağdan erişim kapalı."}), 403


@basic.verify_password
def verify_password(username, password):
    if config.sahip_yalniz_yerel() and not yerel_mi(request.remote_addr):
        return None  # uzaktan yalnızca eşleştirilmiş cihazlar (token)
    if username in users and check_password_hash(users.get(username), password):
        return Kimlik(ad=username, kapsamlar=kapsam.SAHIP)
    return None


@token_auth.verify_token
def verify_token(token):
    cihaz = depo().dogrula(token) if token else None
    if cihaz is None:
        return None
    return Kimlik(ad=cihaz.ad, kapsamlar=cihaz.kapsamlar, cihaz_id=cihaz.id)


def kimlik() -> Kimlik | None:
    return auth.current_user()


def _yetki_yok(gerekli: str):
    return jsonify({"hata": f"Bu cihazın '{gerekli}' yetkisi yok."}), 403


def kapsam_gerekli(gerekli: str):
    """Giriş + kapsam denetimi. Yetkisiz istek denetim kaydına işlenir."""

    def sarmal(f):
        @wraps(f)
        @auth.login_required
        def ic(*args, **kwargs):
            k = kimlik()
            if gerekli not in k.kapsamlar:
                depo().denetle("yetki_reddedildi", k.cihaz_id, kapsam=gerekli, yol=request.path)
                return _yetki_yok(gerekli)
            return f(*args, **kwargs)

        return ic

    return sarmal


def _limit_asildi(
    kayit: dict[str, deque], ip: str, limit: int, pencere: float, now: float | None
) -> bool:
    if limit <= 0:
        return False
    now = time.monotonic() if now is None else now
    hits = kayit[ip]
    while hits and now - hits[0] > pencere:
        hits.popleft()
    if len(hits) >= limit:
        return True
    hits.append(now)
    return False


def rate_limited(ip: str, now: float | None = None) -> bool:
    if yerel_mi(ip):
        return False  # bu cihazın kendisi (sahip) sınırlanmaz
    return _limit_asildi(_hits, ip, config.rate_limit_per_minute(), 60, now)


def eslestirme_limiti(ip: str, now: float | None = None) -> bool:
    return _limit_asildi(_pair_hits, ip, ESLESTIRME_LIMITI, ESLESTIRME_PENCERESI_SN, now)


HTML = """
<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BÖRÜ AI</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: system-ui, -apple-system, sans-serif;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      min-height: 100vh; margin: 0; padding: 1rem;
      display: flex; justify-content: center; align-items: center;
    }
    .container {
      width: 100%; max-width: 700px; background: white; border-radius: 16px;
      box-shadow: 0 20px 60px rgba(0,0,0,0.3); overflow: hidden;
      display: flex; flex-direction: column; height: 90vh;
    }
    header {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white; padding: 1.25rem 1.5rem; text-align: center;
    }
    header h1 { margin: 0; font-size: 1.5rem; }
    header p { margin: 0.25rem 0 0; opacity: 0.9; font-size: 0.9rem; }
    header { position: relative; }
    #yonetim-link {
      position: absolute; right: 1rem; top: 50%; transform: translateY(-50%);
      color: white; text-decoration: none; font-size: 1.3rem;
    }
    #log { flex: 1; overflow-y: auto; padding: 1.5rem; background: #f8f9fa; }
    .msg { margin-bottom: 1rem; display: flex; gap: 0.5rem; }
    .msg.user { justify-content: flex-end; }
    .bubble {
      max-width: 80%; padding: 0.75rem 1rem; border-radius: 16px;
      line-height: 1.4; word-wrap: break-word; white-space: pre-wrap;
    }
    .user .bubble { background: #667eea; color: white; border-bottom-right-radius: 4px; }
    .ai .bubble {
      background: white; color: #333; border: 1px solid #e0e0e0;
      border-bottom-left-radius: 4px;
    }
    .input-row {
      display: flex; gap: 0.5rem; padding: 1rem; background: white;
      border-top: 1px solid #e0e0e0;
    }
    #q {
      flex: 1; padding: 0.75rem 1rem; border: 1px solid #ddd;
      border-radius: 24px; font-size: 1rem; outline: none;
    }
    #q:focus { border-color: #667eea; }
    button {
      padding: 0.75rem 1.5rem; background: #667eea; color: white;
      border: none; border-radius: 24px; cursor: pointer;
      font-size: 1rem; font-weight: 600;
    }
    button:hover { background: #5568d3; }
    button:disabled { background: #ccc; cursor: not-allowed; }
    #mic { background: #e74c3c; padding: 0.75rem 1rem; }
    #mic:hover { background: #c0392b; }
    .typing::after { content: '...'; animation: dots 1.5s steps(4, end) infinite; }
    @keyframes dots {
      0%, 20% { content: ''; } 40% { content: '.'; }
      60% { content: '..'; } 80%, 100% { content: '...'; }
    }
    #pair {
      position: fixed; inset: 0; background: rgba(40,30,80,0.85);
      display: none; align-items: center; justify-content: center; padding: 1rem;
    }
    #pair.open { display: flex; }
    #pair form {
      background: white; border-radius: 16px; padding: 1.5rem; width: 100%;
      max-width: 360px; display: flex; flex-direction: column; gap: 0.75rem;
    }
    #pair h2 { margin: 0; font-size: 1.2rem; }
    #pair p { margin: 0; color: #555; font-size: 0.9rem; }
    #pair input {
      padding: 0.75rem 1rem; border: 1px solid #ddd; border-radius: 12px; font-size: 1rem;
    }
    #pair-code { letter-spacing: 0.4em; text-align: center; font-size: 1.4rem !important; }
    #pair-err { color: #c0392b; min-height: 1.2em; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>🐺 BÖRÜ AI</h1>
      <p>YILDIZTECH Yapay Zeka Asistanı</p>
      {% if not token_modu %}<a id="yonetim-link" href="/cihazlar" title="Cihazlar">🔐</a>{% endif %}
    </header>
    <div id="log">
      <div class="msg ai"><div class="bubble">Merhaba! Ben BÖRÜ. Bana bir şeyler öğretmek için "öğret: soru = cevap" yazabilirsin. Sesli konuşmak için mikrofona bas.</div></div>
    </div>
    <div class="input-row">
      <input id="q" placeholder="Mesajını yaz..." autocomplete="off" autofocus>
      <button id="mic" onclick="startVoice()" title="Sesli Konuş">🎤</button>
      <button id="send" onclick="send()">Gönder</button>
    </div>
  </div>
  <div id="pair">
    <form id="pair-form" autocomplete="off">
      <h2>🔐 Cihazı eşleştir</h2>
      <p>Sahip cihazında <b>boru-guvenlik eslestir</b> ile üretilen 6 haneli kodu gir.</p>
      <input id="pair-code" inputmode="numeric" maxlength="6" placeholder="••••••" required>
      <input id="pair-name" maxlength="40" placeholder="Cihaz adı (ör. Tablet)">
      <div id="pair-err"></div>
      <button type="submit">Eşleştir</button>
    </form>
  </div>
  <script>
    const TOKEN_MODU = {{ 'true' if token_modu else 'false' }};
    const TOKEN_KEY = 'boru_token';
    const pair = document.getElementById('pair');
    function token() { return localStorage.getItem(TOKEN_KEY); }
    function openPair(msg) {
      document.getElementById('pair-err').textContent = msg || '';
      pair.classList.add('open');
      document.getElementById('pair-code').focus();
    }
    document.getElementById('pair-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const kod = document.getElementById('pair-code').value.trim();
      const ad = document.getElementById('pair-name').value.trim();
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

    const log = document.getElementById('log');
    const input = document.getElementById('q');
    const btn = document.getElementById('send');

    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
    function scrollBottom() { log.scrollTop = log.scrollHeight; }

    function addBubble(text, who) {
      const div = document.createElement('div');
      div.className = 'msg ' + who;
      const bubble = document.createElement('div');
      bubble.className = 'bubble';
      bubble.textContent = text;
      div.appendChild(bubble);
      log.appendChild(div);
      scrollBottom();
      return bubble;
    }

    async function send() {
      const text = input.value.trim();
      if (!text) return;
      addBubble(text, 'user');
      input.value = '';
      btn.disabled = true;
      input.disabled = true;
      const placeholder = addBubble('', 'ai');
      placeholder.classList.add('typing');
      try {
        const headers = { 'Content-Type': 'application/json' };
        if (TOKEN_MODU) headers['Authorization'] = 'Bearer ' + (token() || '');
        const res = await fetch('/ask', { method: 'POST', headers, body: JSON.stringify({ text }) });
        placeholder.classList.remove('typing');
        if (TOKEN_MODU && res.status === 401) {
          localStorage.removeItem(TOKEN_KEY);
          placeholder.textContent = 'Bu cihazın erişimi yok ya da iptal edildi.';
          openPair('Yeniden eşleştirmen gerekiyor.');
        } else {
          const data = await res.json();
          placeholder.textContent = data.reply || data.hata || 'Cevap alınamadı.';
        }
      } catch (e) {
        placeholder.classList.remove('typing');
        placeholder.textContent = 'Hata: ' + e.message;
      }
      btn.disabled = false;
      input.disabled = false;
      input.focus();
      scrollBottom();
    }

    function startVoice() {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        alert("Tarayıcınız ses tanımayı desteklemiyor. Lütfen Chrome kullanın.");
        return;
      }
      const recognition = new SpeechRecognition();
      recognition.lang = 'tr-TR';
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;
      recognition.onresult = (event) => {
        const text = event.results[0][0].transcript;
        input.value = text;
        send();
      };
      recognition.onerror = (event) => {
        alert('Ses hatası: ' + event.error);
      };
      recognition.start();
    }
  </script>
</body>
</html>
"""


@app.route("/")
@basic.login_required
def index():
    return render_template_string(HTML, token_modu=False)


@app.route("/c")
def cihaz_sayfasi():
    """Eşleştirilmiş cihazların arayüzü: sayfa veri içermez, her istek token ister."""
    return render_template_string(HTML, token_modu=True)


@app.route("/cihazlar")
@basic.login_required
def yonetim_sayfasi():
    """Sahip için cihaz yönetimi: kod üret, cihazları listele ve iptal et."""
    d = depo()
    html = render_template_string(
        YONETIM_HTML,
        kapsamlar=[[k, kapsam.ACIKLAMA[k]] for k in kapsam.KAPSAMLAR],
        varsayilan=sorted(kapsam.VARSAYILAN),
        totp_var=d.totp_var(),
        olaylar=d.denetim(son=20),
        uzak_adres=uzak_adres,
    )
    return html, 200, {"Cache-Control": "no-store"}


def _answer(text: str, status: int = 200):
    """'reply' (arayüz) ve 'answer' (eski istemciler) birlikte döner."""
    return jsonify({"reply": text, "answer": text}), status


@app.route("/ask", methods=["POST"])
@kapsam_gerekli(kapsam.SOHBET)
def ask():
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        return _answer("Çok fazla mesaj gönderdin. Biraz bekle.", 429)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _answer("Geçersiz istek: JSON gövde bekleniyor.", 400)
    text = str(data.get("text") or data.get("q") or "").strip()
    if not text:
        return _answer("Boş mesaj gönderdin.", 400)
    if len(text) > config.max_message_length():
        return _answer("Mesajın çok uzun, biraz kısalt.", 413)
    k = kimlik()
    if kapsam.HAFIZA_YAZ not in k.kapsamlar and hafizaya_yazar_mi(text):
        depo().denetle("yetki_reddedildi", k.cihaz_id, kapsam=kapsam.HAFIZA_YAZ, yol=request.path)
        return _answer(f"Bu cihazın hafızayı değiştirme yetkisi ({kapsam.HAFIZA_YAZ}) yok.", 403)
    with brain_lock:
        reply = brain.handle(text)
    return _answer(reply.full)


def _json() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@app.route("/v1/eslestir", methods=["POST"])
def eslestir():
    """Tek kullanımlık kodla yeni cihaz eşleştirir. Token yalnızca bir kez gösterilir."""
    ip = request.remote_addr or "unknown"
    if eslestirme_limiti(ip):
        depo().denetle("eslestirme_sinirlandi", ip=ip)
        return jsonify({"hata": "Çok fazla deneme. 10 dakika sonra tekrar dene."}), 429
    data = _json()
    try:
        cihaz, tok = depo().eslestir(str(data.get("kod") or ""), str(data.get("ad") or "") or None)
    except EslestirmeHatasi as e:
        return jsonify({"hata": str(e)}), 400
    return (
        jsonify({"token": tok, "cihaz_id": cihaz.id, "ad": cihaz.ad, "kapsamlar": _sirali(cihaz)}),
        201,
    )


def _sirali(k) -> list[str]:
    return [x for x in kapsam.KAPSAMLAR if x in k.kapsamlar]


@app.route("/v1/ben")
@auth.login_required
def ben():
    k = kimlik()
    return jsonify({"ad": k.ad, "cihaz_id": k.cihaz_id, "sahip": k.sahip, "kapsamlar": _sirali(k)})


def _cihaz_json(c) -> dict:
    return {
        "id": c.id,
        "ad": c.ad,
        "kapsamlar": _sirali(c),
        "olusturma": c.olusturma,
        "son_gorulme": c.son_gorulme,
        "iptal": c.iptal,
    }


@app.route("/v1/cihazlar")
@kapsam_gerekli(kapsam.YONETIM)
def cihaz_listesi():
    tumu = request.args.get("tumu") == "1"
    return jsonify({"cihazlar": [_cihaz_json(c) for c in depo().cihazlar(iptal_dahil=tumu)]})


@app.route("/v1/cihazlar/<int:cihaz_id>", methods=["DELETE"])
@kapsam_gerekli(kapsam.YONETIM)
def cihaz_iptal(cihaz_id: int):
    k = kimlik()
    if depo().iptal(cihaz_id, neden=f"{k.ad} tarafından"):
        return jsonify({"iptal": True})
    return jsonify({"hata": "Böyle etkin bir cihaz yok."}), 404


@app.route("/v1/eslestirme-kodu", methods=["POST"])
@kapsam_gerekli(kapsam.YONETIM)
def eslestirme_kodu():
    """Yeni cihaz için kod üretir. Yönetim yetkisi vermek, kuruluysa TOTP ister."""
    data = _json()
    try:
        secilen = kapsam.ayristir(str(data.get("kapsamlar") or ""))
    except kapsam.KapsamHatasi as e:
        return jsonify({"hata": str(e)}), 400
    totp_kod = str(data.get("totp") or "")
    if kapsam.YONETIM in secilen and depo().totp_var() and not depo().totp_dogrula(totp_kod):
        return jsonify({"hata": "Yönetim yetkisi için geçerli TOTP kodu gerekli."}), 403
    kod = depo().eslestirme_kodu_olustur(str(data.get("ad") or "") or None, secilen)
    return (
        jsonify(
            {
                "kod": kod,
                "sure_sn": KOD_SURESI_SN,
                "kapsamlar": [x for x in kapsam.KAPSAMLAR if x in secilen],
            }
        ),
        201,
    )


@app.route("/health")
@auth.login_required(optional=True)
def health():
    """Sağlık kontrolü (Docker) parolasız çalışır; ayrıntı yalnızca girişle görünür."""
    if auth.current_user() is None:
        return jsonify({"status": "ok"})
    return jsonify({"status": "ok", "memory": len(memory.all())})


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(os.path.join(os.path.dirname(__file__), "static"), filename)


def password_problem(password: str) -> str | None:
    """Başlamayı engelleyen parola sorunu (yoksa None)."""
    if not password:
        return "BORU_PASS tanımlı değil."
    return None


def main() -> None:
    config.setup_logging()
    host, port = config.web_host(), config.web_port()
    password = os.environ.get("BORU_PASS", "")
    problem = password_problem(password)
    if problem:
        print(f"✗ {problem} Web arayüzü parolasız açılmaz.")
        print("  .env dosyasına bir parola ekle, örneğin (rastgele üretildi):")
        print(f"  BORU_PASS={secrets.token_urlsafe(18)}")
        raise SystemExit(2)
    print("🐺 BÖRÜ AI Web Arayüzü")
    print(f"📍 http://{host}:{port}")
    print(f"🔐 Kullanıcı: {BORU_USER}")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"⚠️  Parola kısa: en az {MIN_PASSWORD_LENGTH} karakter önerilir.")
    if host not in ("127.0.0.1", "localhost"):
        print("⚠️  Ağdan erişime açık: aynı ağdaki herkes BÖRÜ'yü kullanabilir.")
    print("Durdurmak için: Ctrl+C\n")
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()
