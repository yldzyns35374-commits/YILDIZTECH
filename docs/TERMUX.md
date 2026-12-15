# Termux (Android) kurulumu

Termux'u Play Store yerine **F-Droid**'den kurun.

```bash
pkg update && pkg upgrade
pkg install python unzip zip
termux-setup-storage            # izin penceresine "İzin ver"

cd ~
unzip ~/storage/downloads/YILDIZTECH_v0.5.0.zip
cd YILDIZTECH
pip install python-dotenv       # terminal sürümü için yeterli
python -m server.ai.boru.cli
```

Web arayüzü için ayrıca `pip install flask` ve `python -m server.ai.interfaces.web` (tarayıcıda `http://127.0.0.1:8000`).

Bulut zekâsı: `cp .env.example .env` ve `nano .env` ile `ANTHROPIC_API_KEY` ekleyin.

## Yedek almak (anahtarınız zip'e girmesin)

```bash
cd ~
zip -r YILDIZTECH_Yedek_$(date +%Y%m%d).zip YILDIZTECH \
  -x "YILDIZTECH/.env" "*/__pycache__/*" "YILDIZTECH/.venv/*" "YILDIZTECH/.ruff_cache/*"
cp YILDIZTECH_Yedek_*.zip ~/storage/downloads/
```

## Güncellemek

```bash
cd ~ && unzip -o ~/storage/downloads/YILDIZTECH_v0.5.0.zip
```

`.env` ve `.venv` zip'te olmadığı için etkilenmez. Hafıza veritabanını korumak için önce `cp -r YILDIZTECH YILDIZTECH_eski` ile yedek alın.
