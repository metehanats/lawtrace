"""Model bölümlemesinin kaynak doğrulaması (model çağrılmaz; yanıt elle verilir)."""

from app.analiz.dilekce_model import model_ile_bolumle, model_yanitini_dogrula
from app.analiz.iddia import DosyaBelgesi, Sayfa, dilekce_olabilir, harita_olustur, kayitli_bolum

METIN = (
    "ÖRNEK 1. ASLİYE HUKUK MAHKEMESİ'NE\n\nDAVACI : Uydurma Kişi\n\n"
    "ANLATIM\n"
    "1.1. Taraflar arasında 02.01.2024 tarihinde\nsözleşme imzalanmıştır.\n"
    "1.2. Davalı bedeli ödememiştir.\n\n"
    "KANITLAR\n- Sözleşme ve ekleri\n- Tanık\n\nİSTEM\nKabulünü talep ederiz."
)
SAYFALAR = [Sayfa(1, METIN)]


def test_kaynakta_bulunan_iddia_ve_deliller_alinir_isaret_atilir():
    yanit = {
        "iddialar": [
            {"sayfa": 1, "baslangic": "1.1. Taraflar arasında 02.01.2024", "bitis": "sözleşme imzalanmıştır."},
            {"sayfa": 1, "baslangic": "Davalı bedeli", "bitis": "bedeli ödememiştir"},
        ],
        "deliller": [{"sayfa": 1, "kalem": "- Sözleşme ve ekleri"}, {"sayfa": 1, "kalem": "Tanık"}],
    }
    d, reddedilen = model_yanitini_dogrula(yanit, SAYFALAR)
    assert reddedilen == []
    assert [p.metin for p in d.iddialar] == [
        "Taraflar arasında 02.01.2024 tarihinde\nsözleşme imzalanmıştır", "Davalı bedeli ödememiştir"]
    assert [p.metin for p in d.deliller] == ["Sözleşme ve ekleri", "Tanık"]
    for p in d.iddialar + d.deliller:
        assert METIN[p.bas:p.bit] == p.metin


def test_uydurulan_iddia_ve_kalem_reddedilir():
    yanit = {
        "iddialar": [{"sayfa": 1, "baslangic": "Davalı 5.000 TL borcunu", "bitis": "ödememiştir"}],
        "deliller": [{"sayfa": 1, "kalem": "Banka dekontları"}],
    }
    d, reddedilen = model_yanitini_dogrula(yanit, SAYFALAR)
    assert d.iddialar == [] and d.deliller == []
    assert len(reddedilen) == 2


def test_sonu_kopyalanmayan_iddia_paragraf_sonunda_biter():
    # Başı doğrulanır; model sonu değiştirerek yazdıysa iddia cümle sonuyla biten satırda kapanır
    yanit = {"iddialar": [{"sayfa": 1, "baslangic": "Taraflar arasında", "bitis": "sözleşme imzalandı"}],
             "deliller": []}
    d, _ = model_yanitini_dogrula(yanit, SAYFALAR)
    assert [p.metin for p in d.iddialar] == ["Taraflar arasında 02.01.2024 tarihinde\nsözleşme imzalanmıştır"]


def test_birlestirilen_numarasiz_paragraflar_satir_satir_bolunur():
    # Demo cevap dilekçesinde model üç ayrı satırı tek iddia döndürmüştü
    metin = ("CEVAP DİLEKÇESİ\nDavacının iddiaları yerinde değildir.\n"
             "Sözleşme tarihi 04.11.2024'tür; bildirilen tarih hatalıdır.\n"
             "Talep edilen tutar 368.420,50 TL olup\nindirilmesi gerekir.")
    yanit = {"iddialar": [{"sayfa": 1, "baslangic": "Davacının iddiaları", "bitis": "indirilmesi gerekir."}],
             "deliller": []}
    d, _ = model_yanitini_dogrula(yanit, [Sayfa(1, metin)])
    assert [p.metin for p in d.iddialar] == [
        "Davacının iddiaları yerinde değildir", "Sözleşme tarihi 04.11.2024'tür; bildirilen tarih hatalıdır",
        "Talep edilen tutar 368.420,50 TL olup\nindirilmesi gerekir"]


