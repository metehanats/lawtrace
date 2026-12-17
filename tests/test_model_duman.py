"""Gerçek yerel modelle duman testi: model güncellenince ya da Ollama değişince analiz bozulursa fark edilsin.

Diğer bütün analiz testleri sahte modelle çalışır. Bu test bilgisayardaki Ollama'yı ve modeli kullanır;
Ollama çalışmıyorsa ya da model kurulu değilse nedenini yazarak atlanır. Model sürümüne bağlı kalmamak için
yalnızca sağlam şeyler denetlenir: yanıt gelir, en az bir kişi/kurum bulunur ve modelin her bulgusunun
alıntısı sayfada birebir geçer (kaynaksız bulgu kaydedilmez ilkesi). Veriler sentetiktir.

    python -m pytest tests/test_model_duman.py -v           # yalnızca bu test
    LAWTRACE_DUMAN_MODELI=qwen3.5:4b                         # denenecek model (varsayılan)
"""

import os
import time

import pytest

from app.analiz.cikarim import adlar_esit, bulgulari_cikar
from app.analiz.modeller import OllamaModeli, yerel_modeller

MODEL = os.environ.get("LAWTRACE_DUMAN_MODELI", "qwen3.5:4b")

SAYFA = (
    "T.C. İSTANBUL 7. ASLİYE TİCARET MAHKEMESİ'NE\n"
    "DAVACI: Ayşe Yılmaz\n"
    "DAVALI: Çağlar Gıda Sanayi ve Ticaret A.Ş.\n"
    "AÇIKLAMALAR: Müvekkil Ayşe Yılmaz ile davalı şirket arasında 03.11.2024 tarihinde mal satış sözleşmesi\n"
    "imzalanmıştır. Davalı, 386.420,50 TL tutarındaki bedeli ödememiştir. Tanık Hüseyin Aksoy teslimatı\n"
    "görmüştür.\n"
)


def _model_hazir() -> str | None:
    modeller = yerel_modeller()
    if modeller is None:
        return "Ollama çalışmıyor (http://127.0.0.1:11434)"
    if MODEL not in modeller:
        return f"{MODEL} kurulu değil (kurulu: {', '.join(modeller) or 'yok'})"
    return None


@pytest.mark.skipif((neden := _model_hazir()) is not None, reason=neden or "")
def test_gercek_model_kaynakli_kisi_ve_kurum_bulur():
    sayfalar = [SAYFA]
    bas = time.perf_counter()
    sonuc = bulgulari_cikar(OllamaModeli(MODEL, baglam=4096), sayfalar)
    sure = time.perf_counter() - bas

    model_bulgulari = [b for b in sonuc.bulgular if b.yontem == "model"]
    assert model_bulgulari, f"Model hiç kişi/kurum bulmadı (reddedilen: {sonuc.reddedilen})"
    # Kaynak ilkesi: modelin her bulgusu sayfadaki birebir bir alıntıya bağlı
    for b in model_bulgulari:
        assert b.sayfa_no == 1 and SAYFA[b.baslangic:b.bitis] == b.alinti, b
    kisiler = [b.deger for b in model_bulgulari if b.tur == "kisi"]
    assert any(adlar_esit(k, "Ayşe Yılmaz") for k in kisiler), kisiler
    # Kurallar (tarih ve tutar) modelden bağımsız olarak da gelmeli
    assert {"tarih", "tutar"} <= {b.tur for b in sonuc.bulgular}
    print(f"\n{MODEL}: {len(model_bulgulari)} model bulgusu, {len(sonuc.reddedilen)} reddedilen, {sure:.1f} sn")
