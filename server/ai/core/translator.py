import urllib.request
import urllib.parse
import json

def translate(text: str, target_lang: str = "tr") -> str:
    """Metni hedef dile çevirir. (Varsayılan: Türkçe)"""
    try:
        # Google Translate'in ücretsiz API uç noktasını kullanıyoruz
        encoded_text = urllib.parse.quote(text)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={target_lang}&dt=t&q={encoded_text}"
        
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            
        # Gelen veri iç içe listelerden oluşur, çevrilmiş metni çekelim
        translated_text = "".join([sentence[0] for sentence in data[0] if sentence[0]])
        return translated_text
        
    except Exception as e:
        return f"Çeviri yapılamadı. (Hata: {e})"
