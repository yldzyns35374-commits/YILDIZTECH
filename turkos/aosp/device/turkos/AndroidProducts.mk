# TÜRKOS ürün listesi. Android 14+ lunch biçimi: <ürün>-<yayın>-<varyant>
#   turkos_cf_x86_64 : sanal cihaz (Cuttlefish), geliştirme
#   turkos_gsi_arm64 : fiziksel arm64 cihazlar için GSI (referans: Redmi Note 12 Pro 5G), DENENMEDİ
PRODUCT_MAKEFILES := \
    $(LOCAL_DIR)/cf_x86_64/turkos_cf_x86_64.mk \
    $(LOCAL_DIR)/gsi_arm64/turkos_gsi_arm64.mk

COMMON_LUNCH_CHOICES := \
    turkos_cf_x86_64-trunk_staging-userdebug \
    turkos_gsi_arm64-trunk_staging-userdebug
