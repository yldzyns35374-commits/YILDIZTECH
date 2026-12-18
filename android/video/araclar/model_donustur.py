"""MediaPipe kişi ayırma modelini (selfie_segmenter.tflite, Apache 2.0) BÖRÜ Video'nun
saf Java çıkarım motorunun (Sinir.java) okuduğu basit ikili biçime çevirir.

Kullanım:  python model_donustur.py selfie_segmenter.tflite kisi_ayir.bnn
Gerekenler: pip install tflite numpy   (yalnızca geliştirici bilgisayarında; uygulamaya girmez)

Biçim (little-endian int32 / float16):
  "BNN1" | tensör sayısı | her tensör: boyut sayısı, boyutlar, tür (0 yok, 1 f16, 3 int32), öğe sayısı, veri
  | işlem sayısı | her işlem: kod, giriş sayısı, girişler, çıkış sayısı, çıkışlar, parametre sayısı, parametreler
  | giriş tensörü | çıkış tensörü
DEQUANTIZE işlemleri dönüştürmede çözülür (f16 ağırlık doğrudan hedef tensöre yazılır).
"""

import struct
import sys

import numpy as np
import tflite

KOD = {
    "CONV_2D": 1, "DEPTHWISE_CONV_2D": 2, "ADD": 3, "MUL": 4, "HARD_SWISH": 5, "RELU": 6,
    "LOGISTIC": 7, "AVERAGE_POOL_2D": 8, "RESIZE_BILINEAR": 9, "Convolution2DTransposeBias": 10,
}  # fmt: skip


def secenek(op, sinif):
    o = sinif()
    t = op.BuiltinOptions()
    o.Init(t.Bytes, t.Pos)
    return o


def main(giris: str, cikis: str) -> None:
    buf = open(giris, "rb").read()
    m = tflite.Model.GetRootAsModel(buf, 0)
    g = m.Subgraphs(0)
    adlar = []
    for i in range(m.OperatorCodesLength()):
        oc = m.OperatorCodes(i)
        b = max(oc.BuiltinCode(), oc.DeprecatedBuiltinCode())
        adlar.append(oc.CustomCode().decode() if oc.CustomCode() else tflite.opcode2name(b))

    veri = {}  # tensör -> (tür, numpy)
    for j in range(g.TensorsLength()):
        t = g.Tensors(j)
        b = m.Buffers(t.Buffer())
        if b.DataLength():
            ham = b.DataAsNumpy().tobytes()
            if t.Type() == tflite.TensorType.FLOAT16:
                veri[j] = (1, np.frombuffer(ham, "<f2"))
            elif t.Type() == tflite.TensorType.INT32:
                veri[j] = (3, np.frombuffer(ham, "<i4"))
            else:
                raise SystemExit(f"desteklenmeyen sabit türü {t.Type()} ({t.Name()})")

    islemler, kullanilan = [], set()
    for i in range(g.OperatorsLength()):
        op = g.Operators(i)
        ad = adlar[op.OpcodeIndex()]
        gir = [int(x) for x in op.InputsAsNumpy() if x >= 0]
        cik = [int(x) for x in op.OutputsAsNumpy()]
        if ad == "DEQUANTIZE":
            veri[cik[0]] = veri[gir[0]]
            continue
        if ad not in KOD:
            raise SystemExit(f"desteklenmeyen işlem: {ad}")
        p = []
        if ad == "CONV_2D":
            o = secenek(op, tflite.Conv2DOptions)
            p = [o.Padding(), o.StrideW(), o.StrideH(), o.FusedActivationFunction(),
                 o.DilationWFactor(), o.DilationHFactor()]  # fmt: skip
        elif ad == "DEPTHWISE_CONV_2D":
            o = secenek(op, tflite.DepthwiseConv2DOptions)
            p = [o.Padding(), o.StrideW(), o.StrideH(), o.FusedActivationFunction(),
                 o.DilationWFactor(), o.DilationHFactor(), o.DepthMultiplier()]  # fmt: skip
        elif ad in ("ADD", "MUL"):
            o = secenek(op, tflite.AddOptions if ad == "ADD" else tflite.MulOptions)
            p = [o.FusedActivationFunction()]
        elif ad == "AVERAGE_POOL_2D":
            o = secenek(op, tflite.Pool2DOptions)
            p = [o.Padding(), o.StrideW(), o.StrideH(), o.FilterWidth(), o.FilterHeight(),
                 o.FusedActivationFunction()]  # fmt: skip
        elif ad == "RESIZE_BILINEAR":
            o = secenek(op, tflite.ResizeBilinearOptions)
            p = [int(o.AlignCorners()), int(o.HalfPixelCenters())]
        elif ad == "Convolution2DTransposeBias":
            # MediaPipe: TfLiteTransposeConvParams {padding (1 aynı, 2 geçerli), stride_w, stride_h}
            p = list(struct.unpack("<3i", op.CustomOptionsAsNumpy().tobytes()[:12]))
        kullanilan.update(gir)
        islemler.append((KOD[ad], gir, cik, p))

    gir_t = int(g.InputsAsNumpy()[0])
    cik_t = int(g.OutputsAsNumpy()[0])
    with open(cikis, "wb") as f:
        f.write(b"BNN1")
        f.write(struct.pack("<i", g.TensorsLength()))
        for j in range(g.TensorsLength()):
            sekil = [int(x) for x in g.Tensors(j).ShapeAsNumpy()] if g.Tensors(j).ShapeLength() else []
            f.write(struct.pack("<i", len(sekil)) + struct.pack(f"<{len(sekil)}i", *sekil))
            if j in veri and j in kullanilan:
                tur, d = veri[j]
                f.write(struct.pack("<ii", tur, d.size) + d.tobytes())
            else:
                f.write(struct.pack("<ii", 0, 0))
        f.write(struct.pack("<i", len(islemler)))
        for kod, gir, cik, p in islemler:
            f.write(struct.pack("<ii", kod, len(gir)) + struct.pack(f"<{len(gir)}i", *gir))
            f.write(struct.pack("<i", len(cik)) + struct.pack(f"<{len(cik)}i", *cik))
            f.write(struct.pack("<i", len(p)) + struct.pack(f"<{len(p)}i", *p))
        f.write(struct.pack("<ii", gir_t, cik_t))
    print(f"{len(islemler)} işlem, {g.TensorsLength()} tensör -> {cikis}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
