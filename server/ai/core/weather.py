import urllib.request
import urllib.parse
import json

# Türkçe karakterleri İngilizce'ye çevir (API uyumluluğu için)
TR_TO_EN = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

def get_weather(city: str) -> str:
    """Şehir adına göre canlı hava durumunu döndürür."""
    
    # 1. Şehir adını temizle
    clean_city = city.split("'")[0].strip().lower()
    
    # Ekleri temizle (istanbulda -> istanbul)
    if clean_city.endswith("da") or clean_city.endswith("de"):
        clean_city = clean_city[:-2]
    elif clean_city.endswith("ta") or clean_city.endswith("te"):
        clean_city = clean_city[:-2]
    
    # Türkçe karakterleri İngilizce'ye çevir ve ilk harfi büyüt
    clean_city = clean_city.translate(TR_TO_EN).capitalize()

    try:
        # 2. Şehrin koordinatlarını bul
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(clean_city)}&count=1&language=tr&format=json"
        req = urllib.request.Request(geo_url, headers={'User-Agent': 'BORU-AI'})
        
        with urllib.request.urlopen(req, timeout=5) as response:
            geo_data = json.loads(response.read().decode())
            
        if not geo_data.get("results"):
            return f"Üzgünüm, '{city}' şehrini bulamadım. (API'ye '{clean_city}' olarak sorguladım.)"
            
        location = geo_data["results"][0]
        lat = location["latitude"]
        lon = location["longitude"]
        name = location["name"]
        
        # 3. Hava durumunu al
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        req_w = urllib.request.Request(weather_url, headers={'User-Agent': 'BORU-AI'})
        
        with urllib.request.urlopen(req_w, timeout=5) as response:
            weather_data = json.loads(response.read().decode())
            
        current = weather_data.get("current_weather", {})
        temp = current.get("temperature")
        wind = current.get("windspeed")
        
        # 4. Hava durumu kodunu Türkçe'ye çevir
        weather_codes = {
            0: "Açık", 1: "Az bulutlu", 2: "Parçalı bulutlu", 3: "Kapalı",
            45: "Sisli", 48: "Kırağılı sis", 51: "Hafif çisenti", 53: "Çisenti",
            55: "Yoğun çisenti", 61: "Hafif yağmurlu", 63: "Yağmurlu", 65: "Şiddetli yağmurlu",
            71: "Hafif kar", 73: "Kar yağışlı", 75: "Yoğun kar", 95: "Fırtına"
        }
        code = current.get("weathercode", 0)
        desc = weather_codes.get(code, "Bilinmiyor")
        
        return f"🌤️ {name} için hava durumu:\nSıcaklık: {temp}°C\nDurum: {desc}\nRüzgar: {wind} km/s"
        
    except Exception as e:
        return f"Hava durumu alınamadı. (Hata: {e})"
