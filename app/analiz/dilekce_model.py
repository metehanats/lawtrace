"""Dilekçe bölümlemesi yerel modelle: iddialar ve delil kalemleri, kaynakla doğrulanarak.

Kural tabanlı bölümleme (iddia.bolumle) yalnızca bildiği başlık ve numara biçimlerini tanır; her yeni
yazım biçiminde kırılıyordu (2026-12-10 ölçümü: yeni saklı setlerde iddia bölümleme %0–25). Burada
model dilekçeyi okur ve bulduklarını sayfadan HARFİ HARFİNE kopyalar:
- her iddia için ilk ve son birkaç kelime ("baslangic", "bitis"),
- her delil kalemi için kalemin kendisi.
Kod bunları sayfada arar; bulamadığını atar. Böylece modelin uydurduğu bir iddia ya da kalem
haritaya giremez, her parçanın kaynakta işaretlenebilir bir yeri olur.

Model iddia ya da delil bulamazsa (dilekçe değilse) boş sonuç döner; harita o belgeyi dilekçe saymaz.
"""

import re

from app.analiz.cikarim import _SAYFA_ISARETI, _istem, _parcala, alinti_bul
from app.analiz.iddia import EN_KISA_IDDIA, Dilekce, Parca, Sayfa
from app.analiz.modeller import DilModeli

# dilekce-2: sayfa sonunda bölümün bitmediği eklendi (demo dava dilekçesinde 2. sayfadaki iddialar kaçıyordu)
ISTEM_SURUMU = "dilekce-2"

SISTEM = """Sen Türk hukukunda dava dilekçelerini okuyan bir yardımcısın.
Görevin, verilen dilekçedeki İDDİALARI ve DELİL KALEMLERİNİ ayırmak.

İddialar:
- Olayların, açıklamaların, vakıaların ya da savunmaların anlatıldığı bölümdeki her ayrı iddia.
  Numaralı ya da işaretli yazılmışsa her madde, değilse her paragraf bir iddiadır.
- Bölüm sayfa sonunda bitmez: sonraki sayfada yeni bir bölüm başlığı (ör. HUKUKİ SEBEPLER, DELİLLER,
  SONUÇ) gelene kadar oradaki paragraflar da iddiadır. Her sayfayı sonuna kadar oku.
- Taraf bilgileri, konu, hukuki sebepler, sonuç ve istem, ekler iddia DEĞİLDİR.
- "baslangic": iddianın ilk 4-8 kelimesi; "bitis": son 3-6 kelimesi. İkisini de dilekçeden
  HARFİ HARFİNE kopyala; madde numarasını ya da işaretini (1., a), I-, §2, -) katma.
- "sayfa": iddianın başladığı sayfa ([SAYFA n] işaretindeki n).

Delil kalemleri:
- Deliller bölümündeki her kalem ayrı yazılır ("A, B ve C" üç kalemdir).
- "kalem": kalemin metni, dilekçeden HARFİ HARFİNE; numarasını ya da işaretini katma.

Dilekçe değilse ya da böyle bölümler yoksa boş liste döndür. Metinde olmayan hiçbir şey yazma."""

SEMA = {
    "type": "object",
    "properties": {
        "iddialar": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"sayfa": {"type": "integer"}, "baslangic": {"type": "string"},
                               "bitis": {"type": "string"}},
                "required": ["sayfa", "baslangic", "bitis"],
            },
        },
        "deliller": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"sayfa": {"type": "integer"}, "kalem": {"type": "string"}},
                "required": ["sayfa", "kalem"],
            },
        },
    },
    "required": ["iddialar", "deliller"],
}

# Model işareti katarsa ya da sayfadaki eşleşme işaretle başlarsa atılır:
# "1.", "1.1.", "(2)", "a)", "(b)", "I-", "IV.", "§3", "-", "•"
_MADDE_ISARETI = re.compile(
    r"^[ \t]*(?:§[ \t]*\d{1,3}|\(?\d{1,2}(?:\.\d{1,2})*(?:[ \t]*[.)-])?|\(?[a-zA-ZçğıöşüÇĞİÖŞÜ][.)]"
    r"|\(?[IVXivx]{1,5}[.)-]"
    r"|[-•*–])[ \t]+"
)
# Tek bir iddia bundan uzunsa model başlangıç/bitişi yanlış eşlemiştir
EN_UZUN_IDDIA = 3000


def _temiz(alinti: str) -> str:
    a = _SAYFA_ISARETI.sub("", str(alinti or "")).strip()
    a = _MADDE_ISARETI.sub("", a, count=1).strip()
    # Model kalemi tırnak içine alabiliyor ('"Yazışmalar, sözleşme."')
    return a.strip("\"'“”‘’").strip()


def _bul(sayfalar: list[Sayfa], sayfa_no, alinti: str, nereden: int = 0) -> tuple[int, int, int] | None:
    """(sayfa sırası, bas, bit); önce modelin dediği sayfada, sonra diğerlerinde."""
    sira = [i for i, s in enumerate(sayfalar) if s.sayfa_no == sayfa_no]
    sira += [i for i in range(len(sayfalar)) if i not in sira]
    for i in sira:
        metin = sayfalar[i].metin
        if (k := alinti_bul(metin[nereden:], alinti)) is not None:
            return i, k[0] + nereden, k[1] + nereden
    return None


