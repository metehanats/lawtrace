"""İşçi nabzı ve sistem durumu: işçi çalışmıyorken bekleyen görev varsa bu görülebilmeli. Veriler sentetiktir."""

import threading
from contextlib import contextmanager

from sqlalchemy import text

from app.belge.isci import nabiz_dongusu, nabiz_yaz
from app.sistem import isci_durumu
from conftest import ekle
from test_sema import _belge_ekle


def _temiz(conn):
    # Geliştirme makinesinde çalışan gerçek işçinin satırı testi etkilemesin (işlem sonunda geri alınır)
    conn.execute(text("DELETE FROM isci_nabzi"))


def _gorev(conn, dava, adim, icerik):
    belge = _belge_ekle(conn, dava, icerik)
    return ekle(conn, "INSERT INTO isleme_gorevi (belge_id, adim) VALUES (:b, :a)", b=belge, a=adim)


def test_nabiz_yoksa_isci_calismiyor_bekleyen_gorev_islenmeyecek(conn, dava):
    _temiz(conn)
    _gorev(conn, dava, "metin_cikarma", b"bir")
    d = isci_durumu(conn, dava["buro"])
    assert (d["isci_calisiyor"], d["bekleyen_gorev"], d["islenmeyen_gorev"], d["son_nabiz"]) == (False, 1, 1, None)


def test_taze_nabiz_isciyi_calisiyor_gosterir_eski_nabiz_gostermez(conn, dava):
    _temiz(conn)
    _gorev(conn, dava, "ocr", b"iki")
    nabiz_yaz(conn, ("metin_cikarma", "ocr", "analiz"), ilk=True)
    d = isci_durumu(conn, dava["buro"])
    assert d["isci_calisiyor"] and d["bekleyen_gorev"] == 1 and d["islenmeyen_gorev"] == 0
    conn.execute(text("UPDATE isci_nabzi SET son_nabiz = now() - interval '5 minutes'"))
    d = isci_durumu(conn, dava["buro"])
    assert not d["isci_calisiyor"] and d["islenmeyen_gorev"] == 1


def test_yalnizca_alinmayan_turdeki_gorevler_islenmeyecek_sayilir(conn, dava):
    _temiz(conn)
    _gorev(conn, dava, "ocr", b"uc")
    _gorev(conn, dava, "analiz", b"dort")
    nabiz_yaz(conn, ("analiz",), ilk=True)          # yalnızca analiz alan bir işçi çalışıyor
    d = isci_durumu(conn, dava["buro"])
    assert d["isci_calisiyor"] and d["bekleyen_gorev"] == 2 and d["islenmeyen_gorev"] == 1


def test_baska_buronun_gorevleri_sayilmaz(conn, dava):
    _temiz(conn)
    _gorev(conn, dava, "ocr", b"bes")
    diger = ekle(conn, "INSERT INTO buro (ad) VALUES ('Başka Büro')")
    assert isci_durumu(conn, diger)["bekleyen_gorev"] == 0


def test_nabiz_dongusu_hemen_yazar_ve_durunca_cikar(conn):
    _temiz(conn)

    @contextmanager
    def islem_ac():
        yield conn

    dur = threading.Event()
    dur.set()                                       # ilk yazımdan sonra beklemeden çıkmalı
    nabiz_dongusu(islem_ac, ("metin_cikarma", "ocr"), dur, aralik=60)
    satir = conn.execute(text("SELECT adimlar, pid FROM isci_nabzi")).one()
    assert satir.adimlar == "metin_cikarma,ocr" and satir.pid


def test_durum_ucu_oturum_ister_ve_buroya_gore_sayar(conn, dava, istemci):
    _temiz(conn)
    _gorev(conn, dava, "analiz", b"alti")
    yanit = istemci.get("/sistem/durum", headers={"X-Kullanici-Id": str(dava["kullanici"])})
    assert yanit.status_code == 200
    assert yanit.json()["islenmeyen_gorev"] == 1
