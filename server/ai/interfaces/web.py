import os
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request, send_from_directory
from flask_httpauth import HTTPBasicAuth
from werkzeug.security import check_password_hash, generate_password_hash

from server.ai.core import config
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.memory_sqlite import SqliteMemory

GAME_DIR = Path(__file__).resolve().parents[3] / "oyun"

app = Flask(__name__)
auth = HTTPBasicAuth()

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Kullanıcı adı ve şifre (.env'den okunur, yoksa varsayılan)
BORU_USER = os.environ.get("BORU_USER", "yunus")
BORU_PASS = os.environ.get("BORU_PASS", "boru2026")

users = {BORU_USER: generate_password_hash(BORU_PASS)}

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
        if ((data.reply || '').includes('/oyun')) {
          const a = document.createElement('a');
          a.href = '/oyun';
          a.textContent = '🛷 Oyunu aç';
          a.style.cssText = 'display:inline-block;margin-top:8px;padding:8px 14px;border-radius:12px;background:#ff3d6e;color:#fff;font-weight:700;text-decoration:none';
          placeholder.appendChild(document.createElement('br'));
          placeholder.appendChild(a);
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
@auth.login_required
def index():
    return render_template_string(HTML)


def _answer(message: str, status: int = 200):
    # "reply" web arayüzü için, "answer" README'deki REST API için: ikisi aynı metin.
    return jsonify({"reply": message, "answer": message}), status


@app.route("/ask", methods=["POST"])
@auth.login_required
def ask():
    ip = request.remote_addr or "unknown"
    if rate_limited(ip):
        return _answer("Çok fazla mesaj gönderdin. Biraz bekle.", 429)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _answer('Geçersiz istek: {"text": "..."} biçiminde JSON gönder.', 400)
    text = str(data.get("text") or data.get("q") or "").strip()
    if not text:
        return _answer("Boş mesaj gönderdin.", 400)
    limit = config.max_message_length()
    if len(text) > limit:
        return _answer(f"Mesaj çok uzun (en fazla {limit} karakter).", 413)
    with brain_lock:
        reply = brain.handle(text)
    return _answer(reply.full)


@app.route("/health")
def health():
    # Şifresiz: Docker sağlık kontrolü buraya giriş yapmadan sorar. Kişisel veri döndürmez.
    return jsonify({"status": "ok"})


@app.route("/oyun")
@auth.login_required
def oyun():
    """Kızak Kapışması: tek dosyalık tarayıcı oyunu."""
    if not (GAME_DIR / "index.html").is_file():
        return jsonify({"error": "Oyun dosyası bulunamadı."}), 404
    return send_from_directory(GAME_DIR, "index.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(os.path.join(os.path.dirname(__file__), "static"), filename)


def main() -> None:
    config.setup_logging()
    host, port = config.web_host(), config.web_port()
    print("🐺 BÖRÜ AI Web Arayüzü")
    print(f"📍 http://{host}:{port}")
    print(f"🔐 Kullanıcı: {BORU_USER}")
    if "BORU_PASS" not in os.environ:
        print("⚠️  Varsayılan şifre kullanılıyor. .env dosyasında BORU_PASS ayarla.")
    if host not in ("127.0.0.1", "localhost"):
        print("⚠️  Ağdan erişime açık: aynı ağdaki herkes BÖRÜ'yü kullanabilir.")
    print("Durdurmak için: Ctrl+C\n")
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()