_CUMLE_SONU = (".", "!", "?", ":", ";")


def _satir_basi(metin: str, konum: int) -> int:
    """Model iddiayı ortasından başlatabiliyor (zorlayıcı denemede tırnaklı alıntıdan başlattı): iddia
    satırın başından başlar. Satırda iki nokta varsa ("AÇIKLAMALAR: Müvekkil …") sonuncusundan sonra."""
    satir_basi = metin.rfind("\n", 0, konum) + 1
    on = metin[satir_basi:konum]
    return satir_basi + on.rfind(":") + 1 if ":" in on else satir_basi


def _paragraf_sonu(metin: str, konum: int) -> int:
    """`konum`dan sonra paragrafın bittiği yer: cümle sonuyla biten satır, boş satırdan ya da
    madde işaretiyle başlayan satırdan önce."""
    son = metin.find("\n", konum)
    while son >= 0:
        if metin[:son].rstrip().endswith(_CUMLE_SONU):
            return son
        sonraki = metin.find("\n", son + 1)
        satir = metin[son + 1: sonraki if sonraki >= 0 else len(metin)]
        if not satir.strip() or _MADDE_ISARETI.match(satir):
            return son
        son = sonraki
    return len(metin)


_YENI_CUMLE_SATIRI = re.compile(r"[.!?][ \t]*\n(?=[ \t]*[A-ZÇĞİÖŞÜ])")


def _satirlara_bol(sayfa: Sayfa, bas: int, bit: int) -> list[Parca]:
    """Model numarasız ardışık paragrafları tek iddia yapabiliyor (demo cevap dilekçesi: üç satır tek iddia).
    Cümle sonuyla biten ve ardından büyük harfle yeni satır gelen yerden bölünür; satırı bölünmüş tek
    cümle ("… tarihinde\\nsağlam olarak …") bölünmez."""
    parcalar, simdiki = [], bas
    for m in _YENI_CUMLE_SATIRI.finditer(sayfa.metin, bas, bit):
        if p := _parca(sayfa, simdiki, m.start() + 1):
            parcalar.append(p)
        simdiki = m.end()
    if p := _parca(sayfa, simdiki, bit):
        parcalar.append(p)
    return parcalar


def _parca(sayfa: Sayfa, bas: int, bit: int) -> Parca | None:
    metin = sayfa.metin[bas:bit]
    bas += len(metin) - len(metin.lstrip())
    if m := _MADDE_ISARETI.match(sayfa.metin[bas:bit]):
        bas += m.end()
    metin = sayfa.metin[bas:bit]
    bit -= len(metin) - len(metin.rstrip(" \t\n.,;"))
    return Parca(sayfa.sayfa_no, bas, bit, sayfa.metin[bas:bit]) if bit > bas else None


def model_yanitini_dogrula(yanit: dict, sayfalar: list[Sayfa]) -> tuple[Dilekce, list[str]]:
    """Modelin yanıtından kaynakta bulunan iddia ve delilleri çıkarır; reddedilenlerin nedenlerini döndürür."""
    reddedilen: list[str] = []
    iddialar: list[Parca] = []
    for h in yanit.get("iddialar") or []:
        bas_a, bit_a = _temiz(h.get("baslangic")), _temiz(h.get("bitis"))
        if not (b := _bul(sayfalar, h.get("sayfa"), bas_a)):
            reddedilen.append(f"iddia başı belgede yok: {bas_a[:40]!r}")
            continue
        i, bas, ilk_bit = b
        sayfa = sayfalar[i]
        bas = _satir_basi(sayfa.metin, bas)
        # Bitiş, başlangıçla aynı sayfada ve ondan sonra aranır (alıntı tek sayfada kalır)
        k = alinti_bul(sayfa.metin[bas:], bit_a) if bit_a else None
        # Model sonu birebir kopyalamadıysa (geliştirme ölçümünde kaçanların çoğu) iddia paragraf
        # sonunda biter: başı doğrulanmıştır, sonu belgenin kendi yapısından bulunur
        # Bulunan sondan sonra da satır sonuna kadar uzatılır: aynı ifade paragrafta daha önce geçiyorsa
        # ilk geçtiği yerde kesilmesin (zorlayıcı denemede iddialar paragrafın ortasında bitiyordu)
        bit = _paragraf_sonu(sayfa.metin, max(bas + k[1], ilk_bit) if k is not None else ilk_bit)
        if bit - bas > EN_UZUN_IDDIA:
            reddedilen.append(f"iddia çok uzun: {bas_a[:40]!r}")
            continue
        for p in _satirlara_bol(sayfa, bas, bit):
            if len(p.metin) >= EN_KISA_IDDIA:
                iddialar.append(p)

    deliller: list[Parca] = []
    for d in yanit.get("deliller") or []:
        kalem = _temiz(d.get("kalem"))
        # Model birkaç kalemi tek kalem yazabiliyor ("Yazışmalar, sözleşme"): bütün olarak
        # bulunsa da virgüllerden bölünür; her parça ayrıca kaynakta aranır
        for parca in [k.strip(" .") for k in re.split(r"[,;]", kalem)]:
            if not re.search(r"[^\W\d_]{3}", parca):
                continue
            if not (b := _bul(sayfalar, d.get("sayfa"), parca)):
                reddedilen.append(f"delil kalemi belgede yok: {parca[:40]!r}")
                continue
            i, bas, bit = b
            if p := _parca(sayfalar[i], bas, bit):
                deliller.append(p)

    # İddiası olmayan "dilekçe" dilekçe değildir: model tutanaktaki mal listesini delil sanabiliyor
    # (zorlayıcı denemenin ikinci turu). Bu durumda hiçbir şey alınmaz; harita kurallara düşer.
    if not iddialar and deliller:
        reddedilen.append("iddia yok, delil kalemleri alınmadı (dilekçe sayılmadı)")
        deliller = []
    return Dilekce(_ortusmeyen(iddialar), _ortusmeyen(deliller)), reddedilen


