"""Öğreticideki (docs/kilavuz/ogretici.md) örnek belgeleri üretir. TÜM İÇERİK UYDURMADIR.

Belgelere bilerek iki şey yerleştirilmiştir:
- Kira başlangıç tarihi dilekçede 01.03.2023, sözleşmede 01.04.2023 yazar → çelişki.
- Delil listesindeki "Banka dekontları" dosyaya konmaz → "Dosyada bulunamadı".

    python araclar/ogretici_belgeleri.py        # docs/kilavuz/ornek-belgeler/ altına yazar

tests/test_ogretici.py, bu belgelerin öğreticide anlatılan sonucu verdiğini denetler.
"""

import io
from pathlib import Path

import docx

KLASOR = Path(__file__).resolve().parents[1] / "docs" / "kilavuz" / "ornek-belgeler"

BELGELER: dict[str, list[str]] = {
    "Dava dilekçesi.docx": [
        "İZMİR NÖBETÇİ SULH HUKUK MAHKEMESİ'NE",
        "DAVACI : Deniz Sentetik",
        "DAVALI : Kaan Örnek",
        "KONU : Ödenmeyen kira bedellerinin tahsili talebidir.",
        "AÇIKLAMALAR :",
        "1. Davalı, müvekkile ait Karşıyaka'daki daireyi 01.03.2023 başlangıç tarihli kira sözleşmesi ile "
        "aylık 15.000,00 TL bedelle kiralamıştır (Ek-1).",
        "2. Davalı, 2025 yılı ocak, şubat ve mart aylarına ait toplam 45.000,00 TL kira bedelini ödememiştir.",
        "3. Davalıya 10.04.2025 tarihli ihtarname gönderilmiş, ancak ödeme yapılmamıştır (Ek-2).",
        "DELİLLER :",
        "1- Kira sözleşmesi (Ek-1)",
        "2- İhtarname (Ek-2)",
        "3- Banka dekontları",
        "4- Tanık beyanları",
        "SONUÇ VE İSTEM : 45.000,00 TL kira alacağının davalıdan tahsiline karar verilmesini arz ederiz.",
    ],
    "Ek-1 Kira sözleşmesi.docx": [
        "EK-1 KİRA SÖZLEŞMESİ",
        "Kiraya veren : Deniz Sentetik",
        "Kiracı : Kaan Örnek",
        "Kiralanan : Karşıyaka / İzmir, 3 numaralı daire",
        "Kira başlangıç tarihi : 01.04.2023",
        "Aylık kira bedeli : 15.000,00 TL; her ayın 5'ine kadar kiraya verenin banka hesabına ödenir.",
    ],
    "Ek-2 İhtarname.docx": [
        "EK-2 İHTARNAME",
        "Keşide eden : Deniz Sentetik",
        "Muhatap : Kaan Örnek",
        "Ödenmeyen 45.000,00 TL kira bedelinin işbu ihtarnamenin tebliğinden itibaren 30 gün içinde ödenmesini, "
        "aksi halde tahliye ve tahsil için yasal yollara başvurulacağını ihtaren bildiririz.",
        "Tarih : 10.04.2025",
    ],
}


def docx_baytlari(satirlar: list[str]) -> bytes:
    belge = docx.Document()
    for satir in satirlar:
        belge.add_paragraph(satir)
    tampon = io.BytesIO()
    belge.save(tampon)
    return tampon.getvalue()


def main() -> None:
    KLASOR.mkdir(parents=True, exist_ok=True)
    for ad, satirlar in BELGELER.items():
        (KLASOR / ad).write_bytes(docx_baytlari(satirlar))
        print(f"Yazıldı: {KLASOR / ad}")


if __name__ == "__main__":
    main()
