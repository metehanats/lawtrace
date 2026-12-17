"""Dilekçe çeşitliliği GELİŞTİRME setindeki sonuçları sabitler (gerileme olmasın).

SAKLI set burada test edilmez: testle sabitlenirse kurallar ona göre ayarlanmış olur ve ölçüm
anlamını yitirir. SAKLI yalnızca araclar/dilekce_olcum.py ile ölçülür.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "araclar"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "sentetik_veri"))

from dilekce_cesitlilik import GELISTIRME  # noqa: E402
from dilekce_olcum import olc  # noqa: E402


def test_gelistirme_seti_gerilemez():
    s = olc(GELISTIRME, ayrinti=False)
    assert s["iddia"] == [51, 9, 12]          # doğru, fazla, kaçan
    assert s["delil"] == [84, 5, 4]
    assert s["etiket"] == [47, 48]   # 2026-12-17: sözlük genişletildi (koşullu kalıplar); kalan: bölünmüş satır
    # Kurallar; 2026-12-10 itibarıyla geliştirmede üçüncü saklı set de var (kurallar ona göre ayarlanmadı,
    # bölümleme artık modelle yapılıyor; bu değerler kural yedeğinin gerilemediğini gösterir).
    # 2026-12-11: delil türü kuralı yenilendi; "Personel dosyası" ve "Ticari defter ve kayıtlar" artık eksik
    assert s["delil_tur"] == [84, 84]