def _ortusmeyen(parcalar: list[Parca]) -> list[Parca]:
    """Belge sırasına dizer; öncekiyle örtüşen parçayı atar (model aynı iddiayı iki kez yazabilir)."""
    sonuc: list[Parca] = []
    for p in sorted(parcalar, key=lambda p: (p.sayfa_no, p.bas, -p.bit)):
        if sonuc and sonuc[-1].sayfa_no == p.sayfa_no and p.bas < sonuc[-1].bit:
            continue
        sonuc.append(p)
    return sonuc


# Sayfa sonundaki ya da başındaki yalnız sayfa numarası satırı ("- 2 -", "2", "Sayfa 2/3") metin sayılmaz
_SAYFA_NUMARASI = re.compile(r"^\s*(?:-\s*)?(?:sayfa\s*)?\d+(?:\s*/\s*\d+)?(?:\s*-)?\s*$", re.IGNORECASE)


def _bos_ya_da_numara(metin: str) -> bool:
    return all(not s.strip() or _SAYFA_NUMARASI.match(s) for s in metin.split("\n"))


def _sayfa_sonunu_birlestir(iddialar: list[Parca], sayfalar: list[Sayfa]) -> list[Parca]:
    """Sayfanın son satırında cümle bitmeden kesilen iddia, sonraki sayfanın başındaki küçük harfle
    başlayan metinle tek iddia yapılır (zorlayıcı denemede devamı ayrı iddia görünüyordu). Devamı
    modelin ayrı iddia olarak verdiği parçadır; vermediyse sonraki sayfanın ilk paragrafıdır."""
    sira = {s.sayfa_no: i for i, s in enumerate(sayfalar)}
    sonuc: list[Parca] = []
    kalan = list(iddialar)
    while kalan:
        a = kalan.pop(0)
        i = sira[a.sayfa_no]
        if i + 1 < len(sayfalar) and a.devam is None and _bos_ya_da_numara(sayfalar[i].metin[a.bit:]):
            sonraki = sayfalar[i + 1]
            bas = len(sonraki.metin) - len(sonraki.metin.lstrip())
            # Başta yalnız sayfa numarası satırı olabilir
            while (sat := sonraki.metin.find("\n", bas)) >= 0 and _SAYFA_NUMARASI.match(sonraki.metin[bas:sat]):
                bas = sat + 1 + len(sonraki.metin[sat + 1:]) - len(sonraki.metin[sat + 1:].lstrip())
            if bas < len(sonraki.metin) and sonraki.metin[bas].islower():
                ayni_sayfada = kalan and kalan[0].sayfa_no == sonraki.sayfa_no
                if ayni_sayfada and kalan[0].bas == bas:
                    a.devam = kalan.pop(0)
                else:
                    # Devam, sonraki sayfadaki ilk iddiaya taşmaz
                    bit = _paragraf_sonu(sonraki.metin, bas)
                    a.devam = _parca(sonraki, bas, min(bit, kalan[0].bas) if ayni_sayfada else bit)
        sonuc.append(a)
    return sonuc


def model_ile_bolumle(model: DilModeli, sayfalar: list[Sayfa]) -> tuple[Dilekce, list[str]]:
    iddialar: list[Parca] = []
    deliller: list[Parca] = []
    reddedilen: list[str] = []
    for parca in _parcala([s.metin for s in sayfalar]):
        # _parcala sıra numarası verir (1'den); modele belgenin kendi sayfa numarası gösterilir
        yanit = model.json_tamamla(SISTEM, _istem([(sayfalar[n - 1].sayfa_no, m) for n, m in parca]), SEMA)
        d, r = model_yanitini_dogrula(yanit, sayfalar)
        iddialar += d.iddialar
        deliller += d.deliller
        reddedilen += r
    return Dilekce(_sayfa_sonunu_birlestir(_ortusmeyen(iddialar), sayfalar), _ortusmeyen(deliller)), reddedilen