def test_ortasindan_baslatilan_iddia_satir_basina_uzar_bas_etiketi_alinmaz():
    # Zorlayıcı deneme: model iddianın başı olarak içindeki tırnaklı alıntıyı yazmıştı
    metin = ("OLAYLAR\n1. Davalı, TBK 1. madde anlamında \"kabul ediyorum\" sözleriyle bildirmiştir.\n"
             "AÇIKLAMALAR: Müvekkil malları teslim etmiştir.")
    yanit = {"iddialar": [{"sayfa": 1, "baslangic": "\"kabul ediyorum\" sözleriyle", "bitis": "bildirmiştir."},
                          {"sayfa": 1, "baslangic": "malları teslim", "bitis": "etmiştir."}], "deliller": []}
    d, _ = model_yanitini_dogrula(yanit, [Sayfa(1, metin)])
    assert [p.metin for p in d.iddialar] == [
        "Davalı, TBK 1. madde anlamında \"kabul ediyorum\" sözleriyle bildirmiştir",
        "Müvekkil malları teslim etmiştir"]


def test_son_ifade_paragrafta_tekrarlansa_da_iddia_satir_sonuna_kadar_surer():
    metin = "AÇIKLAMALAR\nDavalı ödemeyi erteledi. Sonra yine ödemeyi erteledi.\nDELİLLER"
    yanit = {"iddialar": [{"sayfa": 1, "baslangic": "Davalı ödemeyi", "bitis": "ödemeyi erteledi."}],
             "deliller": []}
    d, _ = model_yanitini_dogrula(yanit, [Sayfa(1, metin)])
    assert [p.metin for p in d.iddialar] == ["Davalı ödemeyi erteledi. Sonra yine ödemeyi erteledi"]


def test_zorlayici_ikinci_tur_bulgulari():
    # "1 - " numarası tiresiyle birlikte atılır
    metin = "AÇIKLAMALAR\n1 - Müvekkil 07.08.2024 günü yaralanmıştır.\n\nDELİLLER : Yazışmalar, sözleşme."
    yanit = {"iddialar": [{"sayfa": 1, "baslangic": "1 - Müvekkil 07.08.2024", "bitis": "yaralanmıştır."}],
             "deliller": [{"sayfa": 1, "kalem": "\"Yazışmalar, sözleşme.\""}]}
    d, _ = model_yanitini_dogrula(yanit, [Sayfa(1, metin)])
    assert [p.metin for p in d.iddialar] == ["Müvekkil 07.08.2024 günü yaralanmıştır"]
    assert [p.metin for p in d.deliller] == ["Yazışmalar", "sözleşme"]
    # İddiasız belgede delil kalemi alınmaz (model tutanaktaki mal listesini delil sanmıştı)
    tutanak = "TESLİM TUTANAĞI\nDavacı: Ayşe\n1. 40 koli zeytinyağı\n2. 25 çuval un"
    d, red = model_yanitini_dogrula(
        {"iddialar": [], "deliller": [{"sayfa": 1, "kalem": "koli zeytinyağı"}]}, [Sayfa(1, tutanak)])
    assert d.deliller == [] and red
    # Taraf satırları dilekçe başlığı sayılmaz
    assert not dilekce_olabilir("Teslim tutanağı.pdf", [Sayfa(1, "TESLİM TUTANAĞI\nDavacı: A\nDavalı: B")])


def test_ayni_iddia_iki_kez_yazilirsa_bir_kez_alinir():
    h = {"sayfa": 1, "baslangic": "Davalı bedeli", "bitis": "ödememiştir"}
    d, _ = model_yanitini_dogrula({"iddialar": [h, dict(h)], "deliller": []}, SAYFALAR)
    assert len(d.iddialar) == 1


