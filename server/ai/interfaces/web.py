import logging
import os
import secrets
import threading
import time
from collections import defaultdict, deque

from flask import Flask, jsonify, render_template_string, request, send_from_directory
from flask_httpauth import HTTPBasicAuth
from werkzeug.security import check_password_hash, generate_password_hash

from server.ai.core import config
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory

app = Flask(__name__)
auth = HTTPBasicAuth()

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


@auth.verify_password
def verify_password(username, password):
    if username in users and check_password_hash(users.get(username), password):
        return username
    return None


def rate_limited(ip: str, now: float | None = None) -> bool:
    limit = config.rate_limit_per_minute()
    if limit <= 0:
        return False
    now = time.monotonic() if now is None else now
    hits = _hits[ip]
    while hits and now - hits[0] > 60:
        hits.popleft()
    if len(hits) >= limit:
        return True
    hits.append(now)
    return False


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
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>🐺 BÖRÜ AI</h1>
      <p>YILDIZTECH Yapay Zeka Asistanı</p>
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
  <script>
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
        const res = await fetch('/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text })
        });
        const data = await res.json();
        placeholder.classList.remove('typing');
        placeholder.textContent = data.reply || 'Cevap alınamadı.';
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
@auth.login_required
def index():
    return render_template_string(HTML)


def _answer(text: str, status: int = 200):
    """'reply' (arayüz) ve 'answer' (eski istemciler) birlikte döner."""
    return jsonify({"reply": text, "answer": text}), status


@app.route("/ask", methods=["POST"])
@auth.login_required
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
    with brain_lock:
        reply = brain.handle(text)
    return _answer(reply.full)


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
