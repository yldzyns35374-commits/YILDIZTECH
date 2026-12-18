#
# TÜRKOS ortak ürün tanımı — her TÜRKOS cihazı bunu miras alır.
# DURUM: AOSP ağacında henüz derlenip doğrulanmadı.
#

TURKOS_VERSION := 0.2.0-v2-onizleme

# --- Dil ve bölge: Türkçe varsayılan ---
PRODUCT_LOCALES := tr_TR en_US
PRODUCT_SYSTEM_PROPERTIES += \
    persist.sys.locale=tr-TR \
    persist.sys.timezone=Europe/Istanbul \
    ro.turkos.version=$(TURKOS_VERSION)

# --- TÜRKOS uygulamaları ---
PRODUCT_PACKAGES += \
    TurkosLauncher \
    BoruService \
    BoruBulut

# BoruService için özel SELinux alanı (taslak). İlk başarılı AOSP derlemesinden sonra
# etkinleştirilecek; doğrulanmadan açılırsa derlemeyi kırabilir. Bkz. sepolicy/README.md
# PRODUCT_PRIVATE_SEPOLICY_DIRS += device/turkos/common/sepolicy/private

# --- Sistem arayüzü kaynak katmanı (renkler, varsayılanlar) ---
PRODUCT_PACKAGE_OVERLAYS += device/turkos/common/overlay

# --- Güvenlik varsayılanları ---
# Kullanıcı derlemelerinde adb kapalı başlar; userdebug geliştirme içindir.
PRODUCT_PRODUCT_PROPERTIES += \
    ro.turkos.boru.cloud_default=off
