#
# TÜRKOS ortak ürün tanımı — her TÜRKOS cihazı bunu miras alır.
# DURUM: AOSP ağacında henüz derlenip doğrulanmadı.
#

TURKOS_VERSION := 0.1.0-v1-onizleme

# --- Dil ve bölge: Türkçe varsayılan ---
PRODUCT_LOCALES := tr_TR en_US
PRODUCT_SYSTEM_PROPERTIES += \
    persist.sys.locale=tr-TR \
    persist.sys.timezone=Europe/Istanbul \
    ro.turkos.version=$(TURKOS_VERSION)

# --- TÜRKOS uygulamaları ---
PRODUCT_PACKAGES += \
    TurkosLauncher

# --- Sistem arayüzü kaynak katmanı (renkler, varsayılanlar) ---
PRODUCT_PACKAGE_OVERLAYS += device/turkos/common/overlay

# --- Güvenlik varsayılanları ---
# Kullanıcı derlemelerinde adb kapalı başlar; userdebug geliştirme içindir.
PRODUCT_PRODUCT_PROPERTIES += \
    ro.turkos.boru.cloud_default=off
