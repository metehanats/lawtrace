"""Öğreticideki örnek belgeler (araclar/ogretici_belgeleri.py) anlatılan sonucu veriyor mu?

docs/kilavuz/ogretici.md bu sonuçlara dayanır; biri değişirse öğretici de güncellenmelidir.
Analiz sahte (boş) modelle, yalnızca kurallarla yapılır. Veriler sentetiktir.
"""

import sys
from pathlib import Path

from app.belge.isci import gorevi_isle
from app.belge.yukleme import belge_yukle
from test_celiski import _analiz, _celiskiler, _istek, acik  # noqa: F401 (acik bir fikstürdür)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "araclar"))
from ogretici_belgeleri import BELGELER, docx_baytlari  # noqa: E402


def test_ogretici_belgeleri_celiski_ve_eksik_delil_gosterir(conn, acik, depolama, istemci):
    for ad, satirlar in BELGELER.items():
        belge_yukle(conn, depolama, dava_id=acik["dava"], kullanici_id=acik["kullanici"], orijinal_ad=ad,
                    veri=docx_baytlari(satirlar))
    while gorevi_isle(conn, depolama, ("metin_cikarma",)):
        pass
    _analiz(conn, istemci, acik, depolama)

    # Adım: çelişki — kira başlangıç tarihi iki belgede farklı
    (c,) = _celiskiler(istemci, acik)
    assert "kira başlangıç tarihi" in c["aciklama"]
    assert {c["bulgu_1"]["ozet"], c["bulgu_2"]["ozet"]} == {"01.03.2023", "01.04.2023"}

    # Adım: iddia–delil haritası
    (h,) = _istek(istemci, "GET", f"/davalar/{acik['dava']}/iddia-haritasi", acik["kullanici"]).json()["dilekceler"]
    assert h["belge_adi"] == "Dava dilekçesi.docx"
    assert len(h["iddialar"]) == 3
    birinci, _, ucuncu = h["iddialar"]
    assert ("ek_atfi", "Ek-1 Kira sözleşmesi.docx") in {(b["tur"], b["belge_adi"]) for b in birinci["baglar"]}
    assert ("ek_atfi", "Ek-2 İhtarname.docx") in {(b["tur"], b["belge_adi"]) for b in ucuncu["baglar"]}
    durum = {d["metin"]: d["tur"] for d in h["deliller"]}
    assert durum == {"Kira sözleşmesi (Ek-1)": "dosyada", "İhtarname (Ek-2)": "dosyada",
                     "Banka dekontları": "eksik", "Tanık beyanları": "belge_disi"}
