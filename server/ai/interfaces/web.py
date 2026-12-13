from flask import Flask, jsonify, render_template_string, request, send_from_directory
import os
import re

from server.ai.core.matcher import find_best
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.weather import get_weather

app = Flask(__name__)
memory = SqliteMemory()

HTML = """
<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BÖRÜ AI</title>
  <link rel="manifest" href="/static/manifest.json">
  <meta name="theme-color" content="#667eea">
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
      line-height: 1.4; word-wrap: break-word;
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
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({q: text})
        });
        const data = await res.json();
        placeholder.classList.remove('typing');
        placeholder.textContent = data.answer;
      } catch (err) {
        placeholder.classList.remove('typing');
        placeholder.textContent = 'Bağlantı hatası: ' + err.message;
      } finally {
        btn.disabled = false;
        input.disabled = false;
        input.focus();
      }
    }

    // --- SESLİ ASİSTAN KODU ---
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
      const micBtn = document.getElementById('mic');
      micBtn.style.background = '#f1c40f';
      recognition.start();
      recognition.onresult = function(event) {
        const speechResult = event.results[0][0].transcript;
        document.getElementById('q').value = speechResult;
        micBtn.style.background = '#e74c3c';
        send();
      };
      recognition.onspeechend = function() {
        recognition.stop();
        micBtn.style.background = '#e74c3c';
      };
      recognition.onerror = function(event) {
        alert('Ses tanıma hatası: ' + event.error);
        micBtn.style.background = '#e74c3c';
      };
    }
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = (data.get("q") or "").strip()
    if not question:
        return jsonify(answer="Boş mesaj gönderdin.")

    teach = re.match(r"^öğret\s*:\s*(.+?)\s*=\s*(.+)$", question, re.IGNORECASE)
    if teach:
        q_text = teach.group(1).strip()
        a_text = teach.group(2).strip()
        memory.set(q_text, a_text)
        return jsonify(answer=f"Öğrendim: '{q_text}' → '{a_text}'")

    lowered_q = question.lower()
    if "hava" in lowered_q and ("nasıl" in lowered_q or "durumu" in lowered_q):
        clean_q = re.sub(r"[^\w\s]", "", question)
        words = clean_q.split()
        city = "İstanbul"
        if "hava" in words:
            hava_index = words.index("hava")
            if hava_index > 0:
                city_candidate = words[hava_index - 1]
                if city_candidate not in ["ne", "bugün", "yarın"]:
                    city = city_candidate
        answer = get_weather(city)
        return jsonify(answer=answer)

    answer = find_best(question, memory.all())
    if answer:
        return jsonify(answer=answer)
    return jsonify(answer="Bunu henüz bilmiyorum. Bana öğretebilirsin.")

@app.route("/health")
def health():
    return jsonify(status="ok", memory_size=len(memory.all()))

@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(os.path.join(os.path.dirname(__file__), "static"), filename)

if __name__ == "__main__":
    print("🐺 BÖRÜ AI Web Arayüzü")
    print("📍 http://127.0.0.1:8000")
    print("Durdurmak için: Ctrl+C\n")
    app.run(host="0.0.0.0", port=8000, debug=False)