def test_bos_ya_da_bozuk_yanit_bos_sonuc_verir():
    assert model_yanitini_dogrula({}, SAYFALAR)[0].iddialar == []
    assert model_yanitini_dogrula({"iddialar": [{"sayfa": "x"}], "deliller": None}, SAYFALAR)[0].iddialar == []


def test_sayfa_isareti_modele_belge_sayfa_numarasiyla_verilir():
    class Model:
        def json_tamamla(self, sistem, kullanici, sema):
            self.istem = kullanici
            return {"iddialar": [], "deliller": []}
    m = Model()
    model_ile_bolumle(m, [Sayfa(3, "ilk"), Sayfa(4, "ikinci")])
    assert "[SAYFA 3]" in m.istem and "[SAYFA 4]" in m.istem


def test_dilekce_olabilir():
    assert dilekce_olabilir("x.pdf", SAYFALAR)                         # makama hitap
    assert dilekce_olabilir("Cevap dilekçesi.docx", [Sayfa(1, "metin")])
    assert not dilekce_olabilir("Fatura.pdf", [Sayfa(1, "FATURA\nTutar: 1.000 TL")])


def test_harita_kayitli_model_bolumunu_kullanir_uyusmazsa_kurallara_duser():
    d, _ = model_yanitini_dogrula(
        {"iddialar": [{"sayfa": 1, "baslangic": "Davalı bedeli", "bitis": "ödememiştir"}], "deliller": []}, SAYFALAR)
    kayit = {"iddialar": [vars(p) for p in d.iddialar], "deliller": []}
    belge = DosyaBelgesi("d", "Dava dilekçesi.pdf", SAYFALAR)
    h = harita_olustur([belge], [], None, {"d": kayit})
    assert [i.metin for i in h[0].iddialar] == ["Davalı bedeli ödememiştir"]
    # Sayfa metni değişmişse kayıt kullanılmaz
    assert kayitli_bolum(kayit, [Sayfa(1, "başka metin")]) is None
    assert kayitli_bolum({"iddialar": [], "deliller": []}, SAYFALAR) is None


# Sayfa sonunda bölünen iddia (zorlayıcı denemede devamı ayrı iddia görünüyordu)
S1 = ("ÖRNEK 2. ASLİYE TİCARET MAHKEMESİ'NE\n\nAÇIKLAMALAR\n"
      "1. Davalı teslim aldığı makineyi 10.03.2025 tarihinden sonra da\n"
      "- 1 -\n")
S2 = ("şantiyede kullanmaya devam etmiştir.\n"
      "2. Davalı bedeli ödememiştir.\n\nDELİLLER\n- Teslim tutanağı")
IKI_SAYFA = [Sayfa(1, S1), Sayfa(2, S2)]


class _Model:
    def __init__(self, yanit):
        self.yanit = yanit

    def json_tamamla(self, sistem, kullanici, sema):
        return self.yanit


def test_sayfa_sonunda_bolunen_iddia_devamiyla_tek_iddiadir():
    # Model devamı ayrı iddia yazmış
    yanit = {"iddialar": [
        {"sayfa": 1, "baslangic": "Davalı teslim aldığı", "bitis": "sonra da"},
        {"sayfa": 2, "baslangic": "şantiyede kullanmaya", "bitis": "devam etmiştir"},
        {"sayfa": 2, "baslangic": "Davalı bedeli", "bitis": "ödememiştir"}], "deliller": []}
    d, _ = model_ile_bolumle(_Model(yanit), IKI_SAYFA)
    assert len(d.iddialar) == 2
    ilk = d.iddialar[0]
    assert ilk.tam_metin == ("Davalı teslim aldığı makineyi 10.03.2025 tarihinden sonra da "
                             "şantiyede kullanmaya devam etmiştir")
    assert (ilk.devam.sayfa_no, S2[ilk.devam.bas:ilk.devam.bit]) == (2, ilk.devam.metin)
    # Model devamı hiç yazmamış: sonraki sayfanın ilk paragrafı alınır, ikinci iddiaya taşmaz
    yanit["iddialar"].pop(1)
    d, _ = model_ile_bolumle(_Model(yanit), IKI_SAYFA)
    assert [p.tam_metin for p in d.iddialar] == [ilk.tam_metin, "Davalı bedeli ödememiştir"]


