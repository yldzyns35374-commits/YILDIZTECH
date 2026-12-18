#
# TÜRKOS GSI (Genel Sistem İmajı), arm64 — fiziksel referans cihaz (Redmi Note 12 Pro 5G) için.
# Üreticinin vendor bölümü (sürücüler) olduğu gibi kalır; yalnızca system.img TÜRKOS olur.
#
# DURUM: AOSP ağacında DERLENMEDİ ve hiçbir cihazda DENENMEDİ. Taban ürün olarak AOSP'nin
# arm64 GSI'si (build/make/target/product/aosp_arm64.mk) varsayılmıştır; adını ve içeriğini
# kullanılan AOSP sürümünde doğrulayın. Bkz. docs/07-referans-cihaz.md, Aşama 3.
#
# Not: TÜRKOS uygulamaları product_specific'tir. GSI kart yapılandırmasında product bölümü
# system imajının içine (system/product) yerleştirilir; bu da ilk derlemede doğrulanacak.
#
$(call inherit-product, $(SRC_TARGET_DIR)/product/aosp_arm64.mk)
$(call inherit-product, device/turkos/common/turkos.mk)

PRODUCT_NAME := turkos_gsi_arm64
PRODUCT_DEVICE := generic_arm64
PRODUCT_BRAND := YILDIZTECH
PRODUCT_MODEL := TURKOS GSI arm64
PRODUCT_MANUFACTURER := YILDIZTECH
