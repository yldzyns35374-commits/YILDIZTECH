#
# TÜRKOS referans geliştirme hedefi: Cuttlefish (sanal cihaz, x86_64).
# Gerçek donanım gerektirmez; V1–V2 geliştirmesi burada yapılır.
# Yol, AOSP sürümüne göre değişebilir: device/google/cuttlefish altında doğrulayın.
#
$(call inherit-product, device/google/cuttlefish/vsoc_x86_64_only/phone/aosp_cf.mk)
$(call inherit-product, device/turkos/common/turkos.mk)

PRODUCT_NAME := turkos_cf_x86_64
PRODUCT_DEVICE := vsoc_x86_64_only
PRODUCT_BRAND := YILDIZTECH
PRODUCT_MODEL := TURKOS sanal cihaz (Cuttlefish x86_64)
PRODUCT_MANUFACTURER := YILDIZTECH