def test_cumlesi_biten_ya_da_buyuk_harfle_suren_sayfa_birlestirilmez():
    yanit = {"iddialar": [{"sayfa": 1, "baslangic": "Davalı teslim aldığı", "bitis": "sonra da"},
                          {"sayfa": 2, "baslangic": "Davalı bedeli", "bitis": "ödememiştir"}], "deliller": []}
    biten = [Sayfa(1, S1.replace("sonra da\n", "sonra da kullanmıştır.\n")), Sayfa(2, S2)]
    assert all(p.devam is None for p in model_ile_bolumle(_Model(yanit), biten)[0].iddialar)
    buyuk = [Sayfa(1, S1), Sayfa(2, S2.replace("şantiyede", "Şantiyede"))]
    assert all(p.devam is None for p in model_ile_bolumle(_Model(yanit), buyuk)[0].iddialar)


def test_harita_devami_kaydeder_dogrular_ve_degerleri_iki_sayfadan_alir():
    from dataclasses import asdict

    from app.analiz.iddia import DegerBulgusu
    yanit = {"iddialar": [{"sayfa": 1, "baslangic": "Davalı teslim aldığı", "bitis": "sonra da"}], "deliller": []}
    d, _ = model_ile_bolumle(_Model(yanit), IKI_SAYFA)
    kayit = {"iddialar": [asdict(p) for p in d.iddialar], "deliller": []}
    belge = DosyaBelgesi("d", "Dava dilekçesi.pdf", IKI_SAYFA)
    h = harita_olustur([belge], [], None, {"d": kayit})
    i = h[0].iddialar[0]
    assert i.metin.endswith("şantiyede kullanmaya devam etmiştir") and i.devam_sayfa_no == 2
    assert (i.devam_bas, i.devam_bit) == (d.iddialar[0].devam.bas, d.iddialar[0].devam.bit)
    # Devamın sayfası değişmişse kayıt kullanılmaz
    assert kayitli_bolum(kayit, [Sayfa(1, S1), Sayfa(2, "başka")]) is None
    # Devamdaki değer de iddiaya bağlanır: tutanakta aynı tarih geçiyor
    s2 = S2.replace("etmiştir", "etmiştir (12.04.2025)")
    sayfalar = [Sayfa(1, S1), Sayfa(2, s2)]
    d, _ = model_ile_bolumle(_Model(yanit), sayfalar)
    kayit = {"iddialar": [asdict(p) for p in d.iddialar], "deliller": []}
    t = s2.index("12.04.2025")

    def bulgu(i, belge, sayfa, bas):
        return DegerBulgusu(i, belge, sayfa, "tarih", "2025-04-12", "12.04.2025", bas, bas + 10,
                            "12.04.2025", bas, bas + 10, "onaylandi")
    tutanak = DosyaBelgesi("t", "Teslim tutanağı.pdf", [Sayfa(1, "Teslim 12.04.2025")])
    h = harita_olustur([DosyaBelgesi("d", "Dava dilekçesi.pdf", sayfalar), tutanak],
                       [bulgu("b1", "d", 2, t), bulgu("b2", "t", 1, 7)], None, {"d": kayit})
    assert ("ayni_deger", "t") in [(b.tur, b.belge_id) for b in h[0].iddialar[0].baglar]
